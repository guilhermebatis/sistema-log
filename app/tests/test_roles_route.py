import pytest

from app.extensions import db
from app.models import Permission, Role, User


def make_user(app, username, *role_names):
    with app.app_context():
        user = User(username=username, name=username,
                    email=f"{username}@test.com", password_hash="hash")
        for name in role_names:
            user.roles.append(Role.query.filter_by(name=name).one())
        db.session.add(user)
        db.session.commit()
        return user.id


def roles_of(app, user_id):
    with app.app_context():
        return {role.name for role in db.session.get(User, user_id).roles}


def login(app, user_id):
    client = app.test_client()
    with client.session_transaction() as session:
        session["_user_id"] = str(user_id)
        session["_fresh"] = True
    return client


def url(user_id):
    return f"/roles/{user_id}/user/role"


@pytest.fixture
def admin_client(app):
    return login(app, make_user(app, "admin_user", "ADMIN"))


def test_get_mostra_a_pagina(app, admin_client):
    target = make_user(app, "alvo", "OPERATOR")

    response = admin_client.get(url(target))

    assert response.status_code == 200
    assert b'value="OPERATOR"' in response.data
    assert b"checked" in response.data


@pytest.mark.parametrize("method", ["get", "post"])
def test_usuario_inexistente(admin_client, method):
    response = getattr(admin_client, method)(url(999999))

    assert response.status_code == 302
    with admin_client.session_transaction() as session:
        assert ("danger", "Usuário não encontrado.") in session["_flashes"]


@pytest.mark.parametrize("initial, selected", [
    ([], ["OPERATOR"]),
    (["OPERATOR"], ["FINANCIAL"]),
    (["OPERATOR"], ["OPERATOR"]),
    (["OPERATOR", "FINANCIAL"], []),
])
def test_post_salva_o_que_foi_marcado(app, admin_client, initial, selected):
    target = make_user(app, "alvo", *initial)

    response = admin_client.post(url(target), data={"roles": selected})

    assert response.status_code == 302
    assert roles_of(app, target) == set(selected)


@pytest.mark.parametrize("role_name", ["OPERATOR", "FINANCIAL"])
@pytest.mark.parametrize("method", ["get", "post"])
def test_quem_nao_tem_permissao_e_barrado(app, method, role_name):
    client = login(app, make_user(app, "comum", role_name))
    target = make_user(app, "alvo")

    response = getattr(client, method)(url(target), data={"roles": ["FINANCIAL"]})

    assert response.status_code in (302, 403)
    assert roles_of(app, target) == set()