from flask import Blueprint, render_template, request, redirect, url_for, flash

from app.extensions import db
from app.models import Delivery
from app.models.Route import Route, RouteDelivery, StatusRoute
from app.models.delivery import StatusDelivery
from app.models.driver import Driver, DriverStatus
from app.models.vehicle import Vehicle, VehicleStatus

from service import route_layer

from datetime import datetime
from app.decorators import permission_required


routes_bp = Blueprint('routes', __name__, url_prefix='/routes')


@routes_bp.route('/')
@permission_required("route.access")
def index():
    data = db.session.query(Route).all()
    return render_template("routes/index.html", data=data)


@routes_bp.route('/<int:route_id>/info')
@permission_required("route.access")
def info(route_id):
    route_data = db.session.get(Route, route_id)

    if not route_data:
        flash('Rota não encontrada.', 'danger')
        return redirect(url_for('routes.index'))

    vehicle_data = route_data.vehicle

    route_total_weight, route_total_cubage = route_layer._calculate_route_load(route_data)

    if vehicle_data:
        available_weight = vehicle_data.cargo_capacity_kg - route_total_weight
        available_cubage = vehicle_data.cargo_capacity_m3 - route_total_cubage
    else:
        available_weight = None
        available_cubage = None

    return render_template(
        "routes/info.html",
        data=route_data,
        route_deliveries=route_data.route_deliveries,
        vehicle_data=vehicle_data,
        route_total_weight=route_total_weight,
        route_total_cubage=route_total_cubage,
        available_weight=available_weight,
        available_cubage=available_cubage
    )


@routes_bp.route('/create', methods=['GET', 'POST'])
@permission_required("route.access")
def create_route():
    if request.method == 'GET':
        drivers = db.session.query(Driver).filter_by(
            status=DriverStatus.AVAILABLE
        ).all()

        vehicles = db.session.query(Vehicle).filter_by(
            status=VehicleStatus.AVAILABLE
        ).all()

        return render_template(
            "routes/create.html",
            drivers=drivers,
            vehicles=vehicles
        )

    route_driver_id = request.form.get('route_driver_id', default=None)
    route_vehicle_id = request.form.get('route_vehicle_id', default=None)
    route_departure_date = request.form.get(
        'route_departure_date', ''
    ).strip()

    try:
        if route_driver_id:
            route_driver_id = int(route_driver_id)

        if route_vehicle_id:
            route_vehicle_id = int(route_vehicle_id)

        route_departure_date = datetime.strptime(
            route_departure_date, "%Y-%m-%dT%H:%M"
        )

    except (ValueError, TypeError):
        flash('Data de saída ou identificação dos recursos inválida.', 'danger')
        return redirect(url_for('routes.create_route'))

    driver = db.session.get(Driver, route_driver_id)
    vehicle = db.session.get(Vehicle, route_vehicle_id)

    route = Route(
        driver=driver,
        vehicle=vehicle,
        status=StatusRoute.PLANNED,
        departure_date=route_departure_date
    )

    if route_layer.create_route(route):
        return redirect(url_for('routes.index'))

    return redirect(url_for('routes.create_route'))


