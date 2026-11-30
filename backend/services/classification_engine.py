"""
Classification engine for anomaly reports.
Maps anomaly codes to categories and handles generic code keyword scanning.
"""

from models import ClassificationRule


# Keyword sets for generic code A90 classification
KEYWORD_MAP = {
    'Medical': ['faint', 'collapsed', 'injured', 'unconscious', 'bleeding'],
    'Safety': ['fire', 'smoke', 'weapon', 'suspicious'],
    'Technical': ['escalator', 'signal', 'lift', 'power'],
    'Crowd': ['overcrowding', 'stampede', 'queue'],
    'Cleanliness': ['spill', 'garbage', 'dirty']
}

# Priority order for resolving multiple keyword matches
CATEGORY_PRIORITY = ['Medical', 'Safety', 'Technical', 'Crowd', 'Cleanliness']


def classify_anomaly(anomaly_code, description, classification_rules=None):
    """
    Classify an anomaly report based on its anomaly code and description.

    Logic:
        1. Look up anomaly code in ClassificationRule table
        2. For generic code A90: scan description for keywords
        3. Multiple matches resolved by priority: Medical > Safety > Technical > Crowd > Cleanliness
        4. No match on generic: needs_manual_review = True
        5. Code not in any range (e.g. A77): unknown, manual review

    Args:
        anomaly_code: The anomaly code (e.g., 'A01', 'A90').
        description: Free-text description of the anomaly.
        classification_rules: Optional list of ClassificationRule objects. If None, queries DB.

    Returns:
        dict with keys: category, matched_rule, needs_manual_review, classification_result
    """
    if not anomaly_code:
        return {
            'category': None,
            'matched_rule': None,
            'needs_manual_review': True,
            'classification_result': 'No anomaly code provided'
        }

    anomaly_code = anomaly_code.upper().strip()

    # Get the numeric part of the anomaly code
    try:
        code_num = int(anomaly_code[1:])
    except (ValueError, IndexError):
        return {
            'category': None,
            'matched_rule': None,
            'needs_manual_review': True,
            'classification_result': f'Invalid anomaly code format: {anomaly_code}'
        }

    # Load classification rules from DB if not provided
    if classification_rules is None:
        rules = ClassificationRule.query.all()
    else:
        rules = classification_rules

    # Find matching rule
    matched_rule_obj = None
    for rule in rules:
        try:
            start_num = int(rule.anomaly_code_start[1:])
            end_num = int(rule.anomaly_code_end[1:])
            if start_num <= code_num <= end_num:
                matched_rule_obj = rule
                break
        except (ValueError, IndexError):
            continue

    # No matching rule found
    if matched_rule_obj is None:
        return {
            'category': 'Unknown',
            'matched_rule': None,
            'needs_manual_review': True,
            'classification_result': f'Anomaly code {anomaly_code} does not match any classification range'
        }

    # Handle generic code (A90)
    if matched_rule_obj.is_generic:
        return _classify_generic(anomaly_code, description)

    # Standard classification
    category = matched_rule_obj.category
    rule_desc = f'{matched_rule_obj.anomaly_code_start}-{matched_rule_obj.anomaly_code_end}: {category}'

    return {
        'category': category,
        'matched_rule': rule_desc,
        'needs_manual_review': False,
        'classification_result': f'Classified as {category} based on anomaly code {anomaly_code}'
    }


def _classify_generic(anomaly_code, description):
    """
    Classify a generic anomaly code (A90) by scanning description for keywords.

    Args:
        anomaly_code: The anomaly code (should be A90 or similar generic).
        description: Free-text description to scan.

    Returns:
        dict with classification result.
    """
    if not description:
        return {
            'category': None,
            'matched_rule': 'Generic code - no description provided',
            'needs_manual_review': True,
            'classification_result': 'Generic anomaly code with no description - requires manual review'
        }

    description_lower = description.lower()
    matched_categories = []

    for category in CATEGORY_PRIORITY:
        keywords = KEYWORD_MAP[category]
        for keyword in keywords:
            if keyword in description_lower:
                matched_categories.append(category)
                break  # One keyword match per category is enough

    if not matched_categories:
        return {
            'category': None,
            'matched_rule': 'Generic code A90 - no keyword matches',
            'needs_manual_review': True,
            'classification_result': 'Generic anomaly code with no matching keywords - requires manual review'
        }

    # Use priority order: first match in CATEGORY_PRIORITY wins
    resolved_category = matched_categories[0]

    if len(matched_categories) > 1:
        conflict_note = f'Multiple matches: {", ".join(matched_categories)}. Resolved to {resolved_category} by priority.'
    else:
        conflict_note = f'Keyword match found for {resolved_category}.'

    return {
        'category': resolved_category,
        'matched_rule': f'Generic code {anomaly_code} - keyword scan: {conflict_note}',
        'needs_manual_review': False,
        'classification_result': f'Classified as {resolved_category} via keyword analysis. {conflict_note}'
    }
