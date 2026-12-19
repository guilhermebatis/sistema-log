from sqlalchemy.exc import IntegrityError

from app.models import Route, Vehicle, Driver, vehicle
from app.models.Route import Route, RouteDelivery, StatusRoute
from app.models.driver import Driver, DriverStatus
from app.models.vehicle import Vehicle, VehicleStatus
from flask import flash
from app.extensions import db


def _validate_route(route: Route):
    if route is None:
        flash('Rota não informada.', 'danger')
        return False

    if not route.departure_date:
        flash('A data de saída é obrigatória.', 'danger')
        return False

    return True


def _validate_status_driver(route: Route, route_data):

    if route.driver and (
            not route_data or
            not route_data.driver or
            route.driver.id != route_data.driver.id
    ):
        if route.driver.status != DriverStatus.AVAILABLE:
            flash('Motorista indisponível.', 'warning')
            return False

    return True


def _update_status_driver(route, route_data):

    if not route_data:
        if route.driver:
            route.driver.status = DriverStatus.UNAVAILABLE

        return True

    data_driver = route_data.driver

    if data_driver and not route.driver:
        data_driver.status = DriverStatus.AVAILABLE

    elif route.driver:
        if data_driver and route.driver.id != data_driver.id:
            data_driver.status = DriverStatus.AVAILABLE

        route.driver.status = DriverStatus.UNAVAILABLE

    return True


def _validate_status_vehicle(route: Route, route_data):

    if  route.vehicle and (
        not route_data or
        not route_data.vehicle or
        route.vehicle.id != route_data.vehicle.id
    ):
        if route.vehicle.status != VehicleStatus.AVAILABLE:
            flash('Veiculo indisponível.', 'warning')
            return False

    return True


def _update_status_vehicle(route: Route, route_data):

    if not route_data:
        if route.vehicle:
            route.vehicle.status = VehicleStatus.UNAVAILABLE

        return True

    data_vehicle = route_data.vehicle

    if data_vehicle and not route.vehicle:
        data_vehicle.status = VehicleStatus.AVAILABLE

    elif route.vehicle:
        if data_vehicle and route.vehicle.id != data_vehicle.id:
            data_vehicle.status = VehicleStatus.AVAILABLE

        route.vehicle.status = VehicleStatus.UNAVAILABLE

    return True


def _validate_status_and_update(route: Route):

    if not route.id:
        route_data = None
    else:
        route_data = db.session.get(Route, route.id)

        if not route_data:
            flash('Rota não encontrada.', 'danger')
            return False

    if not _validate_status_driver(route, route_data):
        return False
    if not _validate_status_vehicle(route, route_data):
        return False
    if not _update_status_driver(route, route_data):
        return False
    if not _update_status_vehicle(route, route_data):
        return False

    return True


def create_route(route: Route):
    if not _validate_route(route):
        return False

    try:
        route.status = StatusRoute.PLANNED

        if not _validate_status_and_update(route):
            db.session.rollback()
            return False

        db.session.add(route)
        db.session.commit()

        flash('Rota cadastrada com sucesso.', 'success')
        return True

    except IntegrityError:
        db.session.rollback()
        flash('Erro ao cadastrar a rota.', 'danger')
        return False


def update_route(route: Route):
    if not _validate_route(route):
        return False

    data_route = db.session.get(Route, route.id)

    if not data_route:
        flash('	Rota não encontrada.', 'danger')
        return False

    if data_route.status != StatusRoute.PLANNED:
        flash('Somente rotas planejadas podem ser editadas.', 'warning')
        return False

    try:
        if not _validate_status_and_update(route):
            db.session.rollback()
            return False

        data_route.driver_id = route.driver_id
        data_route.vehicle_id = route.vehicle_id
        data_route.departure_date = route.departure_date

        db.session.commit()
        flash('	Rota atualizada com sucesso.', 'success')
        return True
    except IntegrityError:
        db.session.rollback()
        flash('Erro ao atualizar a rota. Verifique os dados informados.', 'danger')
        return False


def cancel_route(route: Route):
    route_data = db.session.get(Route, route.id)

    if route_data is None:
        flash('Rota não encontrada.', 'danger')
        return False

    if route_data.status != StatusRoute.PLANNED:
        flash('Somente rotas planejadas podem ser canceladas.', 'warning')
        return False

    try:

        if route_data.driver:
            route_data.driver.status = DriverStatus.AVAILABLE
        if route_data.vehicle:
            route_data.vehicle.status = VehicleStatus.AVAILABLE

        route_data.status = StatusRoute.CANCELLED

        db.session.commit()
        flash('Rota cancelada com sucesso.', 'success')
        return True

    except IntegrityError:
        db.session.rollback()
        flash('Erro ao cancelar a rota.', 'danger')
        return False


