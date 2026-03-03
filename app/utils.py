"""Utility functions for the attendance system."""

import json
from datetime import datetime, date, time, timedelta
from functools import wraps
from flask import request, jsonify, current_app
from .models import db, AuditLog, Attendance, Employee, PolicyViolation


def log_audit(action, entity_type, entity_id=None, old_values=None, new_values=None, user_id=None):
    """Log an action to the audit trail."""
    try:
        log = AuditLog(
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            old_values=json.dumps(old_values) if old_values else None,
            new_values=json.dumps(new_values) if new_values else None,
            user_id=user_id,
            ip_address=request.remote_addr if request else None,
        )
        db.session.add(log)
        db.session.commit()
    except Exception as e:
        print(f"Error logging audit: {e}")


def get_request_user_id():
    """Extract user ID from API key or session."""
    api_key = request.headers.get('X-API-KEY')
    return api_key[:16] if api_key else 'unknown'


def calculate_overtime(employee_id, date_obj=None):
    """Calculate overtime minutes for an employee on a given date."""
    if date_obj is None:
        date_obj = datetime.utcnow().date()

    # Get all attendance records for the day
    day_start = datetime.combine(date_obj, time.min)
    day_end = datetime.combine(date_obj, time.max)

    records = Attendance.query.filter(
        Attendance.employee_id == employee_id,
        Attendance.timestamp >= day_start,
        Attendance.timestamp <= day_end,
    ).order_by(Attendance.timestamp).all()

    if len(records) < 2:
        return 0

    # Get check-in and check-out times
    check_in = None
    check_out = None

    for record in records:
        if record.event_type == 'in' and check_in is None:
            check_in = record.timestamp
        elif record.event_type == 'out':
            check_out = record.timestamp

    if not check_in or not check_out:
        return 0

    # Get employee shift
    employee = Employee.query.get(employee_id)
    if not employee or not employee.shift:
        expected_hours = 8  # default
    else:
        shift = employee.shift
        start_hour = shift.start_time.hour
        end_hour = shift.end_time.hour
        expected_hours = end_hour - start_hour

    # Calculate total working time
    working_minutes = (check_out - check_in).total_seconds() / 60
    expected_minutes = expected_hours * 60

    overtime = max(0, int(working_minutes - expected_minutes))
    return overtime


def is_late_arrival(employee_id, check_in_time=None):
    """Check if an employee is late."""
    if check_in_time is None:
        check_in_time = datetime.utcnow()

    employee = Employee.query.get(employee_id)
    if not employee or not employee.shift:
        # Default: late if after 9 AM
        return check_in_time.hour > 9

    policy_start = employee.shift.policy_start_hour
    return check_in_time.hour > policy_start or (
        check_in_time.hour == policy_start and check_in_time.minute > 0
    )


def check_policy_violations(employee_id, date_obj=None):
    """Check and create policy violations for an employee."""
    if date_obj is None:
        date_obj = datetime.utcnow().date()

    # Check if already processed
    existing = PolicyViolation.query.filter_by(
        employee_id=employee_id,
        violation_date=date_obj,
    ).first()

    if existing:
        return existing

    day_start = datetime.combine(date_obj, time.min)
    day_end = datetime.combine(date_obj, time.max)

    # Get attendance records
    records = Attendance.query.filter(
        Attendance.employee_id == employee_id,
        Attendance.timestamp >= day_start,
        Attendance.timestamp <= day_end,
    ).all()

    # Check for late arrival
    if records and records[0].event_type == 'in' and records[0].is_late:
        violation = PolicyViolation(
            employee_id=employee_id,
            violation_type='late_arrival',
            description='Employee checked in late',
            violation_date=date_obj,
            severity='low',
        )
        db.session.add(violation)
        db.session.commit()
        return violation

    # Check for missing checkout
    in_count = sum(1 for r in records if r.event_type == 'in')
    out_count = sum(1 for r in records if r.event_type == 'out')

    if in_count > out_count:
        violation = PolicyViolation(
            employee_id=employee_id,
            violation_type='early_departure',
            description='Employee did not check out',
            violation_date=date_obj,
            severity='medium',
        )
        db.session.add(violation)
        db.session.commit()
        return violation

    return None


def paginate_query(query, page=1, per_page=20):
    """Apply pagination to a query."""
    return query.paginate(page=page, per_page=per_page, error_out=False)


def get_pagination_info(paginated):
    """Extract pagination metadata."""
    return {
        'total': paginated.total,
        'pages': paginated.pages,
        'current_page': paginated.page,
        'per_page': paginated.per_page,
    }
