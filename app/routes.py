from flask import Blueprint, request, jsonify, current_app, render_template
from datetime import datetime, date, timedelta

from .models import db, Employee, Attendance, PolicyViolation
from .face_utils import encode_face, compare_encodings
from .utils import log_audit, get_request_user_id, calculate_overtime, is_late_arrival, check_policy_violations
from .schemas import attendance_schema, attendances_schema

bp = Blueprint('main', __name__, url_prefix='', template_folder='templates')


def check_api_key():
    """Extract key from header and compare to config."""
    from flask import current_app, request, jsonify
    key = request.headers.get('X-API-KEY')
    if not key or key != current_app.config.get('API_KEY'):
        return jsonify({'error': 'unauthorized'}), 401


def auth_required(f):
    """Decorator enforcing API key presence."""
    from functools import wraps

    @wraps(f)
    def decorated(*args, **kwargs):
        result = check_api_key()
        if result is not None:
            return result
        return f(*args, **kwargs)

    return decorated


@bp.route('/')
def health():
    return jsonify({'status': 'ok', 'message': 'Arcolab attendance service'})


@bp.route('/dashboard')
def dashboard():
    """Serve the web dashboard."""
    return render_template('dashboard.html')


# employee management
@bp.route('/employees', methods=['GET'])
@auth_required
def list_employees():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    department = request.args.get('department')
    status = request.args.get('status')
    name = request.args.get('name')

    query = Employee.query

    if department:
        query = query.filter_by(department=department)
    if status:
        query = query.filter_by(status=status)
    if name:
        query = query.filter(Employee.name.ilike(f'%{name}%'))

    paginated = query.paginate(page=page, per_page=per_page, error_out=False)
    return jsonify({
        'data': [e.to_dict() for e in paginated.items],
        'total': paginated.total,
        'pages': paginated.pages,
        'current_page': paginated.page,
        'per_page': per_page,
    })


@bp.route('/employees', methods=['POST'])
@auth_required
def create_employee():
    data = request.get_json() or {}
    name = data.get('name')
    department = data.get('department')
    if not name:
        return jsonify({'error': 'name is required'}), 400
    emp = Employee(name=name, department=department)
    db.session.add(emp)
    db.session.commit()
    return jsonify(emp.to_dict()), 201


@bp.route('/employees/<int:emp_id>/face', methods=['POST'])
@auth_required
def upload_face(emp_id):
    emp = Employee.query.get(emp_id)
    if not emp:
        return jsonify({'error': 'employee not found'}), 404
    # expect multipart/form-data file field 'image' or raw bytes
    file = request.files.get('image')
    if file:
        image_bytes = file.read()
    else:
        # maybe base64 in JSON?
        payload = request.get_json() or {}
        b64 = payload.get('image_base64')
        if not b64:
            return jsonify({'error': 'no image provided'}), 400
        import base64
        try:
            image_bytes = base64.b64decode(b64)
        except Exception:
            return jsonify({'error': 'invalid base64 data'}), 400
    encoding = encode_face(image_bytes)
    if encoding is None:
        return jsonify({'error': 'face could not be encoded'}), 400
    emp.face_encoding = encoding
    db.session.commit()
    return jsonify({'message': 'face registered'}), 200


# attendance recording
@bp.route('/attendance/checkin', methods=['POST'])
@auth_required
def checkin():
    data = request.get_json() or {}
    emp_id = data.get('employee_id')
    if not emp_id:
        return jsonify({'error': 'employee_id is required'}), 400
    emp = Employee.query.get(emp_id)
    if not emp:
        return jsonify({'error': 'employee not found'}), 404

    is_late = is_late_arrival(emp_id)
    att = Attendance(employee_id=emp_id, event_type='in', is_late=is_late)
    db.session.add(att)
    db.session.commit()

    # Log audit trail
    log_audit('CHECKIN', 'Attendance', att.id, None, att.to_dict(), get_request_user_id())

    # Check for policy violations
    check_policy_violations(emp_id)

    return jsonify(att.to_dict()), 201


