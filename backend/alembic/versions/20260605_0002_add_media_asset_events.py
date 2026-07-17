"""add media asset events

Revision ID: 20260605_0002
Revises: 20260605_0001
Create Date: 2026-06-05
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "20260605_0002"
down_revision: Union[str, None] = "20260605_0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


event_type_enum = postgresql.ENUM(
    "uploaded",
    "updated",
    "approved",
    "rejected",
    "deleted",
    "restored",
    "replaced",
    name="media_asset_event_type_enum",
    create_type=False,
)


def upgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'media_asset_event_type_enum') THEN
                CREATE TYPE media_asset_event_type_enum AS ENUM (
                    'uploaded',
                    'updated',
                    'approved',
                    'rejected',
                    'deleted',
                    'restored',
                    'replaced'
                );
            END IF;
        END
        $$;
        """
    )

    op.create_table(
        "media_asset_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("media_asset_id", sa.Integer(), nullable=False),
        sa.Column("asset_id", sa.String(length=80), nullable=False),
        sa.Column("domain_id", sa.Integer(), nullable=False),
        sa.Column("event_type", event_type_enum, nullable=False),
        sa.Column("actor_user_id", sa.Integer(), nullable=True),
        sa.Column("metadata_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["actor_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["domain_id"], ["domains.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["media_asset_id"], ["media_assets.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_media_asset_events_id"), "media_asset_events", ["id"], unique=False)
    op.create_index(
        "ix_media_asset_events_asset_created_at",
        "media_asset_events",
        ["media_asset_id", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_media_asset_events_domain_created_at",
        "media_asset_events",
        ["domain_id", "created_at"],
        unique=False,
    )
    op.create_index("ix_media_asset_events_asset_id", "media_asset_events", ["asset_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_media_asset_events_asset_id", table_name="media_asset_events")
    op.drop_index("ix_media_asset_events_domain_created_at", table_name="media_asset_events")
    op.drop_index("ix_media_asset_events_asset_created_at", table_name="media_asset_events")
    op.drop_index(op.f("ix_media_asset_events_id"), table_name="media_asset_events")
    op.drop_table("media_asset_events")

    op.execute("DROP TYPE IF EXISTS media_asset_event_type_enum")
