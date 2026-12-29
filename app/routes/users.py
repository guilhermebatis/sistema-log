from app.models import User
from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.decorators import permission_required
from app.extensions import db
from service.user_layer import create_user_service, update_user_service, deactivate_user_service

users_bp = Blueprint('users', __name__, url_prefix='/users')


@users_bp.route('/', methods=["GET"])
@permission_required('user.access')
def index():

    user_data = db.session.query(User).all()

    return render_template("users/index.html", user_data=user_data)


@users_bp.route('/create', methods=["GET", "POST"])
@permission_required('user.access')
def create_user():
    if request.method == 'POST':

        username = request.form.get('username', '').strip()
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()

        new_user = User(
            username=username,
            name=name,
            email=email,
            is_active=True,
        )

        if create_user_service(new_user, password):
            return redirect(url_for('users.index'))
        return redirect(url_for('users.create_user'))

    return render_template('users/create.html')


@users_bp.route('/<int:id>/update', methods=["GET", "POST"])
@permission_required('user.access')
def update_user(id):

    if request.method == 'GET':
        user_data = db.session.get(User, id)

        if not user_data:
            flash('Usuario não encontrado.', 'danger')
            return redirect(url_for('users.index'))

        return render_template("users/update.html", user_data=user_data)

    elif request.method == 'POST':

        user_data = db.session.get(User, id)

        if not user_data:
            flash('Usuario não encontrado.', 'danger')
            return redirect(url_for('users.index'))

        username = request.form.get('username', '').strip()
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()

        update_user = User(
            id=id,
            username=username,
            name=name,
            email=email,
        )

        if update_user_service(update_user, password):
            return redirect(url_for('users.index'))
        return redirect(url_for('users.update_user', id=id))


@users_bp.route('/<int:id>/deactivate', methods=["POST"])
@permission_required('user.access')
def deactivate_user(id):
    user_data = db.session.get(User, id)

    if not user_data:
        flash('Usuario não encontrado.', 'danger')
        return redirect(url_for('users.index'))

    deactivate_user_service(user_data)
    return redirect(url_for('users.index'))