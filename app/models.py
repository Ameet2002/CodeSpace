from datetime import datetime
from . import db


class Employee(db.Model):
    __tablename__ = 'employee'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(128), nullable=False)
    department = db.Column(db.String(128), nullable=True)
    email = db.Column(db.String(128), nullable=True, unique=True)
    phone = db.Column(db.String(20), nullable=True)
    face_encoding = db.Column(db.PickleType, nullable=True)
    shift_id = db.Column(db.Integer, db.ForeignKey('shift.id'), nullable=True)
    status = db.Column(db.String(20), default='active')  # active, inactive, on_leave
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    attendances = db.relationship('Attendance', backref='employee', lazy=True)
    policy_violations = db.relationship('PolicyViolation', backref='employee', lazy=True)
    shift = db.relationship('Shift', backref='employees', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'department': self.department,
            'email': self.email,
            'phone': self.phone,
            'shift_id': self.shift_id,
            'status': self.status,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
        }


class Shift(db.Model):
    __tablename__ = 'shift'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), nullable=False)  # Morning, Evening, Night
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    policy_start_hour = db.Column(db.Integer, default=9)  # Expected start hour
    policy_end_hour = db.Column(db.Integer, default=17)    # Expected end hour
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'start_time': self.start_time.isoformat(),
            'end_time': self.end_time.isoformat(),
            'policy_start_hour': self.policy_start_hour,
            'policy_end_hour': self.policy_end_hour,
        }


class Attendance(db.Model):
    __tablename__ = 'attendance'

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey('employee.id'), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    event_type = db.Column(db.String(16), default='in')  # 'in' or 'out'
    is_late = db.Column(db.Boolean, default=False)
    overtime_minutes = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'employee_id': self.employee_id,
            'timestamp': self.timestamp.isoformat(),
            'event_type': self.event_type,
            'is_late': self.is_late,
            'overtime_minutes': self.overtime_minutes,
            'created_at': self.created_at.isoformat(),
        }


class PolicyViolation(db.Model):
    __tablename__ = 'policy_violation'

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey('employee.id'), nullable=False)
    violation_type = db.Column(db.String(64), nullable=False)  # late_arrival, early_departure, absent
    description = db.Column(db.Text, nullable=True)
    violation_date = db.Column(db.Date, nullable=False)
    severity = db.Column(db.String(20), default='low')  # low, medium, high
    notified = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'employee_id': self.employee_id,
            'violation_type': self.violation_type,
            'description': self.description,
            'violation_date': self.violation_date.isoformat(),
            'severity': self.severity,
            'notified': self.notified,
            'created_at': self.created_at.isoformat(),
        }


class AuditLog(db.Model):
    __tablename__ = 'audit_log'

    id = db.Column(db.Integer, primary_key=True)
    action = db.Column(db.String(128), nullable=False)
    entity_type = db.Column(db.String(64), nullable=False)  # Employee, Attendance, etc.
    entity_id = db.Column(db.Integer, nullable=True)
    old_values = db.Column(db.Text, nullable=True)  # JSON string
    new_values = db.Column(db.Text, nullable=True)  # JSON string
    user_id = db.Column(db.String(128), nullable=True)  # API key user or admin
    ip_address = db.Column(db.String(64), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'action': self.action,
            'entity_type': self.entity_type,
            'entity_id': self.entity_id,
            'old_values': self.old_values,
            'new_values': self.new_values,
            'user_id': self.user_id,
            'ip_address': self.ip_address,
            'created_at': self.created_at.isoformat(),
        }
