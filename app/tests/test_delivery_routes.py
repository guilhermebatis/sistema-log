import datetime

import pytest

from app.extensions import db
from app.models import Client, Delivery, DeliveryItem, OrderService
from app.models.delivery import StatusDelivery
from app.models.order_service import OrderItem, OrderStatus


# ---------------------------------------------------------
# FUNÇÕES AUXILIARES
# ---------------------------------------------------------

def create_delivery_dependencies():
    """Cria os registros necessários para testar Delivery e DeliveryItem."""

    client = Client(
        name="client_test",
        CPF_CNPJ="123456789",
        email="test@gmail.com",
        phone="789456123",
    )

    db.session.add(client)
    db.session.flush()

    order_service = OrderService(
        client_id=client.id,
        weight_total=100,
        cubage_total=100,
        origin="SP",
        destination="RJ",
        distance=500,
        price=1000,
        status=OrderStatus.PENDING,
    )

    db.session.add(order_service)
    db.session.flush()

    order_item = OrderItem(
        order_service_id=order_service.id,
        quantity=10,
        weight=10.0,
        cubage=10.0,
    )

    db.session.add(order_item)
    db.session.flush()

    delivery = Delivery(
        order_service_id=order_service.id,
        status=StatusDelivery.PENDING,
    )

    db.session.add(delivery)
    db.session.flush()

    return {
        "client": client,
        "order_service": order_service,
        "order_item": order_item,
        "delivery": delivery,
    }


# ---------------------------------------------------------
# ROTAS DE DELIVERY
# ---------------------------------------------------------

def test_delivery_routes(delivery):
    response = delivery.get("/delivery/")

    assert response.status_code == 200


def test_delivery_info_success(delivery):
    with delivery.application.app_context():
        dependencies = create_delivery_dependencies()

        response = delivery.get(
            f"/delivery/{dependencies['delivery'].id}/info"
        )

        assert response.status_code == 200


def test_delivery_info_not_found(delivery):
    response = delivery.get("/delivery/999/info")

    assert response.status_code == 302


def test_delivery_create_get(delivery):
    response = delivery.get("/delivery/create")

    assert response.status_code == 200


def test_delivery_create_post_success(delivery):
    with delivery.application.app_context():
        dependencies = create_delivery_dependencies()

        response = delivery.post(
            "/delivery/create",
            data={
                "order_service_id": dependencies["order_service"].id,
                "status": StatusDelivery.PENDING.value,
            },
        )

        created_delivery = db.session.query(Delivery).all()

        assert response.status_code == 302
        assert len(created_delivery) == 2

        assert (
            created_delivery[-1].order_service_id
            == dependencies["order_service"].id
        )


def test_delivery_update_get_success(delivery):
    with delivery.application.app_context():
        dependencies = create_delivery_dependencies()

        response = delivery.get(
            f"/delivery/{dependencies['delivery'].id}/update"
        )

        assert response.status_code == 200


def test_delivery_update_get_not_found(delivery):
    response = delivery.get("/delivery/999/update")

    assert response.status_code == 302


def test_delivery_update_post_success(delivery):
    with delivery.application.app_context():
        dependencies = create_delivery_dependencies()

        response = delivery.post(
            f"/delivery/{dependencies['delivery'].id}/update",
            data={
                "order_service_id": dependencies["order_service"].id,
                "status": StatusDelivery.IN_PROGRESS.value,
            },
        )

        updated_delivery = db.session.get(
            Delivery,
            dependencies["delivery"].id,
        )

        assert response.status_code == 302
        assert updated_delivery.status == StatusDelivery.IN_PROGRESS


def test_delivery_update_post_invalid_status(delivery):
    with delivery.application.app_context():
        dependencies = create_delivery_dependencies()

        response = delivery.post(
            f"/delivery/{dependencies['delivery'].id}/update",
            data={
                "order_service_id": dependencies["order_service"].id,
                "status": "INVALID_STATUS",
            },
        )

        assert response.status_code == 302


def test_delivery_delete_success(delivery):
    with delivery.application.app_context():
        dependencies = create_delivery_dependencies()

        response = delivery.post(
            f"/delivery/{dependencies['delivery'].id}/delete"
        )

        deleted_delivery = db.session.get(
            Delivery,
            dependencies["delivery"].id,
        )

        assert response.status_code == 302
        assert deleted_delivery is None


def test_delivery_delete_not_found(delivery):
    response = delivery.post("/delivery/999/delete")

    assert response.status_code == 302


