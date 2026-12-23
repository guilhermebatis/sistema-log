from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.extensions import db
from app.models.role import Role
from app.models import User
from app.models.operational_cost import (
    OperationalCost,
    OperationalCostCategory,
    OperationalCostSource,
    OperationalCostStatus,
)

from app.routes import operational_cost as operational_cost_routes


# ==========================================================
# FIXTURES E FUNÇÕES AUXILIARES
# ==========================================================

@pytest.fixture
def financial_client(app):
    with app.app_context():
        user = User(
            username="financial_user",
            name="Financial User",
            email="financial@test.com",
            password_hash="test_hash",
            is_active=True,
            role="user",
        )

        financial_role = Role.query.filter_by(name="FINANCIAL").first()

        db.session.add(user)

        user.roles.append(financial_role)

        db.session.commit()

        user_id = user.id

    test_client = app.test_client()

    with test_client.session_transaction() as session:
        session["_user_id"] = str(user_id)
        session["_fresh"] = True

    return test_client


def create_test_user():
    user = User(
        username="route_test_user",
        name="Route Test User",
        email="route_test@test.com",
        password_hash="test_hash",
        is_active=True,
        role="user",
    )

    db.session.add(user)

    financial_role = Role.query.filter_by(name="FINANCIAL").first()

    db.session.add(user)

    user.roles.append(financial_role)

    db.session.flush()

    return user


def create_test_operational_cost(app, user):
    from service.operational_cost_layer import create_operational_cost

    operational_cost = OperationalCost(
        description="Custo operacional de teste",
        amount=Decimal("150.00"),
        category=OperationalCostCategory.OTHER,
        source=OperationalCostSource.GENERAL,
        cost_date=date.today(),
        status=OperationalCostStatus.ACTIVE,
        created_by=user.id,
    )

    with app.test_request_context():
        result = create_operational_cost(
            operational_cost,
            date.today() + timedelta(days=30),
        )

    if not result:
        raise AssertionError(
            "Não foi possível criar o custo operacional de teste."
        )

    return operational_cost


def get_flash_messages(client):
    with client.session_transaction() as session:
        return session.get("_flashes", [])


def valid_create_form():
    return {
        "description": "Combustível",
        "amount": "150.00",
        "category": OperationalCostCategory.OTHER.value,
        "source": OperationalCostSource.GENERAL.value,
        "cost_date": date.today().isoformat(),
        "due_date": date.today().isoformat(),
        "delivery_id": "",
        "vehicle_id": "",
        "driver_id": "",
    }


def valid_update_form():
    return {
        "description": "Combustível atualizado",
        "amount": "150.00",
        "category": OperationalCostCategory.OTHER.value,
        "source": OperationalCostSource.GENERAL.value,
        "cost_date": date.today().isoformat(),
        "delivery_id": "",
        "vehicle_id": "",
        "driver_id": "",
        "financial_installment_amounts": ["150.00"],
        "financial_installments_due_dates": [
            date.today().isoformat()
        ],
    }


# ==========================================================
# TESTES DE AUTENTICAÇÃO E AUTORIZAÇÃO
# ==========================================================

def test_operational_cost_index_requires_login(client):
    response = client.get("/operational_cost/")

    assert response.status_code == 302
    assert "/login" in response.location


def test_operational_cost_index_requires_financial_permission(
    authenticated_client,
):
    response = authenticated_client.get("/operational_cost/")

    assert response.status_code == 403


def test_operational_cost_create_requires_financial_permission(
    authenticated_client,
):
    response = authenticated_client.get("/operational_cost/create")

    assert response.status_code == 403


def test_operational_cost_update_requires_financial_permission(
    authenticated_client,
):
    response = authenticated_client.get("/operational_cost/1/update")

    assert response.status_code == 403


def test_operational_cost_cancel_requires_financial_permission(
    authenticated_client,
):
    response = authenticated_client.post("/operational_cost/1/cancel")

    assert response.status_code == 403


# ==========================================================
# TESTES DA ROTA INDEX
# ==========================================================

def test_operational_cost_index_success(
    financial_client,
    monkeypatch,
):
    rendered = {}

    def fake_render_template(template, **kwargs):
        rendered["template"] = template
        rendered["kwargs"] = kwargs
        return "index rendered"

    monkeypatch.setattr(
        operational_cost_routes,
        "render_template",
        fake_render_template,
    )

    response = financial_client.get("/operational_cost/")

    assert response.status_code == 200
    assert response.data == b"index rendered"
    assert rendered["template"] == "operational_cost/index.html"
    assert "data" in rendered["kwargs"]


