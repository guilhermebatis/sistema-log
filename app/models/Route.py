from app.extensions import db
from enum import Enum
from datetime import datetime


class StatusRoute(Enum):
    PLANNED = "PLANNED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class Route(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    driver_id = db.Column(db.Integer, db.ForeignKey("driver.id"), nullable=True)
    vehicle_id = db.Column(db.Integer, db.ForeignKey("vehicle.id"), nullable=True)
    status = db.Column(db.Enum(StatusRoute, name='status_route'), nullable=False, default=StatusRoute.PLANNED)
    departure_date = db.Column(db.DateTime, nullable=False)
    started_at = db.Column(db.DateTime, nullable=True)
    finished_at = db.Column(db.DateTime, nullable=True)
    created_at  = db.Column(db.DateTime, nullable=False, default=datetime.now)

    #ORM
    driver = db.relationship("Driver", back_populates="routes")
    vehicle = db.relationship("Vehicle", back_populates="routes")
    route_deliveries = db.relationship("RouteDelivery", back_populates="route")


class RouteDelivery(db.Model):

    __table_args__ = (
        db.UniqueConstraint(
            "route_id", "delivery_id",
            name="uq_route_delivery"
        ),
        db.UniqueConstraint(
            "route_id", "sequence",
            name="uq_route_sequence"
        ),
        db.CheckConstraint(
            "sequence > 0",
            name="ck_route_delivery_sequence_positive"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    route_id = db.Column(db.Integer, db.ForeignKey("route.id"),  nullable=False)
    delivery_id =db.Column(db.Integer, db.ForeignKey("delivery.id"),  nullable=False)
    sequence = db.Column(db.Integer, nullable=False)

    #ORM
    delivery = db.relationship("Delivery", back_populates="route_deliveries")
    route = db.relationship("Route", back_populates="route_deliveries")

