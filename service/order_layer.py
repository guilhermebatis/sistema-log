from app.models import OrderItem, OrderService, FinancialEntry, financial_installment
from sqlalchemy.exc import IntegrityError

from flask import flash
from app.extensions import db
from app.models.financial_entry import FinancialEntryType, FinancialEntryStatus
from app.models.financial_installment import FinancialInstallment
from app.models.order_service import OrderStatus
from flask_login import current_user
from datetime import datetime, timedelta
from service.financial_layer import create_financial_entry, StatusFinancialInstallment, update_financial_entry

def _validate_order_for_quotation(order):
    order_data = db.session.get(OrderService, order.id)

    if not order_data:
        flash('Ordem de serviço não encontrada.', 'danger')
        return False
    if order_data.price is None or order_data.price <= 0:
        flash('O valor da ordem de serviço deve ser maior que zero para realizar a cotação.', 'danger')
        return False
    if order_data.financial_entry:
        flash('Esta ordem de serviço já possui um lançamento financeiro.', 'danger')
        return False
    if order_data.status != OrderStatus.PENDING:
        flash('Somente ordens pendentes podem ser cotadas.', 'danger')
        return False

    order_items_data = order_data.order_items

    if not order_items_data:
        flash('Adicione pelo menos um item à ordem de serviço antes de realizar a cotação.', 'danger')
        return False

    return True

def quotation_order_service(order):
    order_data = db.session.get(OrderService, order.id)
    if not order_data:
        flash('Ordem de serviço não encontrada.', 'danger')
        return False

    if not _validate_order_for_quotation(order_data):
        return False

    try:
        financial_entry = FinancialEntry(
            type = FinancialEntryType.RECEIVABLE,
            created_by = current_user.id,
            total_amount = order_data.price,
            description = "Entrega",
            status = FinancialEntryStatus.ACTIVE,
            order_service = order_data,
        )

        financial_installment = FinancialInstallment(
            financial_entry = financial_entry,
            amount = financial_entry.total_amount,
            status = StatusFinancialInstallment.PENDING,
            due_date = datetime.today() + timedelta(days=30),
        )
        if create_financial_entry(financial_entry, [financial_installment], commit=False):
            order_data.status = OrderStatus.QUOTED
            db.session.commit()
            flash('Ordem de serviço cotada com sucesso!', 'success')
            return True
        else:
            db.session.rollback()
            flash('Erro ao realizar a criação da entrada financeira.', 'danger')
            return False
    except IntegrityError:
        db.session.rollback()
        flash('Erro ao realizar a cotação da ordem de serviço.', 'danger')
        return False


def _get_pending_order(order_service_id):
    order = db.session.get(OrderService, order_service_id)

    if not order:
        flash('Ordem de serviço não encontrada.', 'danger')
        return None

    if order.status != OrderStatus.PENDING:
        flash('Não é possível modificar uma ordem que já foi cotada.', 'danger')
        return None

    return order


def _validade_order_item(order_item: OrderItem):
    if not order_item.order_service_id:
        flash('Precisa do campo ordem de serviço', 'danger')
        return False
    if not order_item.quantity or order_item.quantity <= 0:
        flash('A quantidade deve ser positiva', 'danger')
        return False
    if order_item.weight is None or order_item.weight < 0:
        flash('O peso não pode ser negativo', 'danger')
        return False
    if order_item.cubage is None or order_item.cubage < 0:
        flash('A cubagem não pode ser negativo', 'danger')
        return False
    if order_item.price_item is None or order_item.price_item  < 0:
        flash('O preço do item não pode ser negativo', 'danger')
        return False
    return True


def create_order_item_service(order_item: OrderItem):
    if not _validade_order_item(order_item):
        return False

    order = _get_pending_order(order_item.order_service_id)

    if not order:
        flash('Não foi possivel localizar a entrega', 'danger')
        return False

    try:
        order_item.order = order
        db.session.add(order_item)
        order.calculate_totals()
        db.session.commit()
        flash('O item foi criado com sucesso', 'success')
        return True
    except IntegrityError:
        db.session.rollback()
        flash('Erro ao criar o item', 'danger')
        return False


