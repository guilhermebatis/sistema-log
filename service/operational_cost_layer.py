from sqlalchemy.exc import IntegrityError

from flask import flash

from app.models import *
from app.extensions import db
from app.models.financial_entry import FinancialEntryType, FinancialEntryStatus
from app.models.financial_installment import StatusFinancialInstallment
from app.models.operational_cost import OperationalCostSource, OperationalCostStatus
from service.financial_layer import create_financial_entry, update_financial_entry


def _validate_operational_cost(operational_cost: OperationalCost):
    if operational_cost.description is None or not operational_cost.description.strip():
        flash('Informe a descrição do custo operacional.', 'danger')
        return False

    if operational_cost.amount is None or operational_cost.amount <= 0:
        flash('O valor do custo operacional deve ser maior que zero.', 'danger')
        return False

    if operational_cost.category is None:
        flash('Selecione uma categoria para o custo operacional.', 'danger')
        return False

    if operational_cost.source is None:
        flash('Selecione a origem do custo operacional.', 'danger')
        return False

    if operational_cost.cost_date is None:
        flash('Informe a data em que o custo ocorreu.', 'danger')
        return False

    if operational_cost.status is None:
        flash('O status do custo operacional é obrigatório.', 'danger')
        return False

    if operational_cost.created_by is None:
        flash('Não foi possível identificar o usuário responsável pelo custo.', 'danger')
        return False

    if not _validate_operational_cost_source(operational_cost):
        return False

    return True


def _validate_operational_cost_source(operational_cost: OperationalCost):
    if operational_cost.source == OperationalCostSource.DELIVERY:

        if operational_cost.delivery_id is None:
            flash('Informe a entrega vinculada ao custo.', 'danger')
            return False

        if operational_cost.vehicle_id is not None or operational_cost.driver_id is not None:
            flash(
                'Custos vinculados a uma entrega não podem ter veículo ou motorista vinculados diretamente.',
                'danger'
            )
            return False

    elif operational_cost.source == OperationalCostSource.VEHICLE:

        if operational_cost.vehicle_id is None:
            flash('Informe o veículo vinculado ao custo.', 'danger')
            return False

        if operational_cost.driver_id is not None or operational_cost.delivery_id is not None:
            flash(
                'Custos vinculados a um veículo não podem ter entrega ou motorista vinculados.',
                'danger'
            )
            return False

    elif operational_cost.source == OperationalCostSource.DRIVER:

        if operational_cost.driver_id is None:
            flash('Informe o motorista vinculado ao custo.', 'danger')
            return False

        if operational_cost.delivery_id is not None or operational_cost.vehicle_id is not None:
            flash(
                'Custos vinculados a um motorista não podem ter entrega ou veículo vinculados.',
                'danger'
            )
            return False

    elif operational_cost.source == OperationalCostSource.GENERAL:

        if (
                operational_cost.driver_id is not None
                or operational_cost.delivery_id is not None
                or operational_cost.vehicle_id is not None
        ):
            flash(
                'Custos gerais não podem possuir vínculos com entrega, veículo ou motorista.',
                'danger'
            )
            return False

    else:
        flash('A origem informada para o custo operacional é inválida.', 'danger')
        return False

    return True


def _validate_operational_cost_update(
        new_operational_cost,
        stored_operational_cost
):
    if not stored_operational_cost.financial_entry:
        flash(
            'Não foi encontrada a conta financeira vinculada a este custo.',
            'danger'
        )
        return False

    if new_operational_cost.status != stored_operational_cost.status:
        flash(
            'O status não pode ser alterado durante a atualização. Utilize a operação de cancelamento.',
            'danger'
        )
        return False

    financial_installments = stored_operational_cost.financial_entry.financial_installments

    if not financial_installments:
        flash(
            'Não foram encontradas parcelas financeiras vinculadas a este custo.',
            'danger'
        )
        return False

    has_paid_installment = any(
        installment.status == StatusFinancialInstallment.PAID
        for installment in financial_installments
    )

    if has_paid_installment:

        if stored_operational_cost.amount != new_operational_cost.amount:
            flash(
                'Não é possível alterar o valor do custo porque já existe uma parcela paga.',
                'danger'
            )
            return False

        if stored_operational_cost.source != new_operational_cost.source:
            flash(
                'Não é possível alterar a origem do custo porque já existe uma parcela paga.',
                'danger'
            )
            return False

        if stored_operational_cost.vehicle_id != new_operational_cost.vehicle_id:
            flash(
                'Não é possível alterar o veículo vinculado porque já existe uma parcela paga.',
                'danger'
            )
            return False

        if stored_operational_cost.delivery_id != new_operational_cost.delivery_id:
            flash(
                'Não é possível alterar a entrega vinculada porque já existe uma parcela paga.',
                'danger'
            )
            return False

        if stored_operational_cost.driver_id != new_operational_cost.driver_id:
            flash(
                'Não é possível alterar o motorista vinculado porque já existe uma parcela paga.',
                'danger'
            )
            return False

    return True


