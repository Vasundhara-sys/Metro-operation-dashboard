"""
Analytics & Visualization routes.
Provides chart-ready data for dashboards: trend lines, distribution breakdowns,
corridor comparisons, handler performance, resolution time analysis, etc.
"""

from datetime import datetime, timezone, timedelta
from collections import defaultdict

from flask import Blueprint, jsonify, request

from database import db
from models import Report, Handler, Assignment, StatusHistory, DispatchQueue

analytics_bp = Blueprint('analytics', __name__, url_prefix='/api/analytics')


# ---------------------------------------------------------------------------
# 1. Reports-over-time trend (line chart data)
# ---------------------------------------------------------------------------
@analytics_bp.route('/trends/reports-over-time')
def reports_over_time():
    """Daily report submission counts for the last N days (default 14).

    Query params:
        days (int): look-back window, default 14
    Returns JSON with 'labels' (date strings) and multiple 'datasets'
    suitable for a line / bar chart.
    """
    days = min(int(request.args.get('days', 14)), 90)
    now = datetime.now(timezone.utc)
    start = now - timedelta(days=days)
    reports = Report.query.filter(Report.submitted_at >= start).all()

    # Bucket by date
    by_date = defaultdict(lambda: {'total': 0, 'resolved': 0, 'rejected': 0, 'open': 0})
    for r in reports:
        day_key = r.submitted_at.strftime('%Y-%m-%d')
        by_date[day_key]['total'] += 1
        if r.current_status == 'Resolved':
            by_date[day_key]['resolved'] += 1
        elif r.current_status == 'Rejected':
            by_date[day_key]['rejected'] += 1
        else:
            by_date[day_key]['open'] += 1

    # Fill missing dates
    labels = []
    totals, resolved, rejected, opened = [], [], [], []
    for i in range(days):
        d = (start + timedelta(days=i + 1)).strftime('%Y-%m-%d')
        labels.append(d)
        totals.append(by_date[d]['total'])
        resolved.append(by_date[d]['resolved'])
        rejected.append(by_date[d]['rejected'])
        opened.append(by_date[d]['open'])

    return jsonify({
        'labels': labels,
        'datasets': [
            {'label': 'Total Submitted', 'data': totals, 'color': '#6366f1'},
            {'label': 'Resolved', 'data': resolved, 'color': '#22c55e'},
            {'label': 'Rejected', 'data': rejected, 'color': '#ef4444'},
            {'label': 'Open', 'data': opened, 'color': '#f59e0b'},
        ]
    })


# ---------------------------------------------------------------------------
# 2. Category distribution (pie / doughnut)
# ---------------------------------------------------------------------------
@analytics_bp.route('/distribution/category')
def category_distribution():
    """Anomaly category distribution across all reports.
    Returns labels + values + colours for a pie chart."""
    reports = Report.query.filter(Report.category.isnot(None)).all()

    counts = defaultdict(int)
    for r in reports:
        counts[r.category] += 1

    palette = {
        'Safety': '#ef4444', 'Technical': '#3b82f6', 'Crowd': '#f59e0b',
        'Cleanliness': '#22c55e', 'Medical': '#a855f7', 'Unknown': '#6b7280',
        'Generic': '#ec4899',
    }

    labels = sorted(counts.keys())
    return jsonify({
        'labels': labels,
        'values': [counts[l] for l in labels],
        'colors': [palette.get(l, '#6b7280') for l in labels],
        'total': sum(counts.values())
    })


# ---------------------------------------------------------------------------
# 3. Priority distribution (pie / doughnut)
# ---------------------------------------------------------------------------
@analytics_bp.route('/distribution/priority')
def priority_distribution():
    """Priority level distribution."""
    reports = Report.query.filter(Report.priority.isnot(None)).all()

    counts = defaultdict(int)
    for r in reports:
        counts[r.priority] += 1

    palette = {
        'Critical': '#ef4444', 'High': '#f59e0b',
        'Medium': '#3b82f6', 'Low': '#22c55e'
    }
    order = ['Critical', 'High', 'Medium', 'Low']
    labels = [p for p in order if p in counts]

    return jsonify({
        'labels': labels,
        'values': [counts[l] for l in labels],
        'colors': [palette[l] for l in labels],
        'total': sum(counts.values())
    })


