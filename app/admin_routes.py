"""Admin panel routes for CRUD operations."""

from flask import Blueprint, request, jsonify, current_app
from datetime import datetime
from .models import db, Employee, Shift, AuditLog, PolicyViolation
from .schemas import employee_schema, employees_schema, shift_schema, shifts_schema
from .utils import log_audit, get_request_user_id

admin_bp = Blueprint('admin', __name__)


def admin_auth_required(f):
    """Decorator for admin-only endpoints."""
    from functools import wraps

    @wraps(f)
    def decorated(*args, **kwargs):
        api_key = request.headers.get('X-API-KEY')
        admin_key = current_app.config.get('API_KEY')
        if not api_key or api_key != admin_key:
            return jsonify({'error': 'unauthorized - admin key required'}), 401
        return f(*args, **kwargs)

    return decorated


# ========== Employee Management ==========

@admin_bp.route('/employees', methods=['GET'])
@admin_auth_required
def list_all_employees():
    """List all employees with optional filtering."""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status = request.args.get('status')
    department = request.args.get('department')

    query = Employee.query
    if status:
        query = query.filter_by(status=status)
    if department:
        query = query.filter_by(department=department)

    paginated = query.paginate(page=page, per_page=per_page, error_out=False)
    return jsonify({
        'data': employees_schema.dump(paginated.items),
        'total': paginated.total,
        'pages': paginated.pages,
        'current_page': paginated.page,
    })


@admin_bp.route('/employees/<int:emp_id>', methods=['GET'])
@admin_auth_required
def get_employee_details(emp_id):
    """Get detailed employee information."""
    employee = Employee.query.get(emp_id)
    if not employee:
        return jsonify({'error': 'employee not found'}), 404

    return jsonify({
        'employee': employee_schema.dump(employee),
        'violations_count': PolicyViolation.query.filter_by(employee_id=emp_id).count(),
        'recent_violations': [v.to_dict() for v in PolicyViolation.query.filter_by(
            employee_id=emp_id
        ).order_by(PolicyViolation.created_at.desc()).limit(5).all()],
    })


@admin_bp.route('/employees/<int:emp_id>', methods=['PUT'])
@admin_auth_required
def update_employee(emp_id):
    """Update employee information."""
    employee = Employee.query.get(emp_id)
    if not employee:
        return jsonify({'error': 'employee not found'}), 404

    data = request.get_json() or {}
    old_values = employee_schema.dump(employee)

    # Update allowed fields
    if 'name' in data:
        employee.name = data['name']
    if 'email' in data:
        employee.email = data['email']
    if 'phone' in data:
        employee.phone = data['phone']
    if 'department' in data:
        employee.department = data['department']
    if 'status' in data:
        employee.status = data['status']
    if 'shift_id' in data:
        employee.shift_id = data['shift_id']

    employee.updated_at = datetime.utcnow()
    db.session.commit()

    new_values = employee_schema.dump(employee)
    log_audit('UPDATE', 'Employee', emp_id, old_values, new_values, get_request_user_id())

    return jsonify(employee_schema.dump(employee)), 200


@admin_bp.route('/employees/<int:emp_id>', methods=['DELETE'])
@admin_auth_required
def delete_employee(emp_id):
    """Soft-delete an employee (mark as inactive)."""
    employee = Employee.query.get(emp_id)
    if not employee:
        return jsonify({'error': 'employee not found'}), 404

    old_values = employee_schema.dump(employee)
    employee.status = 'inactive'
    employee.updated_at = datetime.utcnow()
    db.session.commit()

    log_audit('DELETE', 'Employee', emp_id, old_values, None, get_request_user_id())
    return jsonify({'message': 'employee marked as inactive'}), 200


@admin_bp.route('/employees', methods=['POST'])
@admin_auth_required
def create_employee_admin():
    """Create a new employee via admin panel."""
    data = request.get_json() or {}
    errors = employee_schema.validate(data)
    if errors:
        return jsonify({'error': 'validation failed', 'details': errors}), 400

    employee = Employee(
        name=data['name'],
        department=data.get('department'),
        email=data.get('email'),
        phone=data.get('phone'),
        shift_id=data.get('shift_id'),
        status=data.get('status', 'active'),
    )
    db.session.add(employee)
    db.session.commit()

    log_audit('CREATE', 'Employee', employee.id, None, employee_schema.dump(employee), get_request_user_id())
    return jsonify(employee_schema.dump(employee)), 201