def _create_financial_entry(operational_cost: OperationalCost, due_date):
    financial_entry = FinancialEntry(
        type=FinancialEntryType.PAYABLE,
        created_by=operational_cost.created_by,
        total_amount=operational_cost.amount,
        description=operational_cost.description,
    )

    financial_installment = FinancialInstallment(
        financial_entry=financial_entry,
        amount=operational_cost.amount,
        status=StatusFinancialInstallment.PENDING,
        due_date=due_date,
    )

    if not create_financial_entry(
            financial_entry,
            [financial_installment],
            commit=False
    ):
        return False

    operational_cost.financial_entry = financial_entry

    return True


def _update_financial_entry(
        stored_operational_cost,
        new_operational_cost,
        financial_installments
):
    financial_entry_data = stored_operational_cost.financial_entry

    if not financial_entry_data:
        flash(
            'Não foi encontrada a conta financeira vinculada ao custo.',
            'danger'
        )
        return False

    financial_entry_data.total_amount = new_operational_cost.amount
    financial_entry_data.description = new_operational_cost.description

    if update_financial_entry(
            financial_entry_data,
            financial_installments,
            commit=False
    ):
        return True

    db.session.rollback()
    return False


def create_operational_cost(
        operational_cost: OperationalCost,
        due_date
):
    if not _validate_operational_cost(operational_cost):
        return False

    if not _create_financial_entry(operational_cost, due_date):
        return False

    try:
        db.session.add(operational_cost)
        db.session.commit()

        flash('Custo operacional cadastrado com sucesso.', 'success')
        return True

    except IntegrityError:
        db.session.rollback()

        flash(
            'Não foi possível cadastrar o custo operacional. Verifique os dados informados.',
            'danger'
        )
        return False


def update_operational_cost(
        operational_cost: OperationalCost,
        financial_installments: list[FinancialInstallment]
):
    operational_cost_data = db.session.get(
        OperationalCost,
        operational_cost.id
    )

    if not operational_cost_data:
        flash('Custo operacional não encontrado.', 'danger')
        return False

    if not _validate_operational_cost(operational_cost):
        return False

    if not _validate_operational_cost_update(
            operational_cost,
            operational_cost_data
    ):
        return False

    if not _update_financial_entry(
            operational_cost_data,
            operational_cost,
            financial_installments
    ):
        return False

    operational_cost_data.description = operational_cost.description
    operational_cost_data.amount = operational_cost.amount
    operational_cost_data.category = operational_cost.category
    operational_cost_data.source = operational_cost.source
    operational_cost_data.cost_date = operational_cost.cost_date
    operational_cost_data.delivery_id = operational_cost.delivery_id
    operational_cost_data.vehicle_id = operational_cost.vehicle_id
    operational_cost_data.driver_id = operational_cost.driver_id

    try:
        db.session.commit()

        flash('Custo operacional atualizado com sucesso.', 'success')
        return True

    except IntegrityError:
        db.session.rollback()

        flash(
            'Não foi possível atualizar o custo operacional. Verifique os dados informados.',
            'danger'
        )
        return False


def cancel_operational_cost(operational_cost: OperationalCost):
    operational_cost_data = db.session.get(
        OperationalCost,
        operational_cost.id
    )

    if not operational_cost_data:
        flash('Custo operacional não encontrado.', 'danger')
        return False

    financial_entry = operational_cost_data.financial_entry

    if not financial_entry:
        flash(
            'Não foi encontrada a conta financeira vinculada a este custo.',
            'danger'
        )
        return False

    if operational_cost_data.status == OperationalCostStatus.CANCELLED:
        flash('Este custo operacional já está cancelado.', 'warning')
        return False

    if financial_entry.status == FinancialEntryStatus.CANCELLED:
        flash('A conta financeira vinculada já está cancelada.', 'warning')
        return False

    financial_installments = financial_entry.financial_installments

    for installment in financial_installments:

        if installment.status == StatusFinancialInstallment.PAID:
            flash(
                'Não é possível cancelar este custo porque existe uma parcela financeira paga.',
                'danger'
            )
            return False

    try:
        operational_cost_data.status = OperationalCostStatus.CANCELLED
        financial_entry.status = FinancialEntryStatus.CANCELLED

        db.session.commit()

        flash('Custo operacional cancelado com sucesso.', 'success')
        return True

    except IntegrityError:
        db.session.rollback()

        flash(
            'Não foi possível cancelar o custo operacional.',
            'danger'
        )
        return False
