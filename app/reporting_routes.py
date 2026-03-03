"""Reporting and analytics routes."""

from flask import Blueprint, request, jsonify, current_app
from datetime import datetime, date, timedelta
from sqlalchemy import func
from .models import db, Attendance, Employee, PolicyViolation
from .utils import log_audit, get_request_user_id

reporting_bp = Blueprint('reporting', __name__)


def admin_auth_required(f):
    """Decorator for admin-only endpoints."""
    from functools import wraps

    @wraps(f)
    def decorated(*args, **kwargs):
        api_key = request.headers.get('X-API-KEY')
        admin_key = current_app.config.get('API_KEY')
        if not api_key or api_key != admin_key:
            return jsonify({'error': 'unauthorized'}), 401
        return f(*args, **kwargs)

    return decorated


@reporting_bp.route('/daily', methods=['GET'])
@admin_auth_required
def daily_report():
    """Generate daily attendance report."""
    report_date = request.args.get('date', date.today().isoformat())
    try:
        report_date = datetime.fromisoformat(report_date).date()
    except ValueError:
        return jsonify({'error': 'invalid date format'}), 400

    day_start = datetime.combine(report_date, datetime.min.time())
    day_end = datetime.combine(report_date, datetime.max.time())

    # Get all check-ins for the day
    check_ins = Attendance.query.filter(
        Attendance.event_type == 'in',
        Attendance.timestamp >= day_start,
        Attendance.timestamp <= day_end,
    ).all()

    # Get all check-outs for the day
    check_outs = Attendance.query.filter(
        Attendance.event_type == 'out',
        Attendance.timestamp >= day_start,
        Attendance.timestamp <= day_end,
    ).all()

    # Count violations
    violations = PolicyViolation.query.filter(
        PolicyViolation.violation_date == report_date,
    ).all()

    late_arrivals = [v for v in violations if v.violation_type == 'late_arrival']
    early_departures = [v for v in violations if v.violation_type == 'early_departure']

    return jsonify({
        'date': report_date.isoformat(),
        'total_check_ins': len(check_ins),
        'total_check_outs': len(check_outs),
        'present': len(set(a.employee_id for a in check_ins)),
        'absent': Employee.query.filter_by(status='active').count() - len(set(a.employee_id for a in check_ins)),
        'late_arrivals': len(late_arrivals),
        'early_departures': len(early_departures),
        'total_violations': len(violations),
        'violations': [v.to_dict() for v in violations],
    })


@reporting_bp.route('/weekly', methods=['GET'])
@admin_auth_required
def weekly_report():
    """Generate weekly attendance report."""
    start_date = request.args.get('start_date')
    if start_date:
        try:
            start_date = datetime.fromisoformat(start_date).date()
        except ValueError:
            return jsonify({'error': 'invalid start_date format'}), 400
    else:
        today = date.today()
        start_date = today - timedelta(days=today.weekday())  # Start of this week

    end_date = start_date + timedelta(days=6)

    day_start = datetime.combine(start_date, datetime.min.time())
    day_end = datetime.combine(end_date, datetime.max.time())

    # Get attendance records for the week
    attendances = Attendance.query.filter(
        Attendance.timestamp >= day_start,
        Attendance.timestamp <= day_end,
    ).all()

    # Get violations for the week
    violations = PolicyViolation.query.filter(
        PolicyViolation.violation_date >= start_date,
        PolicyViolation.violation_date <= end_date,
    ).all()

    # Group by violation type
    violation_summary = {}
    for v in violations:
        violation_summary[v.violation_type] = violation_summary.get(v.violation_type, 0) + 1

    # Calculate attendance by employee
    employees = Employee.query.filter_by(status='active').all()
    employee_attendance = {}
    for emp in employees:
        emp_records = [a for a in attendances if a.employee_id == emp.id]
        check_ins = len([a for a in emp_records if a.event_type == 'in'])
        check_outs = len([a for a in emp_records if a.event_type == 'out'])
        employee_attendance[emp.id] = {
            'name': emp.name,
            'check_ins': check_ins,
            'check_outs': check_outs,
            'present_days': min(check_ins, check_outs),
        }

    return jsonify({
        'week_start': start_date.isoformat(),
        'week_end': end_date.isoformat(),
        'total_attendance_records': len(attendances),
        'total_violations': len(violations),
        'violation_summary': violation_summary,
        'employee_attendance': employee_attendance,
    })