# ==========================================================
# TESTES DA ROTA CREATE
# ==========================================================

def test_operational_cost_create_get(
    financial_client,
    monkeypatch,
):
    monkeypatch.setattr(
        operational_cost_routes,
        "render_template",
        lambda template, **kwargs: "create rendered",
    )

    response = financial_client.get("/operational_cost/create")

    assert response.status_code == 200
    assert response.data == b"create rendered"


def test_operational_cost_create_post_success(
    financial_client,
    monkeypatch,
):
    captured = {}

    def fake_create_operational_cost(operational_cost, due_date):
        captured["operational_cost"] = operational_cost
        captured["due_date"] = due_date
        return True

    monkeypatch.setattr(
        operational_cost_routes,
        "create_operational_cost",
        fake_create_operational_cost,
    )

    response = financial_client.post(
        "/operational_cost/create",
        data=valid_create_form(),
    )

    assert response.status_code == 302
    assert response.location.endswith("/operational_cost/")

    operational_cost = captured["operational_cost"]

    assert operational_cost.description == "Combustível"
    assert operational_cost.amount == Decimal("150.00")
    assert operational_cost.category == OperationalCostCategory.OTHER
    assert operational_cost.source == OperationalCostSource.GENERAL
    assert operational_cost.status == OperationalCostStatus.ACTIVE
    assert operational_cost.created_by is not None
    assert captured["due_date"] == date.today()


def test_operational_cost_create_post_invalid_amount(
    financial_client,
    monkeypatch,
):
    service_called = False

    def fake_create_operational_cost(*args, **kwargs):
        nonlocal service_called
        service_called = True
        return True

    monkeypatch.setattr(
        operational_cost_routes,
        "create_operational_cost",
        fake_create_operational_cost,
    )

    form = valid_create_form()
    form["amount"] = "valor_invalido"

    monkeypatch.setattr(
        operational_cost_routes,
        "render_template",
        lambda template, **kwargs: "invalid form",
    )

    response = financial_client.post(
        "/operational_cost/create",
        data=form,
    )

    assert response.status_code == 200
    assert response.data == b"invalid form"
    assert service_called is False

    messages = get_flash_messages(financial_client)

    assert any(
        "valores inválidos" in message
        for category, message in messages
    )


def test_operational_cost_create_post_invalid_category(
    financial_client,
    monkeypatch,
):
    service_called = False

    def fake_create_operational_cost(*args, **kwargs):
        nonlocal service_called
        service_called = True
        return True

    monkeypatch.setattr(
        operational_cost_routes,
        "create_operational_cost",
        fake_create_operational_cost,
    )

    form = valid_create_form()
    form["category"] = "INVALID"

    monkeypatch.setattr(
        operational_cost_routes,
        "render_template",
        lambda template, **kwargs: "invalid form",
    )

    response = financial_client.post(
        "/operational_cost/create",
        data=form,
    )

    assert response.status_code == 200
    assert service_called is False


def test_operational_cost_create_post_invalid_date(
    financial_client,
    monkeypatch,
):
    service_called = False

    def fake_create_operational_cost(*args, **kwargs):
        nonlocal service_called
        service_called = True
        return True

    monkeypatch.setattr(
        operational_cost_routes,
        "create_operational_cost",
        fake_create_operational_cost,
    )

    form = valid_create_form()
    form["cost_date"] = "data_invalida"

    monkeypatch.setattr(
        operational_cost_routes,
        "render_template",
        lambda template, **kwargs: "invalid form",
    )

    response = financial_client.post(
        "/operational_cost/create",
        data=form,
    )

    assert response.status_code == 200
    assert service_called is False


def test_operational_cost_create_post_invalid_optional_id(
    financial_client,
    monkeypatch,
):
    service_called = False

    def fake_create_operational_cost(*args, **kwargs):
        nonlocal service_called
        service_called = True
        return True

    monkeypatch.setattr(
        operational_cost_routes,
        "create_operational_cost",
        fake_create_operational_cost,
    )

    form = valid_create_form()
    form["vehicle_id"] = "abc"

    monkeypatch.setattr(
        operational_cost_routes,
        "render_template",
        lambda template, **kwargs: "invalid form",
    )

    response = financial_client.post(
        "/operational_cost/create",
        data=form,
    )

    assert response.status_code == 200
    assert service_called is False


def test_operational_cost_create_service_failure(
    financial_client,
    monkeypatch,
):
    monkeypatch.setattr(
        operational_cost_routes,
        "create_operational_cost",
        lambda *args, **kwargs: False,
    )

    monkeypatch.setattr(
        operational_cost_routes,
        "render_template",
        lambda template, **kwargs: "create failed",
    )

    response = financial_client.post(
        "/operational_cost/create",
        data=valid_create_form(),
    )

    assert response.status_code == 200
    assert response.data == b"create failed"


