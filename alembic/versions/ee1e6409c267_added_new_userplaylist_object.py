"""Added new UserPlaylist object

Revision ID: ee1e6409c267
Revises: 041c31186764
Create Date: 2026-12-11 01:59:57.884243

"""

from collections.abc import Sequence
from typing import Union

import sqlalchemy as sa

from alembic import op
from st.database.relationships import UserPlaylistRole
from st.database.types import StringValueEnum, UTCDateTime

# revision identifiers, used by Alembic.
revision: str = "ee1e6409c267"
down_revision: Union[str, Sequence[str], None] = "041c31186764"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# SQLite does not store foreign key names, so the naming convention is needed
# to refer to the old playlists.user_id foreign key by name during the batch
# table rebuild.
PLAYLIST_FK_CONVENTION = {
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
}


def upgrade() -> None:
    """Upgrade schema."""

    # Create the user_playlists association table.
    op.create_table(
        "user_playlists",
        sa.Column(
            "playlist_id",
            sa.Uuid(),
            sa.ForeignKey("playlists.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "date_added",
            UTCDateTime(),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "user_order",
            sa.Integer(),
            nullable=True,
            server_default=sa.null(),
        ),
        sa.Column(
            "role",
            StringValueEnum(UserPlaylistRole),
            nullable=False,
            server_default=UserPlaylistRole.VIEWER.value,
        ),
        sa.PrimaryKeyConstraint("playlist_id", "user_id"),
    )

    # Ensure each playlist can only have one owner.
    op.create_index(
        "uq_user_playlist_owner",
        "user_playlists",
        ["playlist_id"],
        unique=True,
        sqlite_where=sa.text("role = 'owner'"),
    )

    # Migrate existing playlist owners into user_playlists.
    user_playlists = sa.table(
        "user_playlists",
        sa.column("playlist_id", sa.Uuid()),
        sa.column("user_id", sa.Uuid()),
        sa.column("role", StringValueEnum(UserPlaylistRole)),
    )

    playlists = sa.table(
        "playlists",
        sa.column("id", sa.Uuid()),
        sa.column("user_id", sa.Uuid()),
    )

    op.execute(
        sa.insert(user_playlists).from_select(
            ["playlist_id", "user_id", "role"],
            sa.select(
                playlists.c.id,
                playlists.c.user_id,
                sa.literal(UserPlaylistRole.OWNER.value),
            ).where(playlists.c.user_id.is_not(None)),
        )
    )

    # Add user_order to playlist_songs.
    op.add_column(
        "playlist_songs",
        sa.Column(
            "user_order",
            sa.Integer(),
            nullable=True,
            server_default=sa.null(),
        ),
    )

    # Remove the old playlist ownership relationship.
    op.drop_index(
        op.f("ix_playlists_user_id"),
        table_name="playlists",
    )

    # Remove the old foreign key and column. SQLite requires a batch table
    # rebuild for this.
    with op.batch_alter_table(
        "playlists",
        naming_convention=PLAYLIST_FK_CONVENTION,
    ) as batch_op:
        batch_op.drop_constraint(
            "fk_playlists_user_id_users",
            type_="foreignkey",
        )
        batch_op.drop_column("user_id")


def downgrade() -> None:
    """Downgrade schema."""

    # Restore the old user_id column.
    with op.batch_alter_table(
        "playlists",
        naming_convention=PLAYLIST_FK_CONVENTION,
    ) as batch_op:
        batch_op.add_column(
            sa.Column(
                "user_id",
                sa.Uuid(),
                nullable=True,
            ),
        )
        batch_op.create_foreign_key(
            "fk_playlists_user_id_users",
            "users",
            ["user_id"],
            ["id"],
            ondelete="SET NULL",
        )

    # Restore playlist ownership from user_playlists.
    op.execute(
        sa.text("""
            UPDATE playlists
            SET user_id = (
                SELECT user_id
                FROM user_playlists
                WHERE user_playlists.playlist_id = playlists.id
                  AND user_playlists.role = :owner
            )
        """).bindparams(owner=UserPlaylistRole.OWNER.value)
    )

    # Restore the old index.
    op.create_index(
        op.f("ix_playlists_user_id"),
        "playlists",
        ["user_id"],
        unique=False,
    )

    # Remove user_order from playlist_songs.
    op.drop_column("playlist_songs", "user_order")

    # Remove the new association table.
    op.drop_index(
        "uq_user_playlist_owner",
        table_name="user_playlists",
    )

    op.drop_table("user_playlists")