# ---------------------------------------------------------------------------
# 4. Status distribution (horizontal bar)
# ---------------------------------------------------------------------------
@analytics_bp.route('/distribution/status')
def status_distribution():
    """Current status distribution of all reports."""
    reports = Report.query.all()

    counts = defaultdict(int)
    for r in reports:
        counts[r.current_status] += 1

    status_order = ['Submitted', 'Validated', 'Classified', 'Routed',
                    'Assigned', 'In Progress', 'Resolved', 'Rejected']
    palette = {
        'Submitted': '#94a3b8', 'Validated': '#60a5fa', 'Classified': '#818cf8',
        'Routed': '#a78bfa', 'Assigned': '#c084fc', 'In Progress': '#f59e0b',
        'Resolved': '#22c55e', 'Rejected': '#ef4444',
    }
    labels = [s for s in status_order if s in counts]

    return jsonify({
        'labels': labels,
        'values': [counts[l] for l in labels],
        'colors': [palette.get(l, '#6b7280') for l in labels],
        'total': sum(counts.values())
    })


# ---------------------------------------------------------------------------
# 5. Corridor comparison (grouped bar)
# ---------------------------------------------------------------------------
@analytics_bp.route('/comparison/corridors')
def corridor_comparison():
    """Compare East / West / Central corridors across categories and priorities.
    Perfect for a grouped-bar or stacked-bar visualisation."""
    reports = Report.query.filter(Report.corridor.isnot(None)).all()

    corridors = ['East', 'West', 'Central']
    categories = ['Safety', 'Technical', 'Crowd', 'Cleanliness', 'Medical']
    priorities = ['Critical', 'High', 'Medium', 'Low']

    # Category breakdown per corridor
    cat_matrix = {c: {cat: 0 for cat in categories} for c in corridors}
    pri_matrix = {c: {p: 0 for p in priorities} for c in corridors}
    status_counts = {c: {'open': 0, 'resolved': 0, 'rejected': 0} for c in corridors}

    for r in reports:
        c = r.corridor
        if c not in corridors:
            continue
        if r.category in categories:
            cat_matrix[c][r.category] += 1
        if r.priority in priorities:
            pri_matrix[c][r.priority] += 1
        if r.current_status == 'Resolved':
            status_counts[c]['resolved'] += 1
        elif r.current_status == 'Rejected':
            status_counts[c]['rejected'] += 1
        else:
            status_counts[c]['open'] += 1

    return jsonify({
        'corridors': corridors,
        'category_breakdown': {
            'categories': categories,
            'data': {c: [cat_matrix[c][cat] for cat in categories] for c in corridors},
            'colors': ['#ef4444', '#3b82f6', '#f59e0b', '#22c55e', '#a855f7']
        },
        'priority_breakdown': {
            'priorities': priorities,
            'data': {c: [pri_matrix[c][p] for p in priorities] for c in corridors},
            'colors': ['#ef4444', '#f59e0b', '#3b82f6', '#22c55e']
        },
        'status_summary': status_counts
    })


# ---------------------------------------------------------------------------
# 6. Handler workload & performance (radar + bar)
# ---------------------------------------------------------------------------
@analytics_bp.route('/handlers/workload')
def handler_workload():
    """Handler workload analysis: capacity usage, assignments completed, etc."""
    handlers = Handler.query.all()

    result = []
    for h in handlers:
        completed = Assignment.query.filter_by(handler_id=h.id, status='Completed').count()
        active = Assignment.query.filter_by(handler_id=h.id, status='Active').count()
        total = Assignment.query.filter_by(handler_id=h.id).count()
        utilisation = round((h.current_workload / h.max_capacity * 100), 1) if h.max_capacity > 0 else 0

        result.append({
            'id': h.id,
            'name': h.name,
            'department': h.department,
            'corridor': h.corridor,
            'availability': h.availability,
            'max_capacity': h.max_capacity,
            'current_workload': h.current_workload,
            'utilisation_pct': utilisation,
            'active_assignments': active,
            'completed_assignments': completed,
            'total_assignments': total,
            'capacity_remaining': max(0, h.max_capacity - h.current_workload),
        })

    # Summary stats
    total_capacity = sum(h.max_capacity for h in handlers)
    total_workload = sum(h.current_workload for h in handlers)
    available_count = sum(1 for h in handlers if h.availability == 'Available')

    # Department breakdown
    dept_data = defaultdict(lambda: {'handlers': 0, 'total_capacity': 0, 'total_workload': 0})
    for h in handlers:
        dept_data[h.department]['handlers'] += 1
        dept_data[h.department]['total_capacity'] += h.max_capacity
        dept_data[h.department]['total_workload'] += h.current_workload

    return jsonify({
        'handlers': result,
        'summary': {
            'total_handlers': len(handlers),
            'available_handlers': available_count,
            'total_capacity': total_capacity,
            'total_workload': total_workload,
            'overall_utilisation_pct': round(total_workload / total_capacity * 100, 1) if total_capacity > 0 else 0,
        },
        'by_department': dict(dept_data),
        'chart_data': {
            'labels': [h['name'] for h in result],
            'workload': [h['current_workload'] for h in result],
            'capacity': [h['max_capacity'] for h in result],
            'utilisation': [h['utilisation_pct'] for h in result],
        }
    })


