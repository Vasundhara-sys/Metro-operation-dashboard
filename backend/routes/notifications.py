"""
Notification management routes.
"""

from datetime import datetime, timezone

from flask import Blueprint, jsonify, request

from database import db
from models import Notification, Report

notifications_bp = Blueprint('notifications', __name__, url_prefix='/api/notifications')


@notifications_bp.route('/')
def list_notifications():
    """List notifications with optional filters.

    Query params:
        user_id, handler_id, is_read (true/false), limit (default 50)
    """
    query = Notification.query

    user_id = request.args.get('user_id')
    handler_id = request.args.get('handler_id')
    is_read = request.args.get('is_read')
    limit = min(int(request.args.get('limit', 50)), 200)

    if user_id:
        query = query.filter_by(user_id=int(user_id))
    if handler_id:
        query = query.filter_by(handler_id=int(handler_id))
    if is_read is not None:
        query = query.filter_by(is_read=is_read.lower() == 'true')

    notifications = query.order_by(Notification.created_at.desc()).limit(limit).all()

    unread_count = Notification.query.filter_by(is_read=False).count()

    return jsonify({
        'notifications': [n.to_dict() for n in notifications],
        'unread_count': unread_count,
        'total_returned': len(notifications),
    })


@notifications_bp.route('/', methods=['POST'])
def create_notification():
    """Create a new notification.

    Request JSON:
        type (str), message (str), user_id (int, opt), handler_id (int, opt), report_id (int, opt)
    """
    data = request.get_json(silent=True) or {}
    notif_type = (data.get('type') or '').strip()
    message = (data.get('message') or '').strip()

    if not notif_type or not message:
        return jsonify({'error': 'type and message are required'}), 400

    n = Notification(
        user_id=data.get('user_id'),
        handler_id=data.get('handler_id'),
        type=notif_type,
        message=message,
        report_id=data.get('report_id'),
        is_read=False,
    )
    db.session.add(n)
    db.session.commit()

    return jsonify(n.to_dict()), 201


@notifications_bp.route('/<int:notif_id>/read', methods=['PATCH'])
def mark_read(notif_id):
    """Mark a notification as read."""
    n = db.session.get(Notification, notif_id)
    if n is None:
        return jsonify({'error': 'Notification not found'}), 404
    n.is_read = True
    db.session.commit()
    return jsonify(n.to_dict())


@notifications_bp.route('/mark-all-read', methods=['PATCH'])
def mark_all_read():
    """Mark all unread notifications as read.

    Query params:
        user_id or handler_id (optional) to scope
    """
    query = Notification.query.filter_by(is_read=False)
    user_id = request.args.get('user_id')
    handler_id = request.args.get('handler_id')
    if user_id:
        query = query.filter_by(user_id=int(user_id))
    if handler_id:
        query = query.filter_by(handler_id=int(handler_id))

    count = query.update({'is_read': True})
    db.session.commit()

    return jsonify({'marked_read': count})


@notifications_bp.route('/summary')
def notification_summary():
    """Summary statistics for the notification system."""
    total = Notification.query.count()
    unread = Notification.query.filter_by(is_read=False).count()
    by_type = db.session.query(
        Notification.type, db.func.count(Notification.id)
    ).group_by(Notification.type).all()

    return jsonify({
        'total': total,
        'unread': unread,
        'read': total - unread,
        'by_type': {t: c for t, c in by_type},
    })
