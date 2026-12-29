from flask import flash
from app.models import User
from app.extensions import db
from sqlalchemy.exc import IntegrityError
from flask_login import current_user
from werkzeug.security import generate_password_hash


def _validate_user(user: User, password: str = None):
    if not user:
        flash('	Usuário não informado.', 'danger')
        return False

    if not user.username:
        flash('Informe o username..', 'danger')
        return False
    if not user.name:
        flash('Informe o nome.', 'danger')
        return False
    if not user.email:
        flash('Informe o e-mail.', 'danger')
        return False
    if not user.id and not password:
        flash('Informe a senha.', 'danger')
        return False

    username_query = db.select(User).where(
        User.username == user.username
    )

    email_query = db.select(User).where(
        User.email == user.email
    )

    if user.id:
        username_query = username_query.where(User.id != user.id)
        email_query = email_query.where(User.id != user.id)

    if db.session.scalar(username_query):
        flash('Este username já está cadastrado.', 'danger')
        return False

    if db.session.scalar(email_query):
        flash('	Este e-mail já está cadastrado.', 'danger')
        return False

    return True


def create_user_service(user: User, password: str):

    if not _validate_user(user, password):
        return False

    try:
        user.password_hash = generate_password_hash(password)
        db.session.add(user)
        db.session.commit()
        flash('	Usuário cadastrado com sucesso.', 'success')
        return True

    except IntegrityError:
        db.session.rollback()
        flash('Erro ao salvar usuário.', 'danger')
        return False


def update_user_service(user: User, password: str = None):

    if not user:
        flash('	Usuário não informado.', 'danger')
        return False

    user_data = db.session.get(User, user.id)

    if not user_data:
        flash('Usuário não encontrado.', 'danger')
        return False

    if not _validate_user(user, password):
        return False

    try:

        user_data.username = user.username
        user_data.name = user.name
        user_data.email = user.email

        if password:
            user_data.password_hash = generate_password_hash(password)

        db.session.commit()
        flash('Usuário atualizado com sucesso.', 'success')
        return True
    except IntegrityError:
        db.session.rollback()
        flash('Erro ao salvar usuário.', 'danger')
        return False


def deactivate_user_service(user: User):

    if not user:
        flash('	Usuário não informado.', 'danger')
        return False

    user_data = db.session.get(User, user.id)

    if not user_data:
        flash('Usuário não encontrado.', 'danger')
        return False

    if current_user.id == user.id:
        flash('Você não pode desativar sua própria conta.', 'danger')
        return False

    if not user_data.is_active:
        flash('O usuário já está desativado.', 'danger')
        return False

    user_data.is_active = False

    try:
        db.session.commit()
        flash('Usuário desativado com sucesso.', 'success')
        return True
    except IntegrityError:
        db.session.rollback()
        flash('Erro ao salvar usuário.', 'danger')
        return False
