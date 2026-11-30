"""
Routing engine for directing anomaly reports to the appropriate corridor and control room.
"""

from models import RoutingRule

# Corridor mapping based on first letter of zone prefix
CORRIDOR_MAP = {
    'E': 'East',
    'W': 'West',
    'C': 'Central'
}

# Known zone prefixes per corridor
KNOWN_ZONES = {
    'East': ['EA', 'EZ', 'EB'],
    'West': ['WA', 'WK', 'WB'],
    'Central': ['CA', 'CM', 'CB']
}


def route_report(report):
    """
    Route a report based on its station code and category.

    Logic:
        1. Extract zone prefix from station code (chars at index 3-4, e.g. STAEZ123 -> EZ)
        2. Determine corridor from first letter: E=East, W=West, C=Central
        3. Medical override: ALL Medical reports -> Central Emergency Control Room
        4. Look up routing rule by zone_prefix and category
        5. Unknown zones route to Central Correction Queue

    Args:
        report: Report object with station_code and category attributes.

    Returns:
        dict with keys: corridor, zone_prefix, control_room, department, routing_decision
    """
    station_code = (report.station_code or '').upper().strip()
    category = report.category or ''

    # Extract zone prefix (characters at index 3-4)
    if len(station_code) >= 5:
        zone_prefix = station_code[3:5]
    else:
        return {
            'corridor': None,
            'zone_prefix': None,
            'control_room': 'Central Correction Queue',
            'department': None,
            'routing_decision': f'Invalid station code format: {station_code}. Routing to Central Correction Queue.'
        }

    # Determine corridor from first letter of zone prefix
    first_letter = zone_prefix[0].upper() if zone_prefix else ''
    corridor = CORRIDOR_MAP.get(first_letter, None)

    if not corridor:
        return {
            'corridor': None,
            'zone_prefix': zone_prefix,
            'control_room': 'Central Correction Queue',
            'department': None,
            'routing_decision': f'Unknown corridor for zone prefix {zone_prefix}. Routing to Central Correction Queue.'
        }

    # Medical override: ALL medical reports go to Central Emergency Control Room
    if category.lower() == 'medical':
        return {
            'corridor': 'Central',
            'zone_prefix': zone_prefix,
            'control_room': 'Central Emergency Control Room',
            'department': 'Medical',
            'routing_decision': f'Medical emergency override: Report from zone {zone_prefix} ({corridor} Corridor) '
                                f'routed to Central Emergency Control Room.'
        }

    # Check if zone is known
    all_known_zones = []
    for zones in KNOWN_ZONES.values():
        all_known_zones.extend(zones)

    if zone_prefix not in all_known_zones:
        return {
            'corridor': corridor,
            'zone_prefix': zone_prefix,
            'control_room': 'Central Correction Queue',
            'department': None,
            'routing_decision': f'Valid format but unknown zone {zone_prefix}. Routing to Central Correction Queue for review.'
        }

    # Look up routing rule by zone_prefix and category
    routing_rule = RoutingRule.query.filter_by(
        zone_prefix=zone_prefix,
        category=category
    ).first()

    if routing_rule:
        return {
            'corridor': routing_rule.corridor,
            'zone_prefix': zone_prefix,
            'control_room': routing_rule.control_room,
            'department': routing_rule.department,
            'routing_decision': f'Routed to {routing_rule.control_room} via {routing_rule.corridor} Corridor. '
                                f'Department: {routing_rule.department}. Handler team: {routing_rule.handler_team}.',
            'routing_rule_id': routing_rule.id,
            'primary_handler_id': routing_rule.primary_handler_id,
            'backup_handler_id': routing_rule.backup_handler_id
        }

    # No routing rule found for this zone/category combination
    return {
        'corridor': corridor,
        'zone_prefix': zone_prefix,
        'control_room': f'{corridor} Control Room',
        'department': category,
        'routing_decision': f'No specific routing rule for zone {zone_prefix}/{category}. '
                            f'Defaulting to {corridor} Control Room.'
    }
