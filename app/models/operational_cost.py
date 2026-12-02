from enum import Enum

from _pytest._code import source

from app.extensions import db
from sqlalchemy import CheckConstraint


class OperationalCostCategory(Enum):
    FUEL = 'FUEL'
    TOLL = 'TOLL'
    INSURANCE = 'INSURANCE'
    MAINTENANCE = 'MAINTENANCE'
    EMPLOYEE_EXPENSE = 'EMPLOYEE_EXPENSE'
    OTHER = 'OTHER'


class OperationalCostSource(Enum):
    DELIVERY = 'DELIVERY'
    VEHICLE = 'VEHICLE'
    DRIVER ='DRIVER'
    GENERAL = 'GENERAL'


class OperationalCostStatus(Enum):
    ACTIVE = 'ACTIVE'
    CANCELLED = 'CANCELLED'


class OperationalCost(db.Model):

    __table_args__ = (
        CheckConstraint(
            "amount > 0",
            name="ck_operational_cost_amount_positive"
        ),
        CheckConstraint(
            """
            (
                source = 'DELIVERY'
                AND delivery_id IS NOT NULL
                AND vehicle_id IS NULL
                AND driver_id IS NULL
            )
            OR
            (
                source = 'VEHICLE'
                AND delivery_id IS NULL
                AND vehicle_id IS NOT NULL
                AND driver_id IS NULL
            )
            OR
            (
                source = 'DRIVER'
                AND delivery_id IS NULL
                AND vehicle_id IS NULL
                AND driver_id IS NOT NULL
            )
            OR
            (
                source = 'GENERAL'
                AND delivery_id IS NULL
                AND vehicle_id IS NULL
                AND driver_id IS NULL
            )
            """,
            name="ck_operational_cost_source_reference"
        ),
    )


    id = db.Column(db.Integer, primary_key=True)
    description = db.Column(db.String(200), nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    category = db.Column(db.Enum(OperationalCostCategory, name="operational_cost_category"), nullable=False)
    source = db.Column(db.Enum(OperationalCostSource, name="operational_cost_source"), nullable=False)
    cost_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.Enum(OperationalCostStatus, name="operational_cost_status"), nullable=False, default=OperationalCostStatus.ACTIVE)
    financial_entry_id = db.Column(db.Integer, db.ForeignKey('financial_entry.id'), nullable=False, unique=True)
    delivery_id = db.Column(db.Integer, db.ForeignKey('delivery.id'))
    vehicle_id = db.Column(db.Integer, db.ForeignKey('vehicle.id'))
    driver_id = db.Column(db.Integer, db.ForeignKey('driver.id'))
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    #ROM
    delivery = db.relationship("Delivery", back_populates="operational_costs")
    vehicle =db.relationship("Vehicle", back_populates="operational_costs")
    driver = db.relationship("Driver", back_populates="operational_costs")
    financial_entry = db.relationship("FinancialEntry", back_populates="operational_cost", uselist=False)
    created_by_user = db.relationship("User", back_populates="operational_costs")