# ========== Shift Management ==========

@admin_bp.route('/shifts', methods=['GET'])
@admin_auth_required
def list_shifts():
    """List all shifts."""
    shifts = Shift.query.all()
    return jsonify(shifts_schema.dump(shifts))


@admin_bp.route('/shifts', methods=['POST'])
@admin_auth_required
def create_shift():
    """Create a new shift."""
    data = request.get_json() or {}
    errors = shift_schema.validate(data)
    if errors:
        return jsonify({'error': 'validation failed', 'details': errors}), 400

    shift = Shift(
        name=data['name'],
        start_time=datetime.fromisoformat(data['start_time']).time(),
        end_time=datetime.fromisoformat(data['end_time']).time(),
        policy_start_hour=data.get('policy_start_hour', 9),
        policy_end_hour=data.get('policy_end_hour', 17),
    )
    db.session.add(shift)
    db.session.commit()

    log_audit('CREATE', 'Shift', shift.id, None, shift_schema.dump(shift), get_request_user_id())
    return jsonify(shift_schema.dump(shift)), 201


@admin_bp.route('/shifts/<int:shift_id>', methods=['PUT'])
@admin_auth_required
def update_shift(shift_id):
    """Update a shift."""
    shift = Shift.query.get(shift_id)
    if not shift:
        return jsonify({'error': 'shift not found'}), 404

    data = request.get_json() or {}
    old_values = shift_schema.dump(shift)

    if 'name' in data:
        shift.name = data['name']
    if 'start_time' in data:
        shift.start_time = datetime.fromisoformat(data['start_time']).time()
    if 'end_time' in data:
        shift.end_time = datetime.fromisoformat(data['end_time']).time()
    if 'policy_start_hour' in data:
        shift.policy_start_hour = data['policy_start_hour']
    if 'policy_end_hour' in data:
        shift.policy_end_hour = data['policy_end_hour']

    db.session.commit()
    new_values = shift_schema.dump(shift)
    log_audit('UPDATE', 'Shift', shift_id, old_values, new_values, get_request_user_id())

    return jsonify(shift_schema.dump(shift)), 200


@admin_bp.route('/shifts/<int:shift_id>', methods=['DELETE'])
@admin_auth_required
def delete_shift(shift_id):
    """Delete a shift."""
    shift = Shift.query.get(shift_id)
    if not shift:
        return jsonify({'error': 'shift not found'}), 404

    # Check if shift is in use
    if shift.employees:
        return jsonify({'error': 'cannot delete shift - employees assigned'}), 400

    old_values = shift_schema.dump(shift)
    db.session.delete(shift)
    db.session.commit()

    log_audit('DELETE', 'Shift', shift_id, old_values, None, get_request_user_id())
    return jsonify({'message': 'shift deleted'}), 200


# ========== Audit Logs ==========

@admin_bp.route('/audit-logs', methods=['GET'])
@admin_auth_required
def get_audit_logs():
    """Get audit trail."""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    action = request.args.get('action')
    entity_type = request.args.get('entity_type')

    query = AuditLog.query
    if action:
        query = query.filter_by(action=action)
    if entity_type:
        query = query.filter_by(entity_type=entity_type)

    paginated = query.order_by(AuditLog.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        'data': [log.to_dict() for log in paginated.items],
        'total': paginated.total,
        'pages': paginated.pages,
        'current_page': paginated.page,
    })


# ========== Policy Violations ==========

@admin_bp.route('/violations', methods=['GET'])
@admin_auth_required
def get_violations():
    """Get all policy violations."""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    employee_id = request.args.get('employee_id', type=int)
    severity = request.args.get('severity')
    notified = request.args.get('notified', type=bool)

    query = PolicyViolation.query
    if employee_id:
        query = query.filter_by(employee_id=employee_id)
    if severity:
        query = query.filter_by(severity=severity)
    if notified is not None:
        query = query.filter_by(notified=notified)

    paginated = query.order_by(PolicyViolation.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        'data': [v.to_dict() for v in paginated.items],
        'total': paginated.total,
        'pages': paginated.pages,
        'current_page': paginated.page,
    })
