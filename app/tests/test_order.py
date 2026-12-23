import pytest

from app.extensions import db
from app.models import Client
from app.models.order_service import OrderService, OrderItem, OrderStatus

from service.order_layer import (
    create_order_service,
    update_order_service,
    delete_order_service,
    create_order_item_service,
    update_order_item_service,
    delete_order_item_service,
)


# ==========================================================
# HELPERS
# ==========================================================

def create_client():
    client = Client(
        name="Cliente teste",
        CPF_CNPJ="12345",
        email="test@gmail.com",
        phone="1233456",
    )

    db.session.add(client)
    db.session.flush()

    return client


def create_order(status=OrderStatus.PENDING):
    client = create_client()

    order = OrderService(
        client_id=client.id,
        weight_total=10,
        cubage_total=10,
        origin="SP",
        destination="RJ",
        distance=500,
        price=1200,
        status=status,
    )

    result = create_order_service(order)

    assert result is True
    order.status = status
    db.session.commit()

    return order


def create_order_item(order_id, **overrides):
    data = {
        "order_service_id": order_id,
        "quantity": 10,
        "weight": 10,
        "cubage": 10,
        "description": "Produto teste",
    }

    data.update(overrides)

    item = OrderItem(**data)

    result = create_order_item_service(item)

    assert result is True

    return item


# ==========================================================
# ORDER SERVICE - CREATE
# ==========================================================

def test_create_order_service_success(app):
    with app.test_request_context():
        order = create_order()

        order_db = db.session.get(OrderService, order.id)

        assert order_db is not None
        assert order_db.origin == "SP"
        assert order_db.destination == "RJ"
        assert order_db.status == OrderStatus.PENDING


def test_create_order_service_forces_pending_status(app):
    with app.test_request_context():
        client = create_client()

        order = OrderService(
            client_id=client.id,
            origin="SP",
            destination="RJ",
            distance=500,
            price=1200,
            status=OrderStatus.QUOTED,
        )

        result = create_order_service(order)

        assert result is True
        assert order.status == OrderStatus.PENDING


@pytest.mark.parametrize(
    "field,value",
    [
        ("client_id", None),
        ("origin", None),
        ("origin", ""),
        ("destination", None),
        ("destination", ""),
        ("distance", None),
        ("distance", 0),
        ("distance", -500),
        ("price", None),
        ("price", -1200),
    ],
)
def test_create_order_service_invalid_data(app, field, value):
    with app.test_request_context():
        client = create_client()

        data = {
            "client_id": client.id,
            "origin": "SP",
            "destination": "RJ",
            "distance": 500,
            "price": 1200,
        }

        data[field] = value

        order = OrderService(**data)

        result = create_order_service(order)

        assert result is False


def test_create_order_service_zero_price_allowed(app):
    with app.test_request_context():
        client = create_client()

        order = OrderService(
            client_id=client.id,
            origin="SP",
            destination="RJ",
            distance=500,
            price=0,
        )

        result = create_order_service(order)

        assert result is True
        assert order.price == 0


# ==========================================================
# ORDER SERVICE - READ
# ==========================================================

def test_read_order_service_success(app):
    with app.test_request_context():
        order = create_order()

        order_db = db.session.get(OrderService, order.id)

        assert order_db is not None
        assert order_db.id == order.id


# ==========================================================
# ORDER SERVICE - UPDATE
# ==========================================================

def test_update_order_service_success(app):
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
            status=OrderStatus.PENDING,
        )

        result = update_order_service(updated_order)

        order_db = db.session.get(OrderService, order.id)

        assert result is True
        assert order_db.origin == "RJ"
        assert order_db.destination == "SP"
        assert order_db.distance == 700
        assert order_db.price == 1500


def test_update_order_service_not_found(app):
    with app.test_request_context():
        order = OrderService(
            id=999999,
            client_id=1,
            origin="SP",
            destination="RJ",
            distance=500,
            price=1200,
        )

        result = update_order_service(order)

        assert result is False


@pytest.mark.parametrize(
    "status",
    [
        OrderStatus.QUOTED,
        OrderStatus.IN_PROGRESS,
        OrderStatus.COMPLETED,
    ],
)
def test_update_order_service_locked_status(app, status):
    with app.test_request_context():
        order = create_order(status=status)

        updated_order = OrderService(
            id=order.id,
            client_id=order.client_id,
            origin="MG",
            destination="RJ",
            distance=700,
            price=1500,
            status=OrderStatus.PENDING,
        )

        result = update_order_service(updated_order)

        order_db = db.session.get(OrderService, order.id)

        assert result is False
        assert order_db.origin == "SP"


# ==========================================================
# ORDER SERVICE - DELETE
# ==========================================================

def test_delete_order_service_success(app):
    with app.test_request_context():
        order = create_order()
        order_id = order.id

        result = delete_order_service(order)

        assert result is True
        assert db.session.get(OrderService, order_id) is None


def test_delete_order_service_not_found(app):
    with app.test_request_context():
        order = OrderService(id=999999)

        result = delete_order_service(order)

        assert result is False


