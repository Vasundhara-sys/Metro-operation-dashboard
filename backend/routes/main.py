"""HTTP API for the Metro Station Anomaly Reporter."""
from datetime import datetime, timezone
from flask import Blueprint, current_app, jsonify, request, send_from_directory
from database import db
from models import (Report, Handler, RoutingRule, ClassificationRule, Assignment,
                    StatusHistory, DispatchQueue)
from services.regex_validator import validate_identifiers
from services.classification_engine import classify_anomaly
from services.priority_manager import compute_priority
from services.routing_engine import route_report
from services.dispatch_algorithm import assign_handler
from services.queue_manager import get_queue, dispatch_next

main_bp = Blueprint('main', __name__)


def error(message, status=400):
    return jsonify({'error': message}), status


@main_bp.route('/')
def index():
    return send_from_directory(current_app.static_folder, 'index.html')


@main_bp.route('/ui-guide')
def ui_guide():
    guide_dir = current_app.config.get('FRONTEND_SOURCE_DIR')
    if not guide_dir:
        from pathlib import Path
        guide_dir = Path(__file__).resolve().parents[2] / 'frontend'
    return send_from_directory(guide_dir, 'UI_GUIDE.md')


@main_bp.route('/api/health')
def health():
    return jsonify({'status': 'healthy', 'service': 'Metro Anomaly Reporter Backend'})


@main_bp.route('/api/dashboard')
def dashboard():
    reports = Report.query.all()
    waiting = DispatchQueue.query.filter_by(queue_status='Waiting').count()
    return jsonify({
        'total_reports': len(reports),
        'open_reports': sum(r.current_status not in ('Resolved', 'Rejected') for r in reports),
        'critical_reports': sum(r.priority == 'Critical' and r.current_status not in ('Resolved', 'Rejected') for r in reports),
        'manual_review': sum(bool(r.needs_manual_review) for r in reports),
        'waiting_dispatch': waiting,
        'available_handlers': Handler.query.filter_by(availability='Available').count(),
        'reports_by_status': {status: sum(r.current_status == status for r in reports) for status in sorted({r.current_status for r in reports})},
        'recent_reports': [r.to_dict() for r in Report.query.order_by(Report.submitted_at.desc()).limit(8).all()]
    })


@main_bp.route('/api/reports', methods=['GET', 'POST'])
def reports():
    if request.method == 'GET':
        query = Report.query
        status = request.args.get('status')
        category = request.args.get('category')
        search = request.args.get('q', '').strip()
        if status:
            query = query.filter_by(current_status=status)
        if category:
            query = query.filter_by(category=category)
        if search:
            pattern = f'%{search}%'
            query = query.filter(db.or_(Report.report_id.ilike(pattern), Report.station_code.ilike(pattern), Report.description.ilike(pattern), Report.reporter_name.ilike(pattern)))
        return jsonify([r.to_dict() for r in query.order_by(Report.submitted_at.desc()).all()])

    data = request.get_json(silent=True) or {}
    required = ('reporter_name', 'employee_id', 'station_code', 'anomaly_code', 'description')
    missing = [field for field in required if not str(data.get(field, '')).strip()]
    if missing:
        return error('Required fields missing: ' + ', '.join(missing))
    identifiers = validate_identifiers(data['station_code'], data['anomaly_code'])
    if not identifiers['all_valid']:
        return jsonify({'error': 'Station or anomaly code is invalid', 'validation': identifiers}), 422
    latest = Report.query.order_by(Report.id.desc()).first()
    report_id = f"RPT-{(latest.id + 1 if latest else 1):04d}"
    report = Report(
        report_id=report_id,
        reporter_name=data['reporter_name'].strip(),
        employee_id=data['employee_id'].strip(),
        station_code=identifiers['station_code']['regex']['normalized'],
        anomaly_code=identifiers['anomaly_code']['regex']['normalized'],
        description=data['description'].strip(),
        urgency=data.get('urgency', 'Medium'),
        dfa_station_result=identifiers['dfa_station_result'],
        regex_station_result=identifiers['regex_station_result'],
        dfa_anomaly_result=identifiers['dfa_anomaly_result'],
        regex_anomaly_result=identifiers['regex_anomaly_result'],
        dfa_regex_agreement=identifiers['dfa_regex_agreement'],
        validation_status='valid'
    )
    db.session.add(report)
    db.session.flush()
    classification = classify_anomaly(report.anomaly_code, report.description)
    priority = compute_priority(classification['category'], report.description, report.urgency)
    report.category = classification['category']
    report.priority = priority['priority']
    report.classification_result = classification['classification_result']
    report.matched_rule = classification['matched_rule']
    report.needs_manual_review = classification['needs_manual_review']
    report.current_status = 'Classified'
    routing = route_report(report)
    report.corridor = routing.get('corridor')
    report.zone_prefix = routing.get('zone_prefix')
    report.routing_decision = routing.get('routing_decision')
    report.current_status = 'Routed'
    db.session.add(StatusHistory(report_id=report.id, previous_status='Submitted', new_status='Routed', updated_by=report.reporter_name, remarks=report.routing_decision))
    db.session.commit()
    assignment = assign_handler(report, routing)
    db.session.add(StatusHistory(report_id=report.id, previous_status='Routed', new_status=report.current_status, updated_by='System', remarks=assignment['reason']))
    db.session.commit()
    return jsonify({'report': report.to_dict(), 'validation': identifiers, 'classification': classification, 'priority': priority, 'routing': routing, 'assignment': assignment}), 201


