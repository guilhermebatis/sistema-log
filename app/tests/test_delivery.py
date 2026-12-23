from decimal import Decimal
from unittest.mock import patch

import pytest
from sqlalchemy.exc import IntegrityError, OperationalError

from app.extensions import db
from app.models.client import Client
from app.models.delivery import Delivery, DeliveryItem, StatusDelivery
from app.models.order_service import OrderService, OrderItem

from service.delivery_layer import create_delivery_item_service


# ==========================================================
# HELPERS
# ==========================================================

def create_order_service(client=None):
    if client is None:
        client = Client(
            name="Cliente Teste",
            CPF_CNPJ="123456789",
            email="teste@gmail.com",
            phone="19999999999",
        )

        db.session.add(client)
        db.session.flush()

    db.session.add(client)
    db.session.flush()

    order_service = OrderService(
        client_id=client.id,
        weight_total=100,
        cubage_total=100,
        origin="SP",
        destination="RJ",
        distance=500,
        price=5000,
        status="PENDING",
    )

    db.session.add(order_service)
    db.session.flush()

    return order_service


def create_delivery(delivery_status=StatusDelivery.PENDING):
    order_service = create_order_service()

    delivery = Delivery(
        order_service_id=order_service.id,
        status=delivery_status,
    )

    db.session.add(delivery)
    db.session.flush()

    return order_service, delivery


def create_delivery_item_data(
    *,
    quantity=10,
    weight=10,
    cubage=10,
    delivery_status=StatusDelivery.PENDING,
    different_order=False,
):
    order_service, delivery = create_delivery(delivery_status)

    item_order_service = order_service

    if different_order:
        item_order_service = create_order_service(
            client=order_service.client
        )

    order_item = OrderItem(
        order_service_id=item_order_service.id,
        weight=10,
        cubage=10,
        quantity=10,
    )

    db.session.add(order_item)
    db.session.flush()

    delivery_item = DeliveryItem(
        order_item_id=order_item.id,
        delivery_id=delivery.id,
        quantity=quantity,
        weight=weight,
        cubage=cubage,
    )

    return delivery_item


# ==========================================================
# MODEL DELIVERY
# ==========================================================

def test_delivery_creation(app):
    with app.app_context():
        order_service, delivery = create_delivery()

        assert delivery.id is not None
        assert delivery.order_service_id == order_service.id
        assert delivery.status == StatusDelivery.PENDING


def test_delivery_default_status(app):
    with app.app_context():
        order_service = create_order_service()

        delivery = Delivery(
            order_service_id=order_service.id,
        )

        db.session.add(delivery)
        db.session.flush()

        assert delivery.status == StatusDelivery.PENDING


def test_delivery_relationships(app):
    with app.app_context():
        order_service, delivery = create_delivery()

        assert delivery.order_service == order_service
        assert delivery in order_service.deliveries


def test_delivery_required_order_service(app):
    with app.app_context():
        delivery = Delivery()

        db.session.add(delivery)

        with pytest.raises(IntegrityError):
            db.session.flush()

        db.session.rollback()


# ==========================================================
# MODEL DELIVERY ITEM
# ==========================================================

def test_delivery_item_creation(app):
    with app.app_context():
        delivery_item = create_delivery_item_data()

        db.session.add(delivery_item)
        db.session.flush()

        assert delivery_item.id is not None
        assert delivery_item.quantity == 10
        assert delivery_item.weight == Decimal("10.00")
        assert delivery_item.cubage == Decimal("10.00")


def test_delivery_item_relationships(app):
    with app.app_context():
        delivery_item = create_delivery_item_data()

        db.session.add(delivery_item)
        db.session.flush()

        assert delivery_item.delivery is not None
        assert delivery_item.order_item is not None

        assert delivery_item in delivery_item.delivery.delivery_itens
        assert delivery_item in delivery_item.order_item.delivery_items


