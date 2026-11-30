"""
Test suite for Metro Station Anomaly Reporter backend.
20 pytest tests covering validators, classification, routing, dispatch, and queue.
"""

import pytest
import sys
import os
from datetime import datetime, timezone, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from config import Config
from database import db as _db
from models import (
    Handler, ClassificationRule, RoutingRule,
    Report, DispatchQueue
)


class TestConfig(Config):
    """Test configuration with in-memory SQLite database."""
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    TESTING = True


@pytest.fixture(scope='function')
def app():
    """Create a test Flask app with in-memory database."""
    application = create_app(TestConfig)
    with application.app_context():
        _db.create_all()
        _seed_test_data()
        yield application
        _db.session.remove()
        _db.drop_all()


@pytest.fixture
def client(app):
    """Create a test client."""
    return app.test_client()


def _seed_test_data():
    """Seed minimal data needed for tests."""
    # Classification rules
    rules = [
        ClassificationRule(anomaly_code_start='A01', anomaly_code_end='A09', category='Safety', is_generic=False, editable=True),
        ClassificationRule(anomaly_code_start='A10', anomaly_code_end='A19', category='Technical', is_generic=False, editable=True),
        ClassificationRule(anomaly_code_start='A20', anomaly_code_end='A29', category='Crowd', is_generic=False, editable=True),
        ClassificationRule(anomaly_code_start='A30', anomaly_code_end='A39', category='Cleanliness', is_generic=False, editable=True),
        ClassificationRule(anomaly_code_start='A40', anomaly_code_end='A49', category='Medical', is_generic=False, editable=True),
        ClassificationRule(
            anomaly_code_start='A90', anomaly_code_end='A90', category='Generic',
            is_generic=True, editable=True,
            keywords='Medical:faint,collapsed,injured;Safety:fire,smoke,weapon;Technical:escalator,signal;Crowd:overcrowding,stampede;Cleanliness:spill,garbage'
        ),
    ]
    for r in rules:
        _db.session.add(r)

    # Handlers
    handlers = [
        Handler(name='Rajesh Kumar', email='rajesh@test.com', department='Safety', corridor='East', availability='Available', max_capacity=5, current_workload=2),
        Handler(name='Priya Sharma', email='priya@test.com', department='Technical', corridor='East', availability='Available', max_capacity=4, current_workload=1),
        Handler(name='Deepa Nair', email='deepa@test.com', department='Safety', corridor='West', availability='Available', max_capacity=5, current_workload=2),
        Handler(name='Suresh Patel', email='suresh@test.com', department='Technical', corridor='West', availability='Available', max_capacity=4, current_workload=4),  # AT CAPACITY
        Handler(name='Vikram Joshi', email='vikram@test.com', department='Safety', corridor='Central', availability='Available', max_capacity=5, current_workload=0),
        Handler(name='Meena Iyer', email='meena@test.com', department='Technical', corridor='Central', availability='Available', max_capacity=4, current_workload=2),
        Handler(name='Lakshmi Menon', email='lakshmi@test.com', department='Medical', corridor='Central', availability='Available', max_capacity=3, current_workload=2),
        Handler(name='Rahul Verma', email='rahul@test.com', department='Emergency', corridor='Central', availability='Unavailable', max_capacity=3, current_workload=0),
        Handler(name='Anita Gupta', email='anita@test.com', department='Emergency', corridor='Central', availability='Available', max_capacity=3, current_workload=1),
        Handler(name='Arjun Das', email='arjun@test.com', department='Cleanliness', corridor='Central', availability='Available', max_capacity=6, current_workload=1),
        Handler(name='Kavita Rao', email='kavita@test.com', department='Crowd', corridor='West', availability='Available', max_capacity=5, current_workload=1),
        Handler(name='Amit Singh', email='amit@test.com', department='Crowd', corridor='East', availability='Available', max_capacity=6, current_workload=3),
    ]
    for h in handlers:
        _db.session.add(h)
    _db.session.flush()

    # Get handler IDs
    h_ids = {h.name: h.id for h in handlers}

    # Routing rules for test zones
    zones = {
        'EA': ('East', h_ids['Rajesh Kumar'], h_ids['Deepa Nair']),
        'EZ': ('East', h_ids['Rajesh Kumar'], h_ids['Deepa Nair']),
        'EB': ('East', h_ids['Rajesh Kumar'], h_ids['Deepa Nair']),
        'WA': ('West', h_ids['Deepa Nair'], h_ids['Rajesh Kumar']),
        'WK': ('West', h_ids['Deepa Nair'], h_ids['Rajesh Kumar']),
        'WB': ('West', h_ids['Deepa Nair'], h_ids['Rajesh Kumar']),
        'CA': ('Central', h_ids['Vikram Joshi'], h_ids['Rajesh Kumar']),
        'CM': ('Central', h_ids['Vikram Joshi'], h_ids['Rajesh Kumar']),
        'CB': ('Central', h_ids['Vikram Joshi'], h_ids['Rajesh Kumar']),
    }

    for zone_prefix, (corridor, primary_id, backup_id) in zones.items():
        for category in ['Safety', 'Technical', 'Crowd', 'Cleanliness', 'Medical']:
            if category == 'Medical':
                control_room = 'Central Emergency Control Room'
            else:
                control_room = f'{corridor} {category} Control Room'

            rule = RoutingRule(
                zone_prefix=zone_prefix,
                corridor=corridor,
                category=category,
                control_room=control_room,
                department=category,
                handler_team=f'{corridor} {category} Team',
                primary_handler_id=primary_id,
                backup_handler_id=backup_id
            )
            _db.session.add(rule)

    _db.session.commit()


