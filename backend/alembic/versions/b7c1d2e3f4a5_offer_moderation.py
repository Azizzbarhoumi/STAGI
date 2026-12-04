"""offer moderation: 'signalee' offer status and the administrator's reason

Revision ID: b7c1d2e3f4a5
Revises: 9962b06115fc
Create Date: 2026-12-04 20:00:00
"""
from alembic import op
import sqlalchemy as sa

revision = "b7c1d2e3f4a5"
down_revision = "9962b06115fc"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint("ck_offre_statut", "offre_stage", type_="check")
    op.create_check_constraint("ck_offre_statut", "offre_stage", "statut IN ('brouillon', 'publiee', 'fermee', 'signalee')")
    op.add_column("offre_stage", sa.Column("motif_signalement", sa.Text(), nullable=True))


def downgrade() -> None:
    op.execute("UPDATE offre_stage SET statut = 'fermee' WHERE statut = 'signalee'")
    op.drop_column("offre_stage", "motif_signalement")
    op.drop_constraint("ck_offre_statut", "offre_stage", type_="check")
    op.create_check_constraint("ck_offre_statut", "offre_stage", "statut IN ('brouillon', 'publiee', 'fermee')")
