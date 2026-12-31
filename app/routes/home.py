from flask import Blueprint, render_template, request
from flask_login import login_required
from service.home_layer import get_dashboard_data
from datetime import date


home_bp = Blueprint('home', __name__)

@home_bp.route('/')
@login_required
def index():
    try:
        year, month = map(int, request.args.get('month', '').split('-'))
        date(year, month, 1)
    except ValueError:
        today = date.today()
        year, month = today.year, today.month

    data = get_dashboard_data(year, month)
    return render_template('home/index.html', data=data)

