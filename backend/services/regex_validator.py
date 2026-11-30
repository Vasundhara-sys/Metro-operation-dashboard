"""
Regex-based validators for station codes and anomaly codes.
Provides a secondary validation mechanism alongside DFA validators.
"""

import re

from services.dfa_validator import StationCodeDFA, AnomalyCodeDFA

# Compiled regex patterns
STATION_CODE_PATTERN = re.compile(r'^STA[A-Za-z]{2}[0-9]{3}$')
ANOMALY_CODE_PATTERN = re.compile(r'^A[0-9]{2}$')


def validate_station_code(code):
    """
    Validate a station code using regex.

    Args:
        code: The station code string to validate.

    Returns:
        dict with keys: valid (bool), pattern (str), normalized (str)
    """
    if not code:
        return {
            'valid': False,
            'pattern': STATION_CODE_PATTERN.pattern,
            'normalized': '',
            'error': 'Empty station code'
        }

    normalized = code.upper().strip()

    match = STATION_CODE_PATTERN.match(normalized)
    return {
        'valid': bool(match),
        'pattern': STATION_CODE_PATTERN.pattern,
        'normalized': normalized
    }


def validate_anomaly_code(code):
    """
    Validate an anomaly code using regex.

    Args:
        code: The anomaly code string to validate.

    Returns:
        dict with keys: valid (bool), pattern (str)
    """
    if not code:
        return {
            'valid': False,
            'pattern': ANOMALY_CODE_PATTERN.pattern,
            'error': 'Empty anomaly code'
        }

    normalized = code.upper().strip()

    match = ANOMALY_CODE_PATTERN.match(normalized)
    return {
        'valid': bool(match),
        'pattern': ANOMALY_CODE_PATTERN.pattern,
        'normalized': normalized
    }


def validate_identifiers(station_code, anomaly_code):
    """
    Run both DFA and regex validation on station code and anomaly code.
    Returns combined results including agreement flags.

    Args:
        station_code: The station code to validate.
        anomaly_code: The anomaly code to validate.

    Returns:
        dict with all validation results and agreement flags.
    """
    # DFA validation
    station_dfa = StationCodeDFA()
    anomaly_dfa = AnomalyCodeDFA()

    dfa_station_result = station_dfa.validate(station_code)
    dfa_anomaly_result = anomaly_dfa.validate(anomaly_code)

    # Regex validation
    regex_station_result = validate_station_code(station_code)
    regex_anomaly_result = validate_anomaly_code(anomaly_code)

    # Check agreement between DFA and regex
    station_agreement = dfa_station_result['valid'] == regex_station_result['valid']
    anomaly_agreement = dfa_anomaly_result['valid'] == regex_anomaly_result['valid']
    overall_agreement = station_agreement and anomaly_agreement

    # Overall validity
    station_valid = dfa_station_result['valid'] and regex_station_result['valid']
    anomaly_valid = dfa_anomaly_result['valid'] and regex_anomaly_result['valid']

    return {
        'station_code': {
            'dfa': dfa_station_result,
            'regex': regex_station_result,
            'agreement': station_agreement,
            'valid': station_valid
        },
        'anomaly_code': {
            'dfa': dfa_anomaly_result,
            'regex': regex_anomaly_result,
            'agreement': anomaly_agreement,
            'valid': anomaly_valid
        },
        'dfa_station_result': dfa_station_result['valid'],
        'regex_station_result': regex_station_result['valid'],
        'dfa_anomaly_result': dfa_anomaly_result['valid'],
        'regex_anomaly_result': regex_anomaly_result['valid'],
        'dfa_regex_agreement': overall_agreement,
        'all_valid': station_valid and anomaly_valid
    }
