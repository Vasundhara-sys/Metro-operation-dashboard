from datetime import datetime, timezone

from database import db


class User(db.Model):
    """User model for authentication and authorization."""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='reporter')  # admin, reporter, handler
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Handler(db.Model):
    """Handler model for personnel who handle anomaly reports."""
    __tablename__ = 'handlers'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    department = db.Column(db.String(50), nullable=False)  # Safety, Technical, Crowd, Cleanliness, Medical, Emergency
    corridor = db.Column(db.String(20), nullable=False)  # East, West, Central
    availability = db.Column(db.String(20), nullable=False, default='Available')  # Available, Busy, Unavailable
    max_capacity = db.Column(db.Integer, nullable=False, default=5)
    current_workload = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    assignments = db.relationship('Assignment', backref='handler', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'department': self.department,
            'corridor': self.corridor,
            'availability': self.availability,
            'max_capacity': self.max_capacity,
            'current_workload': self.current_workload,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Report(db.Model):
    """Report model for anomaly reports submitted by reporters."""
    __tablename__ = 'reports'

    id = db.Column(db.Integer, primary_key=True)
    report_id = db.Column(db.String(20), unique=True, nullable=False)  # e.g., RPT-001
    reporter_name = db.Column(db.String(100), nullable=False)
    employee_id = db.Column(db.String(50), nullable=False)
    station_code = db.Column(db.String(20), nullable=False)
    anomaly_code = db.Column(db.String(10), nullable=False)
    description = db.Column(db.Text, nullable=False)
    urgency = db.Column(db.String(20), nullable=False, default='Medium')  # Low, Medium, High, Emergency

    # Classification fields
    category = db.Column(db.String(50), nullable=True)
    priority = db.Column(db.String(20), nullable=True)
    corridor = db.Column(db.String(20), nullable=True)
    zone_prefix = db.Column(db.String(10), nullable=True)

    # Validation results
    validation_status = db.Column(db.String(20), default='unknown_zone')  # valid, invalid, unknown_zone
    dfa_station_result = db.Column(db.Boolean, default=False)
    regex_station_result = db.Column(db.Boolean, default=False)
    dfa_anomaly_result = db.Column(db.Boolean, default=False)
    regex_anomaly_result = db.Column(db.Boolean, default=False)
    dfa_regex_agreement = db.Column(db.Boolean, default=False)

    # Classification and routing
    classification_result = db.Column(db.Text, nullable=True)
    matched_rule = db.Column(db.Text, nullable=True)
    routing_decision = db.Column(db.Text, nullable=True)

    # Assignment
    assigned_handler_id = db.Column(db.Integer, db.ForeignKey('handlers.id'), nullable=True)

    # Status tracking
    current_status = db.Column(db.String(30), nullable=False, default='Submitted')
    # Statuses: Submitted, Validated, Classified, Routed, Assigned, In Progress, Resolved, Rejected
    submitted_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    resolved_at = db.Column(db.DateTime, nullable=True)

    # Manual review flag
    needs_manual_review = db.Column(db.Boolean, default=False)

    # Relationships
    assigned_handler = db.relationship('Handler', backref='reports', lazy=True)
    assignments = db.relationship('Assignment', backref='report', lazy=True)
    status_history = db.relationship('StatusHistory', backref='report', lazy=True)
    dispatch_entries = db.relationship('DispatchQueue', backref='report', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'report_id': self.report_id,
            'reporter_name': self.reporter_name,
            'employee_id': self.employee_id,
            'station_code': self.station_code,
            'anomaly_code': self.anomaly_code,
            'description': self.description,
            'urgency': self.urgency,
            'category': self.category,
            'priority': self.priority,
            'corridor': self.corridor,
            'zone_prefix': self.zone_prefix,
            'validation_status': self.validation_status,
            'dfa_station_result': self.dfa_station_result,
            'regex_station_result': self.regex_station_result,
            'dfa_anomaly_result': self.dfa_anomaly_result,
            'regex_anomaly_result': self.regex_anomaly_result,
            'dfa_regex_agreement': self.dfa_regex_agreement,
            'classification_result': self.classification_result,
            'matched_rule': self.matched_rule,
            'routing_decision': self.routing_decision,
            'assigned_handler_id': self.assigned_handler_id,
            'current_status': self.current_status,
            'submitted_at': self.submitted_at.isoformat() if self.submitted_at else None,
            'resolved_at': self.resolved_at.isoformat() if self.resolved_at else None,
            'needs_manual_review': self.needs_manual_review
        }


class RoutingRule(db.Model):
    """Routing rules that map zone/category combinations to handlers and control rooms."""
    __tablename__ = 'routing_rules'

    id = db.Column(db.Integer, primary_key=True)
    zone_prefix = db.Column(db.String(10), nullable=False)
    corridor = db.Column(db.String(20), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    control_room = db.Column(db.String(100), nullable=False)
    department = db.Column(db.String(50), nullable=False)
    handler_team = db.Column(db.String(100), nullable=False)
    priority = db.Column(db.String(20), nullable=True)
    primary_handler_id = db.Column(db.Integer, db.ForeignKey('handlers.id'), nullable=True)
    backup_handler_id = db.Column(db.Integer, db.ForeignKey('handlers.id'), nullable=True)

    primary_handler = db.relationship('Handler', foreign_keys=[primary_handler_id], lazy=True)
    backup_handler = db.relationship('Handler', foreign_keys=[backup_handler_id], lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'zone_prefix': self.zone_prefix,
            'corridor': self.corridor,
            'category': self.category,
            'control_room': self.control_room,
            'department': self.department,
            'handler_team': self.handler_team,
            'priority': self.priority,
            'primary_handler_id': self.primary_handler_id,
            'backup_handler_id': self.backup_handler_id
        }


class Assignment(db.Model):
    """Assignment model tracking which handler is assigned to which report."""
    __tablename__ = 'assignments'

    id = db.Column(db.Integer, primary_key=True)
    report_id = db.Column(db.Integer, db.ForeignKey('reports.id'), nullable=False)
    handler_id = db.Column(db.Integer, db.ForeignKey('handlers.id'), nullable=False)
    assignment_type = db.Column(db.String(20), nullable=False, default='Primary')  # Primary, Backup, Escalated
    assigned_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    status = db.Column(db.String(20), nullable=False, default='Active')  # Active, Completed, Reassigned
    notes = db.Column(db.Text, nullable=True)

    # Unique constraint: only one Active assignment per report
    __table_args__ = (
        db.UniqueConstraint('report_id', 'status',
                            name='uq_one_active_per_report',
                            sqlite_on_conflict='ABORT'),
    )

    def to_dict(self):
        return {
            'id': self.id,
            'report_id': self.report_id,
            'handler_id': self.handler_id,
            'assignment_type': self.assignment_type,
            'assigned_at': self.assigned_at.isoformat() if self.assigned_at else None,
            'status': self.status,
            'notes': self.notes
        }


class StatusHistory(db.Model):
    """Tracks the history of status changes for reports."""
    __tablename__ = 'status_history'

    id = db.Column(db.Integer, primary_key=True)
    report_id = db.Column(db.Integer, db.ForeignKey('reports.id'), nullable=False)
    previous_status = db.Column(db.String(30), nullable=True)
    new_status = db.Column(db.String(30), nullable=False)
    updated_by = db.Column(db.String(100), nullable=True)
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    remarks = db.Column(db.Text, nullable=True)

    def to_dict(self):
        return {
            'id': self.id,
            'report_id': self.report_id,
            'previous_status': self.previous_status,
            'new_status': self.new_status,
            'updated_by': self.updated_by,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'remarks': self.remarks
        }


class ClassificationRule(db.Model):
    """Rules for classifying anomaly codes into categories."""
    __tablename__ = 'classification_rules'

    id = db.Column(db.Integer, primary_key=True)
    anomaly_code_start = db.Column(db.String(10), nullable=False)
    anomaly_code_end = db.Column(db.String(10), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    is_generic = db.Column(db.Boolean, default=False)
    keywords = db.Column(db.Text, nullable=True)
    editable = db.Column(db.Boolean, default=True)

    def to_dict(self):
        return {
            'id': self.id,
            'anomaly_code_start': self.anomaly_code_start,
            'anomaly_code_end': self.anomaly_code_end,
            'category': self.category,
            'is_generic': self.is_generic,
            'keywords': self.keywords,
            'editable': self.editable
        }


class DispatchQueue(db.Model):
    """Queue for reports awaiting handler dispatch."""
    __tablename__ = 'dispatch_queue'

    id = db.Column(db.Integer, primary_key=True)
    report_id = db.Column(db.Integer, db.ForeignKey('reports.id'), nullable=False)
    priority_order = db.Column(db.Integer, nullable=False, default=4)
    queue_status = db.Column(db.String(20), nullable=False, default='Waiting')  # Waiting, Dispatched, Cancelled
    queued_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    dispatched_at = db.Column(db.DateTime, nullable=True)
    reason = db.Column(db.Text, nullable=True)

    def to_dict(self):
        return {
            'id': self.id,
            'report_id': self.report_id,
            'priority_order': self.priority_order,
            'queue_status': self.queue_status,
            'queued_at': self.queued_at.isoformat() if self.queued_at else None,
            'dispatched_at': self.dispatched_at.isoformat() if self.dispatched_at else None,
            'reason': self.reason
        }


class Notification(db.Model):
    """Notifications sent to users and handlers."""
    __tablename__ = 'notifications'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    handler_id = db.Column(db.Integer, db.ForeignKey('handlers.id'), nullable=True)
    type = db.Column(db.String(50), nullable=False)
    message = db.Column(db.Text, nullable=False)
    report_id = db.Column(db.Integer, db.ForeignKey('reports.id'), nullable=True)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    user = db.relationship('User', backref='notifications', lazy=True)
    handler = db.relationship('Handler', backref='notifications', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'handler_id': self.handler_id,
            'type': self.type,
            'message': self.message,
            'report_id': self.report_id,
            'is_read': self.is_read,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
