"""Notifications in English too: notification.message_en (shown when the interface is in English).

Revision ID: e5f6a7b8c9d0
Revises: d4e5f6a7b8c9
Create Date: 2026-12-06 11:00:00
"""
from alembic import op
import sqlalchemy as sa

revision = 'e5f6a7b8c9d0'
down_revision = 'd4e5f6a7b8c9'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('notification', sa.Column('message_en', sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column('notification', 'message_en')