def update_order_item_service(order_item: OrderItem):
    if not _validade_order_item(order_item):
        return False

    data = db.session.get(OrderItem, order_item.id)

    if not data:
        flash('Não foi possivel localizar o item da entrega', 'danger')
        return False

    order = _get_pending_order(data.order_service_id)

    if not order:
        flash('Não foi possivel localizar a entrega', 'danger')
        return False

    data.quantity = order_item.quantity
    data.description = order_item.description
    data.weight = order_item.weight
    data.cubage = order_item.cubage
    data.price_item = order_item.price_item

    try:
        order.calculate_totals()
        db.session.commit()
        flash('Item atualizado com sucesso', 'success')
        return True
    except IntegrityError:
        db.session.rollback()
        flash('Erro ao atualizar o item', 'danger')
        return False


def delete_order_item_service(order_item: OrderItem):
    data = db.session.get(OrderItem, order_item.id)

    if not data:
        flash('Não foi possivel localizar o item da entrega', 'danger')
        return False

    order = _get_pending_order(data.order_service_id)

    if not order:
        return False

    try:
        db.session.delete(data)
        order.calculate_totals()
        db.session.commit()
        flash('Item deletado com sucesso', 'success')
        return True
    except IntegrityError as e:
        db.session.rollback()
        print(f"Erro ao deletar item: {e.orig}")
        flash('Erro ao deletar o item', 'danger')
        return False


def _validate_order_service(order_service: OrderService):
    if not order_service.origin or not order_service.destination:
        flash('O campo origem e destino precisam ser preencidos', 'danger')
        return False
    if not order_service.distance or order_service.distance < 0:
        flash('A distançia precisa ser positiva', 'danger')
        return False
    if order_service.price is None or order_service.price < 0:
        flash('O preço precisa ser positivo ou zero', 'danger')
        return False
    if not order_service.status:
        order_service.status = OrderStatus.PENDING
    return True


def create_order_service(order_service: OrderService):
    if not _validate_order_service(order_service):
        return False

    order_service.status = OrderStatus.PENDING

    try:
        db.session.add(order_service)
        db.session.commit()
        flash('A ordem de serviço foi criado com sucesso', 'success')
        return True
    except IntegrityError:
        db.session.rollback()
        flash('Erro ao criar a ordem de serviço', 'danger')
        return False


def update_order_service(order_service: OrderService):

    data = db.session.get(OrderService, order_service.id)

    if not data:
        flash('Não foi possivel localizar a ordem de serviço', 'danger')
        return False
    if not _get_pending_order(data.id):
        return False

    if not _validate_order_service(order_service):
        return False

    data.client_id = order_service.client_id
    data.weight_total = order_service.weight_total
    data.cubage_total = order_service.cubage_total
    data.origin = order_service.origin
    data.destination = order_service.destination
    data.distance = order_service.distance
    data.price = order_service.price

    try:
        db.session.add(data)
        db.session.commit()
        flash('Ordem de serviço atualizado com sucesso', 'success')
        return True
    except IntegrityError as e:
        db.session.rollback()
        print(f"Erro de integridade: {e.orig}")
        flash('Erro ao atualizar a ordem de serviço', 'danger')
        return False


def delete_order_service(order_service: OrderService):

    data = db.session.get(OrderService, order_service.id)

    if not data:
        flash('Não foi possivel localizar a odem de serciço', 'danger')
        return False
    if not _get_pending_order(data.id):
        return False

    try:
        db.session.delete(data)
        db.session.commit()
        flash('Ordem de serviço deletada com sucesso', 'success')
        return True
    except IntegrityError:
        db.session.rollback()
        flash('Error ao deletar a ordem de serviço', 'danger')
        return False