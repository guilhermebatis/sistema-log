from app.extensions import db

class UserRole(db.Model):
    __tablename__ = 'user_role'

    user_id = db.Column(db.Integer, db.ForeignKey('user.id'),primary_key=True)
    role_id = db.Column(db.Integer, db.ForeignKey('role.id'),primary_key=True)

