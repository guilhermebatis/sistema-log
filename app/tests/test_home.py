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
from app.models.user import User
from service import home_layer

PENDING = StatusFinancialInstallment.PENDING
PAID = StatusFinancialInstallment.PAID
RECEIVABLE = FinancialEntryType.RECEIVABLE
PAYABLE = FinancialEntryType.PAYABLE
VEHICLE = OperationalCostSource.VEHICLE
DELIVERY = OperationalCostSource.DELIVERY
FUEL = OperationalCostCategory.FUEL
TOLL = OperationalCostCategory.TOLL

FUNCTIONS = [
    (home_layer.receivable_totals_in_month, RECEIVABLE, PAYABLE),
    (home_layer.payable_totals_in_month, PAYABLE, RECEIVABLE),
]
COSTS = [
    (home_layer.top_costs_by_vehicle, VEHICLE, DELIVERY),
    (home_layer.top_costs_by_delivery, DELIVERY, VEHICLE),
]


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


def rows(result):
    return [tuple(row) for row in result]


@pytest.fixture
def ctx(app):
    with app.app_context():
        yield


@pytest.fixture
def user_id(ctx):
    user = User(username="home_user", name="Home", email="home@test.com",
                password_hash="hash")
    db.session.add(user)
    db.session.commit()
    return user.id


@pytest.fixture
def add_installment(user_id):
    def add(entry_type, amount, due, status=PENDING,
            entry_status=FinancialEntryStatus.ACTIVE):
        entry = FinancialEntry(type=entry_type, created_by=user_id,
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


@pytest.mark.parametrize("function, source, other", COSTS)
def test_custos_vazios(ctx, function, source, other):
    assert function() == []


@pytest.mark.parametrize("function, source, other", COSTS)
def test_custos_agrupa_e_ordena(user_id, function, source, other):
    add_cost(user_id, "30", date(2027, 3, 1), source, ref=1)
    add_cost(user_id, "20", date(2027, 3, 31), source, ref=1)
    add_cost(user_id, "200", date(2027, 3, 10), source, ref=2, category=TOLL)

    assert rows(function()) == [
        (2, TOLL, 1, Decimal("200")),
        (1, FUEL, 2, Decimal("50")),
    ]


@pytest.mark.parametrize("function, source, other", COSTS)
def test_custos_ignora_outra_origem(user_id, function, source, other):
    add_cost(user_id, "8", date(2027, 3, 10), other)
    add_cost(user_id, "16", date(2027, 3, 10), OperationalCostSource.GENERAL)

    assert function() == []


@pytest.mark.parametrize("function, source, other", COSTS)
def test_custos_ignora_cancelado(user_id, function, source, other):
    add_cost(user_id, "4", date(2027, 3, 10), source,
             status=OperationalCostStatus.CANCELLED)

    assert function() == []


@pytest.mark.parametrize("function, source, other", COSTS)
def test_custos_respeita_o_limite(user_id, function, source, other):
    for ref in range(1, 7):
        add_cost(user_id, str(ref * 10), date(2027, 3, 10), source, ref=ref)

    assert [row[0] for row in function()] == [6, 5, 4, 3, 2]
    assert len(function(limit=2)) == 2


@pytest.mark.parametrize("function", [
    home_layer.count_orders,
    home_layer.count_clients,
    home_layer.count_vehicles,
])
def test_contagens_com_banco_vazio(ctx, function):
    assert function() == 0


def test_entregas_com_banco_vazio(ctx):
    assert home_layer.count_deliveries() == (0, 0, 0, 0)


def test_dashboard_entrega_cada_valor_na_chave_certa(ctx, monkeypatch):
    fakes = {
        "count_orders": lambda: 4,
        "count_clients": lambda: 5,
        "count_vehicles": lambda: 6,
        "count_deliveries": lambda: (1, 2, 3, 11),
        "receivable_totals_in_month": lambda y, m: (7, 8),
        "payable_totals_in_month": lambda y, m: (9, 10),
        "top_costs_by_delivery": lambda: "entrega",
        "top_costs_by_vehicle": lambda: "veiculo",
    }
    for name, fake in fakes.items():
        monkeypatch.setattr(home_layer, name, fake)

    assert home_layer.get_dashboard_data(2027, 3) == {
        "pending_deliveries": 1,
        "in_progress_deliveries": 2,
        "completed_deliveries": 3,
        "fail_deliveries": 11,
        "orders": 4,
        "clients": 5,
        "vehicles": 6,
        "total_receivable": 7,
        "total_received": 8,
        "total_payable": 9,
        "total_payabled": 10,
        "selected_month": "2027-03",
        "costs_by_delivery": "entrega",
        "costs_by_vehicle": "veiculo",
    }