import re
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import text

from app.extensions import db
from app.models.financial_entry import (
    FinancialEntry,
    FinancialEntryStatus,
    FinancialEntryType,
)
from app.models.financial_installment import (
    FinancialInstallment,
    StatusFinancialInstallment,
)
from app.models.operational_cost import (
    OperationalCost,
    OperationalCostCategory,
    OperationalCostSource,
    OperationalCostStatus,
)
from app.models.role import Role
from app.models.user import User


def add_cost(user_id, amount, day, source=OperationalCostSource.VEHICLE, ref=1,
             category=OperationalCostCategory.FUEL,
             status=OperationalCostStatus.ACTIVE):
    entry = FinancialEntry(type=FinancialEntryType.PAYABLE, created_by=user_id,
                           total_amount=Decimal(amount), description="custo",
                           status=FinancialEntryStatus.ACTIVE)
    refs = {OperationalCostSource.VEHICLE: {"vehicle_id": ref},
            OperationalCostSource.DELIVERY: {"delivery_id": ref}}.get(source, {})

    # Só no banco de testes: usa um veículo/entrega fictício, sem cadastrá-lo
    db.session.execute(text("SET FOREIGN_KEY_CHECKS=0"))
    db.session.add(OperationalCost(
        description="teste", amount=Decimal(amount), category=category,
        source=source, cost_date=day, status=status, created_by=user_id,
        financial_entry=entry, **refs))
    db.session.flush()
    db.session.execute(text("SET FOREIGN_KEY_CHECKS=1"))
    db.session.commit()


def login(app, role_name):
    with app.app_context():
        user = User(username=f"u_{role_name}", name=role_name,
                    email=f"{role_name}@test.com", password_hash="hash")
        user.roles.append(Role.query.filter_by(name=role_name).one())
        db.session.add(user)
        db.session.commit()
        user_id = user.id

    client = app.test_client()
    with client.session_transaction() as session:
        session["_user_id"] = str(user_id)
        session["_fresh"] = True
    return client


def cards(response):
    found = re.findall(
        r'card-label">([^<]+)</span>\s*<strong class="card-value">\s*([^<]+?)\s*</strong>',
        response.get_data(as_text=True))
    return dict(found)


def test_sem_login_nao_entra(app):
    assert app.test_client().get("/").status_code in (302, 401)


@pytest.mark.parametrize("role_name", ["ADMIN", "FINANCIAL"])
def test_filtro_mostra_os_valores_do_mes(app, role_name):
    client = login(app, role_name)

    with app.app_context():
        user = User.query.filter_by(username=f"u_{role_name}").one()
        for kind, amount, status in [
            (FinancialEntryType.RECEIVABLE, "150", StatusFinancialInstallment.PENDING),
            (FinancialEntryType.RECEIVABLE, "200", StatusFinancialInstallment.PAID),
            (FinancialEntryType.PAYABLE, "70", StatusFinancialInstallment.PENDING),
            (FinancialEntryType.PAYABLE, "40", StatusFinancialInstallment.PAID),
        ]:
            entry = FinancialEntry(type=kind, created_by=user.id,
                                   total_amount=Decimal(amount), description="teste",
                                   status=FinancialEntryStatus.ACTIVE)
            db.session.add(FinancialInstallment(
                financial_entry=entry, amount=Decimal(amount),
                status=status, due_date=date(2027, 3, 10)))
        db.session.commit()

    response = client.get("/?month=2027-03")
    values = cards(response)

    assert response.status_code == 200
    assert b'value="2027-03"' in response.data
    assert values["A receber"] == "R$ 150,00"
    assert values["Recebido"] == "R$ 200,00"
    assert values["A pagar"] == "R$ 70,00"
    assert values["Pago"] == "R$ 40,00"
    assert values["Saldo realizado (recebido − pago)"] == "R$ 160,00"
    assert values["Saldo previsto do mês"] == "R$ 240,00"


def test_tabelas_de_custos_aparecem(app):
    client = login(app, "ADMIN")

    with app.app_context():
        user = User.query.filter_by(username="u_ADMIN").one()
        add_cost(user.id, "321", date(2027, 3, 10), OperationalCostSource.VEHICLE)
        add_cost(user.id, "654", date(2027, 3, 10), OperationalCostSource.DELIVERY)

    page = client.get("/").get_data(as_text=True)

    assert "R$ 321,00" in page
    assert "R$ 654,00" in page


@pytest.mark.parametrize("query", ["", "?month=abc", "?month=2027-13", "?month=2027-03-01"])
def test_mes_invalido_usa_o_mes_atual(app, query):
    response = login(app, "ADMIN").get(f"/{query}")

    assert response.status_code == 200
    assert f'value="{date.today():%Y-%m}"'.encode() in response.data


def test_operator_nao_ve_o_financeiro(app):
    page = login(app, "OPERATOR").get("/").get_data(as_text=True)

    assert "Financeiro do mês" not in page
    assert "Maiores custos" not in page