"""Marshmallow schemas for request/response validation."""

from marshmallow import Schema, fields, validate


class EmployeeSchema(Schema):
    """Employee data schema."""
    id = fields.Int(dump_only=True)
    name = fields.Str(required=True, validate=validate.Length(min=1, max=128))
    department = fields.Str(allow_none=True, validate=validate.Length(max=128))
    email = fields.Email(allow_none=True)
    phone = fields.Str(allow_none=True, validate=validate.Length(max=20))
    shift_id = fields.Int(allow_none=True)
    status = fields.Str(validate=validate.OneOf(['active', 'inactive', 'on_leave']))
    created_at = fields.DateTime(dump_only=True)
    updated_at = fields.DateTime(dump_only=True)


class ShiftSchema(Schema):
    """Shift data schema."""
    id = fields.Int(dump_only=True)
    name = fields.Str(required=True, validate=validate.Length(min=1, max=64))
    start_time = fields.Time(required=True)
    end_time = fields.Time(required=True)
    policy_start_hour = fields.Int(validate=validate.Range(0, 23))
    policy_end_hour = fields.Int(validate=validate.Range(0, 23))
    created_at = fields.DateTime(dump_only=True)


class AttendanceSchema(Schema):
    """Attendance record schema."""
    id = fields.Int(dump_only=True)
    employee_id = fields.Int(required=True)
    timestamp = fields.DateTime(dump_only=True)
    event_type = fields.Str(validate=validate.OneOf(['in', 'out']))
    is_late = fields.Bool(dump_only=True)
    overtime_minutes = fields.Int(dump_only=True)
    created_at = fields.DateTime(dump_only=True)


class PaginationSchema(Schema):
    """Pagination query parameters."""
    # defaults are assigned via load_default in Marshmallow 4+
    page = fields.Int(load_default=1, validate=validate.Range(min=1))
    per_page = fields.Int(load_default=20, validate=validate.Range(min=1, max=100))
    sort_by = fields.Str(load_default='created_at')
    sort_order = fields.Str(load_default='desc', validate=validate.OneOf(['asc', 'desc']))


class AttendanceFilterSchema(Schema):
    """Filter parameters for attendance records."""
    employee_id = fields.Int()
    start_date = fields.Date()
    end_date = fields.Date()
    event_type = fields.Str(validate=validate.OneOf(['in', 'out']))
    is_late = fields.Bool()


class PolicyViolationSchema(Schema):
    """Policy violation schema."""
    id = fields.Int(dump_only=True)
    employee_id = fields.Int(required=True)
    violation_type = fields.Str(required=True, validate=validate.Length(min=1, max=64))
    description = fields.Str(allow_none=True)
    violation_date = fields.Date(required=True)
    severity = fields.Str(validate=validate.OneOf(['low', 'medium', 'high']))
    notified = fields.Bool(dump_only=True)
    created_at = fields.DateTime(dump_only=True)


employee_schema = EmployeeSchema()
employees_schema = EmployeeSchema(many=True)
shift_schema = ShiftSchema()
shifts_schema = ShiftSchema(many=True)
attendance_schema = AttendanceSchema()
attendances_schema = AttendanceSchema(many=True)
violation_schema = PolicyViolationSchema()
violations_schema = PolicyViolationSchema(many=True)
