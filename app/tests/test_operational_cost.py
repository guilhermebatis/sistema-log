from decimal import Decimal
from datetime import date, timedelta

import pytest

from app.extensions import db
from app.models import *
from app.models.operational_cost import *
from app.models.financial_entry import *
from app.models.financial_installment import *
from app.models.financial_payment import FinancialPayment

from service.operational_cost_layer import (
    _validate_operational_cost,
    _validate_operational_cost_source,
    create_operational_cost,
    update_operational_cost,
    cancel_operational_cost,
)

from service.financial_layer import create_financial_payment


# ==========================================================
# FUNÇÕES AUXILIARES
# ==========================================================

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


def create_saved_operational_cost(user):
    operational_cost = create_test_operational_cost(
        created_by=user.id,
    )

    assert create_operational_cost(
        operational_cost,
        date.today(),
    ) is True

    return db.session.get(
        OperationalCost,
        operational_cost.id,
    )


def create_updated_operational_cost(saved_cost, **kwargs):
    data = {
        "id": saved_cost.id,
        "description": saved_cost.description,
        "amount": saved_cost.amount,
        "category": saved_cost.category,
        "source": saved_cost.source,
        "cost_date": saved_cost.cost_date,
        "status": saved_cost.status,
        "created_by": saved_cost.created_by,
        "financial_entry_id": saved_cost.financial_entry_id,
        "delivery_id": saved_cost.delivery_id,
        "vehicle_id": saved_cost.vehicle_id,
        "driver_id": saved_cost.driver_id,
    }

    data.update(kwargs)

    return create_test_operational_cost(**data)


# ==========================================================
# TESTES DE VALIDAÇÃO DA ORIGEM
# ==========================================================