# ---------------------------------------------------------------------------
# 7. Resolution time analysis (box-plot / bar data)
# ---------------------------------------------------------------------------
@analytics_bp.route('/performance/resolution-time')
def resolution_time():
    """Average resolution time analysis grouped by category, corridor, priority."""
    resolved = Report.query.filter(
        Report.current_status == 'Resolved',
        Report.resolved_at.isnot(None),
        Report.submitted_at.isnot(None)
    ).all()

    by_category = defaultdict(list)
    by_corridor = defaultdict(list)
    by_priority = defaultdict(list)
    all_times = []

    for r in resolved:
        delta = (r.resolved_at - r.submitted_at).total_seconds() / 3600  # hours
        all_times.append(delta)
        if r.category:
            by_category[r.category].append(delta)
        if r.corridor:
            by_corridor[r.corridor].append(delta)
        if r.priority:
            by_priority[r.priority].append(delta)

    def _stats(values):
        if not values:
            return {'avg': 0, 'min': 0, 'max': 0, 'count': 0}
        return {
            'avg': round(sum(values) / len(values), 2),
            'min': round(min(values), 2),
            'max': round(max(values), 2),
            'count': len(values)
        }

    return jsonify({
        'overall': _stats(all_times),
        'by_category': {cat: _stats(times) for cat, times in by_category.items()},
        'by_corridor': {cor: _stats(times) for cor, times in by_corridor.items()},
        'by_priority': {pri: _stats(times) for pri, times in by_priority.items()},
        'chart_data': {
            'category': {
                'labels': list(by_category.keys()),
                'avg_hours': [round(sum(v)/len(v), 2) if v else 0 for v in by_category.values()],
            },
            'corridor': {
                'labels': list(by_corridor.keys()),
                'avg_hours': [round(sum(v)/len(v), 2) if v else 0 for v in by_corridor.values()],
            }
        }
    })


# ---------------------------------------------------------------------------
# 8. Urgency vs computed priority heatmap data
# ---------------------------------------------------------------------------
@analytics_bp.route('/comparison/urgency-vs-priority')
def urgency_vs_priority():
    """Cross-tabulation of reporter urgency vs computed priority.
    Useful for a heatmap or matrix chart showing escalation patterns."""
    reports = Report.query.filter(
        Report.priority.isnot(None)
    ).all()

    urgencies = ['Low', 'Medium', 'High', 'Emergency']
    priorities = ['Low', 'Medium', 'High', 'Critical']

    matrix = {u: {p: 0 for p in priorities} for u in urgencies}
    escalated_count = 0
    total = 0

    for r in reports:
        u = r.urgency or 'Medium'
        p = r.priority or 'Medium'
        if u in urgencies and p in priorities:
            matrix[u][p] += 1
            total += 1

        # Count escalations (priority higher than urgency would suggest)
        urgency_map = {'Low': 0, 'Medium': 1, 'High': 2, 'Emergency': 3}
        priority_map = {'Low': 0, 'Medium': 1, 'High': 2, 'Critical': 3}
        if priority_map.get(p, 1) > urgency_map.get(u, 1):
            escalated_count += 1

    return jsonify({
        'urgency_levels': urgencies,
        'priority_levels': priorities,
        'matrix': matrix,
        'flat_data': [
            {'urgency': u, 'priority': p, 'count': matrix[u][p]}
            for u in urgencies for p in priorities
        ],
        'escalation_rate': round(escalated_count / total * 100, 1) if total > 0 else 0,
        'total_reports': total
    })


