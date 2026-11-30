"""
Seed data for populating the Metro Station Anomaly Reporter database.
"""

from datetime import datetime, timezone, timedelta

from werkzeug.security import generate_password_hash

from models import (
    User, Handler, ClassificationRule, RoutingRule,
    Report, StatusHistory, Assignment
)


def seed_database(db):
    """
    Populate the database with initial seed data.

    Creates:
        - 3 Users (admin, reporter, handler)
        - 12 Handlers across departments and corridors
        - 6 Classification Rules
        - 45 Routing Rules (9 zones x 5 categories)
        - 40+ Historical Reports
        - StatusHistory entries for progressed reports
    """
    # Check if already seeded
    if User.query.first():
        return

    # ==================== USERS ====================
    users = [
        User(
            name='Metro Admin',
            email='admin@metro.com',
            password_hash=generate_password_hash('Admin@123'),
            role='admin'
        ),
        User(
            name='Metro Reporter',
            email='reporter@metro.com',
            password_hash=generate_password_hash('Report@123'),
            role='reporter'
        ),
        User(
            name='Metro Handler',
            email='handler@metro.com',
            password_hash=generate_password_hash('Handle@123'),
            role='handler'
        ),
    ]
    for u in users:
        db.session.add(u)
    db.session.flush()

    # ==================== HANDLERS ====================
    handlers_data = [
        {'name': 'Rajesh Kumar',  'email': 'rajesh@metro.com',  'department': 'Safety',      'corridor': 'East',    'availability': 'Available',   'max_capacity': 5, 'current_workload': 2},
        {'name': 'Priya Sharma',  'email': 'priya@metro.com',   'department': 'Technical',   'corridor': 'East',    'availability': 'Available',   'max_capacity': 4, 'current_workload': 1},
        {'name': 'Amit Singh',    'email': 'amit@metro.com',    'department': 'Crowd',       'corridor': 'East',    'availability': 'Available',   'max_capacity': 6, 'current_workload': 3},
        {'name': 'Deepa Nair',    'email': 'deepa@metro.com',   'department': 'Safety',      'corridor': 'West',    'availability': 'Available',   'max_capacity': 5, 'current_workload': 2},
        {'name': 'Suresh Patel',  'email': 'suresh@metro.com',  'department': 'Technical',   'corridor': 'West',    'availability': 'Available',   'max_capacity': 4, 'current_workload': 4},
        {'name': 'Kavita Rao',    'email': 'kavita@metro.com',  'department': 'Crowd',       'corridor': 'West',    'availability': 'Available',   'max_capacity': 5, 'current_workload': 1},
        {'name': 'Vikram Joshi',  'email': 'vikram@metro.com',  'department': 'Safety',      'corridor': 'Central', 'availability': 'Available',   'max_capacity': 5, 'current_workload': 0},
        {'name': 'Meena Iyer',    'email': 'meena@metro.com',   'department': 'Technical',   'corridor': 'Central', 'availability': 'Available',   'max_capacity': 4, 'current_workload': 2},
        {'name': 'Arjun Das',     'email': 'arjun@metro.com',   'department': 'Cleanliness', 'corridor': 'Central', 'availability': 'Available',   'max_capacity': 6, 'current_workload': 1},
        {'name': 'Lakshmi Menon', 'email': 'lakshmi@metro.com', 'department': 'Medical',     'corridor': 'Central', 'availability': 'Available',   'max_capacity': 3, 'current_workload': 2},
        {'name': 'Rahul Verma',   'email': 'rahul@metro.com',   'department': 'Emergency',   'corridor': 'Central', 'availability': 'Unavailable', 'max_capacity': 3, 'current_workload': 0},
        {'name': 'Anita Gupta',   'email': 'anita@metro.com',   'department': 'Emergency',   'corridor': 'Central', 'availability': 'Available',   'max_capacity': 3, 'current_workload': 1},
    ]

    handler_objects = []
    for h in handlers_data:
        handler = Handler(**h)
        db.session.add(handler)
        handler_objects.append(handler)
    db.session.flush()

    # Store handler IDs for routing rules (1-indexed from flush)
    h_ids = {h.name: h.id for h in handler_objects}

    # ==================== CLASSIFICATION RULES ====================
    classification_rules = [
        ClassificationRule(anomaly_code_start='A01', anomaly_code_end='A09', category='Safety', is_generic=False, editable=True),
        ClassificationRule(anomaly_code_start='A10', anomaly_code_end='A19', category='Technical', is_generic=False, editable=True),
        ClassificationRule(anomaly_code_start='A20', anomaly_code_end='A29', category='Crowd', is_generic=False, editable=True),
        ClassificationRule(anomaly_code_start='A30', anomaly_code_end='A39', category='Cleanliness', is_generic=False, editable=True),
        ClassificationRule(anomaly_code_start='A40', anomaly_code_end='A49', category='Medical', is_generic=False, editable=True),
        ClassificationRule(
            anomaly_code_start='A90', anomaly_code_end='A90', category='Generic',
            is_generic=True, editable=True,
            keywords='Medical:faint,collapsed,injured,unconscious,bleeding;Safety:fire,smoke,weapon,suspicious;Technical:escalator,signal,lift,power;Crowd:overcrowding,stampede,queue;Cleanliness:spill,garbage,dirty'
        ),
    ]
    for cr in classification_rules:
        db.session.add(cr)
    db.session.flush()

    # ==================== ROUTING RULES ====================
    # Zone -> corridor mapping
    zone_corridor_map = {
        'EA': 'East', 'EZ': 'East', 'EB': 'East',
        'WA': 'West', 'WK': 'West', 'WB': 'West',
        'CA': 'Central', 'CM': 'Central', 'CB': 'Central',
    }

    # Department handler mapping per corridor
    corridor_handlers = {
        'East': {
            'Safety':      (h_ids['Rajesh Kumar'], h_ids['Deepa Nair']),
            'Technical':   (h_ids['Priya Sharma'], h_ids['Meena Iyer']),
            'Crowd':       (h_ids['Amit Singh'],   h_ids['Kavita Rao']),
            'Cleanliness': (h_ids['Arjun Das'],    None),
            'Medical':     (h_ids['Lakshmi Menon'], h_ids['Anita Gupta']),
        },
        'West': {
            'Safety':      (h_ids['Deepa Nair'],    h_ids['Rajesh Kumar']),
            'Technical':   (h_ids['Suresh Patel'],   h_ids['Priya Sharma']),
            'Crowd':       (h_ids['Kavita Rao'],     h_ids['Amit Singh']),
            'Cleanliness': (h_ids['Arjun Das'],      None),
            'Medical':     (h_ids['Lakshmi Menon'],  h_ids['Anita Gupta']),
        },
        'Central': {
            'Safety':      (h_ids['Vikram Joshi'],   h_ids['Rajesh Kumar']),
            'Technical':   (h_ids['Meena Iyer'],     h_ids['Priya Sharma']),
            'Crowd':       (h_ids['Amit Singh'],     h_ids['Kavita Rao']),
            'Cleanliness': (h_ids['Arjun Das'],      None),
            'Medical':     (h_ids['Lakshmi Menon'],  h_ids['Anita Gupta']),
        },
    }

    for zone_prefix, corridor in zone_corridor_map.items():
        for category in ['Safety', 'Technical', 'Crowd', 'Cleanliness', 'Medical']:
            primary_id, backup_id = corridor_handlers[corridor][category]

            # Medical always routes to Central Emergency Control Room
            if category == 'Medical':
                control_room = 'Central Emergency Control Room'
                department = 'Medical'
            else:
                control_room = f'{corridor} {category} Control Room'
                department = category

            handler_team = f'{corridor} {category} Team'

            rule = RoutingRule(
                zone_prefix=zone_prefix,
                corridor=corridor,
                category=category,
                control_room=control_room,
                department=department,
                handler_team=handler_team,
                priority=None,
                primary_handler_id=primary_id,
                backup_handler_id=backup_id
            )
            db.session.add(rule)

    db.session.flush()

    # ==================== HISTORICAL REPORTS ====================
    now = datetime.now(timezone.utc)

    # Helper to create report IDs
    report_counter = [0]

    def next_report_id():
        report_counter[0] += 1
        return f'RPT-{report_counter[0]:03d}'

    # Define station codes for variety
    station_codes = [
        'STAEA100', 'STAEA101', 'STAEZ200', 'STAEZ201', 'STAEB300',
        'STAWB200', 'STAWA150', 'STAWK250', 'STAWB350', 'STAWA151',
        'STACA300', 'STACM400', 'STACB500', 'STACA301', 'STACM401',
    ]

    reports_data = [
        # --- East Corridor Reports ---
        {'report_id': next_report_id(), 'reporter_name': 'Anil Mehta',   'employee_id': 'EMP001', 'station_code': 'STAEA100', 'anomaly_code': 'A01', 'description': 'Broken railing on platform 2', 'urgency': 'High', 'category': 'Safety', 'priority': 'High', 'corridor': 'East', 'zone_prefix': 'EA', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Safety', 'matched_rule': 'A01-A09: Safety', 'routing_decision': 'Routed to East Safety Control Room', 'assigned_handler_id': h_ids['Rajesh Kumar'], 'current_status': 'Resolved', 'submitted_at': now - timedelta(days=14), 'resolved_at': now - timedelta(days=13)},
        {'report_id': next_report_id(), 'reporter_name': 'Sunita Devi',  'employee_id': 'EMP002', 'station_code': 'STAEA101', 'anomaly_code': 'A12', 'description': 'Escalator malfunction at gate 3', 'urgency': 'Medium', 'category': 'Technical', 'priority': 'Medium', 'corridor': 'East', 'zone_prefix': 'EA', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Technical', 'matched_rule': 'A10-A19: Technical', 'routing_decision': 'Routed to East Technical Control Room', 'assigned_handler_id': h_ids['Priya Sharma'], 'current_status': 'Resolved', 'submitted_at': now - timedelta(days=13), 'resolved_at': now - timedelta(days=12)},
        {'report_id': next_report_id(), 'reporter_name': 'Ravi Teja',    'employee_id': 'EMP003', 'station_code': 'STAEZ200', 'anomaly_code': 'A22', 'description': 'Overcrowding at platform during rush hour', 'urgency': 'High', 'category': 'Crowd', 'priority': 'Medium', 'corridor': 'East', 'zone_prefix': 'EZ', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Crowd', 'matched_rule': 'A20-A29: Crowd', 'routing_decision': 'Routed to East Crowd Control Room', 'assigned_handler_id': h_ids['Amit Singh'], 'current_status': 'In Progress', 'submitted_at': now - timedelta(days=12)},
        {'report_id': next_report_id(), 'reporter_name': 'Geeta Rani',   'employee_id': 'EMP004', 'station_code': 'STAEZ201', 'anomaly_code': 'A31', 'description': 'Water spill near ticket counter', 'urgency': 'Low', 'category': 'Cleanliness', 'priority': 'Low', 'corridor': 'East', 'zone_prefix': 'EZ', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Cleanliness', 'matched_rule': 'A30-A39: Cleanliness', 'routing_decision': 'Routed to East Cleanliness Control Room', 'assigned_handler_id': h_ids['Arjun Das'], 'current_status': 'Resolved', 'submitted_at': now - timedelta(days=11), 'resolved_at': now - timedelta(days=10)},
        {'report_id': next_report_id(), 'reporter_name': 'Manoj Kumar',  'employee_id': 'EMP005', 'station_code': 'STAEB300', 'anomaly_code': 'A05', 'description': 'Suspicious package found near exit B', 'urgency': 'Emergency', 'category': 'Safety', 'priority': 'Critical', 'corridor': 'East', 'zone_prefix': 'EB', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Safety', 'matched_rule': 'A01-A09: Safety', 'routing_decision': 'Routed to East Safety Control Room', 'assigned_handler_id': h_ids['Rajesh Kumar'], 'current_status': 'Resolved', 'submitted_at': now - timedelta(days=10), 'resolved_at': now - timedelta(days=9)},
        {'report_id': next_report_id(), 'reporter_name': 'Pooja Bhatt',  'employee_id': 'EMP006', 'station_code': 'STAEA100', 'anomaly_code': 'A15', 'description': 'Signal light not working on track 1', 'urgency': 'Medium', 'category': 'Technical', 'priority': 'Medium', 'corridor': 'East', 'zone_prefix': 'EA', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Technical', 'matched_rule': 'A10-A19: Technical', 'routing_decision': 'Routed to East Technical Control Room', 'assigned_handler_id': h_ids['Priya Sharma'], 'current_status': 'Assigned', 'submitted_at': now - timedelta(days=9)},
        {'report_id': next_report_id(), 'reporter_name': 'Kiran Bedi',   'employee_id': 'EMP007', 'station_code': 'STAEZ200', 'anomaly_code': 'A33', 'description': 'Garbage accumulated near platform 3', 'urgency': 'Low', 'category': 'Cleanliness', 'priority': 'Low', 'corridor': 'East', 'zone_prefix': 'EZ', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Cleanliness', 'matched_rule': 'A30-A39: Cleanliness', 'routing_decision': 'Routed to East Cleanliness Control Room', 'current_status': 'Classified', 'submitted_at': now - timedelta(days=8)},

        # --- West Corridor Reports ---
        {'report_id': next_report_id(), 'reporter_name': 'Sanjay Gupta', 'employee_id': 'EMP008', 'station_code': 'STAWB200', 'anomaly_code': 'A02', 'description': 'Emergency exit door jammed', 'urgency': 'High', 'category': 'Safety', 'priority': 'High', 'corridor': 'West', 'zone_prefix': 'WB', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Safety', 'matched_rule': 'A01-A09: Safety', 'routing_decision': 'Routed to West Safety Control Room', 'assigned_handler_id': h_ids['Deepa Nair'], 'current_status': 'Resolved', 'submitted_at': now - timedelta(days=13), 'resolved_at': now - timedelta(days=11)},
        {'report_id': next_report_id(), 'reporter_name': 'Nisha Patel',  'employee_id': 'EMP009', 'station_code': 'STAWA150', 'anomaly_code': 'A11', 'description': 'Power outage in section B corridor', 'urgency': 'High', 'category': 'Technical', 'priority': 'High', 'corridor': 'West', 'zone_prefix': 'WA', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Technical', 'matched_rule': 'A10-A19: Technical', 'routing_decision': 'Routed to West Technical Control Room', 'assigned_handler_id': h_ids['Suresh Patel'], 'current_status': 'In Progress', 'submitted_at': now - timedelta(days=12)},
        {'report_id': next_report_id(), 'reporter_name': 'Vijay Reddy',  'employee_id': 'EMP010', 'station_code': 'STAWK250', 'anomaly_code': 'A25', 'description': 'Large queue forming at entry gate 5', 'urgency': 'Medium', 'category': 'Crowd', 'priority': 'Medium', 'corridor': 'West', 'zone_prefix': 'WK', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Crowd', 'matched_rule': 'A20-A29: Crowd', 'routing_decision': 'Routed to West Crowd Control Room', 'assigned_handler_id': h_ids['Kavita Rao'], 'current_status': 'Resolved', 'submitted_at': now - timedelta(days=11), 'resolved_at': now - timedelta(days=10)},
        {'report_id': next_report_id(), 'reporter_name': 'Asha Kumari',  'employee_id': 'EMP011', 'station_code': 'STAWB350', 'anomaly_code': 'A35', 'description': 'Dirty restrooms on west wing', 'urgency': 'Low', 'category': 'Cleanliness', 'priority': 'Low', 'corridor': 'West', 'zone_prefix': 'WB', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Cleanliness', 'matched_rule': 'A30-A39: Cleanliness', 'routing_decision': 'Routed to West Cleanliness Control Room', 'assigned_handler_id': h_ids['Arjun Das'], 'current_status': 'Assigned', 'submitted_at': now - timedelta(days=10)},
        {'report_id': next_report_id(), 'reporter_name': 'Naveen Jain',  'employee_id': 'EMP012', 'station_code': 'STAWA151', 'anomaly_code': 'A03', 'description': 'Fire alarm triggered in corridor W2', 'urgency': 'Emergency', 'category': 'Safety', 'priority': 'Critical', 'corridor': 'West', 'zone_prefix': 'WA', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Safety', 'matched_rule': 'A01-A09: Safety', 'routing_decision': 'Routed to West Safety Control Room', 'assigned_handler_id': h_ids['Deepa Nair'], 'current_status': 'Resolved', 'submitted_at': now - timedelta(days=9), 'resolved_at': now - timedelta(days=8)},
        {'report_id': next_report_id(), 'reporter_name': 'Rekha Bose',   'employee_id': 'EMP013', 'station_code': 'STAWK250', 'anomaly_code': 'A14', 'description': 'Lift stuck between floors 2 and 3', 'urgency': 'High', 'category': 'Technical', 'priority': 'High', 'corridor': 'West', 'zone_prefix': 'WK', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Technical', 'matched_rule': 'A10-A19: Technical', 'routing_decision': 'Routed to West Technical Control Room', 'current_status': 'Validated', 'submitted_at': now - timedelta(days=7)},
        {'report_id': next_report_id(), 'reporter_name': 'Dinesh Thakur','employee_id': 'EMP014', 'station_code': 'STAWB200', 'anomaly_code': 'A21', 'description': 'Stampede risk at west gate during event', 'urgency': 'Emergency', 'category': 'Crowd', 'priority': 'High', 'corridor': 'West', 'zone_prefix': 'WB', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Crowd', 'matched_rule': 'A20-A29: Crowd', 'routing_decision': 'Routed to West Crowd Control Room', 'assigned_handler_id': h_ids['Kavita Rao'], 'current_status': 'In Progress', 'submitted_at': now - timedelta(days=6)},

        # --- Central Corridor Reports ---
        {'report_id': next_report_id(), 'reporter_name': 'Alok Dixit',   'employee_id': 'EMP015', 'station_code': 'STACA300', 'anomaly_code': 'A04', 'description': 'CCTV camera vandalized at gate C1', 'urgency': 'High', 'category': 'Safety', 'priority': 'High', 'corridor': 'Central', 'zone_prefix': 'CA', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Safety', 'matched_rule': 'A01-A09: Safety', 'routing_decision': 'Routed to Central Safety Control Room', 'assigned_handler_id': h_ids['Vikram Joshi'], 'current_status': 'Resolved', 'submitted_at': now - timedelta(days=14), 'resolved_at': now - timedelta(days=12)},
        {'report_id': next_report_id(), 'reporter_name': 'Maya Sharma',  'employee_id': 'EMP016', 'station_code': 'STACM400', 'anomaly_code': 'A16', 'description': 'PA system failure in central hall', 'urgency': 'Medium', 'category': 'Technical', 'priority': 'Medium', 'corridor': 'Central', 'zone_prefix': 'CM', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Technical', 'matched_rule': 'A10-A19: Technical', 'routing_decision': 'Routed to Central Technical Control Room', 'assigned_handler_id': h_ids['Meena Iyer'], 'current_status': 'Resolved', 'submitted_at': now - timedelta(days=13), 'resolved_at': now - timedelta(days=11)},
        {'report_id': next_report_id(), 'reporter_name': 'Raj Malhotra', 'employee_id': 'EMP017', 'station_code': 'STACB500', 'anomaly_code': 'A23', 'description': 'Platform overcrowding during festival', 'urgency': 'High', 'category': 'Crowd', 'priority': 'Medium', 'corridor': 'Central', 'zone_prefix': 'CB', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Crowd', 'matched_rule': 'A20-A29: Crowd', 'routing_decision': 'Routed to Central Crowd Control Room', 'assigned_handler_id': h_ids['Amit Singh'], 'current_status': 'In Progress', 'submitted_at': now - timedelta(days=11)},
        {'report_id': next_report_id(), 'reporter_name': 'Smita Jain',   'employee_id': 'EMP018', 'station_code': 'STACA301', 'anomaly_code': 'A32', 'description': 'Oil spill on main concourse floor', 'urgency': 'Medium', 'category': 'Cleanliness', 'priority': 'Low', 'corridor': 'Central', 'zone_prefix': 'CA', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Cleanliness', 'matched_rule': 'A30-A39: Cleanliness', 'routing_decision': 'Routed to Central Cleanliness Control Room', 'assigned_handler_id': h_ids['Arjun Das'], 'current_status': 'Resolved', 'submitted_at': now - timedelta(days=10), 'resolved_at': now - timedelta(days=9)},
        {'report_id': next_report_id(), 'reporter_name': 'Bharat Singh', 'employee_id': 'EMP019', 'station_code': 'STACM401', 'anomaly_code': 'A07', 'description': 'Smoke detected near ventilation shaft', 'urgency': 'Emergency', 'category': 'Safety', 'priority': 'Critical', 'corridor': 'Central', 'zone_prefix': 'CM', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Safety', 'matched_rule': 'A01-A09: Safety', 'routing_decision': 'Routed to Central Safety Control Room', 'assigned_handler_id': h_ids['Vikram Joshi'], 'current_status': 'Resolved', 'submitted_at': now - timedelta(days=8), 'resolved_at': now - timedelta(days=7)},

        # --- Medical emergency ---
        {'report_id': next_report_id(), 'reporter_name': 'Farhan Khan',  'employee_id': 'EMP020', 'station_code': 'STAEA100', 'anomaly_code': 'A42', 'description': 'Passenger collapsed on platform, unconscious', 'urgency': 'Emergency', 'category': 'Medical', 'priority': 'Critical', 'corridor': 'Central', 'zone_prefix': 'EA', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Medical', 'matched_rule': 'A40-A49: Medical', 'routing_decision': 'Medical override: Routed to Central Emergency Control Room', 'assigned_handler_id': h_ids['Lakshmi Menon'], 'current_status': 'Resolved', 'submitted_at': now - timedelta(days=7), 'resolved_at': now - timedelta(days=7, hours=-2)},

        # --- More varied reports ---
        {'report_id': next_report_id(), 'reporter_name': 'Tina Roy',     'employee_id': 'EMP021', 'station_code': 'STAEB300', 'anomaly_code': 'A18', 'description': 'Ticket vending machine error', 'urgency': 'Low', 'category': 'Technical', 'priority': 'Medium', 'corridor': 'East', 'zone_prefix': 'EB', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Technical', 'matched_rule': 'A10-A19: Technical', 'routing_decision': 'Routed to East Technical Control Room', 'current_status': 'Submitted', 'submitted_at': now - timedelta(days=6)},
        {'report_id': next_report_id(), 'reporter_name': 'Uday Pratap',  'employee_id': 'EMP022', 'station_code': 'STAWB200', 'anomaly_code': 'A36', 'description': 'Overflowing trash bins at west entrance', 'urgency': 'Low', 'category': 'Cleanliness', 'priority': 'Low', 'corridor': 'West', 'zone_prefix': 'WB', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Cleanliness', 'matched_rule': 'A30-A39: Cleanliness', 'routing_decision': 'Routed to West Cleanliness Control Room', 'current_status': 'Submitted', 'submitted_at': now - timedelta(days=5)},
        {'report_id': next_report_id(), 'reporter_name': 'Veena Kapoor', 'employee_id': 'EMP023', 'station_code': 'STACA300', 'anomaly_code': 'A09', 'description': 'Weapon-like object spotted near locker area', 'urgency': 'Emergency', 'category': 'Safety', 'priority': 'Critical', 'corridor': 'Central', 'zone_prefix': 'CA', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Safety', 'matched_rule': 'A01-A09: Safety', 'routing_decision': 'Routed to Central Safety Control Room', 'assigned_handler_id': h_ids['Vikram Joshi'], 'current_status': 'In Progress', 'submitted_at': now - timedelta(days=4)},
        {'report_id': next_report_id(), 'reporter_name': 'Wasim Akram',  'employee_id': 'EMP024', 'station_code': 'STAEZ200', 'anomaly_code': 'A24', 'description': 'Long queue at security check east', 'urgency': 'Medium', 'category': 'Crowd', 'priority': 'Medium', 'corridor': 'East', 'zone_prefix': 'EZ', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Crowd', 'matched_rule': 'A20-A29: Crowd', 'routing_decision': 'Routed to East Crowd Control Room', 'current_status': 'Validated', 'submitted_at': now - timedelta(days=4)},
        {'report_id': next_report_id(), 'reporter_name': 'Yamini Rao',   'employee_id': 'EMP025', 'station_code': 'STACB500', 'anomaly_code': 'A13', 'description': 'Electrical sparks from ceiling panel', 'urgency': 'High', 'category': 'Technical', 'priority': 'High', 'corridor': 'Central', 'zone_prefix': 'CB', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Technical', 'matched_rule': 'A10-A19: Technical', 'routing_decision': 'Routed to Central Technical Control Room', 'assigned_handler_id': h_ids['Meena Iyer'], 'current_status': 'Assigned', 'submitted_at': now - timedelta(days=3)},
        {'report_id': next_report_id(), 'reporter_name': 'Zara Sheikh',  'employee_id': 'EMP026', 'station_code': 'STAWA150', 'anomaly_code': 'A44', 'description': 'Person injured after slip and fall', 'urgency': 'High', 'category': 'Medical', 'priority': 'Critical', 'corridor': 'Central', 'zone_prefix': 'WA', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Medical', 'matched_rule': 'A40-A49: Medical', 'routing_decision': 'Medical override: Routed to Central Emergency Control Room', 'assigned_handler_id': h_ids['Lakshmi Menon'], 'current_status': 'In Progress', 'submitted_at': now - timedelta(days=3)},

        # --- Generic code reports ---
        {'report_id': next_report_id(), 'reporter_name': 'Ashok Pillai', 'employee_id': 'EMP027', 'station_code': 'STAEA100', 'anomaly_code': 'A90', 'description': 'Suspicious smell like smoke near vent', 'urgency': 'High', 'category': 'Safety', 'priority': 'High', 'corridor': 'East', 'zone_prefix': 'EA', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Safety via keyword scan', 'matched_rule': 'Generic A90 - keyword: smoke', 'routing_decision': 'Routed to East Safety Control Room', 'current_status': 'Classified', 'submitted_at': now - timedelta(days=2)},
        {'report_id': next_report_id(), 'reporter_name': 'Bindu Desai',  'employee_id': 'EMP028', 'station_code': 'STACM400', 'anomaly_code': 'A90', 'description': 'Person faint and collapsed on bench', 'urgency': 'Emergency', 'category': 'Medical', 'priority': 'Critical', 'corridor': 'Central', 'zone_prefix': 'CM', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Medical via keyword scan', 'matched_rule': 'Generic A90 - keyword: faint, collapsed', 'routing_decision': 'Medical override: Routed to Central Emergency Control Room', 'assigned_handler_id': h_ids['Anita Gupta'], 'current_status': 'Assigned', 'submitted_at': now - timedelta(days=2)},

        # --- More recent reports ---
        {'report_id': next_report_id(), 'reporter_name': 'Chetan Anand', 'employee_id': 'EMP029', 'station_code': 'STAEB300', 'anomaly_code': 'A06', 'description': 'Broken glass on platform edge', 'urgency': 'Medium', 'category': 'Safety', 'priority': 'High', 'corridor': 'East', 'zone_prefix': 'EB', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Safety', 'matched_rule': 'A01-A09: Safety', 'routing_decision': 'Routed to East Safety Control Room', 'current_status': 'Submitted', 'submitted_at': now - timedelta(days=1)},
        {'report_id': next_report_id(), 'reporter_name': 'Deepak Chopra','employee_id': 'EMP030', 'station_code': 'STAWK250', 'anomaly_code': 'A19', 'description': 'Air conditioning failure in waiting area', 'urgency': 'Medium', 'category': 'Technical', 'priority': 'Medium', 'corridor': 'West', 'zone_prefix': 'WK', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Technical', 'matched_rule': 'A10-A19: Technical', 'routing_decision': 'Routed to West Technical Control Room', 'current_status': 'Submitted', 'submitted_at': now - timedelta(days=1)},
        {'report_id': next_report_id(), 'reporter_name': 'Esha Deol',    'employee_id': 'EMP031', 'station_code': 'STACA300', 'anomaly_code': 'A27', 'description': 'Crowd surge at central main gate', 'urgency': 'High', 'category': 'Crowd', 'priority': 'Medium', 'corridor': 'Central', 'zone_prefix': 'CA', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Crowd', 'matched_rule': 'A20-A29: Crowd', 'routing_decision': 'Routed to Central Crowd Control Room', 'current_status': 'Submitted', 'submitted_at': now - timedelta(hours=18)},
        {'report_id': next_report_id(), 'reporter_name': 'Faisal Shaikh','employee_id': 'EMP032', 'station_code': 'STAEZ201', 'anomaly_code': 'A38', 'description': 'Wet floor near restroom, no warning sign', 'urgency': 'Medium', 'category': 'Cleanliness', 'priority': 'Low', 'corridor': 'East', 'zone_prefix': 'EZ', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Cleanliness', 'matched_rule': 'A30-A39: Cleanliness', 'routing_decision': 'Routed to East Cleanliness Control Room', 'current_status': 'Submitted', 'submitted_at': now - timedelta(hours=12)},
        {'report_id': next_report_id(), 'reporter_name': 'Gaurav Tandon','employee_id': 'EMP033', 'station_code': 'STACB500', 'anomaly_code': 'A45', 'description': 'Elderly passenger feeling dizzy and bleeding from nose', 'urgency': 'High', 'category': 'Medical', 'priority': 'Critical', 'corridor': 'Central', 'zone_prefix': 'CB', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Medical', 'matched_rule': 'A40-A49: Medical', 'routing_decision': 'Medical override: Routed to Central Emergency Control Room', 'current_status': 'Submitted', 'submitted_at': now - timedelta(hours=6)},
        {'report_id': next_report_id(), 'reporter_name': 'Harini Iyer',  'employee_id': 'EMP034', 'station_code': 'STAEA101', 'anomaly_code': 'A08', 'description': 'Loose wiring exposed on ceiling', 'urgency': 'High', 'category': 'Safety', 'priority': 'High', 'corridor': 'East', 'zone_prefix': 'EA', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Safety', 'matched_rule': 'A01-A09: Safety', 'routing_decision': 'Routed to East Safety Control Room', 'current_status': 'Submitted', 'submitted_at': now - timedelta(hours=4)},
        {'report_id': next_report_id(), 'reporter_name': 'Irfan Ahmed',  'employee_id': 'EMP035', 'station_code': 'STAWA150', 'anomaly_code': 'A17', 'description': 'Display board showing incorrect schedule', 'urgency': 'Low', 'category': 'Technical', 'priority': 'Medium', 'corridor': 'West', 'zone_prefix': 'WA', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Technical', 'matched_rule': 'A10-A19: Technical', 'routing_decision': 'Routed to West Technical Control Room', 'current_status': 'Submitted', 'submitted_at': now - timedelta(hours=3)},
        {'report_id': next_report_id(), 'reporter_name': 'Jaya Prabha',  'employee_id': 'EMP036', 'station_code': 'STACM400', 'anomaly_code': 'A34', 'description': 'Pest infestation spotted in food court area', 'urgency': 'Medium', 'category': 'Cleanliness', 'priority': 'Low', 'corridor': 'Central', 'zone_prefix': 'CM', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Cleanliness', 'matched_rule': 'A30-A39: Cleanliness', 'routing_decision': 'Routed to Central Cleanliness Control Room', 'current_status': 'Submitted', 'submitted_at': now - timedelta(hours=2)},
        {'report_id': next_report_id(), 'reporter_name': 'Kumar Sanu',   'employee_id': 'EMP037', 'station_code': 'STAEB300', 'anomaly_code': 'A26', 'description': 'Crowd bottleneck at narrow passage near exit', 'urgency': 'High', 'category': 'Crowd', 'priority': 'Medium', 'corridor': 'East', 'zone_prefix': 'EB', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Crowd', 'matched_rule': 'A20-A29: Crowd', 'routing_decision': 'Routed to East Crowd Control Room', 'current_status': 'Submitted', 'submitted_at': now - timedelta(hours=1)},

        # --- Rejected / invalid reports ---
        {'report_id': next_report_id(), 'reporter_name': 'Lata Mangesh', 'employee_id': 'EMP038', 'station_code': 'STA123', 'anomaly_code': 'A01', 'description': 'Safety concern at platform', 'urgency': 'Medium', 'category': None, 'priority': None, 'corridor': None, 'zone_prefix': None, 'validation_status': 'invalid', 'dfa_station_result': False, 'regex_station_result': False, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Rejected: Invalid station code', 'matched_rule': None, 'routing_decision': None, 'current_status': 'Rejected', 'submitted_at': now - timedelta(days=5), 'needs_manual_review': True},
        {'report_id': next_report_id(), 'reporter_name': 'Mohan Lal',    'employee_id': 'EMP039', 'station_code': 'STAEA100', 'anomaly_code': 'B01', 'description': 'Some issue at station', 'urgency': 'Low', 'category': None, 'priority': None, 'corridor': None, 'zone_prefix': None, 'validation_status': 'invalid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': False, 'regex_anomaly_result': False, 'dfa_regex_agreement': True, 'classification_result': 'Rejected: Invalid anomaly code', 'matched_rule': None, 'routing_decision': None, 'current_status': 'Rejected', 'submitted_at': now - timedelta(days=4), 'needs_manual_review': True},
        {'report_id': next_report_id(), 'reporter_name': 'Neha Dubey',   'employee_id': 'EMP040', 'station_code': 'INVALID', 'anomaly_code': 'XYZ', 'description': 'Malformed report test', 'urgency': 'Low', 'category': None, 'priority': None, 'corridor': None, 'zone_prefix': None, 'validation_status': 'invalid', 'dfa_station_result': False, 'regex_station_result': False, 'dfa_anomaly_result': False, 'regex_anomaly_result': False, 'dfa_regex_agreement': True, 'classification_result': 'Rejected: Both codes invalid', 'matched_rule': None, 'routing_decision': None, 'current_status': 'Rejected', 'submitted_at': now - timedelta(days=3), 'needs_manual_review': True},

        # --- Unknown zone report ---
        {'report_id': next_report_id(), 'reporter_name': 'Om Prakash',   'employee_id': 'EMP041', 'station_code': 'STAXQ123', 'anomaly_code': 'A05', 'description': 'Safety issue at unknown zone station', 'urgency': 'Medium', 'category': 'Safety', 'priority': 'High', 'corridor': None, 'zone_prefix': 'XQ', 'validation_status': 'unknown_zone', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Classified as Safety', 'matched_rule': 'A01-A09: Safety', 'routing_decision': 'Unknown zone XQ - routed to Central Correction Queue', 'current_status': 'Submitted', 'submitted_at': now - timedelta(days=2), 'needs_manual_review': True},

        # --- Unknown anomaly code ---
        {'report_id': next_report_id(), 'reporter_name': 'Pallavi Joshi','employee_id': 'EMP042', 'station_code': 'STAEA100', 'anomaly_code': 'A77', 'description': 'Unclassified anomaly in east wing', 'urgency': 'Medium', 'category': 'Unknown', 'priority': None, 'corridor': 'East', 'zone_prefix': 'EA', 'validation_status': 'valid', 'dfa_station_result': True, 'regex_station_result': True, 'dfa_anomaly_result': True, 'regex_anomaly_result': True, 'dfa_regex_agreement': True, 'classification_result': 'Unknown anomaly code - manual review required', 'matched_rule': None, 'routing_decision': None, 'current_status': 'Submitted', 'submitted_at': now - timedelta(days=1), 'needs_manual_review': True},
    ]

    report_objects = []
    for rd in reports_data:
        r = Report(**rd)
        db.session.add(r)
        report_objects.append(r)
    db.session.flush()

    # ==================== STATUS HISTORY ====================
    # Create status history for reports that have progressed
    status_progressions = {
        'Resolved': ['Submitted', 'Validated', 'Classified', 'Routed', 'Assigned', 'In Progress', 'Resolved'],
        'In Progress': ['Submitted', 'Validated', 'Classified', 'Routed', 'Assigned', 'In Progress'],
        'Assigned': ['Submitted', 'Validated', 'Classified', 'Routed', 'Assigned'],
        'Classified': ['Submitted', 'Validated', 'Classified'],
        'Validated': ['Submitted', 'Validated'],
        'Rejected': ['Submitted', 'Rejected'],
        'Submitted': ['Submitted'],
    }

    for report_obj in report_objects:
        status = report_obj.current_status
        progression = status_progressions.get(status, ['Submitted'])

        base_time = report_obj.submitted_at
        for i, new_status in enumerate(progression):
            prev_status = progression[i - 1] if i > 0 else None
            history_time = base_time + timedelta(minutes=i * 15)

            entry = StatusHistory(
                report_id=report_obj.id,
                previous_status=prev_status,
                new_status=new_status,
                updated_by='System',
                updated_at=history_time,
                remarks=f'Status changed to {new_status}'
            )
            db.session.add(entry)

    db.session.commit()
