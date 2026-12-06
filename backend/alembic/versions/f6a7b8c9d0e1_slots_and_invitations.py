"""Interview slots (CU40) and invitations to apply (CU51).

entretien.creneaux: the 2 to 5 slots the organisme proposes (the class diagram has no slot class).
proposition_pfe: type PFE | INVITATION; an invitation names a student and an offer and has no application.

Revision ID: f6a7b8c9d0e1
Revises: e5f6a7b8c9d0
Create Date: 2026-12-06 15:00:00
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = 'f6a7b8c9d0e1'
down_revision = 'e5f6a7b8c9d0'
branch_labels = None
depends_on = None

JSON = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    op.add_column('entretien', sa.Column('creneaux', JSON, nullable=True))
    with op.batch_alter_table('proposition_pfe') as t:
        t.add_column(sa.Column('type', sa.String(20), nullable=False, server_default='PFE'))
        t.add_column(sa.Column('etudiant_id', sa.Integer(),
                               sa.ForeignKey('etudiant.id', ondelete='CASCADE', name='fk_proposition_etudiant'),
                               nullable=True))
        t.add_column(sa.Column('offre_id', sa.Integer(),
                               sa.ForeignKey('offre_stage.id', ondelete='CASCADE', name='fk_proposition_offre'),
                               nullable=True))
        t.alter_column('candidature_id', existing_type=sa.Integer(), nullable=True)
        t.create_check_constraint('ck_proposition_type', "type IN ('PFE', 'INVITATION')")
    op.create_index('ix_proposition_pfe_etudiant_offre', 'proposition_pfe', ['etudiant_id', 'offre_id'])


def downgrade() -> None:
    op.drop_index('ix_proposition_pfe_etudiant_offre', 'proposition_pfe')
    op.execute("DELETE FROM proposition_pfe WHERE type = 'INVITATION'")
    with op.batch_alter_table('proposition_pfe') as t:
        t.drop_constraint('ck_proposition_type', type_='check')
        t.alter_column('candidature_id', existing_type=sa.Integer(), nullable=False)
        t.drop_column('offre_id')
        t.drop_column('etudiant_id')
        t.drop_column('type')
    op.drop_column('entretien', 'creneaux')