# ---------------------------------------------------------
# ROTAS DE DELIVERY ITEM
# ---------------------------------------------------------

def test_delivery_items_index(delivery):
    response = delivery.get("/delivery_itens/")

    assert response.status_code == 200


def test_delivery_items_info_success(delivery):
    with delivery.application.app_context():
        dependencies = create_delivery_dependencies()

        item = DeliveryItem(
            order_item_id=dependencies["order_item"].id,
            delivery_id=dependencies["delivery"].id,
            quantity=2,
            weight=20,
            cubage=20,
        )

        db.session.add(item)
        db.session.commit()

        response = delivery.get(
            f"/delivery_itens/{item.id}/info"
        )

        assert response.status_code == 200


def test_delivery_items_info_not_found(delivery):
    response = delivery.get("/delivery_itens/999/info")

    assert response.status_code == 302


def test_delivery_items_create_get_success(delivery):
    with delivery.application.app_context():
        dependencies = create_delivery_dependencies()

        response = delivery.get(
            f"/delivery_itens/create/{dependencies['delivery'].id}"
        )

        assert response.status_code == 200


def test_delivery_items_create_get_not_found(delivery):
    response = delivery.get("/delivery_itens/create/999")

    assert response.status_code == 302


def test_delivery_items_create_post_success(delivery):
    with delivery.application.app_context():
        dependencies = create_delivery_dependencies()

        response = delivery.post(
            f"/delivery_itens/create/{dependencies['delivery'].id}",
            data={
                "order_item_id": dependencies["order_item"].id,
                "quantity": 2,
            },
        )

        created_items = db.session.query(DeliveryItem).all()

        assert response.status_code == 302
        assert len(created_items) == 1

        created_item = created_items[0]

        assert created_item.order_item_id == dependencies["order_item"].id
        assert created_item.delivery_id == dependencies["delivery"].id
        assert created_item.quantity == 2


def test_delivery_items_update_get_success(delivery):
    with delivery.application.app_context():
        dependencies = create_delivery_dependencies()

        item = DeliveryItem(
            order_item_id=dependencies["order_item"].id,
            delivery_id=dependencies["delivery"].id,
            quantity=2,
            weight=20,
            cubage=20,
        )

        db.session.add(item)
        db.session.commit()

        response = delivery.get(
            f"/delivery_itens/{item.id}/update"
        )

        assert response.status_code == 200


def test_delivery_items_update_get_not_found(delivery):
    response = delivery.get("/delivery_itens/999/update")

    assert response.status_code == 302


def test_delivery_items_update_post_success(delivery):
    with delivery.application.app_context():
        dependencies = create_delivery_dependencies()

        item = DeliveryItem(
            order_item_id=dependencies["order_item"].id,
            delivery_id=dependencies["delivery"].id,
            quantity=2,
            weight=20,
            cubage=20,
        )

        db.session.add(item)
        db.session.commit()

        response = delivery.post(
            f"/delivery_itens/{item.id}/update",
            data={"quantity": 5},
        )

        updated_item = db.session.get(DeliveryItem, item.id)

        assert response.status_code == 302
        assert updated_item.quantity == 5


def test_delivery_items_update_post_invalid_quantity(delivery):
    with delivery.application.app_context():
        dependencies = create_delivery_dependencies()

        item = DeliveryItem(
            order_item_id=dependencies["order_item"].id,
            delivery_id=dependencies["delivery"].id,
            quantity=2,
            weight=20,
            cubage=20,
        )

        db.session.add(item)
        db.session.commit()

        response = delivery.post(
            f"/delivery_itens/{item.id}/update",
            data={"quantity": "invalid"},
        )

        assert response.status_code == 302


def test_delivery_items_delete_success(delivery):
    with delivery.application.app_context():
        dependencies = create_delivery_dependencies()

        item = DeliveryItem(
            order_item_id=dependencies["order_item"].id,
            delivery_id=dependencies["delivery"].id,
            quantity=2,
            weight=20,
            cubage=20,
        )

        db.session.add(item)
        db.session.commit()

        response = delivery.post(
            f"/delivery_itens/{item.id}/delete"
        )

        deleted_item = db.session.get(DeliveryItem, item.id)

        assert response.status_code == 302
        assert deleted_item is None


def test_delivery_items_delete_not_found(delivery):
    response = delivery.post("/delivery_itens/999/delete")

    assert response.status_code == 302