@routes_bp.route('/<int:route_id>/update', methods=['GET', 'POST'])
@permission_required("route.access")
def update_route(route_id):
    if request.method == "GET":
        data_route = db.session.get(Route, route_id)

        if not data_route:
            flash('Rota não encontrada.', 'danger')
            return redirect(url_for('routes.index'))

        drivers = db.session.query(Driver).filter(
            (Driver.status == DriverStatus.AVAILABLE) |
            (Driver.id == data_route.driver_id)
        ).all()

        vehicles = db.session.query(Vehicle).filter(
            (Vehicle.status == VehicleStatus.AVAILABLE) |
            (Vehicle.id == data_route.vehicle_id)
        ).all()

        return render_template(
            "routes/update.html",
            data=data_route,
            drivers=drivers,
            vehicles=vehicles
        )

    route_driver_id = request.form.get('route_driver_id', default=None)
    route_vehicle_id = request.form.get('route_vehicle_id', default=None)
    route_departure_date = request.form.get(
        'route_departure_date', ''
    ).strip()

    try:
        if route_driver_id:
            route_driver_id = int(route_driver_id)

        if route_vehicle_id:
            route_vehicle_id = int(route_vehicle_id)

        route_departure_date = datetime.strptime(
            route_departure_date, "%Y-%m-%dT%H:%M"
        )

    except (ValueError, TypeError):
        flash('Data de saída ou identificação dos recursos inválida.', 'danger')
        return redirect(
            url_for('routes.update_route', route_id=route_id)
        )

    driver = db.session.get(Driver, route_driver_id)
    vehicle = db.session.get(Vehicle, route_vehicle_id)

    route = Route(
        id=route_id,
        driver=driver,
        vehicle=vehicle,
        departure_date=route_departure_date
    )

    if route_layer.update_route(route):
        return redirect(url_for('routes.info', route_id=route_id))

    return redirect(url_for('routes.update_route', route_id=route_id))


@routes_bp.route('/<int:route_id>/cancel', methods=['POST'])
@permission_required("route.access")
def cancell_route(route_id):
    data_route = db.session.get(Route, route_id)

    if not data_route:
        flash('Rota não encontrada.', 'danger')
        return redirect(url_for('routes.index'))

    route_layer.cancel_route(data_route)

    return redirect(url_for('routes.index'))


@routes_bp.route('/<int:route_id>/start_route', methods=['POST'])
@permission_required("route.access")
def start_route(route_id):
    data_route = db.session.get(Route, route_id)

    if not data_route:
        flash('Rota não encontrada.', 'danger')
        return redirect(url_for('routes.index'))

    route_layer.start_route(data_route)
    return redirect(url_for('routes.info', route_id=route_id))


@routes_bp.route('/<int:route_id>/completed_route', methods=['POST'])
@permission_required("route.access")
def completed_route(route_id):
    data_route = db.session.get(Route, route_id)

    if not data_route:
        flash('Rota não encontrada.', 'danger')
        return redirect(url_for('routes.index'))

    route_layer.completed_route(data_route)
    return redirect(url_for('routes.info', route_id=route_id))


@routes_bp.route('/<int:route_id>/create_route_delivery', methods=['GET', 'POST'])
@permission_required("route.access")
def create_route_delivery(route_id):
    if request.method == "GET":
        data_route = db.session.get(Route, route_id)

        if not data_route:
            flash('Não foi possivel localizar a route', 'danger')
            return redirect(url_for('routes.index'))

        data_delivery = (
            db.session.query(Delivery)
            .filter(
                Delivery.status == StatusDelivery.PENDING,
                ~Delivery.route_deliveries.any(
                    RouteDelivery.route.has(
                        Route.status.in_([
                            StatusRoute.PLANNED,
                            StatusRoute.IN_PROGRESS
                        ])
                    )
                )
            )
            .all()
        )

        return render_template(
            "routes/create_route_delivery.html",
            data_route=data_route,
            data_delivery=data_delivery
        )

    elif request.method == "POST":

        route_delivery_delivery_id = request.form.get(
            'route_delivery_delivery_id', ''
        ).strip()

        route_delivery_sequence = request.form.get(
            'route_delivery_sequence', ''
        ).strip()

        try:
            route_delivery_delivery_id = int(route_delivery_delivery_id)
            route_delivery_sequence = int(route_delivery_sequence)

        except (ValueError, TypeError):
            flash('Identificação dos recursos ou sequência inválida.', 'danger')
            return redirect(url_for('routes.create_route_delivery', route_id=route_id))

        delivery_data = db.session.get(Delivery, route_delivery_delivery_id)

        route_delivery = RouteDelivery(
            route_id=route_id,
            delivery=delivery_data,
            sequence=route_delivery_sequence
        )

        if route_layer.create_route_delivery(route_delivery):
            return redirect(
                url_for('routes.info', route_id=route_id)
            )

        return redirect(url_for('routes.info', route_id=route_id))


