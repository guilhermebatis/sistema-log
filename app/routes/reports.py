from flask import Blueprint, request, url_for, redirect, render_template, flash, send_file
from app.decorators import permission_required
from datetime import date
from service.reports_layer import cost_report, build_costs_excel, income_and_expenses_report, build_financial_excel


reports_bp = Blueprint('report', __name__, url_prefix='/report')


@reports_bp.route('/')
@permission_required('report.access')
def index():
    return render_template('report/index.html')


@reports_bp.route('/costs/excel')
@permission_required('report.access')
def download_costs_excel():
    try:
        start = date.fromisoformat(request.args.get('start', ''))
        end = date.fromisoformat(request.args.get('end', ''))
    except ValueError:
        flash('Período inválido.', 'danger')
        return redirect(url_for('report.index'))

    if start > end:
        flash('A data inicial deve ser anterior à final.', 'danger')
        return redirect(url_for('report.index'))

    costs = cost_report(start, end)
    arquivo = build_costs_excel(costs)

    return send_file(
    arquivo,
    as_attachment=True,
    download_name=f"custos_{start}_{end}.xlsx",)


@reports_bp.route('/financial/excel')
@permission_required('report.access')
def download_income_and_expenses_excel():
    try:
        start = date.fromisoformat(request.args.get('start', ''))
        end = date.fromisoformat(request.args.get('end', ''))
    except ValueError:
        flash('Período inválido.', 'danger')
        return redirect(url_for('report.index'))

    if start > end:
        flash('A data inicial deve ser anterior à final.', 'danger')
        return redirect(url_for('report.index'))

    income, expenses = income_and_expenses_report(start, end)
    arquivo = build_financial_excel(income, expenses)

    return send_file(
    arquivo,
    as_attachment=True,
    download_name=f"receitas_despesas_{start}_{end}.xlsx")
