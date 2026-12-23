from datetime import datetime
from decimal import Decimal, InvalidOperation

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import  current_user
from app.decorators import permission_required

from app.extensions import db

from app.models.operational_cost import (
    OperationalCost,
    OperationalCostCategory,
    OperationalCostSource,
    OperationalCostStatus,
)
from app.models.financial_installment import FinancialInstallment

from service.operational_cost_layer import (
    create_operational_cost,
    update_operational_cost,
    cancel_operational_cost,
)


operational_cost_bp = Blueprint('operational_cost', __name__, url_prefix='/operational_cost')

def _parse_optional_id(value: str):
    value = value.strip()

    if not value :
        return None

    return int(value)

@operational_cost_bp.route('/', methods=['GET'])
@permission_required('operational_cost.access')
def index():
    operational_cost_data = db.session.query(OperationalCost).all()
    return render_template('operational_cost/index.html', data=operational_cost_data)


@operational_cost_bp.route('/create', methods=['GET', 'POST'])
@permission_required('operational_cost.access')
def create():
    if request.method == 'GET':
        return render_template('operational_cost/create.html')

    elif request.method == 'POST':

        description = request.form.get('description', '').strip()
        amount = request.form.get('amount', '').strip()
        category = request.form.get('category', '').strip()
        source = request.form.get('source', '').strip()
        cost_date = request.form.get('cost_date', '').strip()
        delivery_id = request.form.get('delivery_id', '')
        vehicle_id = request.form.get('vehicle_id', '')
        driver_id = request.form.get('driver_id', '')
        due_date = request.form.get('due_date', '').strip()

        try:
            amount = Decimal(amount)
            category = OperationalCostCategory(category)
            source = OperationalCostSource(source)
            cost_date = datetime.strptime(cost_date, "%Y-%m-%d").date()
            created_by = current_user.id
            due_date = datetime.strptime(due_date, "%Y-%m-%d").date()
            delivery_id = _parse_optional_id(delivery_id)
            vehicle_id = _parse_optional_id(vehicle_id)
            driver_id = _parse_optional_id(driver_id)
        except (ValueError, InvalidOperation):
            flash('Verifique os dados informados. Há campos com valores inválidos.', 'danger')
            return render_template('operational_cost/create.html')

        operational_cost = OperationalCost(
            description=description,
            amount=amount,
            category=category,
            source=source,
            cost_date=cost_date,
            status=OperationalCostStatus.ACTIVE,
            created_by=created_by,
            delivery_id=delivery_id,
            vehicle_id=vehicle_id,
            driver_id=driver_id,
        )

        if create_operational_cost(operational_cost, due_date):
            return redirect(url_for('operational_cost.index'))
        else:
            db.session.rollback()
            return render_template('operational_cost/create.html')


@operational_cost_bp.route('/<int:operational_cost_id>/update', methods=['GET', 'POST'])
@permission_required('operational_cost.access')
def update(operational_cost_id: int):
    if request.method == 'GET':
        operational_cost_data = db.session.get(OperationalCost, operational_cost_id)

        if not operational_cost_data:
            flash('Custo operacional não encontrado.', 'danger')
            return redirect(url_for('operational_cost.index'))

        return render_template(
            'operational_cost/update.html',
            data=operational_cost_data,
            operational_cost_id=operational_cost_id
        )

    elif request.method == 'POST':

        operational_cost_data = db.session.get(OperationalCost, operational_cost_id)

        if not operational_cost_data:
            flash('Custo operacional não encontrado.', 'danger')
            return redirect(url_for('operational_cost.index'))

        description = request.form.get('description', '').strip()
        amount = request.form.get('amount', '').strip()
        category = request.form.get('category', '').strip()
        source = request.form.get('source', '').strip()
        cost_date = request.form.get('cost_date', '').strip()
        delivery_id = request.form.get('delivery_id', '').strip()
        vehicle_id = request.form.get('vehicle_id', '').strip()
        driver_id = request.form.get('driver_id', '').strip()

        try:
            amount = Decimal(amount)
            category = OperationalCostCategory(category)
            source = OperationalCostSource(source)
            cost_date = datetime.strptime(cost_date, "%Y-%m-%d").date()
            delivery_id = _parse_optional_id(delivery_id)
            vehicle_id = _parse_optional_id(vehicle_id)
            driver_id = _parse_optional_id(driver_id)
        except (ValueError, InvalidOperation):
            flash('Verifique os dados informados. Há campos com valores inválidos.', 'danger')
            return redirect(url_for('operational_cost.update', operational_cost_id=operational_cost_id))

        operational_cost_updated = OperationalCost(
            id=operational_cost_id,
            description=description,
            amount=amount,
            category=category,
            status=operational_cost_data.status,
            source=source,
            cost_date=cost_date,
            delivery_id=delivery_id,
            vehicle_id=vehicle_id,
            driver_id=driver_id,
            created_by=operational_cost_data.created_by,
        )

        financial_installments = []

        financial_installment_amounts = request.form.getlist('financial_installment_amounts')
        financial_installment_due_dates = request.form.getlist('financial_installments_due_dates')

        try:

            if len(financial_installment_amounts) != len(financial_installment_due_dates):
                flash('Verifique as parcelas: quantidade de valores e vencimentos incompatível.', 'danger')
                return redirect(
                    url_for('operational_cost.update', operational_cost_id=operational_cost_id)
                )

            for amount, due_date in zip(
                    financial_installment_amounts,
                    financial_installment_due_dates
            ):
                financial_installment = FinancialInstallment(
                    amount=Decimal(amount),
                    due_date=datetime.strptime(due_date, "%Y-%m-%d").date(),
                )

                financial_installments.append(financial_installment)

        except (ValueError, InvalidOperation):
            flash('Verifique os valores e as datas de vencimento das parcelas.', 'danger')
            return redirect(url_for('operational_cost.update', operational_cost_id=operational_cost_id))

        if update_operational_cost(operational_cost_updated, financial_installments):
            return redirect(url_for('operational_cost.index'))
        else:
            return redirect(url_for('operational_cost.update', operational_cost_id=operational_cost_id))


@operational_cost_bp.route('/<int:operational_cost_id>/cancel', methods=['POST'])
@permission_required('operational_cost.access')
def cancel(operational_cost_id: int):

    operational_cost_data = db.session.get(OperationalCost, operational_cost_id)

    if not operational_cost_data:
        flash('Custo operacional não encontrado.', 'danger')
        return redirect(url_for('operational_cost.index'))

    cancel_operational_cost(operational_cost_data)
    return redirect(url_for('operational_cost.index'))