# ==================== TESTS ====================

def test_valid_station_id():
    """Test 1: Valid station code STAEZ123 passes both DFA and regex validation"""
    from services.dfa_validator import StationCodeDFA
    from services.regex_validator import validate_station_code

    dfa = StationCodeDFA()
    assert dfa.validate('STAEZ123')['valid'] is True
    assert validate_station_code('STAEZ123')['valid'] is True


def test_invalid_station_id():
    """Test 2: Invalid station code STA123 (missing letters) is rejected"""
    from services.dfa_validator import StationCodeDFA
    from services.regex_validator import validate_station_code

    dfa = StationCodeDFA()
    assert dfa.validate('STA123')['valid'] is False
    assert validate_station_code('STA123')['valid'] is False


def test_valid_anomaly_id():
    """Test 3: Valid anomaly code A01 passes both DFA and regex validation"""
    from services.dfa_validator import AnomalyCodeDFA
    from services.regex_validator import validate_anomaly_code

    dfa = AnomalyCodeDFA()
    assert dfa.validate('A01')['valid'] is True
    assert validate_anomaly_code('A01')['valid'] is True


def test_invalid_anomaly_id():
    """Test 4: Invalid anomaly code B01 (wrong prefix) is rejected"""
    from services.dfa_validator import AnomalyCodeDFA
    from services.regex_validator import validate_anomaly_code

    dfa = AnomalyCodeDFA()
    assert dfa.validate('B01')['valid'] is False
    assert validate_anomaly_code('B01')['valid'] is False


