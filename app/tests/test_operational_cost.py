from datetime import date
from decimal import Decimal

import pytest

from app.extensions import db
from app.models import *
from app.models.operational_cost import *
from app.models.financial_entry import *
from app.models.financial_installment import *
from service.operational_cost_layer import (
    _validate_operational_cost_create,
    _validate_operational_cost_source,
    create_operational_cost,
)


def create_test_user():
    user = User(
        username="test1",
        name="name_test",
        email="test_email_test",
        password_hash="123456",
        is_active=True,
        role="user",
    )

    db.session.add(user)
    db.session.flush()

    return user


def create_test_operational_cost(**kwargs):
    data = {
        "description": "Custo operacional de teste",
        "amount": Decimal("150.00"),
        "category": OperationalCostCategory.OTHER,
        "source": OperationalCostSource.GENERAL,
        "cost_date": date.today(),
        "status": OperationalCostStatus.ACTIVE,
        "created_by": 1,
    }

    data.update(kwargs)

    return OperationalCost(**data)


# ==========================================================
# TESTES DE VALIDAÇÃO DA ORIGEM
# ==========================================================

@pytest.mark.parametrize(
    "source, delivery_id, vehicle_id, driver_id, expected",
    [
        (
            OperationalCostSource.DELIVERY,
            1, None, None, True
        ),
        (
            OperationalCostSource.VEHICLE,
            None, 1, None, True
        ),
        (
            OperationalCostSource.DRIVER,
            None, None, 1, True
        ),
        (
            OperationalCostSource.GENERAL,
            None, None, None, True
        ),
        (
            OperationalCostSource.DELIVERY,
            None, None, None, False
        ),
        (
            OperationalCostSource.DELIVERY,
            1, 1, None, False
        ),
        (
            OperationalCostSource.DELIVERY,
            1, None, 1, False
        ),
        (
            OperationalCostSource.VEHICLE,
            None, None, None, False
        ),
        (
            OperationalCostSource.VEHICLE,
            1, 1, None, False
        ),
        (
            OperationalCostSource.VEHICLE,
            None, 1, 1, False
        ),
        (
            OperationalCostSource.DRIVER,
            None, None, None, False
        ),
        (
            OperationalCostSource.DRIVER,
            1, None, 1, False
        ),
        (
            OperationalCostSource.DRIVER,
            None, 1, 1, False
        ),
        (
            OperationalCostSource.GENERAL,
            1, None, None, False
        ),
        (
            OperationalCostSource.GENERAL,
            None, 1, None, False
        ),
        (
            OperationalCostSource.GENERAL,
            None, None, 1, False
        ),
        (
            OperationalCostSource.GENERAL,
            1, 1, 1, False
        ),
        (
            "INVALID",
            None, None, None, False
        ),
        (
            None,
            None, None, None, False
        ),
    ],
)
def test_validate_operational_cost_source(
    app, source, delivery_id, vehicle_id, driver_id, expected
):
    with app.test_request_context():
        operational_cost = create_test_operational_cost(
            source=source,
            delivery_id=delivery_id,
            vehicle_id=vehicle_id,
            driver_id=driver_id,
        )

        result = _validate_operational_cost_source(operational_cost)

        assert result is expected


# ==========================================================
# TESTES DOS CAMPOS OBRIGATÓRIOS
# ==========================================================

@pytest.mark.parametrize(
    "field, value",
    [
        ("description", None),
        ("description", ""),
        ("description", "   "),
        ("amount", None),
        ("amount", Decimal("0")),
        ("amount", Decimal("-10.00")),
        ("category", None),
        ("source", None),
        ("cost_date", None),
        ("status", None),
        ("created_by", None),
    ],
)
def test_validate_operational_cost_create_invalid_fields(
    app, field, value
):
    with app.test_request_context():
        operational_cost = create_test_operational_cost(
            **{field: value}
        )

        result = _validate_operational_cost_create(
            operational_cost,
            date.today(),
        )

        assert result is False


def test_validate_operational_cost_create_without_due_date(app):
    with app.test_request_context():
        operational_cost = create_test_operational_cost()

        result = _validate_operational_cost_create(
            operational_cost,
            None,
        )

        assert result is False


def test_validate_operational_cost_create_with_valid_data(app):
    with app.test_request_context():
        operational_cost = create_test_operational_cost()

        result = _validate_operational_cost_create(
            operational_cost,
            date.today(),
        )

        assert result is True


