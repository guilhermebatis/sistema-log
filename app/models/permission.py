from app.extensions import db


PERMISSION_CATALOG = {
    "client": ["access"],
    "vehicle": ["access"],
    "driver": ["access"],
    "order": ["access"],
    "delivery": ["access"],
    "route": ["access"],
    "financial": ["access"],
    "operational_cost": ["access"],
}


class Permission(db.Model):

    __tablename__ = 'permission'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), unique=True, nullable=False)
    description = db.Column(db.String(255), nullable=True)

    roles = db.relationship("Role", secondary="role_permission", back_populates="permissions")