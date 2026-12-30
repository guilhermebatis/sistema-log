from datetime import datetime, timezone
from flask_login import UserMixin
from app.extensions import db


class User(UserMixin, db.Model):
    __tablename__ = 'user'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    name = db.Column(db.String(64), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    is_active = db.Column(db.Boolean(), default=True, nullable=False)
    created_at = db.Column(db.DateTime(),
                           nullable=False,
                           default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))

    #ROM
    financial_entries = db.relationship("FinancialEntry", back_populates="user")
    operational_costs = db.relationship("OperationalCost", back_populates="created_by_user")
    roles = db.relationship("Role",secondary="user_role",back_populates="users")


    def has_permission(self, permission_req):

        for role in self.roles:

            if role.name == "ADMIN":
                return True

            role_permission = role.permissions

            for permission in role_permission:

                if permission.name == permission_req:
                    return True

        return False


    def has_role(self, role_name) -> bool:
        user_roles = self.roles
        for role in user_roles:
            if role.name == role_name:
                return True
        return False

