"""
Priority manager for computing report priority based on category, description, and reporter urgency.
"""

# Priority hierarchy (lower number = higher priority)
PRIORITY_ORDER = {
    'Critical': 1,
    'High': 2,
    'Medium': 3,
    'Low': 4
}

# Keywords that can escalate Safety to Critical
CRITICAL_KEYWORDS = ['fire', 'smoke', 'weapon']


def compute_priority(category, description, reporter_urgency):
    """
    Compute the priority of a report based on category, description, and reporter urgency.

    Rules:
        - Medical = Critical (always)
        - Safety = High, but Critical if description contains fire/smoke/weapon
        - Technical = Medium, but High if reporter_urgency is High or Emergency
        - Crowd = Medium
        - Cleanliness = Low
        - Reporter urgency can raise but never lower computed priority
        - Priority order: Critical > High > Medium > Low

    Args:
        category: The classified category of the anomaly.
        description: Free-text description.
        reporter_urgency: The urgency level set by the reporter (Low/Medium/High/Emergency).

    Returns:
        dict with keys: priority, reason, was_escalated
    """
    if not category:
        return {
            'priority': 'Medium',
            'reason': 'No category provided, defaulting to Medium',
            'was_escalated': False
        }

    description_lower = (description or '').lower()
    category_lower = category.lower() if category else ''
    reporter_urgency = (reporter_urgency or 'Medium').strip()

    # Base priority based on category
    base_priority = 'Medium'
    reason = ''

    if category_lower == 'medical':
        base_priority = 'Critical'
        reason = 'Medical reports are always Critical priority'
    elif category_lower == 'safety':
        # Check for critical keywords
        has_critical_keyword = any(kw in description_lower for kw in CRITICAL_KEYWORDS)
        if has_critical_keyword:
            base_priority = 'Critical'
            matched = [kw for kw in CRITICAL_KEYWORDS if kw in description_lower]
            reason = f'Safety report escalated to Critical due to keywords: {", ".join(matched)}'
        else:
            base_priority = 'High'
            reason = 'Safety reports default to High priority'
    elif category_lower == 'technical':
        if reporter_urgency in ('High', 'Emergency'):
            base_priority = 'High'
            reason = f'Technical report elevated to High due to reporter urgency: {reporter_urgency}'
        else:
            base_priority = 'Medium'
            reason = 'Technical reports default to Medium priority'
    elif category_lower == 'crowd':
        base_priority = 'Medium'
        reason = 'Crowd reports default to Medium priority'
    elif category_lower == 'cleanliness':
        base_priority = 'Low'
        reason = 'Cleanliness reports default to Low priority'
    else:
        base_priority = 'Medium'
        reason = f'Unknown category "{category}", defaulting to Medium priority'

    # Reporter urgency can raise but never lower priority
    was_escalated = False
    final_priority = base_priority

    # Map reporter urgency to a priority level
    urgency_to_priority = {
        'Emergency': 'Critical',
        'High': 'High',
        'Medium': 'Medium',
        'Low': 'Low'
    }

    reporter_priority = urgency_to_priority.get(reporter_urgency, 'Medium')

    # If reporter's urgency maps to a higher priority, escalate
    if PRIORITY_ORDER.get(reporter_priority, 3) < PRIORITY_ORDER.get(base_priority, 3):
        final_priority = reporter_priority
        was_escalated = True
        reason += f'. Escalated from {base_priority} to {final_priority} based on reporter urgency ({reporter_urgency})'

    return {
        'priority': final_priority,
        'reason': reason,
        'was_escalated': was_escalated
    }
