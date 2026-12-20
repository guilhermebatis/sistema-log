from datetime import datetime
from decimal import Decimal

import pytest

from app.extensions import db
from app.models import Client, OrderService, Delivery
from app.models.Route import Route, RouteDelivery, StatusRoute
from app.models.driver import Driver, DriverStatus, DrivingLicenceCategory
from app.models.vehicle import Vehicle, VehicleStatus, FuelType

import service.route_layer as route_layer

from service.route_layer import (
    create_route,
    update_route,
    cancel_route,
    create_route_delivery,
    update_route_delivery,
    delete_route_delivery,
)


@pytest.fixture
def request_context(app):
    with app.test_request_context():
        yield


def make_driver(status=DriverStatus.AVAILABLE, suffix="1"):
    driver = Driver(
        name=f"Motorista {suffix}",
        cnh=f"CNH-{suffix}",
        phone=f"1199999{suffix}",
        licence_category=DrivingLicenceCategory.D,
        status=status,
    )
    db.session.add(driver)
    db.session.commit()
    return driver


def make_vehicle(status=VehicleStatus.AVAILABLE, suffix="1"):
    vehicle = Vehicle(
        cargo_capacity_kg=1000,
        cargo_capacity_m3=Decimal("10.00"),
        license_plate=f"ABC{suffix}234",
        status=status,
        model=f"Veículo {suffix}",
        axle_count=2,
        odometer=10000,
        fuel_type=FuelType.DIESEL,
    )
    db.session.add(vehicle)
    db.session.commit()
    return vehicle


def make_delivery(suffix="1"):
    client = Client(
        name=f"Cliente de teste {suffix}",
        CPF_CNPJ=f"1234567890{suffix}",
        email=f"cliente{suffix}@test.com",
        phone=f"1198888777{suffix}",
    )
    db.session.add(client)
    db.session.flush()

    order = OrderService(
        client_id=client.id,
        origin="Santa Bárbara d'Oeste",
        destination="Campinas",
        distance=Decimal("40.00"),
        weight_total=Decimal("100.00"),
        cubage_total=Decimal("2.00"),
        price=Decimal("500.00"),
    )
    db.session.add(order)
    db.session.flush()

    delivery = Delivery(order_service_id=order.id)
    db.session.add(delivery)
    db.session.commit()

    return delivery


def make_route(driver=None, vehicle=None, status=StatusRoute.PLANNED):
    route = Route(
        driver=driver,
        vehicle=vehicle,
        departure_date=datetime(2026, 12, 20, 8, 0),
        status=status,
    )
    db.session.add(route)
    db.session.commit()
    return route


def make_route_delivery(route, delivery, sequence):
    route_delivery = RouteDelivery(
        route_id=route.id,
        delivery_id=delivery.id,
        sequence=sequence,
    )
    db.session.add(route_delivery)
    db.session.commit()
    return route_delivery


# --------------------------------------------------
# ROUTE
# --------------------------------------------------

def test_create_route_success(app, request_context):
    route = Route(
        departure_date=datetime(2026, 12, 20, 8, 0)
    )

    result = create_route(route)

    assert result is True
    assert route.id is not None
    assert route.status == StatusRoute.PLANNED


def test_create_route_with_driver_and_vehicle(app, request_context):
    driver = make_driver()
    vehicle = make_vehicle()

    route = Route(
        driver=driver,
        vehicle=vehicle,
        departure_date=datetime(2026, 12, 20, 8, 0),
    )

    result = create_route(route)

    db.session.refresh(driver)
    db.session.refresh(vehicle)

    assert result is True
    assert driver.status == DriverStatus.UNAVAILABLE
    assert vehicle.status == VehicleStatus.UNAVAILABLE


def test_create_route_without_departure_date(app, request_context):
    route = Route()

    result = create_route(route)

    assert result is False


def test_create_route_with_unavailable_driver(app, request_context):
    driver = make_driver(status=DriverStatus.UNAVAILABLE)

    route = Route(
        driver=driver,
        departure_date=datetime(2026, 12, 20, 8, 0),
    )

    result = create_route(route)

    assert result is False
    assert db.session.query(Route).count() == 0


def test_create_route_with_unavailable_vehicle(app, request_context):
    vehicle = make_vehicle(status=VehicleStatus.MAINTENANCE)

    route = Route(
        vehicle=vehicle,
        departure_date=datetime(2026, 12, 20, 8, 0),
    )

    result = create_route(route)

    assert result is False
    assert db.session.query(Route).count() == 0


def test_update_route_success(app, request_context):
    old_driver = make_driver(suffix="1")
    new_driver = make_driver(suffix="2")

    old_vehicle = make_vehicle(suffix="1")
    new_vehicle = make_vehicle(suffix="2")

    route = make_route(
        driver=old_driver,
        vehicle=old_vehicle,
    )

    updated_route = Route(
        id=route.id,
        driver=new_driver,
        vehicle=new_vehicle,
        departure_date=datetime(2026, 12, 21, 9, 0),
    )

    result = update_route(updated_route)

    db.session.refresh(old_driver)
    db.session.refresh(new_driver)
    db.session.refresh(old_vehicle)
    db.session.refresh(new_vehicle)

    assert result is True
    assert old_driver.status == DriverStatus.AVAILABLE
    assert new_driver.status == DriverStatus.UNAVAILABLE
    assert old_vehicle.status == VehicleStatus.AVAILABLE
    assert new_vehicle.status == VehicleStatus.UNAVAILABLE


