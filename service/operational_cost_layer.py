from sqlalchemy.exc import IntegrityError

from app.models import *
from flask import flash
from app.extensions import db
from app.models.financial_entry import FinancialEntryType
from app.models.financial_installment import StatusFinancialInstallment
from app.models.operational_cost import OperationalCostSource
from service.financial_layer import create_financial_entry


def _validate_operational_cost_create(operational_cost: OperationalCost, due_date):

    if due_date is None:
        flash('A data do custo e obrigatorio', 'danger')
        return False
    if operational_cost.description is None or operational_cost.description.strip() == "":
        flash('A descrição e obrigatoria', 'danger')
        return False
    if operational_cost.amount is None or operational_cost.amount <= 0:
        flash('O valor e obrigatorio', 'danger')
        return False
    if operational_cost.category is None:
        flash('O categoria e obrigatorio', 'danger')
        return False
    if operational_cost.source is None:
        flash('A origem e obrigatorio', 'danger')
        return False
    if operational_cost.cost_date is None:
        flash('A data do custo e obrigatorio', 'danger')
        return False
    if operational_cost.status is None:
        flash('A status do custo e obrigatorio', 'danger')
        return False
    if operational_cost.created_by is None:
        flash('O usuario que criou e obrigatorio', 'danger')
        return False
    if not _validate_operational_cost_source(operational_cost):
        return False
    return True


def _validate_operational_cost_source(operational_cost: OperationalCost):
    if operational_cost.source == OperationalCostSource.DELIVERY:
        if operational_cost.delivery_id is None:
            flash('Uma entrega deve ser informada.', 'danger')
            return False
        if operational_cost.vehicle_id is not None or operational_cost.driver_id is not None:
            flash('Custos de entrega não podem ter veículo ou motorista vinculados diretamente.', 'danger')
            return False

    elif operational_cost.source == OperationalCostSource.VEHICLE:
        if operational_cost.vehicle_id is None:
            flash('Um veículo deve ser informado.', 'danger')
            return False
        if operational_cost.driver_id is not None or operational_cost.delivery_id is not None:
            flash('Origem veículo não permite entrega ou motorista vinculados.', 'danger')
            return False

    elif operational_cost.source == OperationalCostSource.DRIVER:
        if operational_cost.driver_id is None:
            flash('Um motorista deve ser informado.','danger')
            return False
        if operational_cost.delivery_id is not None or operational_cost.vehicle_id is not None:
            flash('	Origem motorista não permite entrega ou veículo vinculados.', 'danger')
            return False

    elif operational_cost.source == OperationalCostSource.GENERAL:
        if (operational_cost.driver_id is not None or
            operational_cost.delivery_id is not None or
            operational_cost.vehicle_id is not None):
            flash('	Custos gerais não podem possuir vínculos com entrega, veículo ou motorista.', 'danger')
            return False
    else:
        flash('	Origem do custo operacional inválida.', 'danger')
        return False

    return True


def _create_financial_entry(operational_cost: OperationalCost, due_date):
    financial_entry = FinancialEntry(
        type = FinancialEntryType.PAYABLE,
        created_by = operational_cost.created_by,
        total_amount = operational_cost.amount,
        description = operational_cost.description,
    )

    financial_installments = FinancialInstallment(
        financial_entry=financial_entry,
        amount = operational_cost.amount,
        status = StatusFinancialInstallment.PENDING,
        due_date = due_date,
    )



    if not create_financial_entry(financial_entry, [financial_installments], commit=False):
        return False

    operational_cost.financial_entry = financial_entry
    return True


def create_operational_cost(operational_cost: OperationalCost, due_date):

    if not _validate_operational_cost_create(operational_cost, due_date):
        return False

    if not _create_financial_entry(operational_cost, due_date):
        return False

    try:
        db.session.add(operational_cost)
        db.session.commit()
        flash('A operacao foi criada com sucesso', 'success')
        return True
    except IntegrityError:
        db.session.rollback()
        flash('Erro ao criar o operacao', 'danger')
        return False