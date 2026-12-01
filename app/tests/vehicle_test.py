
from app import db
from app.models.vehicle import Vehicle, FuelType, VehicleStatus

from service.vehicle_layer import (
    create_vehicle_service,
    update_vehicle_service,
    delete_vehicle_service,
)


def create_vehicle_data(
    license_plate="TXQ-8956",
    cargo_capacity_kg=1000,
    cargo_capacity_m3=200,
    model="MERCEDES",
    axle_count=6,
    odometer=10000,
    fuel_type=FuelType.DIESEL,
):
    return Vehicle(
        cargo_capacity_kg=cargo_capacity_kg,
        cargo_capacity_m3=cargo_capacity_m3,
        license_plate=license_plate,
        model=model,
        axle_count=axle_count,
        odometer=odometer,
        fuel_type=fuel_type,
    )


def test_vehicle_create(app):
    with app.test_request_context():
        vehicle = create_vehicle_data()

        result = create_vehicle_service(vehicle)

        assert result is True


def test_vehicle_update(app):
    with app.test_request_context():
        vehicle = create_vehicle_data()

        result_create = create_vehicle_service(vehicle)
        assert result_create is True

        vehicle_update = Vehicle(
            id=vehicle.id,
            cargo_capacity_kg=2000,
            cargo_capacity_m3=400,
            license_plate="TQA-8563",
            status=VehicleStatus.AVAILABLE,
            model="SCANIA",
            axle_count=8,
            odometer=20000,
            fuel_type=FuelType.ELECTRIC,
        )

        result = update_vehicle_service(vehicle_update)

        vehicle_db = db.session.get(Vehicle, vehicle.id)

        assert result is True
        assert vehicle_db is not None
        assert vehicle_db.cargo_capacity_kg == 2000
        assert vehicle_db.cargo_capacity_m3 == 400
        assert vehicle_db.license_plate == "TQA-8563"
        assert vehicle_db.status == VehicleStatus.AVAILABLE
        assert vehicle_db.model == "SCANIA"
        assert vehicle_db.axle_count == 8
        assert vehicle_db.odometer == 20000
        assert vehicle_db.fuel_type == FuelType.ELECTRIC


def test_vehicle_update_no_data(app):
    with app.test_request_context():
        vehicle = create_vehicle_data()

        result_create = create_vehicle_service(vehicle)
        assert result_create is True

        vehicle_update = Vehicle(
            id=999999,
            cargo_capacity_kg=2000,
            cargo_capacity_m3=400,
            license_plate="TQA-8563",
            status=VehicleStatus.AVAILABLE,
            model="SCANIA",
            axle_count=8,
            odometer=20000,
            fuel_type=FuelType.ELECTRIC,
        )

        result = update_vehicle_service(vehicle_update)

        assert result is False


def test_vehicle_delete(app):
    with app.test_request_context():
        vehicle = create_vehicle_data()

        result_create = create_vehicle_service(vehicle)
        assert result_create is True

        result = delete_vehicle_service(vehicle)

        vehicle_db = db.session.get(Vehicle, vehicle.id)

        assert result is True
        assert vehicle_db is None


def test_vehicle_delete_no_data(app):
    with app.test_request_context():
        vehicle = create_vehicle_data()

        result_create = create_vehicle_service(vehicle)
        assert result_create is True

        vehicle_2 = create_vehicle_data(
            license_plate="ABC-1234",
        )

        result = delete_vehicle_service(vehicle_2)

        vehicles_db = db.session.query(Vehicle).all()

        assert result is False
        assert len(vehicles_db) == 1


def test_vehicle_cargo_capacity_kg_none(app):
    with app.test_request_context():
        vehicle = create_vehicle_data(cargo_capacity_kg=None)

        result = create_vehicle_service(vehicle)

        assert result is False


def test_vehicle_cargo_capacity_kg_negative(app):
    with app.test_request_context():
        vehicle = create_vehicle_data(cargo_capacity_kg=-1000)

        result = create_vehicle_service(vehicle)

        assert result is False


def test_vehicle_cargo_capacity_m3_none(app):
    with app.test_request_context():
        vehicle = create_vehicle_data(cargo_capacity_m3=None)

        result = create_vehicle_service(vehicle)

        assert result is False


def test_vehicle_cargo_capacity_m3_negative(app):
    with app.test_request_context():
        vehicle = create_vehicle_data(cargo_capacity_m3=-200)

        result = create_vehicle_service(vehicle)

        assert result is False


def test_vehicle_license_plate_none(app):
    with app.test_request_context():
        vehicle = create_vehicle_data(license_plate=None)

        result = create_vehicle_service(vehicle)

        assert result is False


def test_vehicle_license_plate_unique(app):
    with app.test_request_context():
        vehicle_1 = create_vehicle_data(
            license_plate="TXQ-8956",
        )

        vehicle_2 = create_vehicle_data(
            license_plate="TXQ-8956",
            model="SCANIA",
        )

        result_1 = create_vehicle_service(vehicle_1)
        result_2 = create_vehicle_service(vehicle_2)

        assert result_1 is True
        assert result_2 is False


def test_vehicle_model_none(app):
    with app.test_request_context():
        vehicle = create_vehicle_data(model=None)

        result = create_vehicle_service(vehicle)

        assert result is False


def test_vehicle_axle_count_none(app):
    with app.test_request_context():
        vehicle = create_vehicle_data(axle_count=None)

        result = create_vehicle_service(vehicle)

        assert result is False


def test_vehicle_axle_count_negative(app):
    with app.test_request_context():
        vehicle = create_vehicle_data(axle_count=-6)

        result = create_vehicle_service(vehicle)

        assert result is False


def test_vehicle_odometer_none(app):
    with app.test_request_context():
        vehicle = create_vehicle_data(odometer=None)

        result = create_vehicle_service(vehicle)

        assert result is False


def test_vehicle_odometer_negative(app):
    with app.test_request_context():
        vehicle = create_vehicle_data(odometer=-10000)

        result = create_vehicle_service(vehicle)

        assert result is False


def test_vehicle_update_license_plate_unique(app):
    with app.test_request_context():
        vehicle_1 = create_vehicle_data(
            license_plate="TXQ-8956",
        )

        vehicle_2 = create_vehicle_data(
            license_plate="QTH-5858",
        )

        result_1 = create_vehicle_service(vehicle_1)
        result_2 = create_vehicle_service(vehicle_2)

        assert result_1 is True
        assert result_2 is True

        vehicle_update = Vehicle(
            id=vehicle_1.id,
            cargo_capacity_kg=2000,
            cargo_capacity_m3=400,
            license_plate="QTH-5858",
            status=VehicleStatus.AVAILABLE,
            model="SCANIA",
            axle_count=8,
            odometer=20000,
            fuel_type=FuelType.ELECTRIC,
        )

        result = update_vehicle_service(vehicle_update)

        assert result is False


def test_vehicle_fuel_type_none(app):
    with app.test_request_context():
        vehicle = create_vehicle_data(fuel_type=None)

        result = create_vehicle_service(vehicle)

        assert result is False
