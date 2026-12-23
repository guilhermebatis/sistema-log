
from app.extensions import db
from app.models.vehicle import Vehicle as VehicleModel, FuelType, VehicleStatus


def make_vehicle_data(**overrides):
    data = {
        "cargo_capacity_kg": 1000,
        "cargo_capacity_m3": 200,
        "license_plate": "TGH-8563",
        "status": VehicleStatus.AVAILABLE.value,
        "model": "SCANIA",
        "axle_count": 6,
        "odometer": 10000,
        "fuel_type": FuelType.DIESEL.value,
    }

    data.update(overrides)
    return data


def create_vehicle():
    vehicle = VehicleModel(**make_vehicle_data())
    db.session.add(vehicle)
    db.session.commit()
    return vehicle


# INDEX

def test_vehicle_index_success(vehicle):
    response = vehicle.get("/vehicle/")

    assert response.status_code == 200


# CREATE

def test_vehicle_create_get_success(vehicle):
    response = vehicle.get("/vehicle/create")

    assert response.status_code == 200


def test_vehicle_create_post_success(vehicle):
    with vehicle.application.app_context():
        response = vehicle.post(
            "/vehicle/create",
            data=make_vehicle_data()
        )

        created_vehicle = VehicleModel.query.all()

        assert response.status_code == 302
        assert len(created_vehicle) == 1
        assert created_vehicle[0].license_plate == "TGH-8563"
        assert created_vehicle[0].cargo_capacity_kg == 1000


# UPDATE

def test_vehicle_update_get_success(vehicle):
    with vehicle.application.app_context():
        created_vehicle = create_vehicle()

        response = vehicle.get(
            f"/vehicle/{created_vehicle.id}/update"
        )

        assert response.status_code == 200


def test_vehicle_update_get_not_found(vehicle):
    response = vehicle.get("/vehicle/999/update")

    assert response.status_code == 302


def test_vehicle_update_post_success(vehicle):
    with vehicle.application.app_context():
        created_vehicle = create_vehicle()
        vehicle_id = created_vehicle.id

        updated_data = make_vehicle_data(
            cargo_capacity_kg=2000,
            cargo_capacity_m3=400,
            odometer=30000,
        )

        response = vehicle.post(
            f"/vehicle/{vehicle_id}/update",
            data=updated_data,
        )

        updated_vehicle = db.session.get(VehicleModel, vehicle_id)

        assert response.status_code == 302
        assert updated_vehicle is not None
        assert updated_vehicle.cargo_capacity_kg == 2000
        assert updated_vehicle.cargo_capacity_m3 == 400
        assert updated_vehicle.odometer == 30000


# DELETE

def test_vehicle_delete_post_success(vehicle):
    with vehicle.application.app_context():
        created_vehicle = create_vehicle()
        vehicle_id = created_vehicle.id

        response = vehicle.post(
            f"/vehicle/{vehicle_id}/delete"
        )

        deleted_vehicle = db.session.get(VehicleModel, vehicle_id)

        assert response.status_code == 302
        assert deleted_vehicle is None


def test_vehicle_delete_post_not_found(vehicle):
    response = vehicle.post("/vehicle/999/delete")

    assert response.status_code == 302