@pytest.mark.parametrize(
    "source, delivery_id, vehicle_id, driver_id, expected",
    [
        (OperationalCostSource.DELIVERY, 1, None, None, True),
        (OperationalCostSource.VEHICLE, None, 1, None, True),
        (OperationalCostSource.DRIVER, None, None, 1, True),
        (OperationalCostSource.GENERAL, None, None, None, True),

        (OperationalCostSource.DELIVERY, None, None, None, False),
        (OperationalCostSource.DELIVERY, 1, 1, None, False),
        (OperationalCostSource.DELIVERY, 1, None, 1, False),

        (OperationalCostSource.VEHICLE, None, None, None, False),
        (OperationalCostSource.VEHICLE, 1, 1, None, False),
        (OperationalCostSource.VEHICLE, None, 1, 1, False),

        (OperationalCostSource.DRIVER, None, None, None, False),
        (OperationalCostSource.DRIVER, 1, None, 1, False),
        (OperationalCostSource.DRIVER, None, 1, 1, False),

        (OperationalCostSource.GENERAL, 1, None, None, False),
        (OperationalCostSource.GENERAL, None, 1, None, False),
        (OperationalCostSource.GENERAL, None, None, 1, False),
        (OperationalCostSource.GENERAL, 1, 1, 1, False),

        ("INVALID", None, None, None, False),
        (None, None, None, None, False),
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

        result = _validate_operational_cost(operational_cost)

        assert result is False


def test_validate_operational_cost_does_not_validate_due_date(app):
    with app.test_request_context():
        operational_cost = create_test_operational_cost()

        result = _validate_operational_cost(operational_cost)

        assert result is True


def test_validate_operational_cost_create_with_valid_data(app):
    with app.test_request_context():
        operational_cost = create_test_operational_cost()

        result = _validate_operational_cost(operational_cost)

        assert result is True


def test_validate_operational_cost_create_with_invalid_source(app):
    with app.test_request_context():
        operational_cost = create_test_operational_cost(
            source=OperationalCostSource.DELIVERY,
            delivery_id=None,
        )

        result = _validate_operational_cost(operational_cost)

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


# ==========================================================
# TESTES DA ATUALIZAÇÃO
# ==========================================================

def test_update_operational_cost_general(app):
    with app.test_request_context():
        user = create_test_user()

        operational_cost = create_test_operational_cost(
            created_by=user.id,
        )

        assert create_operational_cost(
            operational_cost,
            date.today(),
        ) is True

        saved_cost = db.session.get(
            OperationalCost,
            operational_cost.id,
        )

        financial_entry = saved_cost.financial_entry

        updated_cost = create_updated_operational_cost(
            saved_cost,
            description="Combustível atualizado",
        )

        financial_installments = list(
            financial_entry.financial_installments
        )

        result = update_operational_cost(
            updated_cost,
            financial_installments,
        )

        assert result is True

        db.session.refresh(saved_cost)

        assert saved_cost.description == "Combustível atualizado"
        assert saved_cost.amount == Decimal("150.00")

        db.session.refresh(financial_entry)

        assert financial_entry.description == "Combustível atualizado"
        assert financial_entry.total_amount == Decimal("150.00")

        installments = financial_entry.financial_installments

        assert len(installments) == 1
        assert installments[0].amount == Decimal("150.00")
        assert installments[0].status == StatusFinancialInstallment.PENDING


def test_update_operational_cost_paid_installment_cannot_change_amount(app):
    with app.test_request_context():
        user = create_test_user()

        saved_cost = create_saved_operational_cost(user)

        installment = saved_cost.financial_entry.financial_installments[0]

        payment = FinancialPayment(
            financial_installment=installment,
            payment_date=date.today(),
            created_by=user.id,
        )

        assert create_financial_payment(payment) is True

        updated_cost = create_updated_operational_cost(
            saved_cost,
            amount=Decimal("200.00"),
        )

        result = update_operational_cost(
            updated_cost,
            [installment],
        )

        assert result is False

        db.session.refresh(saved_cost)

        assert saved_cost.amount == Decimal("150.00")
        assert saved_cost.financial_entry.total_amount == Decimal("150.00")
        assert installment.status == StatusFinancialInstallment.PAID


def test_update_operational_cost_paid_installment_cannot_cancel(app):
    with app.test_request_context():
        user = create_test_user()

        saved_cost = create_saved_operational_cost(user)

        installment = saved_cost.financial_entry.financial_installments[0]

        payment = FinancialPayment(
            financial_installment=installment,
            payment_date=date.today(),
            created_by=user.id,
        )

        assert create_financial_payment(payment) is True

        updated_cost = create_updated_operational_cost(
            saved_cost,
            status=OperationalCostStatus.CANCELLED,
        )

        result = update_operational_cost(
            updated_cost,
            [installment],
        )

        assert result is False

        db.session.refresh(saved_cost)

        assert saved_cost.status == OperationalCostStatus.ACTIVE
        assert installment.status == StatusFinancialInstallment.PAID


def test_update_operational_cost_paid_installment_can_update_description(app):
    with app.test_request_context():
        user = create_test_user()

        saved_cost = create_saved_operational_cost(user)

        installment = saved_cost.financial_entry.financial_installments[0]

        payment = FinancialPayment(
            financial_installment=installment,
            payment_date=date.today(),
            created_by=user.id,
        )

        assert create_financial_payment(payment) is True

        updated_cost = create_updated_operational_cost(
            saved_cost,
            description="Combustível atualizado",
        )

        result = update_operational_cost(
            updated_cost,
            [installment],
        )

        assert result is True

        db.session.refresh(saved_cost)

        assert saved_cost.description == "Combustível atualizado"
        assert saved_cost.amount == Decimal("150.00")
        assert saved_cost.financial_entry.description == "Combustível atualizado"
        assert installment.status == StatusFinancialInstallment.PAID


def test_update_operational_cost_pending_installment_due_date(app):
    with app.test_request_context():
        user = create_test_user()

        saved_cost = create_saved_operational_cost(user)

        installment = saved_cost.financial_entry.financial_installments[0]

        new_due_date = date.today() + timedelta(days=15)

        updated_cost = create_updated_operational_cost(saved_cost)

        updated_installment = FinancialInstallment(
            id=installment.id,
            amount=installment.amount,
            due_date=new_due_date,
        )

        result = update_operational_cost(
            updated_cost,
            [updated_installment],
        )

        assert result is True

        db.session.refresh(installment)

        assert installment.due_date == new_due_date
        assert installment.amount == Decimal("150.00")
        assert installment.status == StatusFinancialInstallment.PENDING


def test_update_operational_cost_add_and_remove_pending_installments(app):
    with app.test_request_context():
        user = create_test_user()

        saved_cost = create_saved_operational_cost(user)

        original_installment = (
            saved_cost.financial_entry.financial_installments[0]
        )

        updated_cost = create_updated_operational_cost(saved_cost)

        new_installments = [
            FinancialInstallment(
                amount=Decimal("75.00"),
                due_date=date.today() + timedelta(days=15),
            ),
            FinancialInstallment(
                amount=Decimal("75.00"),
                due_date=date.today() + timedelta(days=30),
            ),
        ]

        result = update_operational_cost(
            updated_cost,
            new_installments,
        )

        assert result is True

        installments = (
            db.session.query(FinancialInstallment)
            .filter_by(financial_entry_id=saved_cost.financial_entry_id)
            .all()
        )

        assert len(installments) == 2

        assert sum(
            (installment.amount for installment in installments),
            Decimal("0.00"),
        ) == Decimal("150.00")

        assert original_installment not in installments

        assert all(
            installment.status == StatusFinancialInstallment.PENDING
            for installment in installments
        )


def test_update_operational_cost_cannot_remove_paid_installment(app):
    with app.test_request_context():
        user = create_test_user()

        saved_cost = create_saved_operational_cost(user)

        updated_cost = create_updated_operational_cost(saved_cost)

        new_installments = [
            FinancialInstallment(
                amount=Decimal("75.00"),
                due_date=date.today() + timedelta(days=15),
            ),
            FinancialInstallment(
                amount=Decimal("75.00"),
                due_date=date.today() + timedelta(days=30),
            ),
        ]

        assert update_operational_cost(
            updated_cost,
            new_installments,
        ) is True

        installments = (
            db.session.query(FinancialInstallment)
            .filter_by(financial_entry_id=saved_cost.financial_entry_id)
            .order_by(FinancialInstallment.id)
            .all()
        )

        paid_installment = installments[0]
        pending_installment = installments[1]

        payment = FinancialPayment(
            financial_installment=paid_installment,
            payment_date=date.today(),
            created_by=user.id,
        )

        assert create_financial_payment(payment) is True

        updated_cost = create_updated_operational_cost(saved_cost)

        pending_installment_data = FinancialInstallment(
            id=pending_installment.id,
            amount=pending_installment.amount,
            due_date=pending_installment.due_date,
        )

        result = update_operational_cost(
            updated_cost,
            [pending_installment_data],
        )

        assert result is False

        installments_after = (
            db.session.query(FinancialInstallment)
            .filter_by(financial_entry_id=saved_cost.financial_entry_id)
            .all()
        )

        assert len(installments_after) == 2

        assert paid_installment.status == StatusFinancialInstallment.PAID
        assert pending_installment.id in [
            installment.id for installment in installments_after
        ]


def test_update_operational_cost_invalid_installments_total(app):
    with app.test_request_context():
        user = create_test_user()

        saved_cost = create_saved_operational_cost(user)

        original_installment = (
            saved_cost.financial_entry.financial_installments[0]
        )

        updated_cost = create_updated_operational_cost(saved_cost)

        invalid_installment = FinancialInstallment(
            amount=Decimal("100.00"),
            due_date=date.today() + timedelta(days=15),
        )

        result = update_operational_cost(
            updated_cost,
            [invalid_installment],
        )

        assert result is False

        db.session.refresh(saved_cost)

        assert saved_cost.amount == Decimal("150.00")
        assert saved_cost.financial_entry.total_amount == Decimal("150.00")

        assert original_installment.amount == Decimal("150.00")
        assert original_installment.status == StatusFinancialInstallment.PENDING


# ==========================================================
# TESTES DO CANCELAMENTO
# ==========================================================

def test_cancel_operational_cost_success_preserves_records(app):
    with app.test_request_context():
        user = create_test_user()
        saved_cost = create_saved_operational_cost(user)

        financial_entry = saved_cost.financial_entry
        installment = financial_entry.financial_installments[0]

        cost_id = saved_cost.id
        entry_id = financial_entry.id
        installment_id = installment.id

        result = cancel_operational_cost(saved_cost)

        assert result is True

        db.session.expire_all()

        cancelled_cost = db.session.get(OperationalCost, cost_id)
        cancelled_entry = db.session.get(FinancialEntry, entry_id)
        preserved_installment = db.session.get(
            FinancialInstallment,
            installment_id,
        )

        assert cancelled_cost is not None
        assert cancelled_entry is not None
        assert preserved_installment is not None

        assert cancelled_cost.status == OperationalCostStatus.CANCELLED
        assert cancelled_entry.status == FinancialEntryStatus.CANCELLED
        assert preserved_installment.status == StatusFinancialInstallment.PENDING


def test_cancel_operational_cost_not_found(app):
    with app.test_request_context():
        operational_cost = OperationalCost(id=999999)

        result = cancel_operational_cost(operational_cost)

        assert result is False


def test_cancel_operational_cost_already_cancelled(app):
    with app.test_request_context():
        user = create_test_user()
        saved_cost = create_saved_operational_cost(user)

        saved_cost.status = OperationalCostStatus.CANCELLED
        db.session.commit()

        result = cancel_operational_cost(saved_cost)

        assert result is False
        assert saved_cost.status == OperationalCostStatus.CANCELLED
        assert saved_cost.financial_entry.status == FinancialEntryStatus.ACTIVE


def test_cancel_operational_cost_without_financial_entry(app):
    with app.test_request_context():
        user = create_test_user()
        saved_cost = create_saved_operational_cost(user)

        saved_cost.financial_entry = None

        result = cancel_operational_cost(saved_cost)

        assert result is False
        assert saved_cost.status == OperationalCostStatus.ACTIVE


def test_cancel_operational_cost_with_paid_installment(app):
    with app.test_request_context():
        user = create_test_user()
        saved_cost = create_saved_operational_cost(user)

        financial_entry = saved_cost.financial_entry
        installment = financial_entry.financial_installments[0]

        payment = FinancialPayment(
            financial_installment=installment,
            payment_date=date.today(),
            created_by=user.id,
        )

        assert create_financial_payment(payment) is True

        result = cancel_operational_cost(saved_cost)

        assert result is False

        db.session.refresh(saved_cost)
        db.session.refresh(financial_entry)
        db.session.refresh(installment)

        assert saved_cost.status == OperationalCostStatus.ACTIVE
        assert financial_entry.status == FinancialEntryStatus.ACTIVE
        assert installment.status == StatusFinancialInstallment.PAID


def test_cancel_operational_cost_without_installments(app):
    with app.test_request_context():
        user = create_test_user()
        saved_cost = create_saved_operational_cost(user)

        financial_entry = saved_cost.financial_entry
        financial_entry.financial_installments.clear()
        db.session.flush()

        result = cancel_operational_cost(saved_cost)

        assert result is True
        assert saved_cost.status == OperationalCostStatus.CANCELLED
        assert financial_entry.status == FinancialEntryStatus.CANCELLED
