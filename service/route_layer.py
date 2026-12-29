from sqlalchemy.exc import IntegrityError

from app.models.delivery import StatusDelivery, Delivery
from app.models.Route import Route, RouteDelivery, StatusRoute
from app.models.driver import Driver, DriverStatus
from app.models.vehicle import Vehicle, VehicleStatus
from flask import flash
from app.extensions import db
from datetime import datetime

def _validate_route(route: Route):
    if route is None:
        flash('Rota não informada.', 'danger')
        return False

    if not route.departure_date:
        flash('A data de saída é obrigatória.', 'danger')
        return False

    return True


def _validate_status_driver(route: Route, route_data):

    if not route:
        flash('Rota não encontrada.', 'danger')
        return False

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
    try:

        if not _validate_route(route):
            return False

        route.status = StatusRoute.PLANNED

        db.session.add(route)

        if not _validate_status_and_update(route):
            db.session.rollback()
            return False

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


def start_route(route: Route):
    route_data = db.session.get(Route, route.id)

    if not route_data:
        flash('	Rota não encontrada.', 'danger')
        return False

    if route_data.status != StatusRoute.PLANNED:
        flash('Apenas rotas planejadas podem ser iniciadas.', 'warning')
        return False

    if not route_data.vehicle or not route_data.driver:
        flash('	Associe um motorista e um veículo antes de iniciar a rota.', 'warning')
        return False

    route_delivery_data = route_data.route_deliveries

    if not route_delivery_data:
        flash('	Adicione pelo menos uma entrega à rota antes de iniciá-la.', 'warning')
        return False

    if not _validate_route_capacity(route_data):
        return False

    try:

        for un_route_delivery_data in route_delivery_data:
            if un_route_delivery_data.delivery.status != StatusDelivery.PENDING:
                flash('Todas as entregas devem estar pendentes.', 'warning')
                return False

        for un_route_delivery_data in route_delivery_data:
            un_route_delivery_data.delivery.status = StatusDelivery.IN_PROGRESS

        route_data.status = StatusRoute.IN_PROGRESS
        route_data.started_at = datetime.now()
        route_data.vehicle.status = VehicleStatus.IN_ROUTE
        route_data.driver.status = DriverStatus.IN_ROUTE

        db.session.commit()
        flash('Rota Iniciada com sucesso.', 'success')
        return True

    except IntegrityError:
        db.session.rollback()
        flash('	Não foi possível iniciar a rota. Tente novamente.', 'danger')
        return False


def completed_route(route: Route):
    route_data = db.session.get(Route, route.id)

    if not route_data:
        flash('Rota não encontrada.', 'danger')
        return False

    if route_data.status != StatusRoute.IN_PROGRESS:
        flash('	Apenas rotas em andamento podem ser concluídas.', 'warning')
        return False

    route_delivery_data = route_data.route_deliveries

    if not route_delivery_data:
        flash('A rota não possui entregas vinculadas.', 'warning')
        return False

    for un_route_delivery_data in route_delivery_data:
        if not (un_route_delivery_data.delivery.status == StatusDelivery.COMPLETED or
            un_route_delivery_data.delivery.status == StatusDelivery.CANCELLED or
            un_route_delivery_data.delivery.status == StatusDelivery.FAILED
            ):
            flash('	Todas as entregas precisam estar finalizadas para concluir a rota.', 'warning')
            return False

    try:
        route_data.status = StatusRoute.COMPLETED
        route_data.finished_at = datetime.now()
        route_data.vehicle.status = VehicleStatus.AVAILABLE
        route_data.driver.status = DriverStatus.AVAILABLE

        db.session.commit()
        flash('Rota compleada com sucesso.', 'success')
        return True
    except IntegrityError:
        db.session.rollback()
        flash('	Não foi possível concluir a rota. Tente novamente.', 'danger')
        return False


