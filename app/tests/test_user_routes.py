import pytest

from app.extensions import db
from app.models.user import User
from app.models.role import Role


@pytest.fixture
def admin_client(app):
    with app.app_context():
        user = User(
            username="admin_test",
            name="Admin Test",
            email="admin@test.com",
            password_hash="test_hash",
        )

        admin_role = Role.query.filter_by(name="ADMIN").first()
        assert admin_role is not None

        user.roles.append(admin_role)
        db.session.add(user)
        db.session.commit()

        user_id = user.id

    test_client = app.test_client()

    with test_client.session_transaction() as session:
        session["_user_id"] = str(user_id)
        session["_fresh"] = True

    return test_client


def create_test_user(username="user_test", email="user@test.com"):
    user = User(
        username=username,
        name="User Test",
        email=email,
        password_hash="test_hash",
    )

    db.session.add(user)
    db.session.commit()

    return user


# INDEX

def test_users_index(admin_client):
    response = admin_client.get("/users/")

    assert response.status_code == 200
    assert b"admin_test" in response.data


def test_users_index_unauthenticated(client):
    response = client.get("/users/")

    assert response.status_code == 302


def test_users_index_without_permission(authenticated_client):
    response = authenticated_client.get("/users/")

    assert response.status_code == 403


# CREATE

def test_create_user_get(admin_client):
    response = admin_client.get("/users/create")

    assert response.status_code == 200


def test_create_user_post_success(admin_client, app):
    response = admin_client.post(
        "/users/create",
        data={
            "username": "new_user",
            "name": "New User",
            "email": "new@test.com",
            "password": "123456",
        },
    )

    assert response.status_code == 302
    assert response.location.endswith("/users/")

    with app.app_context():
        user = User.query.filter_by(username="new_user").first()

        assert user is not None
        assert user.name == "New User"
        assert user.email == "new@test.com"
        assert user.is_active is True
        assert user.password_hash != "123456"


def test_create_user_post_invalid(admin_client):
    response = admin_client.post(
        "/users/create",
        data={
            "username": "",
            "name": "",
            "email": "",
            "password": "",
        },
    )

    assert response.status_code == 302
    assert response.location.endswith("/users/create")


# UPDATE

def test_update_user_get(admin_client, app):
    with app.app_context():
        user = create_test_user()
        user_id = user.id

    response = admin_client.get(f"/users/{user_id}/update")

    assert response.status_code == 200
    assert b"user_test" in response.data


def test_update_user_get_not_found(admin_client):
    response = admin_client.get("/users/9999/update")

    assert response.status_code == 302
    assert response.location.endswith("/users/")


def test_update_user_post_success(admin_client, app):
    with app.app_context():
        user = create_test_user()
        user_id = user.id

    response = admin_client.post(
        f"/users/{user_id}/update",
        data={
            "username": "updated_user",
            "name": "Updated User",
            "email": "updated@test.com",
            "password": "",
        },
    )

    assert response.status_code == 302
    assert response.location.endswith("/users/")

    with app.app_context():
        user = db.session.get(User, user_id)

        assert user.username == "updated_user"
        assert user.name == "Updated User"
        assert user.email == "updated@test.com"


def test_update_user_post_invalid(admin_client, app):
    with app.app_context():
        user = create_test_user()
        user_id = user.id

    response = admin_client.post(
        f"/users/{user_id}/update",
        data={
            "username": "",
            "name": "",
            "email": "",
            "password": "",
        },
    )

    assert response.status_code == 302
    assert response.location.endswith(f"/users/{user_id}/update")


def test_update_user_post_not_found(admin_client):
    response = admin_client.post(
        "/users/9999/update",
        data={
            "username": "updated",
            "name": "Updated",
            "email": "updated@test.com",
            "password": "",
        },
    )

    assert response.status_code == 302
    assert response.location.endswith("/users/")


# DEACTIVATE

def test_deactivate_user_success(admin_client, app):
    with app.app_context():
        user = create_test_user()
        user_id = user.id

    response = admin_client.post(f"/users/{user_id}/deactivate")

    assert response.status_code == 302
    assert response.location.endswith("/users/")

    with app.app_context():
        user = db.session.get(User, user_id)
        assert user.is_active is False


def test_deactivate_user_not_found(admin_client):
    response = admin_client.post("/users/9999/deactivate")

    assert response.status_code == 302
    assert response.location.endswith("/users/")


def test_deactivate_current_user(admin_client, app):
    with app.app_context():
        user = User.query.filter_by(username="admin_test").first()
        user_id = user.id

    response = admin_client.post(f"/users/{user_id}/deactivate")

    assert response.status_code == 302

    with app.app_context():
        user = db.session.get(User, user_id)
        assert user.is_active is True


def test_deactivate_without_permission(authenticated_client, app):
    with app.app_context():
        user = create_test_user()
        user_id = user.id

    response = authenticated_client.post(
        f"/users/{user_id}/deactivate"
    )

    assert response.status_code == 403
