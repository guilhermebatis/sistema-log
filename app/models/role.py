from app.extensions import db


ROLE_CATALOG = {
    "ADMIN": "Acesso completo ao sistema e gerenciamento de usuários.",
    "OPERATOR": "Acesso aos módulos operacionais.",
    "FINANCIAL": "Acesso aos módulos financeiros e custos operacionais."
}


ROLE_PERMISSION_CATALOG = {
    "OPERATOR": [
        "client.access",
        "vehicle.access",
        "driver.access",
        "order.access",
        "delivery.access",
        "route.access",
    ],
    "FINANCIAL": [
        "financial.access",
        "operational_cost.access",
    ],
}




class Role(db.Model):

    __tablename__ = "role"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), unique=True, nullable=False)
    description = db.Column(db.String(255), nullable=True)

    #ORM
    users = db.relationship("User", secondary="user_role", back_populates="roles")
    permissions = db.relationship("Permission", secondary="role_permission" ,back_populates="roles")