# ---------------------------------------------------------------------------
# 9. Zone heatmap (station activity)
# ---------------------------------------------------------------------------
@analytics_bp.route('/heatmap/zones')
def zone_heatmap():
    """Report count per zone prefix, suitable for a heatmap grid."""
    reports = Report.query.filter(Report.zone_prefix.isnot(None)).all()

    zone_data = defaultdict(lambda: {
        'total': 0, 'categories': defaultdict(int), 'priorities': defaultdict(int)
    })

    for r in reports:
        zp = r.zone_prefix
        zone_data[zp]['total'] += 1
        if r.category:
            zone_data[zp]['categories'][r.category] += 1
        if r.priority:
            zone_data[zp]['priorities'][r.priority] += 1

    # Corridor grouping
    corridor_zones = {
        'East': ['EA', 'EZ', 'EB'],
        'West': ['WA', 'WK', 'WB'],
        'Central': ['CA', 'CM', 'CB']
    }

    result = {}
    for corridor, zones in corridor_zones.items():
        result[corridor] = {}
        for z in zones:
            d = zone_data.get(z, {'total': 0, 'categories': {}, 'priorities': {}})
            result[corridor][z] = {
                'total': d['total'],
                'categories': dict(d['categories']),
                'priorities': dict(d['priorities']),
            }

    # Unknown zones
    known = set()
    for zones in corridor_zones.values():
        known.update(zones)
    unknowns = {z: {'total': d['total'], 'categories': dict(d['categories'])}
                for z, d in zone_data.items() if z not in known}

    return jsonify({
        'by_corridor': result,
        'unknown_zones': unknowns,
        'zone_totals': {z: d['total'] for z, d in zone_data.items()}
    })


# ---------------------------------------------------------------------------
# 10. DFA vs Regex agreement statistics
# ---------------------------------------------------------------------------
@analytics_bp.route('/comparison/dfa-vs-regex')
def dfa_vs_regex_stats():
    """Aggregate DFA vs Regex validation agreement statistics across all reports."""
    reports = Report.query.all()

    total = len(reports)
    station_agree = sum(1 for r in reports if r.dfa_station_result == r.regex_station_result)
    anomaly_agree = sum(1 for r in reports if r.dfa_anomaly_result == r.regex_anomaly_result)
    both_agree = sum(1 for r in reports if r.dfa_regex_agreement)

    station_both_valid = sum(1 for r in reports if r.dfa_station_result and r.regex_station_result)
    station_both_invalid = sum(1 for r in reports if not r.dfa_station_result and not r.regex_station_result)
    anomaly_both_valid = sum(1 for r in reports if r.dfa_anomaly_result and r.regex_anomaly_result)
    anomaly_both_invalid = sum(1 for r in reports if not r.dfa_anomaly_result and not r.regex_anomaly_result)

    return jsonify({
        'total_reports': total,
        'station_code': {
            'agreement_count': station_agree,
            'agreement_pct': round(station_agree / total * 100, 1) if total > 0 else 0,
            'both_valid': station_both_valid,
            'both_invalid': station_both_invalid,
            'dfa_only_valid': sum(1 for r in reports if r.dfa_station_result and not r.regex_station_result),
            'regex_only_valid': sum(1 for r in reports if not r.dfa_station_result and r.regex_station_result),
        },
        'anomaly_code': {
            'agreement_count': anomaly_agree,
            'agreement_pct': round(anomaly_agree / total * 100, 1) if total > 0 else 0,
            'both_valid': anomaly_both_valid,
            'both_invalid': anomaly_both_invalid,
            'dfa_only_valid': sum(1 for r in reports if r.dfa_anomaly_result and not r.regex_anomaly_result),
            'regex_only_valid': sum(1 for r in reports if not r.dfa_anomaly_result and r.regex_anomaly_result),
        },
        'overall_agreement': {
            'count': both_agree,
            'pct': round(both_agree / total * 100, 1) if total > 0 else 0,
        },
        'chart_data': {
            'labels': ['Station Code', 'Anomaly Code', 'Overall'],
            'agreement_pct': [
                round(station_agree / total * 100, 1) if total > 0 else 0,
                round(anomaly_agree / total * 100, 1) if total > 0 else 0,
                round(both_agree / total * 100, 1) if total > 0 else 0,
            ]
        }
    })


