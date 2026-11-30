"""
DFA vs Regex Comparison & Validation Playground routes.
Interactive endpoints for testing codes live, viewing DFA state transitions,
side-by-side comparisons, and batch validation.
"""

from flask import Blueprint, jsonify, request

from services.dfa_validator import StationCodeDFA, AnomalyCodeDFA
from services.regex_validator import (
    validate_station_code, validate_anomaly_code, validate_identifiers,
    STATION_CODE_PATTERN, ANOMALY_CODE_PATTERN
)

validation_bp = Blueprint('validation', __name__, url_prefix='/api/validation')


# ---------------------------------------------------------------------------
# 1. Live single-code validation with full DFA trace
# ---------------------------------------------------------------------------
@validation_bp.route('/validate', methods=['POST'])
def validate_codes():
    """Validate station_code and/or anomaly_code with full DFA + regex comparison.

    Request JSON:
        station_code (str, optional)
        anomaly_code (str, optional)

    Returns detailed DFA state transitions, regex match details, and agreement.
    """
    data = request.get_json(silent=True) or {}
    station_code = data.get('station_code', '').strip()
    anomaly_code = data.get('anomaly_code', '').strip()

    if not station_code and not anomaly_code:
        return jsonify({'error': 'Provide at least one of station_code or anomaly_code'}), 400

    result = {}

    if station_code:
        station_dfa = StationCodeDFA()
        dfa_res = station_dfa.validate(station_code)
        regex_res = validate_station_code(station_code)

        result['station_code'] = {
            'input': station_code,
            'normalized': dfa_res['normalized_input'],
            'dfa': {
                'valid': dfa_res['valid'],
                'final_state': dfa_res['final_state'],
                'states_visited': dfa_res['states_visited'],
                'transition_count': len(dfa_res['states_visited']) - 1,
                'state_labels': _station_state_labels(),
            },
            'regex': {
                'valid': regex_res['valid'],
                'pattern': regex_res['pattern'],
                'normalized': regex_res['normalized'],
            },
            'agreement': dfa_res['valid'] == regex_res['valid'],
            'verdict': 'VALID' if dfa_res['valid'] and regex_res['valid'] else 'INVALID',
        }

    if anomaly_code:
        anomaly_dfa = AnomalyCodeDFA()
        dfa_res = anomaly_dfa.validate(anomaly_code)
        regex_res = validate_anomaly_code(anomaly_code)

        result['anomaly_code'] = {
            'input': anomaly_code,
            'normalized': dfa_res['normalized_input'],
            'dfa': {
                'valid': dfa_res['valid'],
                'final_state': dfa_res['final_state'],
                'states_visited': dfa_res['states_visited'],
                'transition_count': len(dfa_res['states_visited']) - 1,
                'state_labels': _anomaly_state_labels(),
            },
            'regex': {
                'valid': regex_res['valid'],
                'pattern': regex_res['pattern'],
            },
            'agreement': dfa_res['valid'] == regex_res['valid'],
            'verdict': 'VALID' if dfa_res['valid'] and regex_res['valid'] else 'INVALID',
        }

    if station_code and anomaly_code:
        result['overall_agreement'] = (
            result['station_code']['agreement'] and result['anomaly_code']['agreement']
        )

    return jsonify(result)


# ---------------------------------------------------------------------------
# 2. DFA transition table visualisation data
# ---------------------------------------------------------------------------
@validation_bp.route('/dfa/station-code/transitions')
def station_dfa_transitions():
    """Return the full DFA transition table for station code validation.
    Provides data to render a state-transition diagram."""
    dfa = StationCodeDFA()
    transitions = []
    for state, trans_map in dfa.transitions.items():
        for char, next_state in trans_map.items():
            transitions.append({
                'from': state,
                'input': char,
                'to': next_state
            })

    # Grouped summary
    grouped = {}
    for state, trans_map in dfa.transitions.items():
        by_target = {}
        for char, next_state in trans_map.items():
            by_target.setdefault(next_state, []).append(char)
        grouped[state] = {
            target: _compress_char_range(chars)
            for target, chars in by_target.items()
        }

    return jsonify({
        'states': list(dfa.transitions.keys()),
        'start_state': dfa.start_state,
        'accept_states': list(dfa.accept_states),
        'state_labels': _station_state_labels(),
        'transitions_full': transitions,
        'transitions_grouped': grouped,
        'pattern': '^STA[A-Z]{2}[0-9]{3}$',
        'example_valid': ['STAEZ123', 'STAEA100', 'STACM400'],
        'example_invalid': ['STA123', 'STAEZ12', 'BSTEZ123'],
    })