@routes_bp.route('/route_delivery/<int:route_delivery_id>/update', methods=['GET', 'POST'])
@permission_required("route.access")
def update_route_delivery(route_delivery_id):
    if request.method == "GET":
        data_route_delivery = db.session.get(
            RouteDelivery, route_delivery_id
        )

        if not data_route_delivery:
            flash('Entrega da rota não encontrada.', 'danger')
            return redirect(url_for('routes.index'))

        data_delivery = db.session.query(Delivery).filter(
            (Delivery.status == StatusDelivery.PENDING) |
            (Delivery.status == StatusDelivery.CANCELLED) |
            (Delivery.status == StatusDelivery.FAILED) |
            (Delivery.id == data_route_delivery.delivery_id)
        ).all()

        return render_template(
            "routes/update_route_delivery.html",
            data=data_route_delivery,
            data_delivery=data_delivery
        )

    elif request.method == "POST":

        data_route_delivery = db.session.get(
            RouteDelivery, route_delivery_id
        )

        if not data_route_delivery:
            flash('Entrega da rota não encontrada.', 'danger')
            return redirect(url_for('routes.index'))

        route_delivery_sequence = request.form.get(
            'route_delivery_sequence', ''
        ).strip()

        try:
            route_delivery_sequence = int(route_delivery_sequence)

        except (ValueError, TypeError):
            flash('Identificação da entrega ou sequência inválida.', 'danger')
            return redirect(
                url_for(
                    'routes.update_route_delivery',
                    route_delivery_id=route_delivery_id
                )
            )

        route_delivery = RouteDelivery(
            id=route_delivery_id,
            route_id=data_route_delivery.route_id,
            delivery_id=data_route_delivery.delivery_id,
            sequence=route_delivery_sequence
        )

        if route_layer.update_route_delivery(route_delivery):
            return redirect(
                url_for('routes.info', route_id=data_route_delivery.route_id)
            )

        return redirect(
            url_for(
                'routes.update_route_delivery',
                route_delivery_id=route_delivery_id
            )
        )


@routes_bp.route('/route_delivery/<int:route_delivery_id>/delete', methods=['POST'])
@permission_required("route.access")
def delete_route_delivery(route_delivery_id):
    data_route_delivery = db.session.get(
        RouteDelivery, route_delivery_id
    )

    if not data_route_delivery:
        flash('Entrega da rota não encontrada.', 'danger')
        return redirect(url_for('routes.index'))

    route_id = data_route_delivery.route_id

    route_layer.delete_route_delivery(data_route_delivery)

    return redirect(url_for('routes.info', route_id=route_id))


@routes_bp.route('/route_delivery/<int:route_delivery_id>/complete_route_delivery', methods=['POST'])
@permission_required("route.access")
def complete_route_delivery(route_delivery_id):
    data_route_delivery = db.session.get(RouteDelivery, route_delivery_id)

    if not data_route_delivery:
        flash('Entrega da rota não encontrada.', 'danger')
        return redirect(url_for('routes.index'))

    data_route = data_route_delivery.route

    if not data_route:
        flash('Rota associada à entrega não encontrada.', 'danger')
        return redirect(url_for('routes.index'))

    route_layer.complete_route_delivery(data_route_delivery)
    return redirect(url_for('routes.info', route_id=data_route.id))


@routes_bp.route('/route_delivery/<int:route_delivery_id>/fail_route_delivery', methods=['POST'])
@permission_required("route.access")
def fail_route_delivery(route_delivery_id):
    data_route_delivery = db.session.get(RouteDelivery, route_delivery_id)

    if not data_route_delivery:
        flash('Entrega da rota não encontrada.', 'danger')
        return redirect(url_for('routes.index'))

    data_route = data_route_delivery.route

    if not data_route:
        flash('Rota associada à entrega não encontrada.', 'danger')
        return redirect(url_for('routes.index'))

    route_layer.fail_route_delivery(data_route_delivery)
    return redirect(url_for('routes.info', route_id=data_route.id))