@reporting_bp.route('/monthly', methods=['GET'])
@admin_auth_required
def monthly_report():
    """Generate monthly attendance report."""
    start_date = request.args.get('start_date')
    if start_date:
        try:
            start_date = datetime.fromisoformat(start_date).date()
        except ValueError:
            return jsonify({'error': 'invalid start_date format'}), 400
    else:
        today = date.today()
        start_date = date(today.year, today.month, 1)  # Start of this month

    # End date is last day of month
    if start_date.month == 12:
        end_date = date(start_date.year + 1, 1, 1) - timedelta(days=1)
    else:
        end_date = date(start_date.year, start_date.month + 1, 1) - timedelta(days=1)

    day_start = datetime.combine(start_date, datetime.min.time())
    day_end = datetime.combine(end_date, datetime.max.time())

    # Get attendance records and violations
    attendances = Attendance.query.filter(
        Attendance.timestamp >= day_start,
        Attendance.timestamp <= day_end,
    ).all()

    violations = PolicyViolation.query.filter(
        PolicyViolation.violation_date >= start_date,
        PolicyViolation.violation_date <= end_date,
    ).all()

    # Calculate summary statistics
    unique_employees = len(set(a.employee_id for a in attendances))
    present_days = len(set((a.employee_id, a.timestamp.date()) for a in attendances if a.event_type == 'in'))

    return jsonify({
        'month_start': start_date.isoformat(),
        'month_end': end_date.isoformat(),
        'total_attendance_records': len(attendances),
        'unique_employees': unique_employees,
        'present_days': present_days,
        'total_violations': len(violations),
        'high_severity_violations': len([v for v in violations if v.severity == 'high']),
        'medium_severity_violations': len([v for v in violations if v.severity == 'medium']),
        'low_severity_violations': len([v for v in violations if v.severity == 'low']),
    })


@reporting_bp.route('/employee/<int:emp_id>/summary', methods=['GET'])
@admin_auth_required
def employee_summary(emp_id):
    """Get employment summary for an employee."""
    employee = Employee.query.get(emp_id)
    if not employee:
        return jsonify({'error': 'employee not found'}), 404

    start_date = request.args.get('start_date')
    if start_date:
        try:
            start_date = datetime.fromisoformat(start_date).date()
        except ValueError:
            return jsonify({'error': 'invalid start_date format'}), 400
    else:
        start_date = date.today() - timedelta(days=30)  # Last 30 days

    end_date = date.today()
    day_start = datetime.combine(start_date, datetime.min.time())
    day_end = datetime.combine(end_date, datetime.max.time())

    # Get employee attendance
    attendances = Attendance.query.filter(
        Attendance.employee_id == emp_id,
        Attendance.timestamp >= day_start,
        Attendance.timestamp <= day_end,
    ).all()

    # Get employee violations
    violations = PolicyViolation.query.filter(
        PolicyViolation.employee_id == emp_id,
        PolicyViolation.violation_date >= start_date,
        PolicyViolation.violation_date <= end_date,
    ).all()

    check_ins = len([a for a in attendances if a.event_type == 'in'])
    check_outs = len([a for a in attendances if a.event_type == 'out'])
    present_days = min(check_ins, check_outs)
    total_days = (end_date - start_date).days
    absent_days = total_days - present_days

    total_overtime = sum(a.overtime_minutes for a in attendances)
    total_late_arrivals = len([a for a in attendances if a.is_late])

    return jsonify({
        'employee': employee.to_dict(),
        'period_start': start_date.isoformat(),
        'period_end': end_date.isoformat(),
        'total_days': total_days,
        'present_days': present_days,
        'absent_days': absent_days,
        'attendance_percentage': round((present_days / total_days * 100) if total_days > 0 else 0, 2),
        'total_check_ins': check_ins,
        'total_check_outs': check_outs,
        'late_arrivals': total_late_arrivals,
        'total_overtime_minutes': total_overtime,
        'total_overtime_hours': round(total_overtime / 60, 2),
        'violations': [v.to_dict() for v in violations],
        'total_violations': len(violations),
    })


@reporting_bp.route('/trends', methods=['GET'])
@admin_auth_required
def attendance_trends():
    """Get attendance trends for visualization."""
    days = request.args.get('days', 30, type=int)
    start_date = date.today() - timedelta(days=days)
    end_date = date.today()

    # Get daily attendance counts
    daily_data = []
    for i in range(days):
        current_date = start_date + timedelta(days=i)
        day_start = datetime.combine(current_date, datetime.min.time())
        day_end = datetime.combine(current_date, datetime.max.time())

        check_ins = Attendance.query.filter(
            Attendance.event_type == 'in',
            Attendance.timestamp >= day_start,
            Attendance.timestamp <= day_end,
        ).count()

        violations = PolicyViolation.query.filter(
            PolicyViolation.violation_date == current_date,
        ).count()

        daily_data.append({
            'date': current_date.isoformat(),
            'check_ins': check_ins,
            'violations': violations,
        })

    return jsonify({
        'period_start': start_date.isoformat(),
        'period_end': end_date.isoformat(),
        'daily_data': daily_data,
    })