def test_update_route_not_found(app, request_context):
    route = Route(
        id=999,
        departure_date=datetime(2026, 12, 20, 8, 0),
    )

    result = update_route(route)

    assert result is False


def test_update_route_without_departure_date(app, request_context):
    route = make_route()

    updated_route = Route(id=route.id)

    result = update_route(updated_route)

    assert result is False


def test_update_route_not_planned(app, request_context):
    route = make_route(status=StatusRoute.IN_PROGRESS)

    updated_route = Route(
        id=route.id,
        departure_date=datetime(2026, 12, 21, 9, 0),
    )

    result = update_route(updated_route)

    assert result is False


def test_update_route_with_unavailable_new_driver(app, request_context):
    old_driver = make_driver(suffix="1")
    unavailable_driver = make_driver(
        status=DriverStatus.UNAVAILABLE,
        suffix="2",
    )

    route = make_route(driver=old_driver)

    updated_route = Route(
        id=route.id,
        driver=unavailable_driver,
        departure_date=datetime(2026, 12, 21, 9, 0),
    )

    result = update_route(updated_route)

    assert result is False


def test_cancel_route_success_releases_resources(app, request_context):
    driver = make_driver()
    vehicle = make_vehicle()

    route = make_route(driver=driver, vehicle=vehicle)

    result = cancel_route(route)

    db.session.refresh(route)
    db.session.refresh(driver)
    db.session.refresh(vehicle)

    assert result is True
    assert route.status == StatusRoute.CANCELLED
    assert driver.status == DriverStatus.AVAILABLE
    assert vehicle.status == VehicleStatus.AVAILABLE


def test_cancel_route_not_found(app, request_context):
    route = Route(id=999)

    result = cancel_route(route)

    assert result is False


def test_cancel_route_not_planned(app, request_context):
    route = make_route(status=StatusRoute.IN_PROGRESS)

    result = cancel_route(route)

    assert result is False


# --------------------------------------------------
# ROUTE DELIVERY
# --------------------------------------------------

def test_create_route_delivery_success(app, request_context, monkeypatch):
    vehicle = make_vehicle()
    route = make_route(vehicle=vehicle)
    delivery = make_delivery()

    # Isola o teste da criação dos DeliveryItems:
    # aqui testamos especificamente a validação da capacidade da rota.
    monkeypatch.setattr(
        route_layer,
        "_calculate_delivery_load",
        lambda delivery: (Decimal("500.00"), Decimal("5.00")),
    )

    route_delivery = RouteDelivery(
        route_id=route.id,
        delivery_id=delivery.id,
        sequence=1,
    )

    result = create_route_delivery(route_delivery)

    assert result is True
    assert route_delivery.id is not None


def test_create_route_delivery_exceeds_weight_capacity(
        app,
        request_context,
        monkeypatch,
):
    vehicle = make_vehicle()
    vehicle.cargo_capacity_kg = 400
    db.session.commit()

    route = make_route(vehicle=vehicle)
    delivery = make_delivery()

    monkeypatch.setattr(
        route_layer,
        "_calculate_delivery_load",
        lambda delivery: (Decimal("500.00"), Decimal("5.00")),
    )

    route_delivery = RouteDelivery(
        route_id=route.id,
        delivery_id=delivery.id,
        sequence=1,
    )

    result = create_route_delivery(route_delivery)

    assert result is False
    assert route_delivery.id is None
    assert db.session.query(RouteDelivery).count() == 0


def test_create_route_delivery_exceeds_cubage_capacity(
        app,
        request_context,
        monkeypatch,
):
    vehicle = make_vehicle()
    vehicle.cargo_capacity_m3 = Decimal("4.00")
    db.session.commit()

    route = make_route(vehicle=vehicle)
    delivery = make_delivery()

    monkeypatch.setattr(
        route_layer,
        "_calculate_delivery_load",
        lambda delivery: (Decimal("500.00"), Decimal("5.00")),
    )

    route_delivery = RouteDelivery(
        route_id=route.id,
        delivery_id=delivery.id,
        sequence=1,
    )

    result = create_route_delivery(route_delivery)

    assert result is False
    assert route_delivery.id is None
    assert db.session.query(RouteDelivery).count() == 0


def test_create_route_delivery_without_route(app, request_context):
    delivery = make_delivery()

    route_delivery = RouteDelivery(
        delivery_id=delivery.id,
        sequence=1,
    )

    result = create_route_delivery(route_delivery)

    assert result is False


def test_create_route_delivery_with_invalid_route(app, request_context):
    delivery = make_delivery()

    route_delivery = RouteDelivery(
        route_id=999,
        delivery_id=delivery.id,
        sequence=1,
    )

    result = create_route_delivery(route_delivery)

    assert result is False


