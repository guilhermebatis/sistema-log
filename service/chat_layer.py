from datetime import date, timedelta

from app.models.financial_entry import  FinancialEntry, FinancialEntryType, FinancialEntryStatus
from app.models.financial_installment import FinancialInstallment, StatusFinancialInstallment
from service.home_layer import  receivable_totals_in_month
from sqlalchemy import select, func
from app.extensions import db


def identify(text):
    text = text.lower()
    if "7 dias" in text or "próxim" in text or "proxim" in text:
        return "due_payment_7days"
    if "vencid" in text or "atrasad" in text:
        return "overdue_payment"
    if "receber" in text:
        return "receivable"
    return None


def answer_question(question, user, text=None):
    if not (user.has_role("ADMIN") or user.has_role("FINANCIAL")):
        return "Você não tem permissão para ver valores."

    if question == "receivable":
        today = date.today()
        receivable, _ = receivable_totals_in_month(today.year, today.month)
        return f"Falta receber R$ {receivable:.2f} neste mês."


    elif question == "overdue_payment":
        stmt = (
            select(FinancialInstallment
            )
            .join(FinancialInstallment.financial_entry)
            .where(
                FinancialEntry.status == FinancialEntryStatus.ACTIVE,
                FinancialEntry.type == FinancialEntryType.PAYABLE,
                FinancialInstallment.status == StatusFinancialInstallment.PENDING,
                FinancialInstallment.due_date < date.today())
        )

        overdue_payment = db.session.execute(stmt).all()

        return f"Temos {len(overdue_payment)} parcelas vencidas para pagar"


    elif question == 'due_payment_7days':
        day_7 = date.today() + timedelta(days=7)

        stmt = (
            select(FinancialInstallment)
            .join(FinancialInstallment.financial_entry)
            .where(
                FinancialEntry.status == FinancialEntryStatus.ACTIVE,
                FinancialEntry.type == FinancialEntryType.PAYABLE,
                FinancialInstallment.status == StatusFinancialInstallment.PENDING,
                FinancialInstallment.due_date >= date.today(),
                FinancialInstallment.due_date <= day_7,
            )
        )

        due_payment_7days = db.session.execute(stmt).all()
        return f"Temos {len(due_payment_7days)} parcelas para pagar que irão vencer em 7 dias"

    return "Ainda não sei responder isso."