@bp.route('/attendance/checkout', methods=['POST'])
@auth_required
def checkout():
    data = request.get_json() or {}
    emp_id = data.get('employee_id')
    if not emp_id:
        return jsonify({'error': 'employee_id is required'}), 400
    emp = Employee.query.get(emp_id)
    if not emp:
        return jsonify({'error': 'employee not found'}), 404

    # Calculate overtime for today
    overtime_minutes = calculate_overtime(emp_id)

    att = Attendance(employee_id=emp_id, event_type='out', overtime_minutes=overtime_minutes)
    db.session.add(att)
    db.session.commit()

    # Log audit trail
    log_audit('CHECKOUT', 'Attendance', att.id, None, att.to_dict(), get_request_user_id())

    return jsonify(att.to_dict()), 201


@bp.route('/attendance/<int:emp_id>', methods=['GET'])
@auth_required
def get_attendance(emp_id):
    """Get attendance records for an employee with filtering and pagination."""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    event_type = request.args.get('event_type')  # 'in' or 'out'
    sort_by = request.args.get('sort_by', 'timestamp')
    sort_order = request.args.get('sort_order', 'desc')

    query = Attendance.query.filter_by(employee_id=emp_id)

    # Date range filtering
    if start_date:
        try:
            start_dt = datetime.fromisoformat(start_date)
            query = query.filter(Attendance.timestamp >= start_dt)
        except ValueError:
            return jsonify({'error': 'invalid start_date format, use ISO format'}), 400

    if end_date:
        try:
            end_dt = datetime.fromisoformat(end_date)
            query = query.filter(Attendance.timestamp < end_dt)
        except ValueError:
            return jsonify({'error': 'invalid end_date format, use ISO format'}), 400

    # Event type filtering
    if event_type:
        if event_type not in ['in', 'out']:
            return jsonify({'error': 'event_type must be "in" or "out"'}), 400
        query = query.filter_by(event_type=event_type)

    # Apply sorting
    if sort_order.lower() == 'asc':
        query = query.order_by(Attendance.timestamp.asc())
    else:
        query = query.order_by(Attendance.timestamp.desc())

    paginated = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'data': attendances_schema.dump(paginated.items),
        'total': paginated.total,
        'pages': paginated.pages,
        'current_page': paginated.page,
        'per_page': per_page,
    })


@bp.route('/attendance/scan', methods=['POST'])
@auth_required
def scan_attendance():
    # accepts image file or base64, similar to upload_face
    file = request.files.get('image')
    if file:
        image_bytes = file.read()
    else:
        payload = request.get_json() or {}
        b64 = payload.get('image_base64')
        if not b64:
            return jsonify({'error': 'no image provided'}), 400
        import base64
        try:
            image_bytes = base64.b64decode(b64)
        except Exception:
            return jsonify({'error': 'invalid base64 data'}), 400
    unknown_enc = encode_face(image_bytes)
    if unknown_enc is None:
        return jsonify({'error': 'face could not be encoded'}), 400
    # find matching employee
    employees = Employee.query.filter(Employee.face_encoding.isnot(None)).all()
    match = None
    for emp in employees:
        if compare_encodings(emp.face_encoding, unknown_enc):
            match = emp
            break
    if not match:
        return jsonify({'error': 'no matching employee found'}), 404
    # decide whether checkin or checkout based on last event
    last = Attendance.query.filter_by(employee_id=match.id).order_by(Attendance.timestamp.desc()).first()
    event_type = 'in' if last is None or last.event_type == 'out' else 'out'
    att = Attendance(employee_id=match.id, event_type=event_type)
    db.session.add(att)
    db.session.commit()
    return jsonify({'employee': match.to_dict(), 'attendance': att.to_dict()}), 201