# ==========================================================
# TESTES DA ROTA UPDATE
# ==========================================================

def test_operational_cost_update_get_success(
    app,
    financial_client,
    monkeypatch,
):
    with app.app_context():
        user = create_test_user()
        operational_cost = create_test_operational_cost(app, user)
        cost_id = operational_cost.id

    rendered = {}

    def fake_render_template(template, **kwargs):
        rendered["template"] = template
        rendered["kwargs"] = kwargs
        return "update rendered"

    monkeypatch.setattr(
        operational_cost_routes,
        "render_template",
        fake_render_template,
    )

    response = financial_client.get(
        f"/operational_cost/{cost_id}/update"
    )

    assert response.status_code == 200
    assert response.data == b"update rendered"
    assert rendered["template"] == "operational_cost/update.html"
    assert rendered["kwargs"]["data"].id == cost_id
    assert rendered["kwargs"]["operational_cost_id"] == cost_id


def test_operational_cost_update_get_not_found(
    financial_client,
):
    response = financial_client.get(
        "/operational_cost/999999/update"
    )

    assert response.status_code == 302
    assert response.location.endswith("/operational_cost/")

    messages = get_flash_messages(financial_client)

    assert any(
        "não encontrado" in message.lower()
        for category, message in messages
    )


def test_operational_cost_update_post_not_found(
    financial_client,
):
    response = financial_client.post(
        "/operational_cost/999999/update",
        data=valid_update_form(),
    )

    assert response.status_code == 302
    assert response.location.endswith("/operational_cost/")


def test_operational_cost_update_post_success(
    app,
    financial_client,
    monkeypatch,
):
    with app.app_context():
        user = create_test_user()
        operational_cost = create_test_operational_cost(app, user)
        cost_id = operational_cost.id

    captured = {}

    def fake_update_operational_cost(updated_cost, installments):
        captured["cost"] = updated_cost
        captured["installments"] = installments
        return True

    monkeypatch.setattr(
        operational_cost_routes,
        "update_operational_cost",
        fake_update_operational_cost,
    )

    response = financial_client.post(
        f"/operational_cost/{cost_id}/update",
        data=valid_update_form(),
    )

    assert response.status_code == 302
    assert response.location.endswith("/operational_cost/")

    updated_cost = captured["cost"]

    assert updated_cost.id == cost_id
    assert updated_cost.description == "Combustível atualizado"
    assert updated_cost.amount == Decimal("150.00")
    assert updated_cost.category == OperationalCostCategory.OTHER
    assert updated_cost.source == OperationalCostSource.GENERAL

    assert len(captured["installments"]) == 1

    installment = captured["installments"][0]

    assert installment.amount == Decimal("150.00")
    assert installment.due_date == date.today()


def test_operational_cost_update_does_not_mutate_original_object(
    app,
    financial_client,
    monkeypatch,
):
    with app.app_context():
        user = create_test_user()
        operational_cost = create_test_operational_cost(app, user)
        cost_id = operational_cost.id

    monkeypatch.setattr(
        operational_cost_routes,
        "update_operational_cost",
        lambda *args, **kwargs: True,
    )

    form = valid_update_form()
    form["description"] = "Nova descrição"

    response = financial_client.post(
        f"/operational_cost/{cost_id}/update",
        data=form,
    )

    assert response.status_code == 302

    with app.app_context():
        saved_cost = db.session.get(OperationalCost, cost_id)

        assert saved_cost.description == "Custo operacional de teste"


def test_operational_cost_update_invalid_amount(
    app,
    financial_client,
    monkeypatch,
):
    with app.app_context():
        user = create_test_user()
        operational_cost = create_test_operational_cost(app, user)
        cost_id = operational_cost.id

    service_called = False

    def fake_update_operational_cost(*args, **kwargs):
        nonlocal service_called
        service_called = True
        return True

    monkeypatch.setattr(
        operational_cost_routes,
        "update_operational_cost",
        fake_update_operational_cost,
    )

    form = valid_update_form()
    form["amount"] = "valor_invalido"

    response = financial_client.post(
        f"/operational_cost/{cost_id}/update",
        data=form,
    )

    assert response.status_code == 302
    assert response.location.endswith(
        f"/operational_cost/{cost_id}/update"
    )
    assert service_called is False


