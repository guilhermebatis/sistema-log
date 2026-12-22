from app.extensions import db
from app.models import Permission
from app.models.permission import PERMISSION_CATALOG
from app.models import Role
from app.models.role import ROLE_CATALOG


def sync_permissions():
    data_permission = db.session.query(Permission).all()

    data_permission_name = [permission.name for permission in data_permission]

    for module, actions in PERMISSION_CATALOG.items():
        for action in actions:
            permission_name = f"{module}.{action}"

            if not permission_name in data_permission_name:
                db.session.add(Permission(name=permission_name))

    db.session.commit()


def sync_roles():
    data_roles = db.session.query(Role).all()

    data_roles_name = [role.name for role in data_roles]

    for module, action in ROLE_CATALOG.items():

        if module not in data_roles_name:
            db.session.add(Role(name=module, description=action))

    db.session.commit()