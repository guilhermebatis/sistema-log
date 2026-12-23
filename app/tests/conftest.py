from app import create_app
from app.config import TestConfig
from app.extensions import db
from app.models.user import User
import pytest

from app.models.role import Role
from service.permission_layer import (
    sync_permissions,
    sync_roles,
    sync_role_permissions,
)

@pytest.fixture
def app():
    app = create_app(
        test_config={
            "TESTING": TestConfig.TESTING,
            "SQLALCHEMY_DATABASE_URI": TestConfig.SQLALCHEMY_DATABASE_URI,
            "SECRET_KEY": "test-secret",
        }
    )

    print("Banco de testes:", app.config["SQLALCHEMY_DATABASE_URI"])

    with app.app_context():
        db.create_all()

    with app.app_context():
        db.create_all()

        sync_permissions()
        sync_roles()
        sync_role_permissions()

    yield app

    with app.app_context():
        db.session.remove()
        db.drop_all()


def login_as(client, app, user_id):
    with client.session_transaction() as session:
        session["_user_id"] = str(user_id)
        session["_fresh"] = True


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def authenticated_client(app):
    with app.app_context():
        user = User(
            username="test_user",
            name="Test User",
            email="test@test.com",
            password_hash="test_hash",
        )

        db.session.add(user)
        db.session.commit()

        operator_role = Role.query.filter_by(name="OPERATOR").first()
        user.roles.append(operator_role)

        db.session.commit()

        user_id = user.id

    test_client = app.test_client()
    login_as(test_client, app, user_id)

    return test_client


@pytest.fixture
def delivery(authenticated_client):
    return authenticated_client


@pytest.fixture
def delivery_itens(authenticated_client):
    return authenticated_client


@pytest.fixture
def driver(authenticated_client):
    return authenticated_client


@pytest.fixture
def order_service(authenticated_client):
    return authenticated_client


@pytest.fixture
def order_itens(authenticated_client):
    return authenticated_client


@pytest.fixture
def vehicle(authenticated_client):
    return authenticated_client

@pytest.fixture
def financial_client(app):
    with app.app_context():
        user = User(
            username="financial_user",
            name="Financial User",
            email="financial@test.com",
            password_hash="test_hash",
        )

        financial_role = Role.query.filter_by(name="FINANCIAL").first()

        assert financial_role is not None, "Perfil FINANCIAL não encontrado"

        user.roles.append(financial_role)

        db.session.add(user)
        db.session.commit()

        user_id = user.id

    test_client = app.test_client()
    login_as(test_client, app, user_id)

    return test_client

@pytest.fixture
def route(authenticated_client):
    return authenticated_client