@validation_bp.route('/dfa/anomaly-code/transitions')
def anomaly_dfa_transitions():
    """Return the full DFA transition table for anomaly code validation."""
    dfa = AnomalyCodeDFA()
    transitions = []
    for state, trans_map in dfa.transitions.items():
        for char, next_state in trans_map.items():
            transitions.append({
                'from': state,
                'input': char,
                'to': next_state
            })

    grouped = {}
    for state, trans_map in dfa.transitions.items():
        by_target = {}
        for char, next_state in trans_map.items():
            by_target.setdefault(next_state, []).append(char)
        grouped[state] = {
            target: _compress_char_range(chars)
            for target, chars in by_target.items()
        }

    return jsonify({
        'states': list(dfa.transitions.keys()),
        'start_state': dfa.start_state,
        'accept_states': list(dfa.accept_states),
        'state_labels': _anomaly_state_labels(),
        'transitions_full': transitions,
        'transitions_grouped': grouped,
        'pattern': '^A[0-9]{2}$',
        'example_valid': ['A01', 'A42', 'A90'],
        'example_invalid': ['B01', 'A1', 'AA01'],
    })


# ---------------------------------------------------------------------------
# 3. Batch validation (validate many codes at once)
# ---------------------------------------------------------------------------
@validation_bp.route('/batch', methods=['POST'])
def batch_validate():
    """Validate a batch of codes and return a comparison table.

    Request JSON:
        codes: list of {station_code, anomaly_code} objects

    Returns a table of results with DFA/regex agreement for each.
    """
    data = request.get_json(silent=True) or {}
    codes = data.get('codes', [])

    if not codes or not isinstance(codes, list):
        return jsonify({'error': 'Provide a list of codes'}), 400

    if len(codes) > 100:
        return jsonify({'error': 'Maximum 100 codes per batch'}), 400

    results = []
    agree_count = 0
    total = 0

    for entry in codes:
        sc = (entry.get('station_code') or '').strip()
        ac = (entry.get('anomaly_code') or '').strip()

        if not sc and not ac:
            continue

        row = {'station_code': sc, 'anomaly_code': ac}

        if sc:
            s_dfa = StationCodeDFA().validate(sc)
            s_regex = validate_station_code(sc)
            row['station_dfa_valid'] = s_dfa['valid']
            row['station_regex_valid'] = s_regex['valid']
            row['station_agreement'] = s_dfa['valid'] == s_regex['valid']
        else:
            row['station_dfa_valid'] = None
            row['station_regex_valid'] = None
            row['station_agreement'] = None

        if ac:
            a_dfa = AnomalyCodeDFA().validate(ac)
            a_regex = validate_anomaly_code(ac)
            row['anomaly_dfa_valid'] = a_dfa['valid']
            row['anomaly_regex_valid'] = a_regex['valid']
            row['anomaly_agreement'] = a_dfa['valid'] == a_regex['valid']
        else:
            row['anomaly_dfa_valid'] = None
            row['anomaly_regex_valid'] = None
            row['anomaly_agreement'] = None

        # Overall agreement
        agreements = [v for v in [row['station_agreement'], row['anomaly_agreement']] if v is not None]
        row['overall_agreement'] = all(agreements) if agreements else None
        if row['overall_agreement']:
            agree_count += 1
        total += 1

        results.append(row)

    return jsonify({
        'results': results,
        'summary': {
            'total_validated': total,
            'all_agreed': agree_count,
            'agreement_rate': round(agree_count / total * 100, 1) if total > 0 else 0,
        }
    })


