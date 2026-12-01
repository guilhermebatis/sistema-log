from unittest.mock import patch
from decimal import Decimal
from sqlalchemy.exc import IntegrityError

from app import db
from app.models.delivery import Delivery, DeliveryItem, StatusDelivery
from app.models.order_service import OrderService, OrderItem

from service.delivery_layer import (
    create_delivery_item_service,
)


def create_delivery_item_data(
    app,
    *,
    quantity=10,
    weight=10.0,
    cubage=10.0,
    delivery_status=StatusDelivery.PENDING,
    different_order=False,
):
    """Cria os registros necessários para testar um item de entrega."""

    order_service = OrderService(
        weight_total=10.0,
        cubage_total=10.0,
        origin="SP",
        destination="RJ",
        distance=500.0,
        price=5000.0,
    )

    db.session.add(order_service)
    db.session.flush()

    delivery = Delivery(
        order_service_id=order_service.id,
        status=delivery_status,
    )

    db.session.add(delivery)
    db.session.flush()

    item_order_service_id = order_service.id

    if different_order:
        another_order = OrderService(
            weight_total=10.0,
            cubage_total=10.0,
            origin="SP",
            destination="MG",
            distance=600.0,
            price=6000.0,
        )

        db.session.add(another_order)
        db.session.flush()

        item_order_service_id = another_order.id

    order_item = OrderItem(
        order_service_id=item_order_service_id,
        weight=10.0,
        cubage=10.0,
        quantity=10,
        price_item=2.0,
    )

    db.session.add(order_item)
    db.session.flush()

    delivery_item = DeliveryItem(
        order_item_id=order_item.id,
        delivery_id=delivery.id,
        weight=weight,
        cubage=cubage,
        quantity=quantity,
    )

    return delivery_item


def test_create_delivery_item(app):
    with app.test_request_context():
        delivery_item = create_delivery_item_data(app)

        result = create_delivery_item_service(delivery_item)

        assert result is True


def test_create_delivery_item_quantity_zero(app):
    with app.test_request_context():
        delivery_item = create_delivery_item_data(app, quantity=0)

        result = create_delivery_item_service(delivery_item)

        assert result is False


def test_create_delivery_item_quantity_negative(app):
    with app.test_request_context():
        delivery_item = create_delivery_item_data(app, quantity=-10)

        result = create_delivery_item_service(delivery_item)

        assert result is False


def test_create_delivery_item_maximum_quantity(app):
    with app.test_request_context():
        delivery_item = create_delivery_item_data(app)

        result = create_delivery_item_service(delivery_item)

        assert result is True

        second_delivery_item = create_delivery_item_data(
            app,
            quantity=1,
        )

        # O segundo item ultrapassa o limite do item do pedido.
        second_delivery_item.order_item_id = delivery_item.order_item_id

        result = create_delivery_item_service(second_delivery_item)

        assert result is False


def test_create_delivery_item_calculates_weight_and_cubage(app):
    with app.test_request_context():
        delivery_item = create_delivery_item_data(
            app,
            weight=999,
            cubage=999,
        )

        result = create_delivery_item_service(delivery_item)

        assert result is True

        assert delivery_item.weight == Decimal("100.00")
        assert delivery_item.cubage == Decimal("100.00")


def test_create_delivery_item_order_item_not_found(app):
    with app.test_request_context():
        delivery_item = create_delivery_item_data(app)

        delivery_item.order_item_id = 123456

        result = create_delivery_item_service(delivery_item)

        assert result is False


def test_create_delivery_item_delivery_not_found(app):
    with app.test_request_context():
        delivery_item = create_delivery_item_data(app)

        delivery_item.delivery_id = 123456

        result = create_delivery_item_service(delivery_item)

        assert result is False


def test_create_delivery_item_cancelled_delivery(app):
    with app.test_request_context():
        delivery_item = create_delivery_item_data(
            app,
            delivery_status=StatusDelivery.CANCELLED,
        )

        result = create_delivery_item_service(delivery_item)

        assert result is False


def test_create_delivery_item_different_order_service(app):
    with app.test_request_context():
        delivery_item = create_delivery_item_data(
            app,
            different_order=True,
        )

        result = create_delivery_item_service(delivery_item)

        assert result is False


def test_create_delivery_item_integrity_error(app):
    with app.test_request_context():
        delivery_item = create_delivery_item_data(app)

        with (
            patch(
                "service.delivery_layer.db.session.commit",
                side_effect=IntegrityError(
                    "INSERT",
                    {},
                    Exception("Erro simulado"),
                ),
            ),
            patch(
                "service.delivery_layer.db.session.rollback"
            ) as mock_rollback,
        ):
            result = create_delivery_item_service(delivery_item)

        assert result is False
        mock_rollback.assert_called_once()
