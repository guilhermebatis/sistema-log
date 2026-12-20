from datetime import datetime

import app.routes.routes as routes_module

from app.extensions import db
from app.models import Client, Delivery, OrderService
from app.models.Route import Route, RouteDelivery, StatusRoute
from app.models.delivery import StatusDelivery


# ==========================================================
# AUXILIARES
# ==========================================================

def make_route():
    route = Route(
        departure_date=datetime(2026, 12, 20, 8, 0),
        status=StatusRoute.PLANNED
    )

    db.session.add(route)
    db.session.commit()

    return route


def make_delivery(suffix=1):
    client = Client(
        name=f"Cliente Teste {suffix}",
        CPF_CNPJ=f"{suffix:011d}",
        email=f"cliente{suffix}@teste.com",
        phone=f"1199999{suffix:04d}"
    )

    db.session.add(client)
    db.session.flush()

    order = OrderService(
        client_id=client.id,
        origin="Santa Bárbara d'Oeste",
        destination="Americana",
        distance=15,
        price=100
    )

    db.session.add(order)
    db.session.flush()

    delivery = Delivery(
        order_service_id=order.id,
        status=StatusDelivery.PENDING
    )

    db.session.add(delivery)
    db.session.commit()

    return delivery


def make_route_delivery():
    route = make_route()
    delivery = make_delivery()

    route_delivery = RouteDelivery(
        route_id=route.id,
        delivery_id=delivery.id,
        sequence=1
    )

    db.session.add(route_delivery)
    db.session.commit()

    return route_delivery


# ==========================================================
# INDEX
# ==========================================================

def test_index_routes(authenticated_client):
    response = authenticated_client.get("/routes/")
    assert response.status_code == 200


def test_index_routes_unauthenticated(client):
    response = client.get("/routes/")
    assert response.status_code == 302


# ==========================================================
# INFO
# ==========================================================

def test_info_route_success(authenticated_client, app):
    with app.app_context():
        route = make_route()
        route_id = route.id

    response = authenticated_client.get(f"/routes/{route_id}/info")

    assert response.status_code == 200


def test_info_route_not_found(authenticated_client):
    response = authenticated_client.get("/routes/999/info")

    assert response.status_code == 302
    assert response.location.endswith("/routes/")


# ==========================================================
# CREATE ROUTE
# ==========================================================

def test_create_route_get(authenticated_client):
    response = authenticated_client.get("/routes/create")

    assert response.status_code == 200


def test_create_route_post_success(authenticated_client, monkeypatch):
    called = {}

    def fake_create_route(route):
        called["route"] = route
        return True

    monkeypatch.setattr(
        routes_module.route_layer,
        "create_route",
        fake_create_route
    )

    response = authenticated_client.post(
        "/routes/create",
        data={
            "route_driver_id": "",
            "route_vehicle_id": "",
            "route_departure_date": "2026-12-20T08:00"
        }
    )

    assert response.status_code == 302
    assert response.location.endswith("/routes/")
    assert called["route"].departure_date == datetime(2026, 12, 20, 8, 0)
    assert called["route"].status == StatusRoute.PLANNED


def test_create_route_service_failure(authenticated_client, monkeypatch):
    monkeypatch.setattr(
        routes_module.route_layer,
        "create_route",
        lambda route: False
    )

    response = authenticated_client.post(
        "/routes/create",
        data={
            "route_driver_id": "",
            "route_vehicle_id": "",
            "route_departure_date": "2026-12-20T08:00"
        }
    )

    assert response.status_code == 302
    assert response.location.endswith("/routes/create")


def test_create_route_invalid_date(authenticated_client):
    response = authenticated_client.post(
        "/routes/create",
        data={
            "route_driver_id": "",
            "route_vehicle_id": "",
            "route_departure_date": "data-invalida"
        }
    )

    assert response.status_code == 302
    assert response.location.endswith("/routes/create")


def test_create_route_invalid_driver_id(authenticated_client):
    response = authenticated_client.post(
        "/routes/create",
        data={
            "route_driver_id": "abc",
            "route_vehicle_id": "",
            "route_departure_date": "2026-12-20T08:00"
        }
    )

    assert response.status_code == 302
    assert response.location.endswith("/routes/create")


def test_create_route_invalid_vehicle_id(authenticated_client):
    response = authenticated_client.post(
        "/routes/create",
        data={
            "route_driver_id": "",
            "route_vehicle_id": "xyz",
            "route_departure_date": "2026-12-20T08:00"
        }
    )

    assert response.status_code == 302
    assert response.location.endswith("/routes/create")


# ==========================================================
# UPDATE ROUTE
# ==========================================================

def test_update_route_get_success(authenticated_client, app):
    with app.app_context():
        route = make_route()
        route_id = route.id

    response = authenticated_client.get(f"/routes/{route_id}/update")

    assert response.status_code == 200


