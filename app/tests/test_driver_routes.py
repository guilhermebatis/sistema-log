import datetime

import pytest

from app.extensions import db
from app.models.driver import Driver, DriverStatus, DrivingLicenceCategory


# ---------------------------------------------------------
# FUNÇÕES AUXILIARES
# ---------------------------------------------------------

def make_driver_data(**overrides):
    """Gera dados válidos para criação e atualização de motorista."""

    data = {
        "name": "test_driver",
        "cnh": "123456789",
        "phone": "123456789",
        "admission_date": datetime.date.today().isoformat(),
        "licence_category": DrivingLicenceCategory.E.value,
        "license_expiration_date": datetime.date.today().isoformat(),
        "status": DriverStatus.AVAILABLE.value,
    }

    data.update(overrides)

    return data


def create_driver():
    """Cria um motorista diretamente no banco para os testes."""

    driver = Driver(**make_driver_data())

    db.session.add(driver)
    db.session.commit()

    return driver


# ---------------------------------------------------------
# LISTAGEM
# ---------------------------------------------------------

def test_driver_index_success(driver):
    response = driver.get("/driver/")

    assert response.status_code == 200


# ---------------------------------------------------------
# CRIAÇÃO
# ---------------------------------------------------------

def test_driver_create_get_success(driver):
    response = driver.get("/driver/create")

    assert response.status_code == 200


def test_driver_create_post_success(driver):
    with driver.application.app_context():
        response = driver.post(
            "/driver/create",
            data=make_driver_data(),
        )

        created_driver = db.session.query(Driver).all()

        assert response.status_code == 302
        assert len(created_driver) == 1
        assert created_driver[0].name == "test_driver"
        assert created_driver[0].cnh == "123456789"


def test_driver_create_post_invalid_data(driver):
    with driver.application.app_context():
        response = driver.post(
            "/driver/create",
            data=make_driver_data(
                admission_date="invalid_date",
            ),
        )

        assert response.status_code == 302
        assert db.session.query(Driver).count() == 0


# ---------------------------------------------------------
# ATUALIZAÇÃO
# ---------------------------------------------------------

def test_driver_update_get_success(driver):
    with driver.application.app_context():
        created_driver = create_driver()

        response = driver.get(
            f"/driver/{created_driver.id}/update"
        )

        assert response.status_code == 200


def test_driver_update_get_not_found(driver):
    response = driver.get("/driver/999/update")

    assert response.status_code == 302


def test_driver_update_post_success(driver):
    with driver.application.app_context():
        created_driver = create_driver()

        updated_data = make_driver_data(
            name="test_driver_updated",
            cnh="987654321",
            phone="987654321",
            licence_category=DrivingLicenceCategory.A.value,
            status=DriverStatus.UNAVAILABLE.value,
        )

        response = driver.post(
            f"/driver/{created_driver.id}/update",
            data=updated_data,
        )

        updated_driver = db.session.get(Driver, created_driver.id)

        assert response.status_code == 302
        assert updated_driver.name == "test_driver_updated"
        assert updated_driver.cnh == "987654321"
        assert updated_driver.status == DriverStatus.UNAVAILABLE


def test_driver_update_post_invalid_data(driver):
    with driver.application.app_context():
        created_driver = create_driver()

        response = driver.post(
            f"/driver/{created_driver.id}/update",
            data=make_driver_data(
                admission_date="invalid_date",
            ),
        )

        assert response.status_code == 302

        db.session.refresh(created_driver)

        assert created_driver.name == "test_driver"


# ---------------------------------------------------------
# EXCLUSÃO
# ---------------------------------------------------------

def test_driver_delete_post_success(driver):
    with driver.application.app_context():
        created_driver = create_driver()

        response = driver.post(
            f"/driver/{created_driver.id}/delete"
        )

        deleted_driver = db.session.get(Driver, created_driver.id)

        assert response.status_code == 302
        assert deleted_driver is None


def test_driver_delete_post_not_found(driver):
    response = driver.post("/driver/999/delete")

    assert response.status_code == 302
