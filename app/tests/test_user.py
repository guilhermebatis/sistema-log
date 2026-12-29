import pytest

from flask import get_flashed_messages
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash

from app.extensions import db
from app.models import User
from service import user_layer


def create_user(username="test_user", name="Test User",
                email="test@test.com", password_hash="old_hash",
                is_active=True):

    user = User(
        username=username,
        name=name,
        email=email,
        password_hash=password_hash,
        is_active=is_active,
    )

    db.session.add(user)
    db.session.commit()

    return user


def get_messages():
    return [
        message.strip()
        for category, message in get_flashed_messages(with_categories=True)
    ]


def force_integrity_error():
    raise IntegrityError("statement", {}, Exception("forced error"))


# =========================
# CREATE USER
# =========================

def test_create_user_success(app):
    with app.test_request_context():

        user = User(
            username="new_user",
            name="New User",
            email="new@test.com",
        )

        result = user_layer.create_user_service(user, "123456")

        assert result is True

        user_data = db.session.scalar(
            db.select(User).where(User.username == "new_user")
        )

        assert user_data is not None
        assert user_data.name == "New User"
        assert user_data.email == "new@test.com"
        assert check_password_hash(user_data.password_hash, "123456")


def test_create_user_without_user(app):
    with app.test_request_context():

        result = user_layer.create_user_service(None, "123456")

        assert result is False
        assert "Usuário não informado." in get_messages()


@pytest.mark.parametrize(
    ("field", "message"),
    [
        ("username", "Informe o username.."),
        ("name", "Informe o nome."),
        ("email", "Informe o e-mail."),
    ],
)
def test_create_user_missing_required_fields(app, field, message):
    with app.test_request_context():

        user_data = {
            "username": "new_user",
            "name": "New User",
            "email": "new@test.com",
        }

        user_data[field] = ""

        user = User(**user_data)

        result = user_layer.create_user_service(user, "123456")

        assert result is False
        assert message in get_messages()


def test_create_user_without_password(app):
    with app.test_request_context():

        user = User(
            username="new_user",
            name="New User",
            email="new@test.com",
        )

        result = user_layer.create_user_service(user, "")

        assert result is False
        assert "Informe a senha." in get_messages()


def test_create_user_duplicate_username(app):
    with app.test_request_context():

        create_user()

        user = User(
            username="test_user",
            name="Another User",
            email="another@test.com",
        )

        result = user_layer.create_user_service(user, "123456")

        assert result is False
        assert "Este username já está cadastrado." in get_messages()


def test_create_user_duplicate_email(app):
    with app.test_request_context():

        create_user()

        user = User(
            username="another_user",
            name="Another User",
            email="test@test.com",
        )

        result = user_layer.create_user_service(user, "123456")

        assert result is False
        assert "Este e-mail já está cadastrado." in get_messages()


def test_create_user_integrity_error(app, monkeypatch):
    with app.test_request_context():

        user = User(
            username="new_user",
            name="New User",
            email="new@test.com",
        )

        monkeypatch.setattr(
            user_layer.db.session,
            "commit",
            force_integrity_error,
        )

        result = user_layer.create_user_service(user, "123456")

        assert result is False
        assert "Erro ao salvar usuário." in get_messages()

        db.session.rollback()

        assert db.session.scalar(
            db.select(User).where(User.username == "new_user")
        ) is None


# =========================
# UPDATE USER
# =========================

def test_update_user_without_user(app):
    with app.test_request_context():

        result = user_layer.update_user_service(None)

        assert result is False
        assert "Usuário não informado." in get_messages()


def test_update_user_not_found(app):
    with app.test_request_context():

        user = User(
            id=999,
            username="test_user",
            name="Test User",
            email="test@test.com",
        )

        result = user_layer.update_user_service(user)

        assert result is False
        assert "Usuário não encontrado." in get_messages()


@pytest.mark.parametrize(
    ("field", "message"),
    [
        ("username", "Informe o username.."),
        ("name", "Informe o nome."),
        ("email", "Informe o e-mail."),
    ],
)
def test_update_user_missing_required_fields(app, field, message):
    with app.test_request_context():

        original_user = create_user()

        user_data = {
            "id": original_user.id,
            "username": "updated_user",
            "name": "Updated User",
            "email": "updated@test.com",
        }

        user_data[field] = ""

        user = User(**user_data)

        result = user_layer.update_user_service(user)

        assert result is False
        assert message in get_messages()


def test_update_user_duplicate_username(app):
    with app.test_request_context():

        create_user()
        another_user = create_user(
            username="another_user",
            email="another@test.com",
        )

        user = User(
            id=another_user.id,
            username="test_user",
            name="Updated User",
            email="updated@test.com",
        )

        result = user_layer.update_user_service(user)

        assert result is False
        assert "Este username já está cadastrado." in get_messages()