@pytest.mark.parametrize(
    "status",
    [
        OrderStatus.QUOTED,
        OrderStatus.IN_PROGRESS,
        OrderStatus.COMPLETED,
    ],
)
def test_delete_order_service_locked_status(app, status):
    with app.test_request_context():
        order = create_order(status=status)
        order_id = order.id

        result = delete_order_service(order)

        assert result is False
        assert db.session.get(OrderService, order_id) is not None


# ==========================================================
# ORDER ITEM - CREATE
# ==========================================================

def test_create_order_item_service_success(app):
    with app.test_request_context():
        order = create_order()

        item = create_order_item(order.id)

        item_db = db.session.get(OrderItem, item.id)

        assert item_db is not None
        assert item_db.quantity == 10
        assert item_db.weight == 10
        assert item_db.cubage == 10

        db.session.refresh(order)

        assert order.weight_total == 100
        assert order.cubage_total == 100


def test_create_order_item_without_order_id(app):
    with app.test_request_context():
        item = OrderItem(
            quantity=10,
            weight=10,
            cubage=10,
        )

        result = create_order_item_service(item)

        assert result is False


def test_create_order_item_order_not_found(app):
    with app.test_request_context():
        item = OrderItem(
            order_service_id=999999,
            quantity=10,
            weight=10,
            cubage=10,
        )

        result = create_order_item_service(item)

        assert result is False


@pytest.mark.parametrize(
    "field,value",
    [
        ("quantity", None),
        ("quantity", 0),
        ("quantity", -10),
        ("weight", None),
        ("weight", -10),
        ("cubage", None),
        ("cubage", -10),
    ],
)
def test_create_order_item_invalid_data(app, field, value):
    with app.test_request_context():
        order = create_order()

        data = {
            "order_service_id": order.id,
            "quantity": 10,
            "weight": 10,
            "cubage": 10,
        }

        data[field] = value

        item = OrderItem(**data)

        result = create_order_item_service(item)

        assert result is False


def test_create_order_item_zero_weight_and_cubage(app):
    with app.test_request_context():
        order = create_order()

        item = OrderItem(
            order_service_id=order.id,
            quantity=10,
            weight=0,
            cubage=0,
        )

        result = create_order_item_service(item)

        assert result is True
        assert item.weight == 0
        assert item.cubage == 0


@pytest.mark.parametrize(
    "status",
    [
        OrderStatus.QUOTED,
        OrderStatus.IN_PROGRESS,
        OrderStatus.COMPLETED,
    ],
)
def test_create_order_item_locked_order(app, status):
    with app.test_request_context():
        order = create_order(status=status)

        item = OrderItem(
            order_service_id=order.id,
            quantity=10,
            weight=10,
            cubage=10,
        )

        result = create_order_item_service(item)

        assert result is False


# ==========================================================
# ORDER ITEM - UPDATE
# ==========================================================

def test_update_order_item_service_success(app):
    with app.test_request_context():
        order = create_order()
        item = create_order_item(order.id)

        updated_item = OrderItem(
            id=item.id,
            order_service_id=order.id,
            quantity=20,
            weight=20,
            cubage=20,
            description="Produto atualizado",
        )

        result = update_order_item_service(updated_item)

        item_db = db.session.get(OrderItem, item.id)

        assert result is True
        assert item_db.quantity == 20
        assert item_db.weight == 20
        assert item_db.cubage == 20
        assert item_db.description == "Produto atualizado"

        db.session.refresh(order)

        assert order.weight_total == 400
        assert order.cubage_total == 400


def test_update_order_item_not_found(app):
    with app.test_request_context():
        order = create_order()

        item = OrderItem(
            id=999999,
            order_service_id=order.id,
            quantity=10,
            weight=10,
            cubage=10,
        )

        result = update_order_item_service(item)

        assert result is False


def test_update_order_item_invalid_data(app):
    with app.test_request_context():
        order = create_order()
        item = create_order_item(order.id)

        updated_item = OrderItem(
            id=item.id,
            order_service_id=order.id,
            quantity=0,
            weight=10,
            cubage=10,
        )

        result = update_order_item_service(updated_item)

        assert result is False


# ==========================================================
# ORDER ITEM - DELETE
# ==========================================================

def test_delete_order_item_service_success(app):
    with app.test_request_context():
        order = create_order()
        item = create_order_item(order.id)
        item_id = item.id

        result = delete_order_item_service(item)

        assert result is True
        assert db.session.get(OrderItem, item_id) is None

        db.session.refresh(order)

        assert order.weight_total == 0
        assert order.cubage_total == 0


def test_delete_order_item_not_found(app):
    with app.test_request_context():
        item = OrderItem(id=999999)

        result = delete_order_item_service(item)

        assert result is False


@pytest.mark.parametrize(
    "status",
    [
        OrderStatus.QUOTED,
        OrderStatus.IN_PROGRESS,
        OrderStatus.COMPLETED,
    ],
)
def test_delete_order_item_locked_order(app, status):
    with app.test_request_context():
        order = create_order()
        item = create_order_item(order.id)

        order.status = status
        db.session.commit()

        result = delete_order_item_service(item)

        assert result is False
        assert db.session.get(OrderItem, item.id) is not None