def test_dfa_regex_agreement():
    """Test 5: DFA and regex agree on 50+ sample inputs for both identifiers"""
    from services.dfa_validator import StationCodeDFA, AnomalyCodeDFA
    from services.regex_validator import validate_station_code, validate_anomaly_code

    station_dfa = StationCodeDFA()
    anomaly_dfa = AnomalyCodeDFA()

    # Valid station codes
    valid_stations = [
        'STAEZ123', 'STAEA100', 'STAWB200', 'STACA300', 'STAXQ999',
        'STAAB000', 'STAZZ111', 'STAMN456', 'STAOP789', 'STAHI222',
        'staez123', 'StaEz123',  # lowercase/mixed case
    ]

    # Invalid station codes
    invalid_stations = [
        'STA123', 'STAE123', 'STAEZ12', 'STAEZ1234', 'BSTEZ123',
        'ST', 'S', '', 'STAAAA123', '123STAEZ', 'STA EZ123',
        'XSTAEZ123', 'STAEZ', 'STA1Z123', 'STAE1123',
        'STAEZ12A', 'ASTAEZ123', 'STAEZ 123',
    ]

    # Valid anomaly codes
    valid_anomalies = [
        'A01', 'A09', 'A10', 'A19', 'A20', 'A29', 'A30',
        'A39', 'A40', 'A49', 'A90', 'A99', 'A00', 'A55',
        'a01', 'a99',  # lowercase
    ]

    # Invalid anomaly codes
    invalid_anomalies = [
        'B01', 'A1', 'A100', 'AA01', '01A', '', 'A',
        'AB1', 'A0', 'A0A', 'X99', '99A', 'A 01',
    ]

    total_tests = 0

    for code in valid_stations:
        dfa_result = station_dfa.validate(code)['valid']
        regex_result = validate_station_code(code)['valid']
        assert dfa_result == regex_result, f'Disagreement on station code: {code}'
        assert dfa_result is True, f'Expected valid for: {code}'
        total_tests += 1

    for code in invalid_stations:
        dfa_result = station_dfa.validate(code)['valid']
        regex_result = validate_station_code(code)['valid']
        assert dfa_result == regex_result, f'Disagreement on station code: {code}'
        assert dfa_result is False, f'Expected invalid for: {code}'
        total_tests += 1

    for code in valid_anomalies:
        dfa_result = anomaly_dfa.validate(code)['valid']
        regex_result = validate_anomaly_code(code)['valid']
        assert dfa_result == regex_result, f'Disagreement on anomaly code: {code}'
        assert dfa_result is True, f'Expected valid for: {code}'
        total_tests += 1

    for code in invalid_anomalies:
        dfa_result = anomaly_dfa.validate(code)['valid']
        regex_result = validate_anomaly_code(code)['valid']
        assert dfa_result == regex_result, f'Disagreement on anomaly code: {code}'
        assert dfa_result is False, f'Expected invalid for: {code}'
        total_tests += 1

    assert total_tests >= 50, f'Only tested {total_tests} inputs, need 50+'


def test_safety_category(app):
    """Test 6: Anomaly codes A01-A09 are classified as Safety"""
    with app.app_context():
        from services.classification_engine import classify_anomaly

        for code_num in range(1, 10):
            code = f'A{code_num:02d}'
            result = classify_anomaly(code, 'Test description')
            assert result['category'] == 'Safety', f'{code} should be Safety, got {result["category"]}'
            assert result['needs_manual_review'] is False


def test_technical_category(app):
    """Test 7: Anomaly codes A10-A19 are classified as Technical"""
    with app.app_context():
        from services.classification_engine import classify_anomaly

        for code_num in range(10, 20):
            code = f'A{code_num:02d}'
            result = classify_anomaly(code, 'Test description')
            assert result['category'] == 'Technical', f'{code} should be Technical, got {result["category"]}'
            assert result['needs_manual_review'] is False


def test_crowd_category(app):
    """Test 8: Anomaly codes A20-A29 are classified as Crowd"""
    with app.app_context():
        from services.classification_engine import classify_anomaly

        for code_num in range(20, 30):
            code = f'A{code_num:02d}'
            result = classify_anomaly(code, 'Test description')
            assert result['category'] == 'Crowd', f'{code} should be Crowd, got {result["category"]}'
            assert result['needs_manual_review'] is False


def test_cleanliness_category(app):
    """Test 9: Anomaly codes A30-A39 are classified as Cleanliness"""
    with app.app_context():
        from services.classification_engine import classify_anomaly

        for code_num in range(30, 40):
            code = f'A{code_num:02d}'
            result = classify_anomaly(code, 'Test description')
            assert result['category'] == 'Cleanliness', f'{code} should be Cleanliness, got {result["category"]}'
            assert result['needs_manual_review'] is False


def test_medical_category(app):
    """Test 10: Anomaly codes A40-A49 are classified as Medical"""
    with app.app_context():
        from services.classification_engine import classify_anomaly

        for code_num in range(40, 50):
            code = f'A{code_num:02d}'
            result = classify_anomaly(code, 'Test description')
            assert result['category'] == 'Medical', f'{code} should be Medical, got {result["category"]}'
            assert result['needs_manual_review'] is False