def test_delivery_item_calculate_totals(app):
    with app.app_context():
        delivery_item = create_delivery_item_data(
            quantity=5,
            weight=1,
            cubage=1,
        )

        order_item = db.session.get(
            OrderItem,
            delivery_item.order_item_id,
        )

        delivery_item.calculate_totals(order_item)

        assert delivery_item.weight == Decimal("50.00")
        assert delivery_item.cubage == Decimal("50.00")


# ==========================================================
# DELIVERY ITEM - CONSTRAINTS
# ==========================================================

def test_delivery_item_quantity_constraint(app):
    with app.app_context():
        delivery_item = create_delivery_item_data(quantity=0)

        db.session.add(delivery_item)

        with pytest.raises(OperationalError):
            db.session.flush()

        db.session.rollback()


def test_delivery_item_negative_weight_constraint(app):
    with app.app_context():
        delivery_item = create_delivery_item_data(weight=-1)

        db.session.add(delivery_item)

        with pytest.raises(OperationalError):
            db.session.flush()

        db.session.rollback()


def test_delivery_item_negative_cubage_constraint(app):
    with app.app_context():
        delivery_item = create_delivery_item_data(cubage=-1)

        db.session.add(delivery_item)

        with pytest.raises(OperationalError):
            db.session.flush()

        db.session.rollback()


def test_delivery_item_zero_weight_and_cubage_allowed(app):
    with app.app_context():
        delivery_item = create_delivery_item_data(
            weight=0,
            cubage=0,
        )

        db.session.add(delivery_item)
        db.session.flush()

        assert delivery_item.id is not None


# ==========================================================
# SERVICE - CREATE DELIVERY ITEM
# ==========================================================

def test_create_delivery_item_success(app):
    with app.test_request_context():
        delivery_item = create_delivery_item_data()

        result = create_delivery_item_service(delivery_item)

        assert result is True


def test_create_delivery_item_quantity_zero(app):
    with app.test_request_context():
        delivery_item = create_delivery_item_data(quantity=0)

        result = create_delivery_item_service(delivery_item)

        assert result is False


def test_create_delivery_item_negative_quantity(app):
    with app.test_request_context():
        delivery_item = create_delivery_item_data(quantity=-10)

        result = create_delivery_item_service(delivery_item)

        assert result is False


def test_create_delivery_item_maximum_quantity(app):
    with app.test_request_context():
        delivery_item = create_delivery_item_data()

        result = create_delivery_item_service(delivery_item)

        assert result is True

        second_item = DeliveryItem(
            order_item_id=delivery_item.order_item_id,
            delivery_id=delivery_item.delivery_id,
            quantity=1,
            weight=10,
            cubage=10,
        )

        result = create_delivery_item_service(second_item)

        assert result is False


def test_create_delivery_item_calculates_totals(app):
    with app.test_request_context():
        delivery_item = create_delivery_item_data(
            weight=999,
            cubage=999,
        )

        result = create_delivery_item_service(delivery_item)

        assert result is True
        assert delivery_item.weight == Decimal("100.00")
        assert delivery_item.cubage == Decimal("100.00")


def test_create_delivery_item_order_item_not_found(app):
    with app.test_request_context():
        delivery_item = create_delivery_item_data()

        delivery_item.order_item_id = 123456

        result = create_delivery_item_service(delivery_item)

        assert result is False


def test_create_delivery_item_delivery_not_found(app):
    with app.test_request_context():
        delivery_item = create_delivery_item_data()

        delivery_item.delivery_id = 123456

        result = create_delivery_item_service(delivery_item)

        assert result is False


def test_create_delivery_item_cancelled_delivery(app):
    with app.test_request_context():
        delivery_item = create_delivery_item_data(
            delivery_status=StatusDelivery.CANCELLED,
        )

        result = create_delivery_item_service(delivery_item)

        assert result is False


def test_create_delivery_item_different_order_service(app):
    with app.test_request_context():
        delivery_item = create_delivery_item_data(
            different_order=True,
        )

        result = create_delivery_item_service(delivery_item)

        assert result is False


def test_create_delivery_item_integrity_error(app):
    with app.test_request_context():
        delivery_item = create_delivery_item_data()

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
