import datetime

from app import db
from app.models.driver import DrivingLicenceCategory, DriverStatus, Driver

from service.driver_layer import (
    create_driver_service,
    update_driver_service,
    delete_driver_service,
)


def create_driver_data(
    name="test",
    cnh="123456789",
    phone="123456789",
):
    return Driver(
        name=name,
        cnh=cnh,
        phone=phone,
        admission_date=datetime.datetime.now(),
        licence_category=DrivingLicenceCategory.E,
        license_expiration_date=datetime.datetime.now(),
        status=DriverStatus.AVAILABLE,
    )


def test_driver_create(app):
    with app.test_request_context():
        driver = create_driver_data()

        result = create_driver_service(driver)

        assert result is True


def test_driver_update(app):
    with app.test_request_context():
        driver = create_driver_data()

        create_result = create_driver_service(driver)
        assert create_result is True

        driver_update = Driver(
            id=driver.id,
            name="test1",
            cnh="987654321",
            phone="987654321",
            admission_date=datetime.datetime.now(),
            licence_category=DrivingLicenceCategory.A,
            license_expiration_date=datetime.datetime.now(),
            status=DriverStatus.UNAVAILABLE,
        )

        result = update_driver_service(driver_update)

        driver_db = db.session.get(Driver, driver.id)

        assert result is True
        assert driver_db is not None
        assert driver_db.name == driver_update.name
        assert driver_db.name != "test"


def test_driver_delete(app):
    with app.test_request_context():
        driver = create_driver_data()

        create_result = create_driver_service(driver)
        assert create_result is True

        result = delete_driver_service(driver)

        driver_db = db.session.get(Driver, driver.id)

        assert result is True
        assert driver_db is None


def test_driver_name_none(app):
    with app.test_request_context():
        driver = create_driver_data(name=None)

        result = create_driver_service(driver)

        assert result is False


def test_driver_cnh_none(app):
    with app.test_request_context():
        driver = create_driver_data(cnh=None)

        result = create_driver_service(driver)

        assert result is False


def test_driver_phone_none(app):
    with app.test_request_context():
        driver = create_driver_data(phone=None)

        result = create_driver_service(driver)

        assert result is False


def test_driver_licence_category_none(app):
    with app.test_request_context():
        driver = create_driver_data()
        driver.licence_category = None

        result = create_driver_service(driver)

        assert result is False


def test_driver_cnh_unique(app):
    with app.test_request_context():
        driver1 = create_driver_data(
            cnh="123456789",
            phone="111111111",
        )

        driver2 = create_driver_data(
            name="test2",
            cnh="123456789",
            phone="222222222",
        )

        result1 = create_driver_service(driver1)
        result2 = create_driver_service(driver2)

        assert result1 is True
        assert result2 is False


def test_driver_update_cnh_unique(app):
    with app.test_request_context():
        driver1 = create_driver_data(
            cnh="123456789",
            phone="111111111",
        )

        driver2 = create_driver_data(
            name="test2",
            cnh="987654321",
            phone="222222222",
        )

        result1 = create_driver_service(driver1)
        result2 = create_driver_service(driver2)

        assert result1 is True
        assert result2 is True

        driver_update = Driver(
            id=driver1.id,
            name="test",
            cnh="987654321",
            phone="111111111",
            admission_date=datetime.datetime.now(),
            licence_category=DrivingLicenceCategory.E,
            license_expiration_date=datetime.datetime.now(),
            status=DriverStatus.AVAILABLE,
        )

        result = update_driver_service(driver_update)

        assert result is False