def test_unknown_anomaly_code(app):
    """Test 11: Unknown anomaly code A77 flags manual review"""
    with app.app_context():
        from services.classification_engine import classify_anomaly

        result = classify_anomaly('A77', 'Some anomaly')
        assert result['category'] == 'Unknown'
        assert result['needs_manual_review'] is True


def test_generic_code_conflict(app):
    """Test 12: A90 with multiple keyword matches resolves by priority (Medical > Safety > ...)"""
    with app.app_context():
        from services.classification_engine import classify_anomaly

        # Description with both Medical and Safety keywords
        result = classify_anomaly('A90', 'Person faint near fire exit with smoke')
        assert result['category'] == 'Medical', f'Expected Medical (highest priority), got {result["category"]}'
        assert result['needs_manual_review'] is False
        assert 'Multiple matches' in result['matched_rule'] or 'Medical' in result['category']

        # Description with only Safety keywords
        result2 = classify_anomaly('A90', 'Suspicious smoke detected')
        assert result2['category'] == 'Safety'

        # Description with no keywords
        result3 = classify_anomaly('A90', 'Something unusual happening')
        assert result3['needs_manual_review'] is True


def test_east_corridor_routing(app):
    """Test 13: Station STAEA100 routes to East Corridor"""
    with app.app_context():
        from services.routing_engine import route_report

        report = Report(
            report_id='RPT-TEST-E1', reporter_name='Test', employee_id='T001',
            station_code='STAEA100', anomaly_code='A01', description='Test',
            urgency='Medium', category='Safety'
        )
        result = route_report(report)
        assert result['corridor'] == 'East'
        assert result['zone_prefix'] == 'EA'
        assert 'East' in result['control_room']


def test_west_corridor_routing(app):
    """Test 14: Station STAWB200 routes to West Corridor"""
    with app.app_context():
        from services.routing_engine import route_report

        report = Report(
            report_id='RPT-TEST-W1', reporter_name='Test', employee_id='T002',
            station_code='STAWB200', anomaly_code='A02', description='Test',
            urgency='Medium', category='Safety'
        )
        result = route_report(report)
        assert result['corridor'] == 'West'
        assert result['zone_prefix'] == 'WB'
        assert 'West' in result['control_room']


def test_central_corridor_routing(app):
    """Test 15: Station STACA300 routes to Central Corridor"""
    with app.app_context():
        from services.routing_engine import route_report

        report = Report(
            report_id='RPT-TEST-C1', reporter_name='Test', employee_id='T003',
            station_code='STACA300', anomaly_code='A03', description='Test',
            urgency='Medium', category='Safety'
        )
        result = route_report(report)
        assert result['corridor'] == 'Central'
        assert result['zone_prefix'] == 'CA'
        assert 'Central' in result['control_room']


def test_medical_override(app):
    """Test 16: Medical report from East Corridor overrides to Central Emergency Control Room"""
    with app.app_context():
        from services.routing_engine import route_report

        report = Report(
            report_id='RPT-TEST-M1', reporter_name='Test', employee_id='T004',
            station_code='STAEA100', anomaly_code='A42', description='Person collapsed',
            urgency='Emergency', category='Medical'
        )
        result = route_report(report)
        assert result['corridor'] == 'Central', 'Medical should override to Central corridor'
        assert result['control_room'] == 'Central Emergency Control Room'
        assert result['department'] == 'Medical'


def test_handler_unavailable(app):
    """Test 17: When primary handler is unavailable, backup handler is assigned"""
    with app.app_context():
        from services.dispatch_algorithm import assign_handler

        # Make primary handler unavailable
        primary = Handler.query.filter_by(name='Rajesh Kumar').first()
        primary.availability = 'Unavailable'
        _db.session.commit()

        report = Report(
            report_id='RPT-TEST-H1', reporter_name='Test', employee_id='T005',
            station_code='STAEA100', anomaly_code='A01', description='Test safety issue',
            urgency='Medium', category='Safety', priority='High'
        )
        _db.session.add(report)
        _db.session.flush()

        routing_result = {
            'primary_handler_id': primary.id,
            'backup_handler_id': Handler.query.filter_by(name='Deepa Nair').first().id
        }

        result = assign_handler(report, routing_result)
        assert result['assignment_type'] == 'Backup'
        assert result['handler']['name'] == 'Deepa Nair'
        assert result['escalated'] is False


