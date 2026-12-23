from flask import Blueprint, render_template, request, redirect, url_for, flash

from app.extensions import db
from app.models.delivery import Delivery, DeliveryItem
from app.models.order_service import OrderItem
from service.delivery_layer import create_delivery_item_service, update_delivery_item_service, delete_delivery_item_service
from app.decorators import permission_required


delivery_itens_bp = Blueprint('delivery_itens', __name__, url_prefix='/delivery_itens')


@delivery_itens_bp.route('/')
@permission_required('delivery.access')
def index():
    delivery_itens_data = db.session.query(DeliveryItem).all()
    delivery_data = db.session.query(Delivery).all()

    return render_template('delivery_itens/index.html',
                           deliveries=delivery_data,
                           delivery_itens=delivery_itens_data)


@delivery_itens_bp.route('<int:id>/info', methods=['GET'])
@permission_required('delivery.access')
def info(id):
    delivery_itens_data = db.session.get(DeliveryItem, id)

    if not delivery_itens_data:
        flash('Não foi possivel localizar o item da entrega')
        return redirect(url_for('delivery_itens.index'))

    delivery_data = delivery_itens_data.delivery

    return render_template('delivery_itens/info.html',
                           delivery=delivery_data,
                           delivery_itens=delivery_itens_data)


@delivery_itens_bp.route('/create/<int:delivery_id>', methods=['GET', 'POST'])
@permission_required('delivery.access')
def create_delivery_itens(delivery_id):
    if request.method == 'GET':

        selected_delivery = db.session.get(Delivery, delivery_id)

        if not selected_delivery:
            flash('Não foi possível localizar a entrega.', 'danger')
            return redirect(url_for('delivery.index'))

        order_items_data = selected_delivery.order_service.order_items


        return render_template(
            'delivery_itens/create.html',
            order_items=order_items_data,
            selected_delivery=selected_delivery
        )

    if request.method == 'POST':
        delivery_itens_order_item_id = request.form.get('order_item_id', '').strip()
        delivery_itens_quantity = request.form.get('quantity', '').strip()

        try:
            delivery_itens_order_item_id = int(delivery_itens_order_item_id)
            delivery_itens_quantity = int(delivery_itens_quantity)
        except ValueError:
            flash('Não foi possivel criar o item da entrega, somente numeros nos campos numericos', 'danger')
            return redirect(url_for('delivery_itens.create_delivery_itens'))

        new_delivery_itens = DeliveryItem(
            order_item_id = delivery_itens_order_item_id,
            delivery_id=delivery_id,
            quantity = delivery_itens_quantity,
        )

        if create_delivery_item_service(new_delivery_itens):

            return redirect(url_for('delivery.info', id=delivery_id))

        return redirect(url_for('delivery_itens.create_delivery_itens'))


@delivery_itens_bp.route('<int:id>/update', methods=['GET', 'POST'])
@permission_required('delivery.access')
def update_delivery_itens(id):
    if request.method == 'GET':

        delivery_itens_data = db.session.get(DeliveryItem, id)

        if not delivery_itens_data:
            flash('Não foi possivel localizar o item', 'danger')
            return redirect(url_for('delivery_itens.index'))
        order_items_data = db.session.query(OrderItem).all()
        deliveries_data = db.session.query(Delivery).all()

        return render_template(
            'delivery_itens/update.html',
            delivery_item=delivery_itens_data,
            order_items=order_items_data,
            deliveries=deliveries_data,
        )

    if request.method == 'POST':


        delivery_itens_quantity = request.form.get('quantity', '').strip()

        try:
            delivery_itens_quantity = int(delivery_itens_quantity)

        except ValueError:
            flash('Não foi possivel criar o item da entrega, somente numeros nos campos numericos', 'danger')
            return redirect(url_for('delivery_itens.update_delivery_itens', id=id))

        delivery_item = DeliveryItem(
            id = id,
            quantity = delivery_itens_quantity,
        )

        if update_delivery_item_service(delivery_item):

            delivery_item_data = db.session.get(DeliveryItem, id)

            return redirect(url_for('delivery.info', id=delivery_item_data.delivery_id))
        else:
            return redirect(url_for('delivery_itens.update_delivery_itens', id=id))


@delivery_itens_bp.route('/<int:id>/delete', methods=['POST'])
@permission_required('delivery.access')
def delete_delivery_itens(id):
    delivery_item = db.session.get(DeliveryItem, id)

    if not delivery_item:
        flash('Erro ao localizar o item da entrega', 'danger')
        return redirect(url_for('delivery.index'))

    delete_delivery_item_service(delivery_item)
    return redirect(url_for('delivery.info', id=delivery_item.delivery_id))