def _validate_route_delivery(route_delivery: RouteDelivery):
    with db.session.no_autoflush:
        if not route_delivery:
            flash('Dados da associação entre rota e entrega não informados.', 'danger')
            return False

        if not route_delivery.route_id:
            flash('É obrigatório informar a rota.', 'danger')
            return False

        data_delivery = route_delivery.delivery

        if not data_delivery:
            data_delivery = db.session.get(Delivery, route_delivery.delivery_id)

        if not data_delivery:
            flash('Entrega não localizada', 'danger')
            return False

        if not data_delivery:
            flash('É obrigatório informar uma entrega.', 'danger')
            return False

        if data_delivery.status != StatusDelivery.PENDING:
            flash('Somente entregas pendentes podem ser associadas a uma rota.', 'danger')
            return False

        data_route = db.session.get(Route, route_delivery.route_id)


        if not data_route:
            flash('Não foi possivel localizar a rota.', 'danger')
            return False

        query = db.session.query(RouteDelivery).join(Route).filter(
            RouteDelivery.delivery_id == data_delivery.id,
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

        if not route_delivery.sequence or route_delivery.sequence <= 0:
            flash('A sequência da entrega deve ser maior que zero.', 'danger')
            return False

    return True


def _calculate_route_load(route_data):
    route_total_weight = 0
    route_total_cubage = 0

    for route_delivery_data in route_data.route_deliveries:
        delivery = route_delivery_data.delivery

        for delivery_item in delivery.delivery_itens:

            route_total_weight += delivery_item.weight
            route_total_cubage += delivery_item.cubage

    return route_total_weight, route_total_cubage


def _calculate_delivery_load(delivery):

    if not delivery:
        return None

    if not delivery.delivery_itens:
        return None

    delivery_total_weight = 0
    delivery_total_cubage = 0

    for delivery_item in delivery.delivery_itens:
        delivery_total_weight += delivery_item.weight
        delivery_total_cubage += delivery_item.cubage

    return delivery_total_weight, delivery_total_cubage


def _validate_route_capacity(route_data):
    vehicle = db.session.get(Vehicle, route_data.vehicle_id)

    if not vehicle:
        return False

    total_weight, total_cubage = _calculate_route_load(route_data)

    if vehicle.cargo_capacity_kg < total_weight:
        flash('A carga ultrapassa a capacidade máxima de peso do veículo.', 'danger')
        return False
    if vehicle.cargo_capacity_m3 < total_cubage:
        flash('A carga ultrapassa a capacidade máxima de cubagem do veículo.', 'danger')
        return False

    return True


def _validate_capacity_vehile_in_route(route_delivery: RouteDelivery):
    route_data = db.session.get(Route, route_delivery.route_id)

    vehicle_data = db.session.get(Vehicle, route_data.vehicle_id)

    route_total_weight, route_total_cubage = _calculate_route_load(route_data)

    delivery_load = _calculate_delivery_load(route_delivery.delivery)

    if delivery_load is None:
        flash('A entrega não possui itens.', 'danger')
        return False

    delivery_total_weight, delivery_total_cubage = delivery_load

    delivery_ids = {
        item.delivery_id for item in route_data.route_deliveries
    }

    total_weight = route_total_weight
    total_cubage = route_total_cubage

    if route_delivery.delivery_id not in delivery_ids:
        total_weight += delivery_total_weight
        total_cubage += delivery_total_cubage

    if vehicle_data.cargo_capacity_kg < total_weight:
        flash('A carga ultrapassa a capacidade máxima de peso do veículo.', 'danger')
        return False

    if vehicle_data.cargo_capacity_m3 < total_cubage:
        flash('A carga ultrapassa a capacidade máxima de cubagem do veículo.', 'danger')
        return False

    return True


def create_route_delivery(route_delivery):
    with db.session.no_autoflush:
        if not _validate_route_delivery(route_delivery):
            return False

        if not _validate_capacity_vehile_in_route(route_delivery):
            return False

    try:
        db.session.add(route_delivery)
        db.session.commit()
        flash('Entrega adicionada à rota com sucesso.', 'success')
        return True

    except IntegrityError:
        db.session.rollback()
        flash('Erro ao adicionar entrega à rota.', 'danger')
        return False


def update_route_delivery(route_delivery: RouteDelivery):
    if not _validate_route_delivery(route_delivery):
        return False

    data_route_delivery = db.session.get(RouteDelivery, route_delivery.id)

    if not data_route_delivery:
        flash('Associação entre rota e entrega não encontrada.', 'danger')
        return False

    data_route = db.session.get(Route, route_delivery.route_id)

    if not data_route:
        flash('	Rota não encontrada.', 'danger')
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


def complete_route_delivery(route_delivery: RouteDelivery):
    route_delivery_data = db.session.get(RouteDelivery, route_delivery.id)

    if not route_delivery_data:
        flash('Entrega não encontrada na rota.', 'danger')
        return False

    route_data = route_delivery_data.route

    if not route_data:
        flash('	Entrega não encontrada.', 'danger')
        return False

    if route_data.status != StatusRoute.IN_PROGRESS:
        flash('A entrega não está em andamento e não pode ser concluída.', 'warning')
        return False

    delivery_data = route_delivery_data.delivery

    if not delivery_data:
        flash('Entrega não encontrada.', 'danger')
        return False

    if delivery_data.status != StatusDelivery.IN_PROGRESS:
        flash('Apenas entregas de rotas em andamento podem ser concluídas.', 'warning')
        return False

    try:
        delivery_data.status = StatusDelivery.COMPLETED
        db.session.commit()
        flash('Entrega concluída com sucesso!', 'success')
        return True
    except IntegrityError:
        db.session.rollback()
        flash('Não foi possível concluir a entrega. Tente novamente.', 'danger')
        return False


def fail_route_delivery(route_delivery: RouteDelivery):
    route_delivery_data = db.session.get(RouteDelivery, route_delivery.id)

    if not route_delivery_data:
        flash('Entrega não encontrada na rota.', 'danger')
        return False

    route_data = route_delivery_data.route

    if not route_data:
        flash('	Entrega não encontrada.', 'danger')
        return False

    if route_data.status != StatusRoute.IN_PROGRESS:
        flash('A entrega não está em andamento e não pode ser concluída.', 'warning')
        return False

    delivery_data = route_delivery_data.delivery

    if not delivery_data:
        flash('Entrega não encontrada.', 'danger')
        return False

    if delivery_data.status != StatusDelivery.IN_PROGRESS:
        flash('Apenas entregas de rotas em andamento podem ser marcadas como falha.', 'warning')
        return False

    try:
        delivery_data.status = StatusDelivery.FAILED
        db.session.commit()
        flash('Entrega marcada como falha com sucesso.', 'success')
        return True
    except IntegrityError:
        db.session.rollback()
        flash('	Não foi possível registrar a falha da entrega. Tente novamente.', 'danger')
        return False