def test_update_user_duplicate_email(app):
    with app.test_request_context():

        create_user()
        another_user = create_user(
            username="another_user",
            email="another@test.com",
        )

        user = User(
            id=another_user.id,
            username="updated_user",
            name="Updated User",
            email="test@test.com",
        )

        result = user_layer.update_user_service(user)

        assert result is False
        assert "Este e-mail já está cadastrado." in get_messages()


def test_update_user_without_changing_password(app):
    with app.test_request_context():

        original_user = create_user(
            is_active=False,
            password_hash="old_hash",
        )

        user = User(
            id=original_user.id,
            username="updated_user",
            name="Updated User",
            email="updated@test.com",
        )

        result = user_layer.update_user_service(user)

        assert result is True

        updated_user = db.session.get(User, original_user.id)

        assert updated_user.username == "updated_user"
        assert updated_user.name == "Updated User"
        assert updated_user.email == "updated@test.com"
        assert updated_user.password_hash == "old_hash"
        assert updated_user.is_active is False

        assert "Usuário atualizado com sucesso." in get_messages()


def test_update_user_with_new_password(app):
    with app.test_request_context():

        original_user = create_user(password_hash="old_hash")

        user = User(
            id=original_user.id,
            username="updated_user",
            name="Updated User",
            email="updated@test.com",
        )

        result = user_layer.update_user_service(user, "new_password")

        assert result is True

        updated_user = db.session.get(User, original_user.id)

        assert check_password_hash(
            updated_user.password_hash,
            "new_password",
        )

        assert "Usuário atualizado com sucesso." in get_messages()


def test_update_user_integrity_error(app, monkeypatch):
    with app.test_request_context():

        original_user = create_user()

        user = User(
            id=original_user.id,
            username="updated_user",
            name="Updated User",
            email="updated@test.com",
        )

        monkeypatch.setattr(
            user_layer.db.session,
            "commit",
            force_integrity_error,
        )

        result = user_layer.update_user_service(user)

        assert result is False
        assert "Erro ao salvar usuário." in get_messages()

        db.session.rollback()

        updated_user = db.session.get(User, original_user.id)

        assert updated_user.username == "test_user"


# =========================
# DEACTIVATE USER
# =========================

def test_deactivate_user_without_user(app):
    with app.test_request_context():

        result = user_layer.deactivate_user_service(None)

        assert result is False
        assert "Usuário não informado." in get_messages()


def test_deactivate_user_not_found(app, monkeypatch):
    with app.test_request_context():

        monkeypatch.setattr(
            user_layer,
            "current_user",
            type("AnonymousUser", (), {"id": None})(),
        )

        user = User(id=999)

        result = user_layer.deactivate_user_service(user)

        assert result is False
        assert "Usuário não encontrado." in get_messages()


def test_deactivate_own_user(app, monkeypatch):
    with app.test_request_context():

        user = create_user()

        monkeypatch.setattr(
            user_layer,
            "current_user",
            type("CurrentUser", (), {"id": user.id})(),
        )

        result = user_layer.deactivate_user_service(user)

        assert result is False
        assert "Você não pode desativar sua própria conta." in get_messages()

        assert user.is_active is True


def test_deactivate_already_inactive_user(app, monkeypatch):
    with app.test_request_context():

        user = create_user(is_active=False)

        monkeypatch.setattr(
            user_layer,
            "current_user",
            type("CurrentUser", (), {"id": 999})(),
        )

        result = user_layer.deactivate_user_service(user)

        assert result is False
        assert "O usuário já está desativado." in get_messages()


def test_deactivate_user_success(app, monkeypatch):
    with app.test_request_context():

        user = create_user()

        monkeypatch.setattr(
            user_layer,
            "current_user",
            type("CurrentUser", (), {"id": 999})(),
        )

        result = user_layer.deactivate_user_service(user)

        assert result is True

        user_data = db.session.get(User, user.id)

        assert user_data.is_active is False
        assert "Usuário desativado com sucesso." in get_messages()


def test_deactivate_user_integrity_error(app, monkeypatch):
    with app.test_request_context():

        user = create_user()

        monkeypatch.setattr(
            user_layer,
            "current_user",
            type("CurrentUser", (), {"id": 999})(),
        )

        monkeypatch.setattr(
            user_layer.db.session,
            "commit",
            force_integrity_error,
        )

        result = user_layer.deactivate_user_service(user)

        assert result is False
        assert "Erro ao salvar usuário." in get_messages()

        db.session.rollback()

        user_data = db.session.get(User, user.id)

        assert user_data.is_active is True