@main_bp.route('/api/reports/<int:report_id>', methods=['GET'])
def report_detail(report_id):
    report = db.session.get(Report, report_id)
    if report is None:
        return error('Report not found', 404)
    result = report.to_dict()
    result['handler'] = report.assigned_handler.to_dict() if report.assigned_handler else None
    result['history'] = [h.to_dict() for h in StatusHistory.query.filter_by(report_id=report.id).order_by(StatusHistory.updated_at.asc()).all()]
    result['assignments'] = [a.to_dict() for a in Assignment.query.filter_by(report_id=report.id).all()]
    result['dispatch_entries'] = [q.to_dict() for q in DispatchQueue.query.filter_by(report_id=report.id).all()]
    return jsonify(result)


@main_bp.route('/api/reports/<int:report_id>/status', methods=['PATCH'])
def update_report_status(report_id):
    report = db.session.get(Report, report_id)
    if report is None:
        return error('Report not found', 404)
    data = request.get_json(silent=True) or {}
    allowed = {'Submitted', 'Validated', 'Classified', 'Routed', 'Assigned', 'In Progress', 'Resolved', 'Rejected'}
    status = data.get('status')
    if status not in allowed:
        return error('Invalid status')
    previous = report.current_status
    report.current_status = status
    if status == 'Resolved':
        report.resolved_at = datetime.now(timezone.utc)
    db.session.add(StatusHistory(report_id=report.id, previous_status=previous, new_status=status, updated_by=data.get('updated_by', 'Operator'), remarks=data.get('remarks')))
    db.session.commit()
    return jsonify(report.to_dict())


@main_bp.route('/api/handlers', methods=['GET'])
def handlers():
    return jsonify([h.to_dict() for h in Handler.query.order_by(Handler.corridor, Handler.department, Handler.name).all()])


@main_bp.route('/api/handlers/<int:handler_id>', methods=['PATCH'])
def update_handler(handler_id):
    handler = db.session.get(Handler, handler_id)
    if handler is None:
        return error('Handler not found', 404)
    data = request.get_json(silent=True) or {}
    if 'availability' in data:
        if data['availability'] not in ('Available', 'Busy', 'Unavailable'):
            return error('Availability must be Available, Busy, or Unavailable')
        handler.availability = data['availability']
    if 'max_capacity' in data:
        try:
            capacity = int(data['max_capacity'])
        except (ValueError, TypeError):
            return error('max_capacity must be an integer')
        if capacity < handler.current_workload or capacity < 1:
            return error('Capacity must be positive and at least the current workload')
        handler.max_capacity = capacity
    db.session.commit()
    return jsonify(handler.to_dict())


@main_bp.route('/api/queue', methods=['GET'])
def queue():
    filters = {key: request.args[key] for key in ('queue_status', 'priority') if request.args.get(key)}
    entries = get_queue(filters)
    result = []
    for entry in entries:
        item = entry.to_dict()
        report = db.session.get(Report, entry.report_id)
        item['report'] = report.to_dict() if report else None
        result.append(item)
    return jsonify(result)


@main_bp.route('/api/queue/dispatch-next', methods=['POST'])
def dispatch_queue_next():
    result = dispatch_next()
    return jsonify(result), (200 if result.get('dispatched') else 409)


@main_bp.route('/api/routing-rules', methods=['GET'])
def routing_rules():
    rules = RoutingRule.query.order_by(RoutingRule.zone_prefix, RoutingRule.category).all()
    return jsonify([dict(rule.to_dict(), primary_handler=rule.primary_handler.name if rule.primary_handler else None, backup_handler=rule.backup_handler.name if rule.backup_handler else None) for rule in rules])


@main_bp.route('/api/routing-rules/<int:rule_id>', methods=['PATCH'])
def update_routing_rule(rule_id):
    rule = db.session.get(RoutingRule, rule_id)
    if rule is None:
        return error('Routing rule not found', 404)

    data = request.get_json(silent=True) or {}
    for field in ('primary_handler_id', 'backup_handler_id'):
        if field not in data:
            continue
        value = data[field]
        if value in (None, ''):
            setattr(rule, field, None)
            continue
        try:
            handler_id = int(value)
        except (ValueError, TypeError):
            return error(f'{field} must be a handler ID or null')
        if db.session.get(Handler, handler_id) is None:
            return error(f'Handler {handler_id} not found', 404)
        setattr(rule, field, handler_id)

    db.session.commit()
    return jsonify(dict(
        rule.to_dict(),
        primary_handler=rule.primary_handler.name if rule.primary_handler else None,
        backup_handler=rule.backup_handler.name if rule.backup_handler else None
    ))


@main_bp.route('/api/classification-rules', methods=['GET'])
def classification_rules():
    return jsonify([rule.to_dict() for rule in ClassificationRule.query.order_by(ClassificationRule.anomaly_code_start).all()])
