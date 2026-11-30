"""
Handler management and workload routes.
"""

from datetime import datetime, timezone

from flask import Blueprint, jsonify, request

from database import db
from models import Handler, Assignment, Report

handlers_bp = Blueprint('handlers_mgmt', __name__, url_prefix='/api/handlers')


# ---------------------------------------------------------------------------
# 1. Handler detail with full assignment history
# ---------------------------------------------------------------------------
@handlers_bp.route('/<int:handler_id>/detail')
def handler_detail(handler_id):
    """Get detailed handler info with assignments and performance metrics."""
    handler = db.session.get(Handler, handler_id)
    if handler is None:
        return jsonify({'error': 'Handler not found'}), 404

    assignments = Assignment.query.filter_by(handler_id=handler_id).all()
    active = [a for a in assignments if a.status == 'Active']
    completed = [a for a in assignments if a.status == 'Completed']

    # Assigned reports
    active_reports = []
    for a in active:
        report = db.session.get(Report, a.report_id)
        if report:
            active_reports.append({
                'assignment': a.to_dict(),
                'report': report.to_dict(),
            })

    return jsonify({
        'handler': handler.to_dict(),
        'metrics': {
            'total_assignments': len(assignments),
            'active_assignments': len(active),
            'completed_assignments': len(completed),
            'reassigned': sum(1 for a in assignments if a.status == 'Reassigned'),
            'utilisation_pct': round(handler.current_workload / handler.max_capacity * 100, 1) if handler.max_capacity > 0 else 0,
            'capacity_remaining': max(0, handler.max_capacity - handler.current_workload),
        },
        'active_reports': active_reports,
        'assignment_history': [a.to_dict() for a in assignments],
    })


# ---------------------------------------------------------------------------
# 2. Handler workload comparison (all handlers side-by-side)
# ---------------------------------------------------------------------------
@handlers_bp.route('/comparison')
def handler_comparison():
    """Side-by-side comparison of all handlers for workload balancing visualisation."""
    handlers = Handler.query.order_by(Handler.corridor, Handler.department).all()

    comparison = []
    for h in handlers:
        active_count = Assignment.query.filter_by(handler_id=h.id, status='Active').count()
        completed_count = Assignment.query.filter_by(handler_id=h.id, status='Completed').count()
        total_count = Assignment.query.filter_by(handler_id=h.id).count()
        utilisation = round(h.current_workload / h.max_capacity * 100, 1) if h.max_capacity > 0 else 0

        comparison.append({
            'id': h.id,
            'name': h.name,
            'department': h.department,
            'corridor': h.corridor,
            'availability': h.availability,
            'max_capacity': h.max_capacity,
            'current_workload': h.current_workload,
            'utilisation_pct': utilisation,
            'active_assignments': active_count,
            'completed_assignments': completed_count,
            'total_assignments': total_count,
            'is_at_capacity': h.current_workload >= h.max_capacity,
            'status_color': (
                '#ef4444' if h.availability == 'Unavailable'
                else '#f59e0b' if utilisation >= 80
                else '#22c55e'
            ),
        })

    # Grouped views
    by_corridor = {}
    by_department = {}
    for c in comparison:
        by_corridor.setdefault(c['corridor'], []).append(c)
        by_department.setdefault(c['department'], []).append(c)

    return jsonify({
        'handlers': comparison,
        'by_corridor': {k: v for k, v in by_corridor.items()},
        'by_department': {k: v for k, v in by_department.items()},
        'chart_data': {
            'labels': [c['name'] for c in comparison],
            'workload': [c['current_workload'] for c in comparison],
            'capacity': [c['max_capacity'] for c in comparison],
            'utilisation': [c['utilisation_pct'] for c in comparison],
            'corridors': [c['corridor'] for c in comparison],
        },
        'summary': {
            'total': len(comparison),
            'available': sum(1 for c in comparison if c['availability'] == 'Available'),
            'at_capacity': sum(1 for c in comparison if c['is_at_capacity']),
            'avg_utilisation': round(
                sum(c['utilisation_pct'] for c in comparison) / len(comparison), 1
            ) if comparison else 0,
        }
    })


# ---------------------------------------------------------------------------
# 3. Resolve an assignment (complete work on a report)
# ---------------------------------------------------------------------------
@handlers_bp.route('/<int:handler_id>/resolve/<int:report_id>', methods=['POST'])
def resolve_assignment(handler_id, report_id):
    """Mark an assignment as completed and resolve the report."""
    handler = db.session.get(Handler, handler_id)
    if handler is None:
        return jsonify({'error': 'Handler not found'}), 404

    report = db.session.get(Report, report_id)
    if report is None:
        return jsonify({'error': 'Report not found'}), 404

    assignment = Assignment.query.filter_by(
        handler_id=handler_id, report_id=report_id, status='Active'
    ).first()

    if assignment is None:
        return jsonify({'error': 'No active assignment found'}), 404

    data = request.get_json(silent=True) or {}

    # Complete the assignment
    assignment.status = 'Completed'
    assignment.notes = data.get('notes', 'Resolved by handler')

    # Update handler workload
    handler.current_workload = max(0, handler.current_workload - 1)

    # Resolve the report
    report.current_status = 'Resolved'
    report.resolved_at = datetime.now(timezone.utc)

    # Add status history
    from models import StatusHistory
    history = StatusHistory(
        report_id=report.id,
        previous_status='Assigned',
        new_status='Resolved',
        updated_by=handler.name,
        remarks=data.get('notes', 'Resolved by handler'),
    )
    db.session.add(history)
    db.session.commit()

    return jsonify({
        'handler': handler.to_dict(),
        'report': report.to_dict(),
        'assignment': assignment.to_dict(),
        'message': f'Report {report.report_id} resolved by {handler.name}'
    })


# ---------------------------------------------------------------------------
# 4. Department overview
# ---------------------------------------------------------------------------
@handlers_bp.route('/departments')
def department_overview():
    """Overview of each department's handler capacity and workload."""
    handlers = Handler.query.all()

    departments = {}
    for h in handlers:
        dept = h.department
        if dept not in departments:
            departments[dept] = {
                'department': dept,
                'handler_count': 0,
                'available_count': 0,
                'total_capacity': 0,
                'total_workload': 0,
                'handlers': [],
            }
        departments[dept]['handler_count'] += 1
        if h.availability == 'Available':
            departments[dept]['available_count'] += 1
        departments[dept]['total_capacity'] += h.max_capacity
        departments[dept]['total_workload'] += h.current_workload
        departments[dept]['handlers'].append(h.to_dict())

    for dept in departments.values():
        cap = dept['total_capacity']
        dept['utilisation_pct'] = round(dept['total_workload'] / cap * 100, 1) if cap > 0 else 0
        dept['capacity_remaining'] = cap - dept['total_workload']

    return jsonify({
        'departments': list(departments.values()),
        'chart_data': {
            'labels': [d['department'] for d in departments.values()],
            'workload': [d['total_workload'] for d in departments.values()],
            'capacity': [d['total_capacity'] for d in departments.values()],
            'utilisation': [d['utilisation_pct'] for d in departments.values()],
        }
    })
