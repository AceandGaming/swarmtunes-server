from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from st.abstract.id_object import IDObject
from st.database.types import StringValueEnum

if TYPE_CHECKING:
    from st.features.identity.legacy_creds import LegacyCredentials
    from st.features.user.user import User


class AuthProvider(StrEnum):
    GOOGLE = "google"
    DISCORD = "discord"
    LEGACY = "legacy"


class Identity(IDObject):
    __tablename__ = "identities"

    user_id = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    user: Mapped["User"] = relationship("User", back_populates="identities")
    provider: Mapped[AuthProvider] = mapped_column(
        StringValueEnum(AuthProvider)
    )
    provider_id: Mapped[str]

    legacy_creds: Mapped["LegacyCredentials"] = relationship(
        "LegacyCredentials", back_populates="identity"
    )

    __table_args__ = (
        UniqueConstraint(
            "provider", "provider_id", name="uq_auth_provider_identity"
        ),
    )
