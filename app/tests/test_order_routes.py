from app.extensions import db
from app.models.client import Client
from app.models.order_service import OrderService, OrderStatus
from app.models import OrderItem


# HELPERS

def create_client():
    client = Client(
        name="client_test",
        CPF_CNPJ="123456789",
        email="test@gmail.com",
        phone="789456123",
    )

    db.session.add(client)
    db.session.flush()

    return client


def make_order_service_data(client_id, **overrides):
    data = {
        "client_id": client_id,
        "weight_total": 100,
        "cubage_total": 100,
        "origin": "SP",
        "destination": "RJ",
        "distance": 500,
        "price": 1000,
        "status": OrderStatus.PENDING.value,
    }

    data.update(overrides)
    return data


def create_order_service():
    client = create_client()

    order = OrderService(
        client_id=client.id,
        weight_total=100,
        cubage_total=100,
        origin="SP",
        destination="RJ",
        distance=500,
        price=1000,
        status=OrderStatus.PENDING,
    )

    db.session.add(order)
    db.session.flush()

    return order


def create_order_item(order_service_id):
    item = OrderItem(
        order_service_id=order_service_id,
        quantity=5,
        weight=5,
        cubage=5,
    )

    db.session.add(item)
    db.session.commit()

    return item


# ORDER SERVICE - INDEX

def test_order_service_index_success(order_service):
    response = order_service.get("/orders/")

    assert response.status_code == 200


# ORDER SERVICE - CREATE

def test_order_service_create_post_success(order_service):
    with order_service.application.app_context():
        client = create_client()

        response = order_service.post(
            "/orders/create",
            data=make_order_service_data(client.id),
        )

        created_order = OrderService.query.all()

        assert response.status_code == 302
        assert len(created_order) == 1
        assert created_order[0].client_id == client.id
        assert created_order[0].origin == "SP"
        assert created_order[0].destination == "RJ"
        assert created_order[0].status == OrderStatus.PENDING


# ORDER SERVICE - UPDATE

def test_order_service_update_post_success(order_service):
    with order_service.application.app_context():
        created_order = create_order_service()
        order_id = created_order.id
        client_id = created_order.client_id

        updated_data = make_order_service_data(
            client_id,
            weight_total=200,
            cubage_total=200,
            origin="MG",
            destination="RJ",
            distance=600,
            price=2000,
        )

        response = order_service.post(
            f"/orders/{order_id}/update",
            data=updated_data,
        )

        updated_order = db.session.get(OrderService, order_id)

        assert response.status_code == 302
        assert updated_order is not None
        assert updated_order.origin == "MG"
        assert updated_order.destination == "RJ"
        assert updated_order.distance == 600
        assert updated_order.price == 2000
        assert updated_order.status == OrderStatus.PENDING


def test_order_service_update_get_not_found(order_service):
    response = order_service.get("/orders/999/update")

    assert response.status_code == 302


# ORDER SERVICE - DELETE

def test_order_service_delete_post_success(order_service):
    with order_service.application.app_context():
        created_order = create_order_service()
        order_id = created_order.id

        response = order_service.post(
            f"/orders/{order_id}/delete"
        )

        deleted_order = db.session.get(OrderService, order_id)

        assert response.status_code == 302
        assert deleted_order is None


# ORDER ITEM - INDEX

def test_order_item_index_success(order_itens):
    response = order_itens.get("/order_items/")

    assert response.status_code == 200


# ORDER ITEM - CREATE

def test_order_item_create_post_success(order_itens):
    with order_itens.application.app_context():
        created_order = create_order_service()

        response = order_itens.post(
            "/order_items/create",
            data={
                "order_service_id": created_order.id,
                "quantity": 10,
                "weight": 10,
                "cubage": 10,
            },
        )

        created_items = OrderItem.query.all()

        assert response.status_code == 302
        assert len(created_items) == 1
        assert created_items[0].order_service_id == created_order.id
        assert created_items[0].quantity == 10


# ORDER ITEM - UPDATE

def test_order_item_update_post_success(order_itens):
    with order_itens.application.app_context():
        created_order = create_order_service()
        created_item = create_order_item(created_order.id)
        item_id = created_item.id

        response = order_itens.post(
            f"/order_items/{item_id}/update",
            data={
                "order_service_id": created_order.id,
                "quantity": 10,
                "weight": 10,
                "cubage": 10,
            },
        )

        updated_item = db.session.get(OrderItem, item_id)

        assert response.status_code == 302
        assert updated_item is not None
        assert updated_item.quantity == 10


def test_order_item_update_get_not_found(order_itens):
    response = order_itens.get("/order_items/999/update")

    assert response.status_code == 302


# ORDER ITEM - DELETE

def test_order_item_delete_post_success(order_itens):
    with order_itens.application.app_context():
        created_order = create_order_service()
        created_item = create_order_item(created_order.id)
        item_id = created_item.id

        response = order_itens.post(
            f"/order_items/{item_id}/delete"
        )

        deleted_item = db.session.get(OrderItem, item_id)

        assert response.status_code == 302
        assert deleted_item is None