def test_create_route_delivery_without_delivery(app, request_context):
    route = make_route()

    route_delivery = RouteDelivery(
        route_id=route.id,
        sequence=1,
    )

    result = create_route_delivery(route_delivery)

    assert result is False


@pytest.mark.parametrize("sequence", [0, -1, None])
def test_create_route_delivery_with_invalid_sequence(
        app,
        request_context,
        sequence,
):
    route = make_route()
    delivery = make_delivery()

    route_delivery = RouteDelivery(
        route_id=route.id,
        delivery_id=delivery.id,
        sequence=sequence,
    )

    result = create_route_delivery(route_delivery)

    assert result is False


def test_create_route_delivery_on_route_not_planned(app, request_context):
    route = make_route(status=StatusRoute.IN_PROGRESS)
    delivery = make_delivery()

    route_delivery = RouteDelivery(
        route_id=route.id,
        delivery_id=delivery.id,
        sequence=1,
    )

    result = create_route_delivery(route_delivery)

    assert result is False


def test_create_route_delivery_with_repeated_sequence(app, request_context):
    route = make_route()
    delivery1 = make_delivery("1")
    delivery2 = make_delivery("2")

    make_route_delivery(route, delivery1, 1)

    route_delivery = RouteDelivery(
        route_id=route.id,
        delivery_id=delivery2.id,
        sequence=1,
    )

    result = create_route_delivery(route_delivery)

    assert result is False


def test_update_route_delivery_without_conflict(app, request_context):
    route = make_route()
    delivery1 = make_delivery("1")
    delivery2 = make_delivery("2")

    route_delivery = make_route_delivery(route, delivery1, 1)
    make_route_delivery(route, delivery2, 2)

    updated = RouteDelivery(
        id=route_delivery.id,
        route_id=route.id,
        delivery_id=delivery1.id,
        sequence=3,
    )

    result = update_route_delivery(updated)

    db.session.refresh(route_delivery)

    assert result is True
    assert route_delivery.sequence == 3


def test_update_route_delivery_with_sequence_conflict(app, request_context):
    route = make_route()
    delivery1 = make_delivery("1")
    delivery2 = make_delivery("2")

    first = make_route_delivery(route, delivery1, 1)
    second = make_route_delivery(route, delivery2, 2)

    updated = RouteDelivery(
        id=first.id,
        route_id=route.id,
        delivery_id=delivery1.id,
        sequence=2,
    )

    result = update_route_delivery(updated)

    db.session.refresh(first)
    db.session.refresh(second)

    assert result is True
    assert first.sequence == 2
    assert second.sequence == 1


def test_update_route_delivery_same_sequence(app, request_context):
    route = make_route()
    delivery = make_delivery()

    route_delivery = make_route_delivery(route, delivery, 1)

    updated = RouteDelivery(
        id=route_delivery.id,
        route_id=route.id,
        delivery_id=delivery.id,
        sequence=1,
    )

    result = update_route_delivery(updated)

    assert result is True
    assert route_delivery.sequence == 1


def test_update_route_delivery_not_found(app, request_context):
    route = make_route()
    delivery = make_delivery()

    updated = RouteDelivery(
        id=999,
        route_id=route.id,
        delivery_id=delivery.id,
        sequence=1,
    )

    result = update_route_delivery(updated)

    assert result is False


def test_update_route_delivery_cannot_transfer_between_routes(
        app,
        request_context,
):
    route1 = make_route()
    route2 = make_route()

    delivery = make_delivery()
    route_delivery = make_route_delivery(route1, delivery, 1)

    updated = RouteDelivery(
        id=route_delivery.id,
        route_id=route2.id,
        delivery_id=delivery.id,
        sequence=1,
    )

    result = update_route_delivery(updated)

    assert result is False


def test_update_route_delivery_route_not_planned(app, request_context):
    route = make_route()
    delivery = make_delivery()

    route_delivery = make_route_delivery(route, delivery, 1)

    route.status = StatusRoute.IN_PROGRESS
    db.session.commit()

    updated = RouteDelivery(
        id=route_delivery.id,
        route_id=route.id,
        delivery_id=delivery.id,
        sequence=2,
    )

    result = update_route_delivery(updated)

    assert result is False


def test_delete_route_delivery_success(app, request_context):
    route = make_route()
    delivery = make_delivery()

    route_delivery = make_route_delivery(route, delivery, 1)

    result = delete_route_delivery(route_delivery)

    assert result is True
    assert db.session.get(RouteDelivery, route_delivery.id) is None
    assert db.session.get(Delivery, delivery.id) is not None


def test_delete_route_delivery_not_found(app, request_context):
    route_delivery = RouteDelivery(id=999)

    result = delete_route_delivery(route_delivery)

    assert result is False


def test_delete_route_delivery_route_not_planned(app, request_context):
    route = make_route()
    delivery = make_delivery()

    route_delivery = make_route_delivery(route, delivery, 1)

    route.status = StatusRoute.IN_PROGRESS
    db.session.commit()

    result = delete_route_delivery(route_delivery)

    assert result is False