def test_operational_cost_update_invalid_installment_amount(
    app,
    financial_client,
    monkeypatch,
):
    with app.app_context():
        user = create_test_user()
        operational_cost = create_test_operational_cost(app, user)
        cost_id = operational_cost.id

    service_called = False

    def fake_update_operational_cost(*args, **kwargs):
        nonlocal service_called
        service_called = True
        return True

    monkeypatch.setattr(
        operational_cost_routes,
        "update_operational_cost",
        fake_update_operational_cost,
    )

    form = valid_update_form()
    form["financial_installment_amounts"] = ["valor_invalido"]

    response = financial_client.post(
        f"/operational_cost/{cost_id}/update",
        data=form,
    )

    assert response.status_code == 302
    assert service_called is False


def test_operational_cost_update_invalid_installment_date(
    app,
    financial_client,
    monkeypatch,
):
    with app.app_context():
        user = create_test_user()
        operational_cost = create_test_operational_cost(app, user)
        cost_id = operational_cost.id

    service_called = False

    def fake_update_operational_cost(*args, **kwargs):
        nonlocal service_called
        service_called = True
        return True

    monkeypatch.setattr(
        operational_cost_routes,
        "update_operational_cost",
        fake_update_operational_cost,
    )

    form = valid_update_form()
    form["financial_installments_due_dates"] = ["data_invalida"]

    response = financial_client.post(
        f"/operational_cost/{cost_id}/update",
        data=form,
    )

    assert response.status_code == 302
    assert service_called is False


def test_operational_cost_update_incompatible_installment_lists(
    app,
    financial_client,
    monkeypatch,
):
    with app.app_context():
        user = create_test_user()
        operational_cost = create_test_operational_cost(app, user)
        cost_id = operational_cost.id

    service_called = False

    def fake_update_operational_cost(*args, **kwargs):
        nonlocal service_called
        service_called = True
        return True

    monkeypatch.setattr(
        operational_cost_routes,
        "update_operational_cost",
        fake_update_operational_cost,
    )

    form = valid_update_form()
    form["financial_installment_amounts"] = [
        "75.00",
        "75.00",
    ]
    form["financial_installments_due_dates"] = [
        date.today().isoformat(),
    ]

    response = financial_client.post(
        f"/operational_cost/{cost_id}/update",
        data=form,
    )

    assert response.status_code == 302
    assert service_called is False


def test_operational_cost_update_service_failure(
    app,
    financial_client,
    monkeypatch,
):
    with app.app_context():
        user = create_test_user()
        operational_cost = create_test_operational_cost(app, user)
        cost_id = operational_cost.id

    monkeypatch.setattr(
        operational_cost_routes,
        "update_operational_cost",
        lambda *args, **kwargs: False,
    )

    response = financial_client.post(
        f"/operational_cost/{cost_id}/update",
        data=valid_update_form(),
    )

    assert response.status_code == 302
    assert response.location.endswith(
        f"/operational_cost/{cost_id}/update"
    )


# ==========================================================
# TESTES DA ROTA CANCEL
# ==========================================================

def test_operational_cost_cancel_success(
    app,
    financial_client,
    monkeypatch,
):
    with app.app_context():
        user = create_test_user()
        operational_cost = create_test_operational_cost(app, user)
        cost_id = operational_cost.id

    captured = {}

    def fake_cancel_operational_cost(cost):
        captured["cost"] = cost
        return True

    monkeypatch.setattr(
        operational_cost_routes,
        "cancel_operational_cost",
        fake_cancel_operational_cost,
    )

    response = financial_client.post(
        f"/operational_cost/{cost_id}/cancel"
    )

    assert response.status_code == 302
    assert response.location.endswith("/operational_cost/")
    assert captured["cost"].id == cost_id


def test_operational_cost_cancel_not_found(
    financial_client,
    monkeypatch,
):
    service_called = False

    def fake_cancel_operational_cost(cost):
        nonlocal service_called
        service_called = True
        return True

    monkeypatch.setattr(
        operational_cost_routes,
        "cancel_operational_cost",
        fake_cancel_operational_cost,
    )

    response = financial_client.post(
        "/operational_cost/999999/cancel"
    )

    assert response.status_code == 302
    assert response.location.endswith("/operational_cost/")
    assert service_called is False


def test_operational_cost_cancel_service_failure(
    app,
    financial_client,
    monkeypatch,
):
    with app.app_context():
        user = create_test_user()
        operational_cost = create_test_operational_cost(app, user)
        cost_id = operational_cost.id

    monkeypatch.setattr(
        operational_cost_routes,
        "cancel_operational_cost",
        lambda cost: False,
    )

    response = financial_client.post(
        f"/operational_cost/{cost_id}/cancel"
    )

    assert response.status_code == 302
    assert response.location.endswith("/operational_cost/")
