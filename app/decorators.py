from functools import wraps
from flask_login import current_user, login_required
from flask import abort


def financial_required(func):
    @wraps(func)
    def decorated_view(*args, **kwargs):
        if not current_user.can_access_financial:
            abort(403)
        return func(*args, **kwargs)

    return decorated_view


def permission_required(permission_name):
    def decorator(func):
        @wraps(func)
        @login_required
        def decorated_view(*args, **kwargs):
            if not current_user.has_permission(permission_name):
                abort(403)
            return func(*args, **kwargs)
        return decorated_view
    return decorator
