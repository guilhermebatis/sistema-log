from app.extensions import db

class RolePermission(db.Model):

    __tablename__ = 'role_permission'

    permission_id = db.Column(db.Integer, db.ForeignKey('permission.id'), primary_key=True)
    role_id = db.Column(db.Integer, db.ForeignKey('role.id'), primary_key=True)

