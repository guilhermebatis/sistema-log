from types import SimpleNamespace

import pytest
from flask import get_flashed_messages
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Permission, Role, User
from service.permission_layer import (
    add_role_user,
    remove_role_user,
    sync_permissions,
    sync_role_permissions,
    sync_roles,
)


def make_user(username, *role_names):
    user = User(username=username, name=username,
                email=f"{username}@test.com", password_hash="hash")
    for name in role_names:
        user.roles.append(Role.query.filter_by(name=name).one())
    db.session.add(user)
    db.session.commit()
    return user


def names(user):
    return {role.name for role in user.roles}


@pytest.fixture
def ctx(app):
    # flash() precisa de um contexto de requisição
    with app.test_request_context():
        yield


@pytest.fixture
def admin(ctx):
    return make_user("admin_user", "ADMIN")


def test_sync_nao_duplica(ctx):
    def snapshot():
        links = sum(len(role.permissions) for role in Role.query.all())
        return Permission.query.count(), Role.query.count(), links

    before = snapshot()
    sync_permissions()
    sync_roles()
    sync_role_permissions()

    assert snapshot() == before


def test_add_com_sucesso(admin):
    target = make_user("alvo")

    assert add_role_user("OPERATOR", target, admin) is True
    assert names(target) == {"OPERATOR"}
    assert get_flashed_messages() == ["Role adicionada com sucesso!"]


def test_remove_com_sucesso(admin):
    target = make_user("alvo", "OPERATOR")

    assert remove_role_user("OPERATOR", target, admin) is True
    assert names(target) == set()
    assert get_flashed_messages() == ["Role removida com sucesso!"]


@pytest.mark.parametrize("action", [add_role_user, remove_role_user])
def test_recusa_quem_nao_e_admin(ctx, action):
    common = make_user("comum", "FINANCIAL")
    target = make_user("alvo", "OPERATOR")

    assert action("OPERATOR", target, common) is False
    assert names(target) == {"OPERATOR"}
    assert "permissão" in get_flashed_messages()[0]


@pytest.mark.parametrize("action", [add_role_user, remove_role_user])
def test_recusa_role_inexistente(admin, action):
    target = make_user("alvo")

    assert action("NAO_EXISTE", target, admin) is False
    assert get_flashed_messages() == ["Não foi possível localizar a role."]


@pytest.mark.parametrize("action", [add_role_user, remove_role_user])
def test_recusa_usuario_inexistente(admin, action):
    ghost = SimpleNamespace(username="ninguem")

    assert action("OPERATOR", ghost, admin) is False
    assert get_flashed_messages() == ["Não foi possível localizar o usuário."]


@pytest.mark.parametrize("action", [add_role_user, remove_role_user])
def test_protege_outro_admin(admin, action):
    other = make_user("outro_admin", "ADMIN")

    assert action("OPERATOR", other, admin) is False
    assert names(other) == {"ADMIN"}


def test_add_role_repetida(admin):
    target = make_user("alvo", "OPERATOR")

    assert add_role_user("OPERATOR", target, admin) is False
    assert get_flashed_messages() == ["Este usuário já possui essa role."]


def test_remove_role_que_nao_tem(admin):
    target = make_user("alvo")

    assert remove_role_user("OPERATOR", target, admin) is False
    assert get_flashed_messages() == ["Este usuário não possui essa role."]


@pytest.mark.parametrize("action, initial, message", [
    (add_role_user, [], "Erro ao adicionar a role."),
    (remove_role_user, ["OPERATOR"], "Erro ao remover a role."),
])
def test_erro_no_banco_faz_rollback(admin, monkeypatch, action, initial, message):
    target = make_user("alvo", *initial)

    def fail():
        raise IntegrityError("stmt", {}, Exception("falha simulada"))

    monkeypatch.setattr(db.session, "commit", fail)

    assert action("OPERATOR", target, admin) is False
    assert names(target) == set(initial)
    assert get_flashed_messages() == [message]