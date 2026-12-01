from functools import wraps
from flask_login import current_user
from flask import abort

def financial_required(func):
    @wraps(func)
    def decorated_view(*args, **kwargs):
        if not current_user.can_access_financial:
            abort(403)
        return func(*args, **kwargs)

    return decorated_view