def test_handler_capacity_exceeded(app):
    """Test 18: When handler at max capacity, report goes to backup or escalation"""
    with app.app_context():
        from services.dispatch_algorithm import assign_handler

        # Suresh Patel is already at max capacity (4/4)
        suresh = Handler.query.filter_by(name='Suresh Patel').first()
        assert suresh.current_workload >= suresh.max_capacity

        # Priya Sharma has capacity
        priya = Handler.query.filter_by(name='Priya Sharma').first()

        report = Report(
            report_id='RPT-TEST-H2', reporter_name='Test', employee_id='T006',
            station_code='STAWK250', anomaly_code='A11', description='Test technical issue',
            urgency='Medium', category='Technical', priority='Medium'
        )
        _db.session.add(report)
        _db.session.flush()

        routing_result = {
            'primary_handler_id': suresh.id,
            'backup_handler_id': priya.id
        }

        result = assign_handler(report, routing_result)
        # Should go to backup (Priya) since Suresh is at capacity
        assert result['assignment_type'] == 'Backup'
        assert result['handler']['name'] == 'Priya Sharma'
        assert result['escalated'] is False


def test_unknown_zone(app):
    """Test 19: Valid format station STAXQ123 with unconfigured zone routes to Central Correction Queue"""
    with app.app_context():
        from services.routing_engine import route_report

        report = Report(
            report_id='RPT-TEST-UZ', reporter_name='Test', employee_id='T007',
            station_code='STAXQ123', anomaly_code='A05', description='Unknown zone test',
            urgency='Medium', category='Safety'
        )
        result = route_report(report)
        assert result['zone_prefix'] == 'XQ'
        assert 'Central Correction Queue' in result['control_room']
        assert 'unknown zone' in result['routing_decision'].lower() or 'Unknown zone' in result['routing_decision']


def test_priority_queue_ordering(app):
    """Test 20: Queue orders by priority (Critical first) then by timestamp"""
    with app.app_context():
        from services.queue_manager import add_to_queue, get_queue

        now = datetime.now(timezone.utc)

        # Create reports with different priorities
        reports = [
            Report(report_id='RPT-Q1', reporter_name='T1', employee_id='TQ1',
                   station_code='STAEA100', anomaly_code='A31', description='Low priority',
                   urgency='Low', priority='Low', submitted_at=now - timedelta(hours=3)),
            Report(report_id='RPT-Q2', reporter_name='T2', employee_id='TQ2',
                   station_code='STAEA100', anomaly_code='A01', description='Critical priority',
                   urgency='Emergency', priority='Critical', submitted_at=now - timedelta(hours=2)),
            Report(report_id='RPT-Q3', reporter_name='T3', employee_id='TQ3',
                   station_code='STAEA100', anomaly_code='A11', description='Medium priority',
                   urgency='Medium', priority='Medium', submitted_at=now - timedelta(hours=1)),
            Report(report_id='RPT-Q4', reporter_name='T4', employee_id='TQ4',
                   station_code='STAEA100', anomaly_code='A02', description='High priority',
                   urgency='High', priority='High', submitted_at=now),
        ]
        for r in reports:
            _db.session.add(r)
        _db.session.flush()

        # Add to queue
        add_to_queue(reports[0].id, 'Low', 'Low priority item')
        add_to_queue(reports[1].id, 'Critical', 'Critical priority item')
        add_to_queue(reports[2].id, 'Medium', 'Medium priority item')
        add_to_queue(reports[3].id, 'High', 'High priority item')

        # Get queue - should be ordered: Critical, High, Medium, Low
        queue = get_queue({'queue_status': 'Waiting'})

        assert len(queue) == 4
        assert queue[0].priority_order == 1  # Critical
        assert queue[1].priority_order == 2  # High
        assert queue[2].priority_order == 3  # Medium
        assert queue[3].priority_order == 4  # Low

        # Verify the report IDs match expected order
        assert queue[0].report_id == reports[1].id  # Critical
        assert queue[1].report_id == reports[3].id  # High
        assert queue[2].report_id == reports[2].id  # Medium
        assert queue[3].report_id == reports[0].id  # Low