def test_update_route_get_not_found(authenticated_client):
    response = authenticated_client.get("/routes/999/update")

    assert response.status_code == 302
    assert response.location.endswith("/routes/")


def test_update_route_post_success(authenticated_client, app, monkeypatch):
    with app.app_context():
        route = make_route()
        route_id = route.id

    called = {}

    def fake_update_route(route):
        called["route"] = route
        return True

    monkeypatch.setattr(
        routes_module.route_layer,
        "update_route",
        fake_update_route
    )

    response = authenticated_client.post(
        f"/routes/{route_id}/update",
        data={
            "route_driver_id": "",
            "route_vehicle_id": "",
            "route_departure_date": "2026-12-21T09:00"
        }
    )

    assert response.status_code == 302
    assert response.location.endswith(f"/routes/{route_id}/info")
    assert called["route"].id == route_id
    assert called["route"].departure_date == datetime(2026, 12, 21, 9, 0)


def test_update_route_service_failure(authenticated_client, app, monkeypatch):
    with app.app_context():
        route = make_route()
        route_id = route.id

    monkeypatch.setattr(
        routes_module.route_layer,
        "update_route",
        lambda route: False
    )

    response = authenticated_client.post(
        f"/routes/{route_id}/update",
        data={
            "route_driver_id": "",
            "route_vehicle_id": "",
            "route_departure_date": "2026-12-21T09:00"
        }
    )

    assert response.status_code == 302
    assert response.location.endswith(f"/routes/{route_id}/update")


def test_update_route_invalid_date(authenticated_client, app):
    with app.app_context():
        route = make_route()
        route_id = route.id

    response = authenticated_client.post(
        f"/routes/{route_id}/update",
        data={
            "route_driver_id": "",
            "route_vehicle_id": "",
            "route_departure_date": "invalida"
        }
    )

    assert response.status_code == 302
    assert response.location.endswith(f"/routes/{route_id}/update")


def test_update_route_invalid_driver_id(authenticated_client, app):
    with app.app_context():
        route = make_route()
        route_id = route.id

    response = authenticated_client.post(
        f"/routes/{route_id}/update",
        data={
            "route_driver_id": "abc",
            "route_vehicle_id": "",
            "route_departure_date": "2026-12-21T09:00"
        }
    )

    assert response.status_code == 302
    assert response.location.endswith(f"/routes/{route_id}/update")


# ==========================================================
# CANCEL ROUTE
# ==========================================================

def test_cancel_route_success(authenticated_client, app, monkeypatch):
    with app.app_context():
        route = make_route()
        route_id = route.id

    called = {}

    def fake_cancel_route(route):
        called["route"] = route
        return True

    monkeypatch.setattr(
        routes_module.route_layer,
        "cancel_route",
        fake_cancel_route
    )

    response = authenticated_client.post(f"/routes/{route_id}/cancel")

    assert response.status_code == 302
    assert response.location.endswith("/routes/")
    assert called["route"].id == route_id


def test_cancel_route_not_found(authenticated_client):
    response = authenticated_client.post("/routes/999/cancel")

    assert response.status_code == 302
    assert response.location.endswith("/routes/")


# ==========================================================
# CREATE ROUTE DELIVERY
# ==========================================================

def test_create_route_delivery_get(authenticated_client, app):
    with app.app_context():
        route = make_route()
        route_id = route.id

    response = authenticated_client.get(
        f"/routes/{route_id}/create_route_delivery"
    )

    assert response.status_code == 200


def test_create_route_delivery_get_not_found(authenticated_client):
    response = authenticated_client.get(
        "/routes/999/create_route_delivery"
    )

    assert response.status_code == 302
    assert response.location.endswith("/routes/")


def test_create_route_delivery_post_success(
    authenticated_client, app, monkeypatch
):
    with app.app_context():
        route = make_route()
        delivery = make_delivery()

        route_id = route.id
        delivery_id = delivery.id

    called = {}

    def fake_create_route_delivery(route_delivery):
        called["route_delivery"] = route_delivery
        return True

    monkeypatch.setattr(
        routes_module.route_layer,
        "create_route_delivery",
        fake_create_route_delivery
    )

    response = authenticated_client.post(
        f"/routes/{route_id}/create_route_delivery",
        data={
            "route_delivery_delivery_id": str(delivery_id),
            "route_delivery_sequence": "1"
        }
    )

    assert response.status_code == 302
    assert response.location.endswith(f"/routes/{route_id}/info")
    assert called["route_delivery"].route_id == route_id
    assert called["route_delivery"].delivery.id == delivery_id
    assert called["route_delivery"].sequence == 1