# ---------------------------------------------------------------------------
# 11. Daily category trend (stacked area)
# ---------------------------------------------------------------------------
@analytics_bp.route('/trends/category-daily')
def category_daily_trend():
    """Daily report count broken down by category for stacked area charts."""
    days = min(int(request.args.get('days', 14)), 90)
    now = datetime.now(timezone.utc)
    start = now - timedelta(days=days)
    reports = Report.query.filter(Report.submitted_at >= start, Report.category.isnot(None)).all()

    categories = ['Safety', 'Technical', 'Crowd', 'Cleanliness', 'Medical']
    by_date = defaultdict(lambda: {c: 0 for c in categories})

    for r in reports:
        day_key = r.submitted_at.strftime('%Y-%m-%d')
        if r.category in categories:
            by_date[day_key][r.category] += 1

    labels = []
    datasets = {c: [] for c in categories}
    for i in range(days):
        d = (start + timedelta(days=i + 1)).strftime('%Y-%m-%d')
        labels.append(d)
        for c in categories:
            datasets[c].append(by_date[d][c])

    palette = {
        'Safety': '#ef4444', 'Technical': '#3b82f6', 'Crowd': '#f59e0b',
        'Cleanliness': '#22c55e', 'Medical': '#a855f7'
    }

    return jsonify({
        'labels': labels,
        'datasets': [
            {'label': c, 'data': datasets[c], 'color': palette[c]}
            for c in categories
        ]
    })


# ---------------------------------------------------------------------------
# 12. Assignment type distribution
# ---------------------------------------------------------------------------
@analytics_bp.route('/distribution/assignments')
def assignment_distribution():
    """Distribution of assignment types (Primary / Backup / Escalated)."""
    assignments = Assignment.query.all()

    type_counts = defaultdict(int)
    status_counts = defaultdict(int)
    for a in assignments:
        type_counts[a.assignment_type] += 1
        status_counts[a.status] += 1

    return jsonify({
        'by_type': {
            'labels': list(type_counts.keys()),
            'values': list(type_counts.values()),
            'colors': ['#22c55e', '#f59e0b', '#ef4444'],
        },
        'by_status': {
            'labels': list(status_counts.keys()),
            'values': list(status_counts.values()),
        },
        'total': len(assignments)
    })


# ---------------------------------------------------------------------------
# 13. Summary statistics card data
# ---------------------------------------------------------------------------
@analytics_bp.route('/summary')
def summary_stats():
    """Comprehensive summary statistics for dashboard cards."""
    reports = Report.query.all()
    handlers = Handler.query.all()

    total_reports = len(reports)
    resolved = sum(1 for r in reports if r.current_status == 'Resolved')
    rejected = sum(1 for r in reports if r.current_status == 'Rejected')
    open_reports = total_reports - resolved - rejected
    critical_open = sum(1 for r in reports if r.priority == 'Critical' and r.current_status not in ('Resolved', 'Rejected'))
    manual_review = sum(1 for r in reports if r.needs_manual_review and r.current_status not in ('Resolved', 'Rejected'))
    waiting_queue = DispatchQueue.query.filter_by(queue_status='Waiting').count()

    # Avg resolution time
    resolved_reports = [r for r in reports if r.current_status == 'Resolved' and r.resolved_at and r.submitted_at]
    if resolved_reports:
        avg_res_hours = sum((r.resolved_at - r.submitted_at).total_seconds() / 3600 for r in resolved_reports) / len(resolved_reports)
    else:
        avg_res_hours = 0

    return jsonify({
        'reports': {
            'total': total_reports,
            'open': open_reports,
            'resolved': resolved,
            'rejected': rejected,
            'critical_open': critical_open,
            'needs_manual_review': manual_review,
            'resolution_rate': round(resolved / total_reports * 100, 1) if total_reports > 0 else 0,
            'avg_resolution_hours': round(avg_res_hours, 1),
        },
        'handlers': {
            'total': len(handlers),
            'available': sum(1 for h in handlers if h.availability == 'Available'),
            'busy': sum(1 for h in handlers if h.availability == 'Busy'),
            'unavailable': sum(1 for h in handlers if h.availability == 'Unavailable'),
            'total_capacity': sum(h.max_capacity for h in handlers),
            'total_workload': sum(h.current_workload for h in handlers),
        },
        'queue': {
            'waiting': waiting_queue,
            'dispatched_today': DispatchQueue.query.filter(
                DispatchQueue.queue_status == 'Dispatched',
                DispatchQueue.dispatched_at >= datetime.now(timezone.utc).replace(hour=0, minute=0, second=0)
            ).count(),
        }
    })