def _validate_route_delivery(route_delivery: RouteDelivery):
    if not route_delivery:
        flash('Dados da associação entre rota e entrega não informados.', 'danger')
        return False

    if not route_delivery.route_id:
        flash('É obrigatório informar a rota.', 'danger')
        return False

    data_route = db.session.get(Route, route_delivery.route_id)


    if not data_route:
        flash('Não foi possivel localizar a rota.', 'danger')
        return False

    query = db.session.query(RouteDelivery).join(Route).filter(
        RouteDelivery.delivery_id == route_delivery.delivery_id,
        Route.status.in_([
            StatusRoute.PLANNED,
            StatusRoute.IN_PROGRESS
        ])
    )

    if route_delivery.id:
        query = query.filter(RouteDelivery.id != route_delivery.id)

    if query.first():
        flash('Esta entrega já está vinculada a outra rota ativa.', 'warning')
        return False

    if data_route.status != StatusRoute.PLANNED:
        flash('Somente rotas planejadas podem ter suas entregas alteradas.', 'warning')
        return False

    if not route_delivery.delivery_id:
        flash('É obrigatório informar a entrega.', 'danger')
        return False

    if not route_delivery.sequence or route_delivery.sequence <= 0:
        flash('A sequência da entrega deve ser maior que zero.', 'danger')
        return False

    return True


def create_route_delivery(route_delivery: RouteDelivery):
    if not _validate_route_delivery(route_delivery):
        return False

    try:
        db.session.add(route_delivery)
        db.session.commit()
        flash('Entrega adicionada à rota com sucesso.', 'success')
        return True
    except IntegrityError:
        db.session.rollback()
        flash(
            'Não foi possível adicionar a entrega. Verifique se ela já está vinculada à rota ou se a sequência está ocupada.',
            'danger')
        return False


def update_route_delivery(route_delivery: RouteDelivery):
    if not _validate_route_delivery(route_delivery):
        return False

    data_route_delivery = db.session.get(RouteDelivery, route_delivery.id)

    if not data_route_delivery:
        flash('')
        return False

    data_route = db.session.get(Route, route_delivery.route_id)

    if not data_route:
        flash('')
        return False

    if data_route_delivery.route_id != route_delivery.route_id:
        flash('Não é permitido transferir uma entrega entre rotas por esta operação.', 'warning')
        return False

    old_sequence = data_route_delivery.sequence
    new_sequence = route_delivery.sequence

    if old_sequence == new_sequence:
        return True

    conflicting_delivery = None

    for item in data_route.route_deliveries:

        if item.id != route_delivery.id:
            if item.sequence == route_delivery.sequence:
                conflicting_delivery = item

    if not conflicting_delivery:
        data_route_delivery.sequence = new_sequence

    if conflicting_delivery:
        temp_sequence = max(
            item.sequence for item in data_route.route_deliveries
        ) + 1

    try:
        if conflicting_delivery:
            data_route_delivery.sequence = temp_sequence
            db.session.flush()
            conflicting_delivery.sequence = old_sequence
            db.session.flush()
            data_route_delivery.sequence = new_sequence
        else:
            data_route_delivery.sequence = new_sequence

        db.session.commit()
        flash('Rota atualizada com sucesso.', 'success')
        return True
    except IntegrityError:
        db.session.rollback()
        flash('Erro ao atualizar a rota.', 'danger')
        return False


def delete_route_delivery(route_delivery: RouteDelivery):

    if not route_delivery:
        flash('Dados da associação entre rota e entrega não informados.', 'danger')
        return False

    data_route_delivery = db.session.get(RouteDelivery, route_delivery.id)

    if not data_route_delivery:
        flash('Associação entre rota e entrega não encontrada.', 'danger')
        return False

    if data_route_delivery.route.status != StatusRoute.PLANNED:
        flash('Somente entregas de rotas planejadas podem ser removidas.', 'danger')
        return False

    try:
        db.session.delete(data_route_delivery)
        db.session.commit()
        flash('	Entrega removida da rota com sucesso.', 'success')
        return True
    except IntegrityError:
        db.session.rollback()
        flash('Não foi possível remover a entrega da rota.', 'danger')
        return False

