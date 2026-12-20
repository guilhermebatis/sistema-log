from datetime import datetime
from decimal import Decimal

import pytest

from app.extensions import db
from app.models import Delivery
from app.models.delivery import StatusDelivery
from app.models.Route import *
from app.models.driver import *
from app.models.vehicle import *
from app.models.order_service import *
from app.models.client import Client

from service.route_layer import (
    start_route,
    completed_route,
    complete_route_delivery,
    fail_route_delivery,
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
# HELPERS
# --------------------------------------------------

def make_in_progress_route():
    driver = make_driver()
    vehicle = make_vehicle()

    route = make_route(
        driver=driver,
        vehicle=vehicle,
        status=StatusRoute.IN_PROGRESS
    )

    driver.status = DriverStatus.IN_ROUTE
    vehicle.status = VehicleStatus.IN_ROUTE

    db.session.commit()

    return route, driver, vehicle


def make_in_progress_delivery(route, suffix="1"):
    delivery = make_delivery(suffix)
    delivery.status = StatusDelivery.IN_PROGRESS

    db.session.commit()

    route_delivery = make_route_delivery(route, delivery, 1)

    return delivery, route_delivery


# --------------------------------------------------
# START ROUTE
# --------------------------------------------------

def test_start_route_success(app, request_context):
    driver = make_driver()
    vehicle = make_vehicle()
    route = make_route(driver=driver, vehicle=vehicle)

    delivery = make_delivery()
    make_route_delivery(route, delivery, 1)

    result = start_route(route)

    db.session.refresh(route)
    db.session.refresh(driver)
    db.session.refresh(vehicle)
    db.session.refresh(delivery)

    assert result is True
    assert route.status == StatusRoute.IN_PROGRESS
    assert route.started_at is not None
    assert driver.status == DriverStatus.IN_ROUTE
    assert vehicle.status == VehicleStatus.IN_ROUTE
    assert delivery.status == StatusDelivery.IN_PROGRESS


def test_start_route_not_found(app, request_context):
    route = Route(id=999)

    result = start_route(route)

    assert result is False


def test_start_route_not_planned(app, request_context):
    driver = make_driver()
    vehicle = make_vehicle()

    route = make_route(
        driver=driver,
        vehicle=vehicle,
        status=StatusRoute.IN_PROGRESS
    )

    result = start_route(route)

    assert result is False


@pytest.mark.parametrize("missing_resource", ["driver", "vehicle"])
def test_start_route_without_resource(
    app, request_context, missing_resource
):
    driver = None if missing_resource == "driver" else make_driver()
    vehicle = None if missing_resource == "vehicle" else make_vehicle()

    route = make_route(driver=driver, vehicle=vehicle)

    delivery = make_delivery()
    make_route_delivery(route, delivery, 1)

    result = start_route(route)

    assert result is False
    assert route.status == StatusRoute.PLANNED


def test_start_route_without_deliveries(app, request_context):
    driver = make_driver()
    vehicle = make_vehicle()
    route = make_route(driver=driver, vehicle=vehicle)

    result = start_route(route)

    assert result is False
    assert route.status == StatusRoute.PLANNED


@pytest.mark.parametrize(
    "delivery_status",
    [
        StatusDelivery.COMPLETED,
        StatusDelivery.IN_PROGRESS,
        StatusDelivery.FAILED,
        StatusDelivery.CANCELLED,
    ]
)
def test_start_route_with_delivery_not_pending(
    app, request_context, delivery_status
):
    driver = make_driver()
    vehicle = make_vehicle()
    route = make_route(driver=driver, vehicle=vehicle)

    delivery = make_delivery()
    delivery.status = delivery_status

    db.session.commit()

    make_route_delivery(route, delivery, 1)

    result = start_route(route)

    db.session.refresh(route)
    db.session.refresh(driver)
    db.session.refresh(vehicle)
    db.session.refresh(delivery)

    assert result is False
    assert route.status == StatusRoute.PLANNED
    assert driver.status == DriverStatus.AVAILABLE
    assert vehicle.status == VehicleStatus.AVAILABLE
    assert delivery.status == delivery_status


def test_start_route_does_not_partially_update_deliveries(
    app, request_context
):
    driver = make_driver()
    vehicle = make_vehicle()
    route = make_route(driver=driver, vehicle=vehicle)

    delivery1 = make_delivery("1")
    delivery2 = make_delivery("2")

    delivery2.status = StatusDelivery.COMPLETED
    db.session.commit()

    make_route_delivery(route, delivery1, 1)
    make_route_delivery(route, delivery2, 2)

    result = start_route(route)

    db.session.refresh(route)
    db.session.refresh(driver)
    db.session.refresh(vehicle)
    db.session.refresh(delivery1)

    assert result is False
    assert route.status == StatusRoute.PLANNED
    assert driver.status == DriverStatus.AVAILABLE
    assert vehicle.status == VehicleStatus.AVAILABLE
    assert delivery1.status == StatusDelivery.PENDING


# --------------------------------------------------
# COMPLETE ROUTE
# --------------------------------------------------

def test_completed_route_success(app, request_context):
    route, driver, vehicle = make_in_progress_route()

    statuses = [
        StatusDelivery.COMPLETED,
        StatusDelivery.FAILED,
        StatusDelivery.CANCELLED,
    ]

    for index, status in enumerate(statuses, start=1):
        delivery = make_delivery(str(index))
        delivery.status = status
        db.session.commit()

        make_route_delivery(route, delivery, index)

    result = completed_route(route)

    db.session.refresh(route)
    db.session.refresh(driver)
    db.session.refresh(vehicle)

    assert result is True
    assert route.status == StatusRoute.COMPLETED
    assert route.finished_at is not None
    assert driver.status == DriverStatus.AVAILABLE
    assert vehicle.status == VehicleStatus.AVAILABLE


def test_completed_route_not_found(app, request_context):
    route = Route(id=999)

    result = completed_route(route)

    assert result is False


def test_completed_route_not_in_progress(app, request_context):
    route = make_route(status=StatusRoute.PLANNED)

    result = completed_route(route)

    assert result is False


def test_completed_route_without_deliveries(app, request_context):
    route, driver, vehicle = make_in_progress_route()

    result = completed_route(route)

    assert result is False

    db.session.refresh(route)
    db.session.refresh(driver)
    db.session.refresh(vehicle)

    assert route.status == StatusRoute.IN_PROGRESS
    assert driver.status == DriverStatus.IN_ROUTE
    assert vehicle.status == VehicleStatus.IN_ROUTE


@pytest.mark.parametrize(
    "delivery_status",
    [
        StatusDelivery.PENDING,
        StatusDelivery.IN_PROGRESS,
    ]
)
def test_completed_route_with_unfinished_delivery(
    app, request_context, delivery_status
):
    route, driver, vehicle = make_in_progress_route()

    delivery = make_delivery()
    delivery.status = delivery_status
    db.session.commit()

    make_route_delivery(route, delivery, 1)

    result = completed_route(route)

    db.session.refresh(route)
    db.session.refresh(driver)
    db.session.refresh(vehicle)

    assert result is False
    assert route.status == StatusRoute.IN_PROGRESS
    assert driver.status == DriverStatus.IN_ROUTE
    assert vehicle.status == VehicleStatus.IN_ROUTE


# --------------------------------------------------
# COMPLETE ROUTE DELIVERY
# --------------------------------------------------

def test_complete_route_delivery_success(app, request_context):
    route, driver, vehicle = make_in_progress_route()
    delivery, route_delivery = make_in_progress_delivery(route)

    result = complete_route_delivery(route_delivery)

    db.session.refresh(delivery)

    assert result is True
    assert delivery.status == StatusDelivery.COMPLETED

    # Concluir uma entrega não libera os recursos da rota.
    db.session.refresh(driver)
    db.session.refresh(vehicle)

    assert driver.status == DriverStatus.IN_ROUTE
    assert vehicle.status == VehicleStatus.IN_ROUTE


def test_complete_route_delivery_not_found(app, request_context):
    route_delivery = RouteDelivery(id=999)

    result = complete_route_delivery(route_delivery)

    assert result is False


def test_complete_route_delivery_route_not_in_progress(
    app, request_context
):
    route = make_route(status=StatusRoute.PLANNED)
    delivery = make_delivery()
    route_delivery = make_route_delivery(route, delivery, 1)

    delivery.status = StatusDelivery.IN_PROGRESS
    db.session.commit()

    result = complete_route_delivery(route_delivery)

    assert result is False
    assert delivery.status == StatusDelivery.IN_PROGRESS


@pytest.mark.parametrize(
    "delivery_status",
    [
        StatusDelivery.PENDING,
        StatusDelivery.COMPLETED,
        StatusDelivery.FAILED,
        StatusDelivery.CANCELLED,
    ]
)
def test_complete_route_delivery_with_invalid_status(
    app, request_context, delivery_status
):
    route, _, _ = make_in_progress_route()

    delivery = make_delivery()
    delivery.status = delivery_status
    db.session.commit()

    route_delivery = make_route_delivery(route, delivery, 1)

    result = complete_route_delivery(route_delivery)

    assert result is False
    assert delivery.status == delivery_status


# --------------------------------------------------
# FAIL ROUTE DELIVERY
# --------------------------------------------------

def test_fail_route_delivery_success(app, request_context):
    route, driver, vehicle = make_in_progress_route()
    delivery, route_delivery = make_in_progress_delivery(route)

    result = fail_route_delivery(route_delivery)

    db.session.refresh(delivery)

    assert result is True
    assert delivery.status == StatusDelivery.FAILED

    db.session.refresh(driver)
    db.session.refresh(vehicle)

    assert driver.status == DriverStatus.IN_ROUTE
    assert vehicle.status == VehicleStatus.IN_ROUTE


def test_fail_route_delivery_not_found(app, request_context):
    route_delivery = RouteDelivery(id=999)

    result = fail_route_delivery(route_delivery)

    assert result is False


def test_fail_route_delivery_route_not_in_progress(
    app, request_context
):
    route = make_route(status=StatusRoute.PLANNED)
    delivery = make_delivery()
    delivery.status = StatusDelivery.IN_PROGRESS
    db.session.commit()

    route_delivery = make_route_delivery(route, delivery, 1)

    result = fail_route_delivery(route_delivery)

    assert result is False
    assert delivery.status == StatusDelivery.IN_PROGRESS


@pytest.mark.parametrize(
    "delivery_status",
    [
        StatusDelivery.PENDING,
        StatusDelivery.COMPLETED,
        StatusDelivery.FAILED,
        StatusDelivery.CANCELLED,
    ]
)
def test_fail_route_delivery_with_invalid_status(
    app, request_context, delivery_status
):
    route, _, _ = make_in_progress_route()

    delivery = make_delivery()
    delivery.status = delivery_status
    db.session.commit()

    route_delivery = make_route_delivery(route, delivery, 1)

    result = fail_route_delivery(route_delivery)

    assert result is False
    assert delivery.status == delivery_status
