from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from app.models.operational_cost import OperationalCost, OperationalCostStatus
from sqlalchemy import select
from app.extensions import db
from sqlalchemy.orm import selectinload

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