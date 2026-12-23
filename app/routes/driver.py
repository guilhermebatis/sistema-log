from flask import Blueprint, render_template, request, redirect, url_for, flash

from app.extensions import db
from app.models.driver import Driver
from app.models.driver import DriverStatus, DrivingLicenceCategory
from datetime import date, datetime
from service.driver_layer import create_driver_service, update_driver_service, delete_driver_service
from app.decorators import permission_required


driver_bp = Blueprint('driver', __name__, url_prefix='/driver')

@driver_bp.route('/')
@permission_required("driver.access")
def index():
    data = db.session.query(Driver).all()
    return render_template('driver/index.html', data=data)


@driver_bp.route('/create', methods=['GET', 'POST'])
@permission_required("driver.access")
def driver_create():
    if request.method == 'POST':
        # recive data from form
        driver_name = request.form.get('name', '').strip()
        driver_cnh = request.form.get('cnh', '').strip()
        driver_phone = request.form.get('phone', '').strip()
        driver_admission_date = request.form.get('admission_date', '').strip()
        driver_licence_category = request.form.get('licence_category', '').strip()
        driver_license_expiration_date = request.form.get('license_expiration_date', '').strip()
        driver_status = request.form.get('status', '').strip()

        # data tranformation
        try:
            driver_licence_category = DrivingLicenceCategory(driver_licence_category)
            driver_status = DriverStatus(driver_status)
            driver_admission_date = datetime.strptime(driver_admission_date, "%Y-%m-%d").date()
            driver_license_expiration_date = datetime.strptime(driver_license_expiration_date, "%Y-%m-%d").date()

        except ValueError:
            flash('Não foi possivel criar o motorista', 'danger')
            return redirect(url_for('driver.driver_create'))

        #Create drive in database
        new_driver = Driver(
            name = driver_name,
            cnh = driver_cnh,
            phone = driver_phone,
            admission_date = driver_admission_date,
            licence_category = driver_licence_category,
            license_expiration_date = driver_license_expiration_date,
            status = driver_status,
        )

        if create_driver_service(new_driver):
            return redirect(url_for('driver.index'))
        else:
            return redirect(url_for('driver.index'))

    return render_template("driver/create.html")


@driver_bp.route('/<int:id>/update', methods=['GET', 'POST'])
@permission_required("driver.access")
def driver_update(id):
    if request.method == 'GET':

        data = db.session.get(Driver, id)

        if not data:
            flash('Não foi possivel editar o motorista', 'danger')
            return redirect(url_for('driver.index'))

        return render_template("driver/update.html", data=data)

    if request.method == 'POST':

        data = db.session.get(Driver, id)

        if not data:
            flash('Não foi possivel editar o motorista', 'danger')
            return redirect(url_for('driver.index'))

        driver_name = request.form.get('name', '').strip()
        driver_cnh =  request.form.get('cnh', '').strip()
        driver_phone = request.form.get('phone', '').strip()
        driver_admission_date = request.form.get('admission_date', '').strip()
        driver_licence_category = request.form.get('licence_category', '').strip()
        driver_license_expiration_date = request.form.get('license_expiration_date', '').strip()
        driver_status = request.form.get('status', '').strip()


        # data tranformation
        try:
            driver_licence_category = DrivingLicenceCategory(driver_licence_category)
            driver_status = DriverStatus(driver_status)
            driver_admission_date = datetime.strptime(driver_admission_date, "%Y-%m-%d").date()
            driver_license_expiration_date = datetime.strptime(driver_license_expiration_date, "%Y-%m-%d").date()
        except:
            flash('Não foi possivel criar o motorista', 'danger')
            return redirect(url_for('driver.driver_update', id=id))

        #Update Driver
        data.name = driver_name
        data.cnh = driver_cnh
        data.phone = driver_phone
        data.admission_date = driver_admission_date
        data.licence_category = driver_licence_category
        data.license_expiration_date = driver_license_expiration_date
        data.status = driver_status

        if update_driver_service(data):
            return redirect(url_for('driver.index'))
        else:
            return redirect(url_for('driver.driver_update', id=id))


@driver_bp.route('/<int:id>/delete', methods=['POST'])
@permission_required("driver.access")
def driver_delete(id):
    data = db.session.get(Driver, id)

    if not data:
        flash('Não foi possivel editar o motorista', 'danger')
        return redirect(url_for('driver.index'))

    if delete_driver_service(data):
        return redirect(url_for('driver.index'))
    else:
        return redirect(url_for('driver.index'))