# ---------------------------------------------------------------------------
# 4. Side-by-side comparison: run one code through DFA step-by-step vs regex
# ---------------------------------------------------------------------------
@validation_bp.route('/compare/step-by-step', methods=['POST'])
def step_by_step_comparison():
    """Step-by-step DFA trace alongside regex result for a single code.

    Request JSON:
        code (str): the code to validate
        type (str): 'station' or 'anomaly'

    Returns each character consumed with the DFA state transition.
    """
    data = request.get_json(silent=True) or {}
    code = (data.get('code') or '').strip()
    code_type = data.get('type', 'station')

    if not code:
        return jsonify({'error': 'Provide a code to analyze'}), 400

    if code_type == 'station':
        dfa = StationCodeDFA()
        regex_result = validate_station_code(code)
        state_labels = _station_state_labels()
    else:
        dfa = AnomalyCodeDFA()
        regex_result = validate_anomaly_code(code)
        state_labels = _anomaly_state_labels()

    dfa_result = dfa.validate(code)
    normalized = dfa_result['normalized_input']
    states = dfa_result['states_visited']

    steps = []
    for i, char in enumerate(normalized):
        from_state = states[i]
        to_state = states[i + 1]
        steps.append({
            'step': i + 1,
            'character': char,
            'char_index': i,
            'from_state': from_state,
            'from_label': state_labels.get(from_state, from_state),
            'to_state': to_state,
            'to_label': state_labels.get(to_state, to_state),
            'is_dead': to_state == 'DEAD',
        })

    return jsonify({
        'code': code,
        'normalized': normalized,
        'type': code_type,
        'dfa': {
            'valid': dfa_result['valid'],
            'final_state': dfa_result['final_state'],
            'final_label': state_labels.get(dfa_result['final_state'], dfa_result['final_state']),
            'steps': steps,
            'total_transitions': len(steps),
            'reached_dead_at': next((s['step'] for s in steps if s['is_dead']), None),
        },
        'regex': {
            'valid': regex_result['valid'],
            'pattern': regex_result['pattern'],
        },
        'agreement': dfa_result['valid'] == regex_result['valid'],
        'verdict': 'VALID' if dfa_result['valid'] and regex_result['valid'] else 'INVALID',
    })


# ---------------------------------------------------------------------------
# 5. Pattern reference & format guide
# ---------------------------------------------------------------------------
@validation_bp.route('/patterns')
def pattern_reference():
    """Return the validation patterns and format guides for both code types."""
    return jsonify({
        'station_code': {
            'regex_pattern': STATION_CODE_PATTERN.pattern,
            'format': 'STA + 2 letters (zone prefix) + 3 digits',
            'example_valid': ['STAEZ123', 'STAEA100', 'STACM400', 'STAWB200'],
            'example_invalid': ['STA123', 'STAEZ12', 'BSTEZ123', 'STAEZ1234'],
            'dfa_states': 10,
            'components': [
                {'position': '1-3', 'value': 'STA', 'description': 'Fixed prefix'},
                {'position': '4-5', 'value': '[A-Z]{2}', 'description': 'Zone prefix (e.g. EA, WB, CM)'},
                {'position': '6-8', 'value': '[0-9]{3}', 'description': 'Station number'},
            ],
            'known_zones': {
                'East': ['EA', 'EZ', 'EB'],
                'West': ['WA', 'WK', 'WB'],
                'Central': ['CA', 'CM', 'CB'],
            }
        },
        'anomaly_code': {
            'regex_pattern': ANOMALY_CODE_PATTERN.pattern,
            'format': 'A + 2 digits',
            'example_valid': ['A01', 'A42', 'A90', 'A99'],
            'example_invalid': ['B01', 'A1', 'AA01', 'A100'],
            'dfa_states': 5,
            'components': [
                {'position': '1', 'value': 'A', 'description': 'Fixed prefix'},
                {'position': '2-3', 'value': '[0-9]{2}', 'description': 'Anomaly number'},
            ],
            'code_ranges': {
                'A01-A09': 'Safety',
                'A10-A19': 'Technical',
                'A20-A29': 'Crowd',
                'A30-A39': 'Cleanliness',
                'A40-A49': 'Medical',
                'A90': 'Generic (keyword-based)',
            }
        }
    })


