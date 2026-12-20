from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from st.abstract.id_object import IDObject
from st.database.types import UTCDateTime

if TYPE_CHECKING:
    from st.features.user.user import User


class Token(IDObject):
    __tablename__ = "tokens"

    @property
    def maxAge(self):
        return (self.expires_at - datetime.now(UTC)).total_seconds()

    @property
    def expired(self):
        return self.maxAge < 0

    user_id = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    identity_id = mapped_column(ForeignKey("identities.id", ondelete="CASCADE"))
    user: Mapped["User"] = relationship("User", back_populates="tokens")

    expires_at: Mapped[datetime] = mapped_column(UTCDateTime())
    secret_hash: Mapped[str]  # Hashed
