from flask import Blueprint, request, url_for, redirect, render_template, flash
from flask_login import current_user

from app.decorators import permission_required
from app.extensions import db
from app.models import Role
from app.models.user import User
from service.permission_layer import add_role_user, remove_role_user

roles_bp = Blueprint('roles', __name__, url_prefix="/roles")


@roles_bp.route('/<int:id>/user/role', methods=["GET", "POST"])
@permission_required('roles.access')
def manage_roles(id):

    user_data = db.session.get(User, id)
    if not user_data:
        flash('Usuário não encontrado.', 'danger')
        return redirect(url_for('users.index'))

    if request.method == "POST":
        roles_selected = request.form.getlist("roles")
        users_current_roles = [role.name for role in user_data.roles]

        for role_name in roles_selected:
            if not user_data.has_role(role_name):
                add_role_user(role_name, user_data, current_user)

        for role_name in users_current_roles:
            if role_name not in roles_selected:
                remove_role_user(role_name, user_data, current_user)

        return redirect(url_for('users.index'))

    roles_data = db.session.query(Role).all()

    return render_template("users/roles_update.html",
                           user_data=user_data,
                           roles_data=roles_data)