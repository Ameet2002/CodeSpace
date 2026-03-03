"""Shift management routes for employees."""

from flask import Blueprint, request, jsonify, current_app
from datetime import datetime, time
from .models import db, Employee, Shift, Attendance
from .schemas import shift_schema, shifts_schema

shift_bp = Blueprint('shift', __name__)


def auth_required(f):
    """Decorator enforcing API key presence."""
    from functools import wraps

    @wraps(f)
    def decorated(*args, **kwargs):
        api_key = request.headers.get('X-API-KEY')
        if not api_key or api_key != current_app.config.get('API_KEY'):
            return jsonify({'error': 'unauthorized'}), 401
        return f(*args, **kwargs)

    return decorated


@shift_bp.route('', methods=['GET'])
@auth_required
def list_shifts():
    """List all available shifts."""
    shifts = Shift.query.all()
    return jsonify(shifts_schema.dump(shifts))


@shift_bp.route('/<int:shift_id>', methods=['GET'])
@auth_required
def get_shift(shift_id):
    """Get shift details with employee count."""
    shift = Shift.query.get(shift_id)
    if not shift:
        return jsonify({'error': 'shift not found'}), 404

    return jsonify({
        'shift': shift_schema.dump(shift),
        'employee_count': len(shift.employees),
        'employees': [e.to_dict() for e in shift.employees],
    })


@shift_bp.route('/<int:shift_id>/employees', methods=['GET'])
@auth_required
def get_shift_employees(shift_id):
    """Get all employees assigned to a shift."""
    shift = Shift.query.get(shift_id)
    if not shift:
        return jsonify({'error': 'shift not found'}), 404

    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)

    page_obj = Employee.query.filter_by(shift_id=shift_id, status='active').paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        'shift': shift_schema.dump(shift),
        'total': page_obj.total,
        'pages': page_obj.pages,
        'current_page': page_obj.page,
        'employees': [e.to_dict() for e in page_obj.items],
    })


@shift_bp.route('/<int:shift_id>/working-today', methods=['GET'])
@auth_required
def get_shift_working_today(shift_id):
    """Get employees scheduled for this shift who are working today."""
    shift = Shift.query.get(shift_id)
    if not shift:
        return jsonify({'error': 'shift not found'}), 404

    today = datetime.utcnow().date()
    today_start = datetime.combine(today, datetime.min.time())
    today_end = datetime.combine(today, datetime.max.time())

    # Get check-ins for today from shift employees
    today_check_ins = Attendance.query.filter(
        Attendance.employee_id.in_([e.id for e in shift.employees]),
        Attendance.event_type == 'in',
        Attendance.timestamp >= today_start,
        Attendance.timestamp <= today_end,
    ).all()

    checked_in_ids = set(a.employee_id for a in today_check_ins)

    active_employees = [e for e in shift.employees if e.status == 'active']
    present = [e for e in active_employees if e.id in checked_in_ids]
    absent = [e for e in active_employees if e.id not in checked_in_ids]

    return jsonify({
        'shift': shift_schema.dump(shift),
        'date': today.isoformat(),
        'total_assigned': len(active_employees),
        'present': len(present),
        'absent': len(absent),
        'present_employees': [e.to_dict() for e in present],
        'absent_employees': [e.to_dict() for e in absent],
    })
