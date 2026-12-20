from sqlalchemy.orm import Session

from st.core.service import Service

from .identity import AuthProvider, Identity
from .legacy_creds import LegacyCredentials


def create_identity_service(db: Session):
    return Service(db, Identity)


__all__ = [
    "AuthProvider",
    "Identity",
    "LegacyCredentials",
    "create_identity_service",
]
