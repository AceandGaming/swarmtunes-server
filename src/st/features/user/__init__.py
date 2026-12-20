from sqlalchemy.orm import Session

from st.core.service import Service

from .convert import to_network_v1, to_network_v2
from .user import User, UserRoles


def create_user_service(db: Session):
    return Service(db, User)


__all__ = [
    "User",
    "UserRoles",
    "create_user_service",
    "to_network_v1",
    "to_network_v2",
]
