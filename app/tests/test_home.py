from datetime import date
from decimal import Decimal

import pytest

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
from app.models.user import User
from service import home_layer

PENDING = StatusFinancialInstallment.PENDING
PAID = StatusFinancialInstallment.PAID
RECEIVABLE = FinancialEntryType.RECEIVABLE
PAYABLE = FinancialEntryType.PAYABLE

FUNCTIONS = [
    (home_layer.receivable_totals_in_month, RECEIVABLE, PAYABLE),
    (home_layer.payable_totals_in_month, PAYABLE, RECEIVABLE),
]


@pytest.fixture
def ctx(app):
    with app.app_context():
        yield


@pytest.fixture
def add_installment(ctx):
    user = User(username="home_user", name="Home", email="home@test.com",
                password_hash="hash")
    db.session.add(user)
    db.session.commit()

    def add(entry_type, amount, due, status=PENDING,
            entry_status=FinancialEntryStatus.ACTIVE):
        entry = FinancialEntry(type=entry_type, created_by=user.id,
                               total_amount=Decimal(amount),
                               description="teste", status=entry_status)
        db.session.add(FinancialInstallment(
            financial_entry=entry, amount=Decimal(amount),
            status=status, due_date=due))
        db.session.commit()

    return add


@pytest.mark.parametrize("function, kind, other", FUNCTIONS)
def test_mes_vazio_devolve_zero(ctx, function, kind, other):
    assert function(2027, 3) == (0, 0)


@pytest.mark.parametrize("function, kind, other", FUNCTIONS)
def test_separa_pendente_de_pago(add_installment, function, kind, other):
    add_installment(kind, "100", date(2027, 3, 1))
    add_installment(kind, "50", date(2027, 3, 31))
    add_installment(kind, "200", date(2027, 3, 15), status=PAID)

    assert function(2027, 3) == (Decimal("150"), Decimal("200"))


@pytest.mark.parametrize("function, kind, other", FUNCTIONS)
def test_ignora_outro_mes_outro_tipo_e_inativo(add_installment, function, kind, other):
    inactive = next(s for s in FinancialEntryStatus
                    if s != FinancialEntryStatus.ACTIVE)
    add_installment(kind, "1", date(2027, 2, 28))
    add_installment(kind, "2", date(2027, 4, 1))
    add_installment(other, "4", date(2027, 3, 10))
    add_installment(kind, "8", date(2027, 3, 10), entry_status=inactive)

    assert function(2027, 3) == (0, 0)


@pytest.mark.parametrize("function, kind, other", FUNCTIONS)
def test_dezembro_vira_o_ano(add_installment, function, kind, other):
    add_installment(kind, "10", date(2027, 12, 31))
    add_installment(kind, "20", date(2028, 1, 1))

    assert function(2027, 12) == (Decimal("10"), 0)


@pytest.mark.parametrize("function, kind, other", FUNCTIONS)
@pytest.mark.parametrize("year, month", [(2027, 0), (2027, 13), (0, 1), (2027, None)])
def test_periodo_invalido(ctx, function, kind, other, year, month):
    with pytest.raises(ValueError):
        function(year, month)


@pytest.mark.parametrize("function", [
    home_layer.count_pending_deliveries,
    home_layer.count_in_progress_deliveries,
    home_layer.count_completed_deliveries,
    home_layer.count_orders,
    home_layer.count_clients,
    home_layer.count_vehicles,
])
def test_contagens_com_banco_vazio(ctx, function):
    assert function() == 0


def test_dashboard_entrega_cada_valor_na_chave_certa(ctx, monkeypatch):
    counts = {
        "count_pending_deliveries": 1,
        "count_in_progress_deliveries": 2,
        "count_completed_deliveries": 3,
        "count_orders": 4,
        "count_clients": 5,
        "count_vehicles": 6,
    }
    for name, value in counts.items():
        monkeypatch.setattr(home_layer, name, lambda value=value: value)
    monkeypatch.setattr(home_layer, "receivable_totals_in_month", lambda y, m: (7, 8))
    monkeypatch.setattr(home_layer, "payable_totals_in_month", lambda y, m: (9, 10))

    assert home_layer.get_dashboard_data(2027, 3) == {
        "pending_deliveries": 1,
        "in_progress_deliveries": 2,
        "completed_deliveries": 3,
        "orders": 4,
        "clients": 5,
        "vehicles": 6,
        "total_receivable": 7,
        "total_received": 8,
        "total_payable": 9,
        "total_payabled": 10,
        "selected_month": "2027-03",
    }