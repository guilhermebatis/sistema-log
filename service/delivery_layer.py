from sqlalchemy.exc import IntegrityError

from flask import flash
from app.models.delivery import StatusDelivery
from app.models import DeliveryItem, Delivery, OrderService, Driver, Vehicle
from app.models import OrderItem
from sqlalchemy import func, select
from app.extensions import db
from app.models.driver import DriverStatus
from app.models.vehicle import VehicleStatus
from decimal import Decimal


def _calculate_delivery_item_totals(delivery_item: DeliveryItem):

    order_item = db.session.get(
        OrderItem,
        delivery_item.order_item_id
    )

    if order_item is None:
        flash('Item da ordem não encontrado.', 'danger')
        return False

    if order_item.weight is None or order_item.cubage is None:
        flash('O item da ordem não possui peso ou cubagem definidos.', 'danger')
        return False

    delivery_item.calculate_totals(order_item)

    return True


def _validate_delivery_item(delivery_item: DeliveryItem):
    if delivery_item.order_item_id is None:
        flash('Não foi possivel criar o item da entrega, a precisa do item', 'danger')
        return False
    if delivery_item.delivery_id is None:
        flash('Não foi possivel criar o item da entrega, a precisa da entrega', 'danger')
        return False
    if not delivery_item.quantity or delivery_item.quantity <= 0:
        flash('Não foi possivel criar o item da entrega, a quantidade precisa ser positiva', 'danger')
        return False
    return True


def _validate_delivery_item_relations_and_limits(delivery_item: DeliveryItem):
    ordem_item_data = db.session.execute(
        select(
            OrderItem.quantity,
            OrderItem.weight,
            OrderItem.cubage,
            OrderItem.order_service_id,
        ).where(
            OrderItem.id == delivery_item.order_item_id
        )
    ).one_or_none()

    if ordem_item_data is None:
        flash('Item do pedido não encontrado', 'danger')
        return False

    delivery_data = db.session.execute(
        select(Delivery.status,
               Delivery.order_service_id)
        .where(Delivery.id == delivery_item.delivery_id)
    ).one_or_none()

    if delivery_data is None:
        flash('Não foi possivel criar o item da entrega, Entrega não localizada', 'danger')
        return False

    if delivery_data.status in (
            StatusDelivery.CANCELLED,
            StatusDelivery.COMPLETED,
            StatusDelivery.FAILED,
    ):
        flash('Não foi possivel criar o item da entrega,'
              ' a entrega ja foi concluida ou cancelada', 'danger')
        return False

    if delivery_data.order_service_id != ordem_item_data.order_service_id:
        flash('Não foi possivel criar o item da entrega, a ordem de serviço e diferente', 'danger')
        return False

    query = (select(
            func.coalesce(func.sum(DeliveryItem.quantity), 0).label('quantity'),
            func.coalesce(func.sum(DeliveryItem.cubage), 0).label('cubage'),
            func.coalesce(func.sum(DeliveryItem.weight), 0).label('weight'),
        )
        .join(
            Delivery,
            Delivery.id == DeliveryItem.delivery_id,
        )
        .where(
            DeliveryItem.order_item_id == delivery_item.order_item_id,
            Delivery.status.notin_([
                StatusDelivery.CANCELLED,
                StatusDelivery.FAILED,
            ])
        ))

    if delivery_item.id is not None:
        query = query.where(
            DeliveryItem.id != delivery_item.id
        )

    total_order_item_data = db.session.execute(query).one()

    # Limites máximos permitidos pelo item da ordem
    max_weight = (
            Decimal(str(ordem_item_data.weight or 0))
            * ordem_item_data.quantity
    )

    max_cubage = (
            Decimal(str(ordem_item_data.cubage or 0))
            * ordem_item_data.quantity
    )

    # Normaliza os valores para Decimal
    delivery_weight = Decimal(str(delivery_item.weight or 0))
    delivery_cubage = Decimal(str(delivery_item.cubage or 0))

    total_weight = Decimal(str(total_order_item_data.weight or 0))
    total_cubage = Decimal(str(total_order_item_data.cubage or 0))

    # Validação de quantidade
    if (
            delivery_item.quantity + total_order_item_data.quantity
    ) > ordem_item_data.quantity:
        flash('A quantidade ultrapassa a quantidade solicitada.', 'danger')
        return False

    # Validação de peso
    if delivery_weight + total_weight > max_weight:
        flash('O peso ultrapassa o peso solicitado.', 'danger')
        return False

    # Validação de cubagem
    if delivery_cubage + total_cubage > max_cubage:
        flash('A cubagem ultrapassa a cubagem solicitada.', 'danger')
        return False

    return True