def test_create_route_delivery_service_failure(
    authenticated_client, app, monkeypatch
):
    with app.app_context():
        route = make_route()
        delivery = make_delivery()

        route_id = route.id
        delivery_id = delivery.id

    monkeypatch.setattr(
        routes_module.route_layer,
        "create_route_delivery",
        lambda route_delivery: False
    )

    response = authenticated_client.post(
        f"/routes/{route_id}/create_route_delivery",
        data={
            "route_delivery_delivery_id": str(delivery_id),
            "route_delivery_sequence": "1"
        }
    )

    assert response.status_code == 302
    assert response.location.endswith(f"/routes/{route_id}/info")


def test_create_route_delivery_invalid_data(authenticated_client, app):
    with app.app_context():
        route = make_route()
        route_id = route.id

    response = authenticated_client.post(
        f"/routes/{route_id}/create_route_delivery",
        data={
            "route_delivery_delivery_id": "abc",
            "route_delivery_sequence": "1"
        }
    )

    assert response.status_code == 302
    assert response.location.endswith(
        f"/routes/{route_id}/create_route_delivery"
    )


def test_create_route_delivery_invalid_sequence(authenticated_client, app):
    with app.app_context():
        route = make_route()
        delivery = make_delivery()

        route_id = route.id
        delivery_id = delivery.id

    response = authenticated_client.post(
        f"/routes/{route_id}/create_route_delivery",
        data={
            "route_delivery_delivery_id": str(delivery_id),
            "route_delivery_sequence": "abc"
        }
    )

    assert response.status_code == 302
    assert response.location.endswith(
        f"/routes/{route_id}/create_route_delivery"
    )


# ==========================================================
# UPDATE ROUTE DELIVERY
# ==========================================================

def test_update_route_delivery_get_success(authenticated_client, app):
    with app.app_context():
        route_delivery = make_route_delivery()
        route_delivery_id = route_delivery.id

    response = authenticated_client.get(
        f"/routes/route_delivery/{route_delivery_id}/update"
    )

    assert response.status_code == 200


def test_update_route_delivery_get_not_found(authenticated_client):
    response = authenticated_client.get(
        "/routes/route_delivery/999/update"
    )

    assert response.status_code == 302
    assert response.location.endswith("/routes/")


def test_update_route_delivery_post_success(
    authenticated_client, app, monkeypatch
):
    with app.app_context():
        route_delivery = make_route_delivery()

        route_delivery_id = route_delivery.id
        route_id = route_delivery.route_id
        delivery_id = route_delivery.delivery_id

    called = {}

    def fake_update_route_delivery(route_delivery):
        called["route_delivery"] = route_delivery
        return True

    monkeypatch.setattr(
        routes_module.route_layer,
        "update_route_delivery",
        fake_update_route_delivery
    )

    response = authenticated_client.post(
        f"/routes/route_delivery/{route_delivery_id}/update",
        data={
            "route_delivery_delivery_id": str(delivery_id),
            "route_delivery_sequence": "2"
        }
    )

    assert "route_delivery" in called
    assert response.status_code == 302
    assert response.location.endswith(f"/routes/{route_id}/info")
    assert called["route_delivery"].id == route_delivery_id
    assert called["route_delivery"].route_id == route_id
    assert called["route_delivery"].sequence == 2


def test_update_route_delivery_service_failure(
    authenticated_client, app, monkeypatch
):
    with app.app_context():
        route_delivery = make_route_delivery()
        route_delivery_id = route_delivery.id

    monkeypatch.setattr(
        routes_module.route_layer,
        "update_route_delivery",
        lambda route_delivery: False
    )

    response = authenticated_client.post(
        f"/routes/route_delivery/{route_delivery_id}/update",
        data={
            "route_delivery_delivery_id": str(route_delivery.delivery_id),
            "route_delivery_sequence": "2"
        }
    )

    assert response.status_code == 302
    assert response.location.endswith(
        f"/routes/route_delivery/{route_delivery_id}/update"
    )


def test_update_route_delivery_invalid_data(authenticated_client, app):
    with app.app_context():
        route_delivery = make_route_delivery()
        route_delivery_id = route_delivery.id

    response = authenticated_client.post(
        f"/routes/route_delivery/{route_delivery_id}/update",
        data={
            "route_delivery_sequence": "abc"
        }
    )

    assert response.status_code == 302
    assert response.location.endswith(
        f"/routes/route_delivery/{route_delivery_id}/update"
    )


def test_update_route_delivery_post_not_found(authenticated_client):
    response = authenticated_client.post(
        "/routes/route_delivery/999/update",
        data={
            "route_delivery_delivery_id": "1",
            "route_delivery_sequence": "1"
        }
    )

    assert response.status_code == 302
    assert response.location.endswith("/routes/")


