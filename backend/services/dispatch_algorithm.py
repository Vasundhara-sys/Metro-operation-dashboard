"""
Dispatch algorithm for assigning handlers to reports.
Uses threading lock to prevent race conditions on handler workload.
"""

import threading
from datetime import datetime, timezone

from database import db
from models import Handler, Assignment, DispatchQueue, Report

assignment_lock = threading.Lock()


def assign_handler(report, routing_result):
    """
    Assign a handler to a report with thread-safe locking.

    Logic:
        1. Acquire lock
        2. Check primary handler: available AND current_workload < max_capacity
        3. If not, try backup handler
        4. If not, escalate (add to DispatchQueue with reason)
        5. Increment handler's current_workload
        6. Create Assignment record
        7. Update report's assigned_handler_id and current_status
        8. Unique constraint prevents duplicate active assignments

    Args:
        report: Report object to assign.
        routing_result: dict from routing_engine with handler IDs.

    Returns:
        dict with keys: handler, assignment_type, escalated, reason
    """
    with assignment_lock:
        primary_handler_id = routing_result.get('primary_handler_id')
        backup_handler_id = routing_result.get('backup_handler_id')

        # Try primary handler
        if primary_handler_id:
            primary_handler = db.session.get(Handler, primary_handler_id)
            if primary_handler and _is_handler_available(primary_handler):
                return _do_assignment(report, primary_handler, 'Primary')

        # Try backup handler
        if backup_handler_id:
            backup_handler = db.session.get(Handler, backup_handler_id)
            if backup_handler and _is_handler_available(backup_handler):
                return _do_assignment(report, backup_handler, 'Backup')

        # Escalate - no available handler
        return _escalate(report, routing_result)


def _is_handler_available(handler):
    """Check if a handler is available and has capacity."""
    return (
        handler.availability == 'Available' and
        handler.current_workload < handler.max_capacity
    )


def _do_assignment(report, handler, assignment_type):
    """
    Perform the actual assignment of a handler to a report.

    Args:
        report: Report object.
        handler: Handler object.
        assignment_type: 'Primary', 'Backup', or 'Escalated'.

    Returns:
        dict with assignment details.
    """
    # Check for existing active assignment
    existing = Assignment.query.filter_by(
        report_id=report.id,
        status='Active'
    ).first()

    if existing:
        # Mark existing as reassigned
        existing.status = 'Reassigned'

    # Increment handler workload
    handler.current_workload += 1

    # Create assignment record
    assignment = Assignment(
        report_id=report.id,
        handler_id=handler.id,
        assignment_type=assignment_type,
        status='Active',
        notes=f'{assignment_type} assignment to {handler.name}'
    )
    db.session.add(assignment)

    # Update report
    report.assigned_handler_id = handler.id
    report.current_status = 'Assigned'

    db.session.commit()

    return {
        'handler': handler.to_dict(),
        'assignment_type': assignment_type,
        'escalated': False,
        'reason': f'{assignment_type} handler {handler.name} assigned successfully. '
                  f'Workload: {handler.current_workload}/{handler.max_capacity}'
    }


def _escalate(report, routing_result):
    """
    Escalate a report when no handlers are available.
    Adds the report to the dispatch queue.

    Args:
        report: Report object.
        routing_result: dict from routing_engine.

    Returns:
        dict with escalation details.
    """
    from services.queue_manager import add_to_queue

    priority = report.priority or 'Medium'
    reason = (
        f'No available handler for report {report.report_id}. '
        f'Primary and backup handlers are either unavailable or at capacity. '
        f'Added to dispatch queue for manual assignment.'
    )

    add_to_queue(report.id, priority, reason)

    report.current_status = 'Routed'
    db.session.commit()

    return {
        'handler': None,
        'assignment_type': 'Escalated',
        'escalated': True,
        'reason': reason
    }
