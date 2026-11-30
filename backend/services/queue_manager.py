"""
Queue manager for the dispatch queue.
Manages priority ordering and dispatching of queued reports.
"""

from datetime import datetime, timezone

from database import db
from models import DispatchQueue, Report

# Priority numeric mapping: lower number = higher priority
PRIORITY_MAP = {
    'Critical': 1,
    'High': 2,
    'Medium': 3,
    'Low': 4
}


def add_to_queue(report_id, priority, reason=None):
    """
    Add a report to the dispatch queue.

    Args:
        report_id: The ID of the report to queue.
        priority: Priority string (Critical, High, Medium, Low).
        reason: Optional reason for queueing.

    Returns:
        The created DispatchQueue entry.
    """
    priority_order = PRIORITY_MAP.get(priority, 3)

    entry = DispatchQueue(
        report_id=report_id,
        priority_order=priority_order,
        queue_status='Waiting',
        reason=reason
    )
    db.session.add(entry)
    db.session.commit()

    return entry


def get_queue(filters=None):
    """
    Get the dispatch queue ordered by priority, then submitted_at, then report_id.

    Priority ordering: Critical (1) > High (2) > Medium (3) > Low (4)
    Within same priority: earlier submitted_at first
    Within same timestamp: lower report_id first

    Args:
        filters: Optional dict with filter criteria:
            - queue_status: filter by status (Waiting, Dispatched, Cancelled)
            - priority: filter by priority string

    Returns:
        List of DispatchQueue entries ordered by priority.
    """
    query = DispatchQueue.query.join(Report, DispatchQueue.report_id == Report.id)

    if filters:
        if 'queue_status' in filters:
            query = query.filter(DispatchQueue.queue_status == filters['queue_status'])
        if 'priority' in filters:
            priority_order = PRIORITY_MAP.get(filters['priority'])
            if priority_order:
                query = query.filter(DispatchQueue.priority_order == priority_order)

    # Order by priority_order (ascending = highest priority first),
    # then by report submitted_at, then by report_id
    query = query.order_by(
        DispatchQueue.priority_order.asc(),
        Report.submitted_at.asc(),
        DispatchQueue.report_id.asc()
    )

    return query.all()


def dispatch_next():
    """
    Attempt to dispatch the next item in the queue.
    Finds the highest priority waiting item and tries to assign it.

    Returns:
        dict with dispatch result or None if queue is empty.
    """
    from services.dispatch_algorithm import assign_handler
    from services.routing_engine import route_report

    # Get next waiting item
    queue_items = get_queue({'queue_status': 'Waiting'})

    if not queue_items:
        return {
            'dispatched': False,
            'reason': 'No items in queue'
        }

    next_item = queue_items[0]
    report = db.session.get(Report, next_item.report_id)

    if not report:
        next_item.queue_status = 'Cancelled'
        next_item.reason = 'Report not found'
        db.session.commit()
        return {
            'dispatched': False,
            'reason': 'Report not found for queue item'
        }

    # Try to route and assign
    routing_result = route_report(report)
    assignment_result = assign_handler(report, routing_result)

    if not assignment_result['escalated']:
        # Successfully assigned
        next_item.queue_status = 'Dispatched'
        next_item.dispatched_at = datetime.now(timezone.utc)
        db.session.commit()

        return {
            'dispatched': True,
            'report_id': report.report_id,
            'handler': assignment_result['handler'],
            'reason': assignment_result['reason']
        }

    return {
        'dispatched': False,
        'report_id': report.report_id,
        'reason': 'Still no available handlers'
    }
