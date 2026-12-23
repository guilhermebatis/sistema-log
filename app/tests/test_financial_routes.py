from datetime import date
from decimal import Decimal

import pytest

from app.extensions import db
from app.models.user import User
from app.models.financial_entry import FinancialEntry, FinancialEntryType
from app.models.financial_installment import (
    FinancialInstallment,
    StatusFinancialInstallment,
)
from app.models.financial_payment import FinancialPayment
from app.models.role import Role

def login_as(client, app, user_id):
    app.config["SECRET_KEY"] = "test-secret"

    with client.session_transaction() as session:
        session["_user_id"] = str(user_id)
        session["_fresh"] = True



@pytest.fixture
def financial_records(app):
    with app.app_context():
        financial_role = Role.query.filter_by(name="FINANCIAL").first()

        authorized_user = User(
            username="authorized",
            name="Authorized User",
            email="authorized@test.com",
            password_hash="test_hash",
        )

        authorized_user.roles.append(financial_role)

        unauthorized_user = User(
            username="unauthorized",
            name="Unauthorized User",
            email="unauthorized@test.com",
            password_hash="test_hash",
        )

        db.session.add_all([authorized_user, unauthorized_user])
        db.session.commit()

        entry = FinancialEntry(
            type=FinancialEntryType.PAYABLE,
            created_by=authorized_user.id,
            total_amount=Decimal("100.00"),
            description="Test entry",
        )

        other_entry = FinancialEntry(
            type=FinancialEntryType.PAYABLE,
            created_by=authorized_user.id,
            total_amount=Decimal("50.00"),
            description="Other entry",
        )

        db.session.add_all([entry, other_entry])
        db.session.commit()

        installment = FinancialInstallment(
            financial_entry_id=entry.id,
            amount=Decimal("100.00"),
            due_date=date(2026, 12, 10),
            status=StatusFinancialInstallment.PENDING,
        )

        other_installment = FinancialInstallment(
            financial_entry_id=other_entry.id,
            amount=Decimal("50.00"),
            due_date=date(2026, 12, 15),
            status=StatusFinancialInstallment.PENDING,
        )

        db.session.add_all([installment, other_installment])
        db.session.commit()

        return {
            "authorized_user_id": authorized_user.id,
            "unauthorized_user_id": unauthorized_user.id,
            "entry_id": entry.id,
            "other_entry_id": other_entry.id,
            "installment_id": installment.id,
            "other_installment_id": other_installment.id,
        }


def payment_url(entry_id, installment_id):
    return (
        f"/financial/{entry_id}/installment/"
        f"{installment_id}/payment"
    )


def get_installment(app, installment_id):
    with app.app_context():
        return db.session.get(FinancialInstallment, installment_id)


def count_payments(app, installment_id):
    with app.app_context():
        return FinancialPayment.query.filter_by(
            financial_installment_id=installment_id
        ).count()


def test_payment_success(client, app, financial_records):
    records = financial_records

    login_as(client, app, records["authorized_user_id"])

    response = client.post(
        payment_url(records["entry_id"], records["installment_id"]),
        data={"payment_date": "2026-11-30"},
    )

    assert response.status_code == 302

    installment = get_installment(app, records["installment_id"])

    assert installment.status == StatusFinancialInstallment.PAID
    assert count_payments(app, records["installment_id"]) == 1


@pytest.mark.parametrize(
    "payment_date",
    [
        "",
        "data-invalida",
        "2026-02-30",
        "30/11/2026",
    ],
)
def test_payment_invalid_date(
    client, app, financial_records, payment_date
):
    records = financial_records

    login_as(client, app, records["authorized_user_id"])

    response = client.post(
        payment_url(records["entry_id"], records["installment_id"]),
        data={"payment_date": payment_date},
    )

    assert response.status_code == 302

    installment = get_installment(app, records["installment_id"])

    assert installment.status == StatusFinancialInstallment.PENDING
    assert count_payments(app, records["installment_id"]) == 0


def test_payment_installment_not_found(
    client, app, financial_records
):
    records = financial_records

    login_as(client, app, records["authorized_user_id"])

    response = client.post(
        payment_url(records["entry_id"], 999999),
        data={"payment_date": "2026-11-30"},
    )

    assert response.status_code == 302
    assert count_payments(app, 999999) == 0


def test_payment_installment_from_another_entry(
    client, app, financial_records
):
    records = financial_records

    login_as(client, app, records["authorized_user_id"])

    response = client.post(
        payment_url(
            records["entry_id"],
            records["other_installment_id"],
        ),
        data={"payment_date": "2026-11-30"},
    )

    assert response.status_code == 302

    installment = get_installment(
        app, records["other_installment_id"]
    )

    assert installment.status == StatusFinancialInstallment.PENDING
    assert count_payments(app, records["other_installment_id"]) == 0


def test_payment_already_paid(
    client, app, financial_records
):
    records = financial_records

    with app.app_context():
        installment = db.session.get(
            FinancialInstallment,
            records["installment_id"],
        )
        installment.status = StatusFinancialInstallment.PAID
        db.session.commit()

    login_as(client, app, records["authorized_user_id"])

    response = client.post(
        payment_url(records["entry_id"], records["installment_id"]),
        data={"payment_date": "2026-11-30"},
    )

    assert response.status_code == 302
    assert count_payments(app, records["installment_id"]) == 0


def test_payment_duplicate_request(
    client, app, financial_records
):
    records = financial_records

    login_as(client, app, records["authorized_user_id"])

    url = payment_url(
        records["entry_id"],
        records["installment_id"],
    )

    client.post(url, data={"payment_date": "2026-11-30"})
    client.post(url, data={"payment_date": "2026-11-30"})

    assert count_payments(app, records["installment_id"]) == 1


def test_payment_without_authentication(
    client, financial_records
):
    records = financial_records

    response = client.post(
        payment_url(records["entry_id"], records["installment_id"]),
        data={"payment_date": "2026-11-30"},
    )

    assert response.status_code == 302


def test_payment_without_financial_permission(
    client, app, financial_records
):
    records = financial_records

    login_as(client, app, records["unauthorized_user_id"])

    response = client.post(
        payment_url(records["entry_id"], records["installment_id"]),
        data={"payment_date": "2026-11-30"},
    )

    assert response.status_code == 403
    assert count_payments(app, records["installment_id"]) == 0