# ==========================================================
# DELETE ROUTE DELIVERY
# ==========================================================

def test_delete_route_delivery_success(
    authenticated_client, app, monkeypatch
):
    with app.app_context():
        route_delivery = make_route_delivery()

        route_delivery_id = route_delivery.id
        route_id = route_delivery.route_id

    called = {}

    def fake_delete_route_delivery(route_delivery):
        called["route_delivery"] = route_delivery
        return True

    monkeypatch.setattr(
        routes_module.route_layer,
        "delete_route_delivery",
        fake_delete_route_delivery
    )

    response = authenticated_client.post(
        f"/routes/route_delivery/{route_delivery_id}/delete"
    )

    assert response.status_code == 302
    assert response.location.endswith(f"/routes/{route_id}/info")
    assert called["route_delivery"].id == route_delivery_id


def test_delete_route_delivery_not_found(authenticated_client):
    response = authenticated_client.post(
        "/routes/route_delivery/999/delete"
    )

    assert response.status_code == 302
    assert response.location.endswith("/routes/")


# ==========================================================
# START ROUTE
# ==========================================================

def test_start_route_success(authenticated_client, app, monkeypatch):
    with app.app_context():
        route = make_route()
        route_id = route.id

    called = {}

    def fake_start_route(route):
        called["route"] = route
        return True

    monkeypatch.setattr(
        routes_module.route_layer,
        "start_route",
        fake_start_route
    )

    response = authenticated_client.post(f"/routes/{route_id}/start_route")

    assert response.status_code == 302
    assert response.location.endswith(f"/routes/{route_id}/info")
    assert called["route"].id == route_id


def test_start_route_not_found(authenticated_client):
    response = authenticated_client.post("/routes/999/start_route")

    assert response.status_code == 302
    assert response.location.endswith("/routes/")


# ==========================================================
# COMPLETED ROUTE
# ==========================================================

def test_completed_route_success(authenticated_client, app, monkeypatch):
    with app.app_context():
        route = make_route()
        route_id = route.id

    called = {}

    def fake_completed_route(route):
        called["route"] = route
        return True

    monkeypatch.setattr(
        routes_module.route_layer,
        "completed_route",
        fake_completed_route
    )

    response = authenticated_client.post(
        f"/routes/{route_id}/completed_route"
    )

    assert response.status_code == 302
    assert response.location.endswith(f"/routes/{route_id}/info")
    assert called["route"].id == route_id


def test_completed_route_not_found(authenticated_client):
    response = authenticated_client.post("/routes/999/completed_route")

    assert response.status_code == 302
    assert response.location.endswith("/routes/")


# ==========================================================
# COMPLETE ROUTE DELIVERY
# ==========================================================

def test_complete_route_delivery_success(
    authenticated_client, app, monkeypatch
):
    with app.app_context():
        route_delivery = make_route_delivery()

        route_delivery_id = route_delivery.id
        route_id = route_delivery.route_id

    called = {}

    def fake_complete_route_delivery(route_delivery):
        called["route_delivery"] = route_delivery
        return True

    monkeypatch.setattr(
        routes_module.route_layer,
        "complete_route_delivery",
        fake_complete_route_delivery
    )

    response = authenticated_client.post(
        f"/routes/route_delivery/{route_delivery_id}/complete_route_delivery"
    )

    assert response.status_code == 302
    assert response.location.endswith(f"/routes/{route_id}/info")
    assert called["route_delivery"].id == route_delivery_id


def test_complete_route_delivery_not_found(authenticated_client):
    response = authenticated_client.post(
        "/routes/route_delivery/999/complete_route_delivery"
    )

    assert response.status_code == 302
    assert response.location.endswith("/routes/")


# ==========================================================
# FAIL ROUTE DELIVERY
# ==========================================================

def test_fail_route_delivery_success(
    authenticated_client, app, monkeypatch
):
    with app.app_context():
        route_delivery = make_route_delivery()

        route_delivery_id = route_delivery.id
        route_id = route_delivery.route_id

    called = {}

    def fake_fail_route_delivery(route_delivery):
        called["route_delivery"] = route_delivery
        return True

    monkeypatch.setattr(
        routes_module.route_layer,
        "fail_route_delivery",
        fake_fail_route_delivery
    )

    response = authenticated_client.post(
        f"/routes/route_delivery/{route_delivery_id}/fail_route_delivery"
    )

    assert response.status_code == 302
    assert response.location.endswith(f"/routes/{route_id}/info")
    assert called["route_delivery"].id == route_delivery_id


def test_fail_route_delivery_not_found(authenticated_client):
    response = authenticated_client.post(
        "/routes/route_delivery/999/fail_route_delivery"
    )

    assert response.status_code == 302
    assert response.location.endswith("/routes/")