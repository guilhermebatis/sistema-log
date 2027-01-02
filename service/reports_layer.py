from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from app.models.operational_cost import OperationalCost, OperationalCostStatus
from app.models.financial_entry import FinancialEntry, FinancialEntryStatus, FinancialEntryType
from app.models.financial_installment import FinancialInstallment, StatusFinancialInstallment
from sqlalchemy import select
from app.extensions import db
from sqlalchemy.orm import selectinload, contains_eager

def cost_report(start, end):
    if not start or not end:
        return False

    stmt = (
        select(OperationalCost)
        .options(
            selectinload(OperationalCost.vehicle))
        .where(
            OperationalCost.cost_date >= start,
            OperationalCost.cost_date <= end,
            OperationalCost.status == OperationalCostStatus.ACTIVE,
        )
        .order_by(OperationalCost.cost_date.desc())
    )

    return db.session.scalars(stmt).all()


def income_and_expenses_report(start, end):
    if not start or not end:
        return False

    stmt = (
        select(FinancialInstallment)
        .join(FinancialInstallment.financial_entry)
        .options(contains_eager(FinancialInstallment.financial_entry)
        )
        .where(
            FinancialEntry.status == FinancialEntryStatus.ACTIVE,
            FinancialInstallment.due_date >= start,
            FinancialInstallment.due_date <= end,

        ).order_by(FinancialInstallment.due_date.desc())
    )

    income = stmt.where(
        FinancialEntry.type == FinancialEntryType.RECEIVABLE
    )

    expenses = stmt.where(
        FinancialEntry.type == FinancialEntryType.PAYABLE
    )

    income_report = db.session.scalars(income).all()
    expense_report = db.session.scalars(expenses).all()

    return income_report, expense_report


def build_costs_excel(costs):
    wb = Workbook()
    ws = wb.active
    ws.title = "Custos"
    ws.append(["Data", "Descrição", "Categoria", "Fonte", "Valor",
               "Entrega", "Veículo", "Motorista", "Criado por"])

    for cost in costs:
        ws.append([cost.cost_date,
                   cost.description,
                   cost.category.value,
                   cost.source.value,
                   cost.amount,
                   cost.delivery_id or "-",
                   cost.vehicle.license_plate if cost.vehicle else "-",
                   cost.driver_id or "-",
                   cost.created_by])
        # descrição sempre como texto, mesmo que comece com "="
        ws.cell(row=ws.max_row, column=2).data_type = "s"

    ws.append(["TOTAL", "", "", "", sum(cost.amount for cost in costs)])

    # bordas em toda a tabela e formatos
    linha = Side(style="thin")
    for row in ws.iter_rows():
        for cell in row:
            cell.border = Border(left=linha, right=linha, top=linha, bottom=linha)

    for row in ws.iter_rows(min_row=2):
        row[0].number_format = "DD/MM/YYYY"
        row[4].number_format = 'R$ #,##0.00'

    # cabeçalho: amarelo, negrito e centralizado
    for cell in ws[1]:
        cell.fill = PatternFill(fill_type="solid", fgColor="FFFF00")
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal="center")

    for cell in ws[ws.max_row]:
        cell.font = Font(bold=True)

    larguras = {"A": 14, "B": 40, "C": 12, "D": 12, "E": 15,
                "F": 10, "G": 12, "H": 12, "I": 12}
    for coluna, largura in larguras.items():
        ws.column_dimensions[coluna].width = largura

    arquivo = BytesIO()
    wb.save(arquivo)
    arquivo.seek(0)
    return arquivo


def style_sheet(ws, widths, money_column, total_rows):
    side = Side(style="thin")
    border = Border(left=side, right=side, top=side, bottom=side)

    for row in ws.iter_rows():
        for cell in row:
            cell.border = border

    for row in ws.iter_rows(min_row=2):
        row[0].number_format = "DD/MM/YYYY"
        row[money_column].number_format = 'R$ #,##0.00'

    for cell in ws[1]:
        cell.fill = PatternFill(fill_type="solid", fgColor="FFFF00")
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal="center")

    for row in ws.iter_rows(min_row=ws.max_row - total_rows + 1):
        for cell in row:
            cell.font = Font(bold=True)

    for column, width in widths.items():
        ws.column_dimensions[column].width = width


def build_financial_excel(income_report, expense_report):
    wb = Workbook()
    ws = wb.active
    ws.title = "Receitas e despesas"
    ws.append(["Vencimento", "Descrição", "Tipo", "Status", "Valor"])

    installments = sorted(income_report + expense_report, key=lambda i: i.due_date)

    for installment in installments:
        entry = installment.financial_entry
        is_income = entry.type == FinancialEntryType.RECEIVABLE
        status = "Pago" if installment.status == StatusFinancialInstallment.PAID else "Pendente"

        ws.append([installment.due_date,
                   entry.description,
                   "Receita" if is_income else "Despesa",
                   status,
                   installment.amount])
        ws.cell(row=ws.max_row, column=2).data_type = "s"

    total_income = sum(i.amount for i in income_report)
    total_expenses = sum(i.amount for i in expense_report)

    ws.append(["TOTAL RECEITAS", "", "", "", total_income])
    ws.append(["TOTAL DESPESAS", "", "", "", total_expenses])
    ws.append(["SALDO PREVISTO", "", "", "", total_income - total_expenses])

    style_sheet(ws, {"A": 20, "B": 40, "C": 12, "D": 12, "E": 16},
                money_column=4, total_rows=3)

    file = BytesIO()
    wb.save(file)
    file.seek(0)
    return file
