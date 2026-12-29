from decimal import Decimal, InvalidOperation

from app.extensions import db

from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import current_user

from app.models.financial_payment import FinancialPayment
from app.models.financial_installment import FinancialInstallment
from app.models.financial_entry import FinancialEntry, FinancialEntryType

from service.financial_layer import (create_financial_entry,
                                     update_financial_entry,
                                     delete_financial_entry,
                                     create_financial_payment)
from app.decorators import permission_required



financial_bp = Blueprint('financial', __name__, url_prefix='/financial')


@financial_bp.route('/', methods=['GET'])
@permission_required('financial.access')
def index():
    financial_entry_data = db.session.query(FinancialEntry).all()

    return render_template('financial/index.html',
                           financial_entry_data=financial_entry_data,)


@financial_bp.route('/<int:id>/info', methods=['GET'])
@permission_required('financial.access')
def info(id):
    financial_entry_data = db.session.get(FinancialEntry, id)

    if financial_entry_data is None:
        flash('Financial entry not found.', 'warning')
        return redirect(url_for('financial.index'))

    return render_template(
        'financial/info.html',
        financial_entry_data=financial_entry_data
    )


@financial_bp.route('/create_entry', methods=['GET', 'POST'])
@permission_required('financial.access')
def create_entry():
    if request.method == 'GET':
        return render_template('financial/create_entry.html')

    if request.method == 'POST':
        financial_entry_type = request.form.get('financial_entry_type', '').strip()
        financial_entry_total_amount = request.form.get('financial_entry_total_amount', '').strip()
        financial_entry_description = request.form.get('financial_entry_description', '').strip()

        try:
            financial_entry_type = FinancialEntryType(financial_entry_type)
            financial_entry_total_amount = Decimal(financial_entry_total_amount)

            financial_entry = FinancialEntry(
                type=financial_entry_type,
                created_by=current_user.id,
                total_amount=financial_entry_total_amount,
                description=financial_entry_description,
            )

        except (ValueError, InvalidOperation):
            flash('Please enter a valid financial entry type.')
            return render_template('financial/create_entry.html',)

        financial_installment_amounts = request.form.getlist('financial_installment_amount')
        financial_installment_due_dates = request.form.getlist('financial_installment_due_date')

        financial_installments = []

        if len(financial_installment_amounts) != len(financial_installment_due_dates):
            flash('The number of installment values and due dates must match.')
            return render_template('financial/create_entry.html')

        try:
            for amount, due_date in zip(
                financial_installment_amounts,
                financial_installment_due_dates
            ):

                financial_installment = FinancialInstallment(
                    amount=Decimal(amount),
                    due_date=datetime.strptime(due_date, "%Y-%m-%d").date()
                )

                financial_installments.append(financial_installment)

        except (ValueError, InvalidOperation):
            flash('Please enter a valid financial entry type.')
            return render_template('financial/create_entry.html', )

        if create_financial_entry(financial_entry, financial_installments):
            return redirect(url_for('financial.index'))
        else:
            flash('Please enter a valid financial entry type.')
            return render_template('financial/create_entry.html', )


@financial_bp.route('/<int:id>/update_entry', methods=['GET', 'POST'])
@permission_required('financial.access')
def update_entry(id):
    if request.method == 'GET':
        financial_entry_data = db.session.get(FinancialEntry, id)

        if financial_entry_data is None:
            flash('Please enter a valid financial entry type.')
            return redirect(url_for('financial.index'))

        financial_installment_data = financial_entry_data.financial_installments
        return render_template('financial/update_entry.html',
                               financial_entry_data=financial_entry_data,
                               financial_installment_data=financial_installment_data)

    if request.method == 'POST':

        financial_entry_data = db.session.get(FinancialEntry, id)

        if financial_entry_data is None:
            flash('Please enter a valid financial entry type.')
            return redirect(url_for('financial.index'))


        financial_entry_type = request.form.get('financial_entry_type', '').strip()
        financial_entry_total_amount = request.form.get('financial_entry_total_amount', '').strip()
        financial_entry_description = request.form.get('financial_entry_description', '').strip()

        try:
            financial_entry_type = FinancialEntryType(financial_entry_type)
            financial_entry_total_amount = Decimal(financial_entry_total_amount)
            financial_entry_description = str(financial_entry_description)

            financial_entry = FinancialEntry(
                id=financial_entry_data.id,
                type=financial_entry_type,
                total_amount=financial_entry_total_amount,
                description=financial_entry_description,
            )

        except (ValueError, InvalidOperation):
            flash('Please enter a valid financial entry type.')
            return redirect(url_for('financial.update_entry', id=id))

        financial_installment_amounts = request.form.getlist('financial_installment_amount')
        financial_installment_due_dates = request.form.getlist('financial_installment_due_date')

        financial_installments = []

        try:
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
            flash('Please enter a valid financial entry type.')
            return redirect(url_for('financial.update_entry', id=id))


        if update_financial_entry(financial_entry, financial_installments):
            return redirect(url_for('financial.index'))
        else:
            return redirect(url_for('financial.update_entry', id=id))


@financial_bp.route('/<int:id>/delete_entry', methods=['POST'])
@permission_required('financial.access')
def delete_entry(id):
    financial_entry_data = db.session.get(FinancialEntry, id)

    if financial_entry_data is None:
        flash('Não foi possivel localizar a entrada financeira.', 'danger')
        return redirect(url_for('financial.index'))

    delete_financial_entry(financial_entry_data)
    return redirect(url_for('financial.index'))


@financial_bp.route('/<int:entry_id>/installment/<int:installment_id>/payment', methods=['POST'])
@permission_required('financial.access')
def payment(entry_id, installment_id):

    financial_installment_data = db.session.get(FinancialInstallment, installment_id)

    if financial_installment_data is None:
        flash('Parcela não encontrada.', 'danger')
        return redirect(url_for('financial.info', id=entry_id))

    if financial_installment_data.financial_entry_id != entry_id:
        flash('Esta parcela não pertence a esta conta.', 'danger')
        return redirect(url_for('financial.info', id=entry_id))

    payment_date = request.form.get('payment_date', '').strip()

    try:
        payment_date = datetime.strptime(payment_date, "%Y-%m-%d").date()
    except ValueError:
        flash('Informe uma data de pagamento válida.', 'danger')
        return redirect(url_for('financial.info', id=entry_id))

    financial_payment = FinancialPayment(
        financial_installment=financial_installment_data,
        payment_date=payment_date,
        created_by=current_user.id,
    )

    if create_financial_payment(financial_payment):
        return redirect(url_for('financial.info', id=entry_id))
    return redirect(url_for('financial.info', id=entry_id))