def test_validate_operational_cost_create_with_invalid_source(app):
    with app.test_request_context():
        operational_cost = create_test_operational_cost(
            source=OperationalCostSource.DELIVERY,
            delivery_id=None,
        )

        result = _validate_operational_cost_create(
            operational_cost,
            date.today(),
        )

        assert result is False


# ==========================================================
# TESTES DA CRIAÇÃO DO CUSTO OPERACIONAL
# ==========================================================

def test_create_operational_cost_general(app):
    with app.test_request_context():
        user = create_test_user()

        operational_cost = create_test_operational_cost(
            created_by=user.id,
        )

        due_date = date.today()

        result = create_operational_cost(
            operational_cost,
            due_date,
        )

        assert result is True

        saved_cost = db.session.get(
            OperationalCost,
            operational_cost.id,
        )

        assert saved_cost is not None
        assert saved_cost.description == "Custo operacional de teste"
        assert saved_cost.amount == Decimal("150.00")
        assert saved_cost.source == OperationalCostSource.GENERAL
        assert saved_cost.created_by == user.id

        financial_entry = db.session.get(
            FinancialEntry,
            saved_cost.financial_entry_id,
        )

        assert financial_entry is not None
        assert financial_entry.type == FinancialEntryType.PAYABLE
        assert financial_entry.created_by == user.id
        assert financial_entry.total_amount == Decimal("150.00")
        assert financial_entry.description == saved_cost.description

        installments = (
            db.session.query(FinancialInstallment)
            .filter_by(financial_entry_id=financial_entry.id)
            .all()
        )

        assert len(installments) == 1
        assert installments[0].amount == Decimal("150.00")
        assert installments[0].due_date == due_date
        assert installments[0].status == StatusFinancialInstallment.PENDING


def test_create_operational_cost_invalid_source(app):
    with app.test_request_context():
        user = create_test_user()

        operational_cost = create_test_operational_cost(
            source=OperationalCostSource.DELIVERY,
            delivery_id=None,
            created_by=user.id,
        )

        result = create_operational_cost(
            operational_cost,
            date.today(),
        )

        assert result is False

        assert db.session.query(OperationalCost).count() == 0
        assert db.session.query(FinancialEntry).count() == 0
        assert db.session.query(FinancialInstallment).count() == 0


def test_create_operational_cost_invalid_amount(app):
    with app.test_request_context():
        user = create_test_user()

        operational_cost = create_test_operational_cost(
            amount=Decimal("0"),
            created_by=user.id,
        )

        result = create_operational_cost(
            operational_cost,
            date.today(),
        )

        assert result is False

        assert db.session.query(OperationalCost).count() == 0
        assert db.session.query(FinancialEntry).count() == 0
        assert db.session.query(FinancialInstallment).count() == 0


def test_create_operational_cost_without_due_date(app):
    with app.test_request_context():
        user = create_test_user()

        operational_cost = create_test_operational_cost(
            created_by=user.id,
        )

        result = create_operational_cost(
            operational_cost,
            None,
        )

        assert result is False

        assert db.session.query(OperationalCost).count() == 0
        assert db.session.query(FinancialEntry).count() == 0
        assert db.session.query(FinancialInstallment).count() == 0


# ==========================================================
# TESTES DA INTEGRIDADE DO VÍNCULO FINANCEIRO
# ==========================================================

def test_operational_cost_has_one_financial_entry(app):
    with app.test_request_context():
        user = create_test_user()

        operational_cost = create_test_operational_cost(
            created_by=user.id,
        )

        result = create_operational_cost(
            operational_cost,
            date.today(),
        )

        assert result is True

        saved_cost = db.session.get(
            OperationalCost,
            operational_cost.id,
        )

        assert saved_cost.financial_entry is not None
        assert saved_cost.financial_entry_id is not None

        assert (
            saved_cost.financial_entry.id
            == saved_cost.financial_entry_id
        )


def test_operational_cost_financial_entry_is_unique(app):
    with app.test_request_context():
        user = create_test_user()

        first_cost = create_test_operational_cost(
            created_by=user.id,
        )

        second_cost = create_test_operational_cost(
            created_by=user.id,
        )

        assert create_operational_cost(
            first_cost,
            date.today(),
        ) is True

        financial_entry = first_cost.financial_entry

        second_cost.financial_entry = financial_entry

        db.session.add(second_cost)

        with pytest.raises(Exception):
            db.session.commit()

        db.session.rollback()

        assert db.session.query(OperationalCost).count() == 1
