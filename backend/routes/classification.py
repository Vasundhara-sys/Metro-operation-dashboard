"""
Classification playground & comparison routes.
Test classification, priority, and routing decisions interactively.
"""

from flask import Blueprint, jsonify, request

from database import db
from models import ClassificationRule, Report
from services.classification_engine import classify_anomaly, KEYWORD_MAP, CATEGORY_PRIORITY
from services.priority_manager import compute_priority, PRIORITY_ORDER, CRITICAL_KEYWORDS
from services.routing_engine import route_report, CORRIDOR_MAP, KNOWN_ZONES

classification_bp = Blueprint('classification', __name__, url_prefix='/api/classification')


# ---------------------------------------------------------------------------
# 1. Test classification without creating a report
# ---------------------------------------------------------------------------
@classification_bp.route('/test', methods=['POST'])
def test_classification():
    """Test the classification engine on arbitrary input.

    Request JSON:
        anomaly_code (str)
        description (str)
        urgency (str, optional): default 'Medium'
        station_code (str, optional): to also test routing

    Returns full classification, priority, and optional routing results.
    """
    data = request.get_json(silent=True) or {}
    anomaly_code = (data.get('anomaly_code') or '').strip()
    description = (data.get('description') or '').strip()
    urgency = data.get('urgency', 'Medium')
    station_code = (data.get('station_code') or '').strip()

    if not anomaly_code:
        return jsonify({'error': 'anomaly_code is required'}), 400

    # Classification
    classification = classify_anomaly(anomaly_code, description)

    # Priority
    priority = compute_priority(
        classification['category'], description, urgency
    )

    result = {
        'input': {
            'anomaly_code': anomaly_code,
            'description': description,
            'urgency': urgency,
            'station_code': station_code or None,
        },
        'classification': classification,
        'priority': priority,
    }

    # Optional routing
    if station_code:
        mock_report = Report(
            report_id='TEST-000',
            reporter_name='Test',
            employee_id='T000',
            station_code=station_code,
            anomaly_code=anomaly_code,
            description=description,
            urgency=urgency,
            category=classification['category'],
            priority=priority['priority'],
        )
        routing = route_report(mock_report)
        result['routing'] = routing

    return jsonify(result)


# ---------------------------------------------------------------------------
# 2. Compare classification across all anomaly code ranges
# ---------------------------------------------------------------------------
@classification_bp.route('/code-map')
def anomaly_code_map():
    """Full map of anomaly codes A00-A99 to categories with visual data."""
    rules = ClassificationRule.query.all()

    code_map = []
    for num in range(100):
        code = f'A{num:02d}'
        result = classify_anomaly(code, 'test')
        code_map.append({
            'code': code,
            'number': num,
            'category': result['category'],
            'needs_manual_review': result['needs_manual_review'],
            'matched_rule': result['matched_rule'],
        })

    # Group into ranges
    category_palette = {
        'Safety': '#ef4444', 'Technical': '#3b82f6', 'Crowd': '#f59e0b',
        'Cleanliness': '#22c55e', 'Medical': '#a855f7', 'Unknown': '#6b7280',
        'Generic': '#ec4899', None: '#d1d5db',
    }

    ranges = []
    for rule in sorted(rules, key=lambda r: r.anomaly_code_start):
        ranges.append({
            'start': rule.anomaly_code_start,
            'end': rule.anomaly_code_end,
            'category': rule.category,
            'is_generic': rule.is_generic,
            'color': category_palette.get(rule.category, '#6b7280'),
        })

    # Summary
    category_counts = {}
    for c in code_map:
        cat = c['category'] or 'Unmapped'
        category_counts[cat] = category_counts.get(cat, 0) + 1

    return jsonify({
        'code_map': code_map,
        'ranges': ranges,
        'category_counts': category_counts,
        'total_codes': 100,
        'mapped_codes': sum(1 for c in code_map if not c['needs_manual_review']),
        'unmapped_codes': sum(1 for c in code_map if c['needs_manual_review']),
        'palette': category_palette,
    })


