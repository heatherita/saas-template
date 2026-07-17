"""add domain preview media asset

Revision ID: 20260717_0001
Revises: 5f859c0e9690
Create Date: 2026-07-17
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20260717_0001"
down_revision: Union[str, Sequence[str], None] = "5f859c0e9690"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("domains", sa.Column("preview_media_asset_id", sa.String(), nullable=True))


def downgrade() -> None:
    op.drop_column("domains", "preview_media_asset_id")
