import pytest

from app import db
from app.models import Client
from app.models.order_service import OrderService, OrderItem
from service.order_layer import (
    create_order_service,
    update_order_service,
    delete_order_service,
    create_order_item_service,
    update_order_item_service,
    delete_order_item_service,
)


def create_client():
    client = Client(
        name="Cliente teste",
        CPF_CNPJ="12345",
        email="test@gmail.com",
        phone="1233456",
    )

    db.session.add(client)
    db.session.commit()

    return client


def create_order():
    client = create_client()

    order = OrderService(
        client_id=client.id,
        weight_total=10,
        cubage_total=10,
        origin="SP",
        destination="RJ",
        distance=500,
        price=1200,
    )

    result = create_order_service(order)

    assert result is True

    return order


def create_order_item_data(
    order_id,
    quantity=10,
    weight=10,
    cubage=10,
    price_item=10,
):
    return OrderItem(
        order_service_id=order_id,
        quantity=quantity,
        weight=weight,
        cubage=cubage,
        price_item=price_item,
    )


# --------------------------------------------------
# ORDER SERVICE
# --------------------------------------------------

def test_create_order_service(app):
    with app.test_request_context():
        order = create_order()

        order_db = db.session.get(OrderService, order.id)

        assert order_db is not None
        assert order_db.origin == "SP"
        assert order_db.destination == "RJ"


def test_update_order_service(app):
    with app.test_request_context():
        order = create_order()

        updated_order = OrderService(
            id=order.id,
            client_id=order.client_id,
            weight_total=20,
            cubage_total=20,
            origin="RJ",
            destination="SP",
            distance=700,
            price=1500,
        )

        result = update_order_service(updated_order)

        assert result is True

        order_db = db.session.get(OrderService, order.id)

        assert order_db.origin == "RJ"
        assert order_db.destination == "SP"
        assert order_db.distance == 700
        assert order_db.price == 1500


def test_update_order_service_not_found(app):
    with app.test_request_context():
        client = create_client()

        order = OrderService(
            id=999999,
            client_id=client.id,
            weight_total=10,
            cubage_total=10,
            origin="SP",
            destination="RJ",
            distance=500,
            price=1200,
        )

        result = update_order_service(order)

        assert result is False


def test_delete_order_service(app):
    with app.test_request_context():
        order = create_order()

        result = delete_order_service(order)

        assert result is True
        assert db.session.get(OrderService, order.id) is None


def test_delete_order_service_not_found(app):
    with app.test_request_context():
        order = OrderService(id=999999)

        result = delete_order_service(order)

        assert result is False


@pytest.mark.parametrize(
    "origin,destination,distance",
    [
        (None, "RJ", 500),
        ("SP", None, 500),
        ("", "RJ", 500),
        ("SP", "", 500),
        ("SP", "RJ", None),
        ("SP", "RJ", 0),
        ("SP", "RJ", -500),
    ],
)
def test_create_order_service_invalid_data(
    app, origin, destination, distance
):
    with app.test_request_context():
        client = create_client()

        order = OrderService(
            client_id=client.id,
            weight_total=10,
            cubage_total=10,
            origin=origin,
            destination=destination,
            distance=distance,
            price=1200,
        )

        result = create_order_service(order)

        assert result is False


def test_create_order_service_negative_price(app):
    with app.test_request_context():
        client = create_client()

        order = OrderService(
            client_id=client.id,
            weight_total=10,
            cubage_total=10,
            origin="SP",
            destination="RJ",
            distance=500,
            price=-1200,
        )

        result = create_order_service(order)

        assert result is False


def test_read_order_service(app):
    with app.test_request_context():
        order = create_order()

        order_db = db.session.get(OrderService, order.id)

        assert order_db is not None
        assert order_db.id == order.id


# --------------------------------------------------
# ORDER ITEM
# --------------------------------------------------

def test_create_order_item_service(app):
    with app.test_request_context():
        order = create_order()

        order_item = create_order_item_data(order.id)

        result = create_order_item_service(order_item)

        assert result is True

        item_db = db.session.get(OrderItem, order_item.id)

        assert item_db is not None
        assert item_db.quantity == 10


def test_update_order_item_service(app):
    with app.test_request_context():
        order = create_order()

        order_item = create_order_item_data(order.id)

        db.session.add(order_item)
        db.session.commit()

        updated_item = OrderItem(
            id=order_item.id,
            order_service_id=order.id,
            quantity=20,
            weight=20,
            cubage=20,
            price_item=20,
        )

        result = update_order_item_service(updated_item)

        assert result is True

        item_db = db.session.get(OrderItem, order_item.id)

        assert item_db.quantity == 20
        assert item_db.weight == 20
        assert item_db.cubage == 20
        assert item_db.price_item == 20


def test_update_order_item_service_not_found(app):
    with app.test_request_context():
        order = create_order()

        order_item = OrderItem(
            id=999999,
            order_service_id=order.id,
            quantity=10,
            weight=10,
            cubage=10,
            price_item=10,
        )

        result = update_order_item_service(order_item)

        assert result is False


def test_delete_order_item_service(app):
    with app.test_request_context():
        order = create_order()

        order_item = create_order_item_data(order.id)

        db.session.add(order_item)
        db.session.commit()

        result = delete_order_item_service(order_item)

        assert result is True
        assert db.session.get(OrderItem, order_item.id) is None


def test_create_order_item_without_order_id(app):
    with app.test_request_context():
        order_item = create_order_item_data(
            order_id=None
        )

        result = create_order_item_service(order_item)

        assert result is False


@pytest.mark.parametrize(
    "field,value",
    [
        ("quantity", None),
        ("quantity", 0),
        ("quantity", -10),
        ("weight", None),
        ("weight", 0),
        ("weight", -10),
        ("cubage", None),
        ("cubage", 0),
        ("cubage", -10),
        ("price_item", None),
        ("price_item", 0),
        ("price_item", -10),
    ],
)
def test_create_order_item_invalid_data(app, field, value):
    with app.test_request_context():
        order = create_order()

        data = {
            "quantity": 10,
            "weight": 10,
            "cubage": 10,
            "price_item": 10,
        }

        data[field] = value

        order_item = create_order_item_data(
            order.id,
            **data,
        )

        result = create_order_item_service(order_item)

        assert result is False