# ---------------------------------------------------------------------------
# 3. Keyword analysis for generic code A90
# ---------------------------------------------------------------------------
@classification_bp.route('/keywords')
def keyword_analysis():
    """Return the keyword sets used for generic code classification."""
    return jsonify({
        'keyword_map': KEYWORD_MAP,
        'priority_order': CATEGORY_PRIORITY,
        'description': 'When anomaly code A90 is used, the description is scanned for these '
                        'keywords. If multiple categories match, the highest priority wins.',
        'priority_hierarchy': ' > '.join(CATEGORY_PRIORITY),
    })


@classification_bp.route('/keywords/test', methods=['POST'])
def test_keywords():
    """Test keyword scanning on a description string.

    Request JSON:
        description (str)

    Returns which keywords match and what category would be assigned.
    """
    data = request.get_json(silent=True) or {}
    description = (data.get('description') or '').strip()

    if not description:
        return jsonify({'error': 'description is required'}), 400

    desc_lower = description.lower()
    matches = {}
    for category in CATEGORY_PRIORITY:
        keywords = KEYWORD_MAP.get(category, [])
        found = [kw for kw in keywords if kw in desc_lower]
        if found:
            matches[category] = found

    resolved = None
    if matches:
        for cat in CATEGORY_PRIORITY:
            if cat in matches:
                resolved = cat
                break

    return jsonify({
        'description': description,
        'matches': matches,
        'match_count': len(matches),
        'resolved_category': resolved,
        'has_conflict': len(matches) > 1,
        'resolution_rule': 'Priority: ' + ' > '.join(CATEGORY_PRIORITY),
    })


# ---------------------------------------------------------------------------
# 4. Priority calculation comparison
# ---------------------------------------------------------------------------
@classification_bp.route('/priority/compare', methods=['POST'])
def compare_priorities():
    """Compare priority results across different urgency levels for a category.

    Request JSON:
        category (str)
        description (str)

    Returns priority computed for every urgency level side-by-side.
    """
    data = request.get_json(silent=True) or {}
    category = (data.get('category') or '').strip()
    description = (data.get('description') or '').strip()

    if not category:
        return jsonify({'error': 'category is required'}), 400

    urgencies = ['Low', 'Medium', 'High', 'Emergency']
    results = []

    for urgency in urgencies:
        p = compute_priority(category, description, urgency)
        results.append({
            'urgency': urgency,
            'computed_priority': p['priority'],
            'was_escalated': p['was_escalated'],
            'reason': p['reason'],
            'priority_rank': PRIORITY_ORDER.get(p['priority'], 99),
        })

    return jsonify({
        'category': category,
        'description': description,
        'comparison': results,
        'priority_hierarchy': PRIORITY_ORDER,
        'critical_keywords': CRITICAL_KEYWORDS,
        'has_critical_keyword': any(kw in (description or '').lower() for kw in CRITICAL_KEYWORDS),
    })