def create_delivery_item_service(delivery_item: DeliveryItem):

    if not _validate_delivery_item(delivery_item):
        return False

    if not _calculate_delivery_item_totals(delivery_item):
        return False

    if not _validate_delivery_item_relations_and_limits(delivery_item):
        return False

    try:
        db.session.add(delivery_item)
        db.session.commit()
        flash('Item da entrega criado com sucesso', 'success')
        return True
    except IntegrityError:
        db.session.rollback()
        flash('Error ao criar o item da entrega', 'danger')
        return False


def update_delivery_item_service(delivery_item: DeliveryItem):

    data = db.session.get(DeliveryItem, delivery_item.id)

    if not data:
        flash('Erro ao localizar o item da entrega', 'danger')
        return False

    if not _validate_delivery_item(delivery_item):
        return False

    if not _calculate_delivery_item_totals(delivery_item):
        return False

    if not _validate_delivery_item_relations_and_limits(delivery_item):
        return False

    data.order_item_id = delivery_item.order_item_id
    data.delivery_id = delivery_item.delivery_id
    data.weight = delivery_item.weight
    data.quantity = delivery_item.quantity
    data.cubage = delivery_item.cubage

    try:
        db.session.commit()
        flash('Item da entrega atualizado com sucesso', 'success')
        return True
    except IntegrityError:
        db.session.rollback()
        flash('Error ao atualizar o item da entrega', 'danger')
        return False


def delete_delivery_item_service(delivery_item: DeliveryItem):

    data = db.session.get(DeliveryItem, delivery_item.id)
    if not data:
        flash('Erro ao localizar o item da entrega', 'danger')
        return False

    try:
        db.session.delete(data)
        db.session.commit()
        flash('Item da entrega deletado com sucesso', 'success')
        return True
    except IntegrityError:
        db.session.rollback()
        flash('Error ao deletar o item da entrega', 'danger')
        return False


def _validade_delivery_service(delivery: Delivery):

    order_service_data = db.session.get(OrderService, delivery.order_service_id)

    if order_service_data is None:
        flash('Não foi possivel criar a entrega, precisa da ordem de serviço', 'danger')
        return False
    if delivery.status is None or delivery.status == '':
        delivery.status = StatusDelivery.PENDING

    # MOTORISTA
    if delivery.driver_id is not None:

        driver = db.session.get(Driver, delivery.driver_id)

        if not driver:
            flash('Não foi possivel localizar o motorista')
            return False
        if driver.status == DriverStatus.UNAVAILABLE:
            flash('O motorista não esta disponivel', 'danger')
            return False
        if driver.status == DriverStatus.IN_ROUTE:
            flash('O motorista esta em rota de entrega', 'danger')
            return False

    #VEICULO
    if delivery.vehicle_id is not None:

        vehicle = db.session.get(Vehicle, delivery.vehicle_id)

        if not vehicle:
            flash('Não foi possivel localizar o veiculo')
            return False
        if vehicle.status == VehicleStatus.UNAVAILABLE:
            flash('O veiculo não esta disponivel', 'danger')
            return False
        if vehicle.status == VehicleStatus.MAINTENANCE:
            flash('O veiculo esta em manutenção', 'danger')
            return False

    return True


def create_delivery_service(delivery: Delivery):

    if not _validade_delivery_service(delivery):
        return False

    try:
        db.session.add(delivery)
        db.session.commit()
        flash('entrega criado com sucesso', 'success')
        return True
    except IntegrityError:
        db.session.rollback()
        flash('Error ao criar a entrega', 'danger')
        return False


def update_delivery_service(delivery: Delivery):

    data = db.session.get(Delivery, delivery.id)
    if not data:
        flash('Não foi possivel localizar a entrega', 'danger')
        return False

    if not _validade_delivery_service(delivery):
        return False

    data.order_service_id = delivery.order_service_id
    data.driver_id = delivery.driver_id
    data.vehicle_id = delivery.vehicle_id

    try:
        db.session.commit()
        flash('Entrega atualizada com sucesso', 'success')
        return True
    except IntegrityError:
        db.session.rollback()
        flash('Error ao atualizar o entrega', 'danger')
        return False


def delete_delivery_service(delivery: Delivery):

    data = db.session.get(Delivery, delivery.id)

    if not data:
        flash('Não foi possivel localizar a entrega', 'danger')
        return False

    try:
        db.session.delete(data)
        db.session.commit()
        flash('Entrega deletada com sucesso', 'success')
        return True
    except IntegrityError:
        db.session.rollback()
        flash('Error ao deletar o entrega', 'danger')
        return False