# ---------------------------------------------------------------------------
# 6. Stress test: validate a range of codes and report statistics
# ---------------------------------------------------------------------------
@validation_bp.route('/stress-test', methods=['POST'])
def stress_test():
    """Generate and validate a range of codes to test DFA/regex agreement.

    Request JSON:
        station_prefix (str): e.g. 'STAEZ' - will append 000-999
        anomaly_range (list of 2 ints): e.g. [0, 99] - will test A00-A99
    """
    data = request.get_json(silent=True) or {}
    station_prefix = (data.get('station_prefix') or 'STAEZ').upper()
    anomaly_range = data.get('anomaly_range', [0, 99])

    station_results = {'total': 0, 'dfa_valid': 0, 'regex_valid': 0, 'agreed': 0, 'disagreements': []}
    anomaly_results = {'total': 0, 'dfa_valid': 0, 'regex_valid': 0, 'agreed': 0, 'disagreements': []}

    # Test station codes: prefix + 000 to 999 (sample every 50th to keep fast)
    station_dfa = StationCodeDFA()
    for num in range(0, 1000, 10):
        code = f'{station_prefix}{num:03d}'
        dfa_r = station_dfa.validate(code)
        regex_r = validate_station_code(code)
        station_results['total'] += 1
        if dfa_r['valid']:
            station_results['dfa_valid'] += 1
        if regex_r['valid']:
            station_results['regex_valid'] += 1
        if dfa_r['valid'] == regex_r['valid']:
            station_results['agreed'] += 1
        else:
            station_results['disagreements'].append({
                'code': code, 'dfa': dfa_r['valid'], 'regex': regex_r['valid']
            })

    # Test anomaly codes
    anomaly_dfa = AnomalyCodeDFA()
    start = max(0, anomaly_range[0])
    end = min(99, anomaly_range[1])
    for num in range(start, end + 1):
        code = f'A{num:02d}'
        dfa_r = anomaly_dfa.validate(code)
        regex_r = validate_anomaly_code(code)
        anomaly_results['total'] += 1
        if dfa_r['valid']:
            anomaly_results['dfa_valid'] += 1
        if regex_r['valid']:
            anomaly_results['regex_valid'] += 1
        if dfa_r['valid'] == regex_r['valid']:
            anomaly_results['agreed'] += 1
        else:
            anomaly_results['disagreements'].append({
                'code': code, 'dfa': dfa_r['valid'], 'regex': regex_r['valid']
            })

    # Also test invalid formats
    invalid_tests = [
        'STA', 'STAE', 'STAEZ', 'STAEZ1', 'STAEZ12', 'STAEZ1234',
        '', 'ABC', '123', 'A', 'B01', 'AA', 'A1', 'A100',
        'staez123', 'a01',  # lowercase
    ]
    invalid_results = []
    for code in invalid_tests:
        s_dfa = StationCodeDFA().validate(code)
        s_regex = validate_station_code(code)
        a_dfa = AnomalyCodeDFA().validate(code)
        a_regex = validate_anomaly_code(code)
        invalid_results.append({
            'code': code or '(empty)',
            'station_dfa': s_dfa['valid'], 'station_regex': s_regex['valid'],
            'station_agree': s_dfa['valid'] == s_regex['valid'],
            'anomaly_dfa': a_dfa['valid'], 'anomaly_regex': a_regex['valid'],
            'anomaly_agree': a_dfa['valid'] == a_regex['valid'],
        })

    return jsonify({
        'station_code_results': {
            **station_results,
            'agreement_rate': round(station_results['agreed'] / station_results['total'] * 100, 1) if station_results['total'] > 0 else 0,
        },
        'anomaly_code_results': {
            **anomaly_results,
            'agreement_rate': round(anomaly_results['agreed'] / anomaly_results['total'] * 100, 1) if anomaly_results['total'] > 0 else 0,
        },
        'invalid_format_tests': invalid_results,
        'perfect_agreement': len(station_results['disagreements']) == 0 and len(anomaly_results['disagreements']) == 0,
    })


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------
def _station_state_labels():
    """Human-readable labels for station code DFA states."""
    return {
        'S0': 'Start',
        'S1': 'After S',
        'S2': 'After ST',
        'S3': 'After STA',
        'S4': 'After STA + 1st letter',
        'S5': 'After STA + 2nd letter (zone complete)',
        'S6': 'After 1st digit',
        'S7': 'After 2nd digit',
        'S8': 'Accept (3rd digit complete)',
        'DEAD': 'Dead (rejected)',
    }


def _anomaly_state_labels():
    """Human-readable labels for anomaly code DFA states."""
    return {
        'S0': 'Start',
        'S1': 'After A',
        'S2': 'After 1st digit',
        'S3': 'Accept (2nd digit complete)',
        'DEAD': 'Dead (rejected)',
    }


def _compress_char_range(chars):
    """Compress a list of characters into a human-readable range string."""
    if not chars:
        return ''
    chars = sorted(chars)
    if len(chars) <= 3:
        return ', '.join(chars)
    # Check if all digits
    if all(c.isdigit() for c in chars):
        return f'0-9 ({len(chars)} chars)'
    if all(c.isalpha() for c in chars):
        return f'{chars[0]}-{chars[-1]} ({len(chars)} chars)'
    return f'{chars[0]}...{chars[-1]} ({len(chars)} chars)'