# ---------------------------------------------------------------------------
# 5. Full pipeline simulation (classify → prioritize → route)
# ---------------------------------------------------------------------------
@classification_bp.route('/pipeline', methods=['POST'])
def full_pipeline():
    """Simulate the full report processing pipeline without creating a record.

    Request JSON:
        station_code, anomaly_code, description, urgency

    Returns step-by-step results through each stage.
    """
    data = request.get_json(silent=True) or {}
    station_code = (data.get('station_code') or '').strip()
    anomaly_code = (data.get('anomaly_code') or '').strip()
    description = (data.get('description') or '').strip()
    urgency = data.get('urgency', 'Medium')

    if not station_code or not anomaly_code or not description:
        return jsonify({'error': 'station_code, anomaly_code, and description are required'}), 400

    # Step 1: Validation
    from services.regex_validator import validate_identifiers
    validation = validate_identifiers(station_code, anomaly_code)

    # Step 2: Classification
    classification = classify_anomaly(anomaly_code, description)

    # Step 3: Priority
    priority = compute_priority(classification['category'], description, urgency)

    # Step 4: Routing
    mock_report = Report(
        report_id='SIM-000',
        reporter_name='Simulation',
        employee_id='SIM',
        station_code=station_code,
        anomaly_code=anomaly_code,
        description=description,
        urgency=urgency,
        category=classification['category'],
        priority=priority['priority'],
    )
    routing = route_report(mock_report)

    # Pipeline summary
    pipeline_steps = [
        {
            'step': 1,
            'name': 'Validation',
            'status': 'pass' if validation['all_valid'] else 'fail',
            'summary': f"Station: {'✓' if validation['dfa_station_result'] else '✗'}, "
                       f"Anomaly: {'✓' if validation['dfa_anomaly_result'] else '✗'}, "
                       f"Agreement: {'✓' if validation['dfa_regex_agreement'] else '✗'}",
            'details': validation,
        },
        {
            'step': 2,
            'name': 'Classification',
            'status': 'pass' if classification['category'] else 'review',
            'summary': f"Category: {classification['category'] or 'Unknown'}, "
                       f"Manual Review: {'Yes' if classification['needs_manual_review'] else 'No'}",
            'details': classification,
        },
        {
            'step': 3,
            'name': 'Priority',
            'status': 'pass',
            'summary': f"Priority: {priority['priority']}, "
                       f"Escalated: {'Yes' if priority['was_escalated'] else 'No'}",
            'details': priority,
        },
        {
            'step': 4,
            'name': 'Routing',
            'status': 'pass' if routing.get('corridor') else 'unknown',
            'summary': f"Corridor: {routing.get('corridor', 'Unknown')}, "
                       f"Control Room: {routing.get('control_room', 'Unknown')}",
            'details': routing,
        },
    ]

    overall_status = 'complete'
    if not validation['all_valid']:
        overall_status = 'validation_failed'
    elif classification['needs_manual_review']:
        overall_status = 'needs_review'

    return jsonify({
        'input': {
            'station_code': station_code,
            'anomaly_code': anomaly_code,
            'description': description,
            'urgency': urgency,
        },
        'pipeline': pipeline_steps,
        'overall_status': overall_status,
        'final_result': {
            'valid': validation['all_valid'],
            'category': classification['category'],
            'priority': priority['priority'],
            'corridor': routing.get('corridor'),
            'control_room': routing.get('control_room'),
            'needs_manual_review': classification['needs_manual_review'],
        }
    })


# ---------------------------------------------------------------------------
# 6. Routing map / zone guide
# ---------------------------------------------------------------------------
@classification_bp.route('/routing-map')
def routing_map():
    """Full routing map showing corridor → zones → control rooms."""
    return jsonify({
        'corridor_map': CORRIDOR_MAP,
        'known_zones': KNOWN_ZONES,
        'zone_details': {
            'EA': {'corridor': 'East',    'name': 'East Alpha'},
            'EZ': {'corridor': 'East',    'name': 'East Zeta'},
            'EB': {'corridor': 'East',    'name': 'East Bravo'},
            'WA': {'corridor': 'West',    'name': 'West Alpha'},
            'WK': {'corridor': 'West',    'name': 'West Kappa'},
            'WB': {'corridor': 'West',    'name': 'West Bravo'},
            'CA': {'corridor': 'Central', 'name': 'Central Alpha'},
            'CM': {'corridor': 'Central', 'name': 'Central Main'},
            'CB': {'corridor': 'Central', 'name': 'Central Bravo'},
        },
        'medical_override': 'ALL Medical reports route to Central Emergency Control Room regardless of corridor.',
        'unknown_zone_handling': 'Valid format but unknown zone prefix routes to Central Correction Queue.',
    })
