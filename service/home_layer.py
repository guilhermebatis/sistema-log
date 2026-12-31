from datetime import date

from app.models.financial_installment import FinancialInstallment, StatusFinancialInstallment
from app.models.financial_entry import FinancialEntryStatus, FinancialEntryType, FinancialEntry
from app.models.delivery import Delivery, StatusDelivery
from app.models.order_service import OrderService
from app.models.client import Client
from app.models.vehicle import Vehicle
from app.models.operational_cost import OperationalCost, OperationalCostStatus
from app import db
from flask import flash
from sqlalchemy import select, func


def count_deliveries():
    stmt = select(func.count(Delivery.id))

    pending_deliveries = db.session.scalar(
        stmt.where(Delivery.status == StatusDelivery.PENDING))

    in_progress_deliveries = db.session.scalar(
        stmt.where(Delivery.status == StatusDelivery.IN_PROGRESS))

    completed_deliveries = db.session.scalar(
        stmt.where(Delivery.status == StatusDelivery.COMPLETED))

    fail_deliveries = db.session.scalar(
        stmt.where(Delivery.status == StatusDelivery.FAILED))

    return pending_deliveries, in_progress_deliveries, completed_deliveries, fail_deliveries


def count_orders():
    query = db.func.count(OrderService.id)

    data = db.session.scalar(db.select(query))

    return data


def count_clients():
    query = db.func.count(Client.id)

    data = db.session.scalar(db.select(query))

    return data


def count_vehicles():
    query = db.func.count(Vehicle.id)

    data = db.session.scalar(db.select(query))
    return data


def top_costs_by_vehicle(limit=5):
    total = func.sum(OperationalCost.amount).label("total")

    stmt = (
        select(OperationalCost.vehicle_id,
               OperationalCost.category,
               func.count(OperationalCost.id),
               total)
        .where(OperationalCost.vehicle_id.is_not(None))
        .where(OperationalCost.status == OperationalCostStatus.ACTIVE)
        .group_by(OperationalCost.vehicle_id, OperationalCost.category)
        .order_by(total.desc())
        .limit(limit)
    )

    return db.session.execute(stmt).all()


def top_costs_by_delivery(limit=5):

    total = func.sum(OperationalCost.amount).label("total")

    stmt = (
        select(OperationalCost.delivery_id,
               OperationalCost.category,
               func.count(OperationalCost.id),
               total
        )
        .where(OperationalCost.delivery_id.is_not(None))
        .where(OperationalCost.status == OperationalCostStatus.ACTIVE)
        .group_by(OperationalCost.delivery_id, OperationalCost.category)
        .order_by(total.desc())
        .limit(limit)
    )

    return db.session.execute(stmt).all()


def receivable_totals_in_month(year, month):

    if not year or not month or not (1 <= month <= 12):
        raise ValueError("Mês inválido.")

    start_date = date(year, month, 1)

    if month == 12:
        end_date = date(year + 1, 1, 1)
    else:
        end_date = date(year, month+1, 1)

    stmt = (
        select(func.coalesce(func.sum(FinancialInstallment.amount), 0))
        .join(FinancialInstallment.financial_entry)
        .where(
            FinancialInstallment.due_date >= start_date,
            FinancialInstallment.due_date < end_date,
            FinancialEntry.status == FinancialEntryStatus.ACTIVE,
            FinancialEntry.type == FinancialEntryType.RECEIVABLE,
        )
    )

    total_receivable = db.session.scalar(
        stmt.where(FinancialInstallment.status == StatusFinancialInstallment.PENDING)
    )
    total_received = db.session.scalar(
        stmt.where(FinancialInstallment.status == StatusFinancialInstallment.PAID)
    )

    return total_receivable, total_received


def payable_totals_in_month(year, month):
    if not year or not month or not (1 <= month <= 12):
        raise ValueError("Mês inválido.")

    start_date = date(year, month, 1)

    if month == 12:
        end_date = date(year + 1, 1, 1)
    else:
        end_date = date(year, month+1, 1)

    stmt = (
        select(func.coalesce(func.sum(FinancialInstallment.amount), 0))
        .join(FinancialInstallment.financial_entry)
        .where(
            FinancialInstallment.due_date >= start_date,
            FinancialInstallment.due_date < end_date,
            FinancialEntry.status == FinancialEntryStatus.ACTIVE,
            FinancialEntry.type == FinancialEntryType.PAYABLE,
        )
    )

    total_payable = db.session.scalar(
        stmt.where(FinancialInstallment.status == StatusFinancialInstallment.PENDING)
    )
    total_payabled = db.session.scalar(
        stmt.where(FinancialInstallment.status == StatusFinancialInstallment.PAID)
    )

    return total_payable, total_payabled


def get_dashboard_data(year, month):

    pending_deliveries, in_progress_deliveries, completed_deliveries, fail_deliveries = count_deliveries()

    orders = count_orders()
    clients = count_clients()
    vehicles = count_vehicles()
    costs_by_delivery = top_costs_by_delivery()
    costs_by_vehicle = top_costs_by_vehicle()
    total_receivable, total_received = receivable_totals_in_month(year, month)
    total_payable, total_payabled = payable_totals_in_month(year, month)


    return {'pending_deliveries': pending_deliveries,
            'in_progress_deliveries': in_progress_deliveries,
            'completed_deliveries': completed_deliveries,
            'fail_deliveries': fail_deliveries,
            'orders': orders,
            'clients': clients,
            'vehicles': vehicles,
            'total_receivable': total_receivable,
            'total_received': total_received,
            'total_payable': total_payable,
            'total_payabled': total_payabled,
            'selected_month': f"{year}-{month:02d}",
            'costs_by_delivery': costs_by_delivery,
            'costs_by_vehicle': costs_by_vehicle
            }
