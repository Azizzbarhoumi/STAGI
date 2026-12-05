"""PFE Connect schema (document section 5.1): Organisme + RepresentantOrganisme, Administrateur,
PreferenceEtudiant, Favori, PropositionPFE, Message, Signalement, CritereMatching, Domaine, Ville,
ScoreMatching, CV versions, status history; statuses in UPPERCASE.

The STAGI tables held demo data only (reloaded by ``python -m app.seed``) and their statuses do not
map one-to-one (``entretien`` was a status of the application), so this revision drops them and
creates the new schema. Reseed after upgrading. Downgrade is not supported.

Revision ID: c3d4e5f6a7b8
Revises: b7c1d2e3f4a5
Create Date: 2026-12-05 17:27:51.809806
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = 'c3d4e5f6a7b8'
down_revision = 'b7c1d2e3f4a5'
branch_labels = None
depends_on = None


OLD_TABLES = ("notification", "entretien", "candidature", "analyse_cv", "cv", "offre_competence", "offre_stage",
              "competence", "entreprise", "etudiant", "utilisateur")


def upgrade() -> None:
    for t in OLD_TABLES:
        op.execute(f"DROP TABLE IF EXISTS {t} CASCADE")
    op.create_table('competence',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('libelle', sa.String(length=100), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('libelle')
    )
    op.create_table('domaine',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('libelle', sa.String(length=100), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('libelle')
    )
    op.create_table('utilisateur',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('email', sa.String(length=255), nullable=False),
    sa.Column('mot_de_passe_hash', sa.String(length=255), nullable=False),
    sa.Column('role', sa.String(length=20), nullable=False),
    sa.Column('statut', sa.String(length=20), nullable=False),
    sa.Column('date_inscription', sa.DateTime(timezone=True), nullable=False),
    sa.Column('date_consentement', sa.DateTime(timezone=True), nullable=True),
    sa.Column('recevoir_emails', sa.Boolean(), nullable=False),
    sa.Column('version_jeton', sa.Integer(), nullable=False),
    sa.CheckConstraint("role IN ('etudiant', 'representant', 'administrateur')", name='ck_utilisateur_role'),
    sa.CheckConstraint("statut IN ('EN_ATTENTE', 'ACTIF', 'SUSPENDU')", name='ck_utilisateur_statut'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_utilisateur_email'), 'utilisateur', ['email'], unique=True)
    op.create_table('ville',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('nom', sa.String(length=100), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('nom')
    )
    op.create_table('administrateur',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('utilisateur_id', sa.Integer(), nullable=False),
    sa.Column('niveau_acces', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['utilisateur_id'], ['utilisateur.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('utilisateur_id')
    )
    op.create_table('etudiant',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('utilisateur_id', sa.Integer(), nullable=False),
    sa.Column('nom', sa.String(length=100), nullable=False),
    sa.Column('prenom', sa.String(length=100), nullable=False),
    sa.Column('telephone', sa.String(length=30), nullable=True),
    sa.Column('ville', sa.String(length=100), nullable=True),
    sa.Column('filiere', sa.String(length=150), nullable=True),
    sa.Column('niveau', sa.String(length=50), nullable=True),
    sa.Column('etablissement', sa.String(length=200), nullable=True),
    sa.Column('profil_visible', sa.Boolean(), nullable=False),
    sa.ForeignKeyConstraint(['utilisateur_id'], ['utilisateur.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('utilisateur_id')
    )
    op.create_table('notification',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('utilisateur_id', sa.Integer(), nullable=False),
    sa.Column('type', sa.String(length=30), nullable=False),
    sa.Column('message', sa.Text(), nullable=False),
    sa.Column('lien', sa.String(length=255), nullable=True),
    sa.Column('date_envoi', sa.DateTime(timezone=True), nullable=False),
    sa.Column('lue', sa.Boolean(), nullable=False),
    sa.CheckConstraint("type IN ('CANDIDATURE', 'PRESELECTION', 'DECISION', 'ENTRETIEN', 'PROPOSITION', 'MESSAGE', 'VALIDATION_ORGANISME', 'MODERATION')", name='ck_notification_type'),
    sa.ForeignKeyConstraint(['utilisateur_id'], ['utilisateur.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_notification_utilisateur_id'), 'notification', ['utilisateur_id'], unique=False)
    op.create_table('cv',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('etudiant_id', sa.Integer(), nullable=False),
    sa.Column('fichier_pdf', sa.String(length=500), nullable=False),
    sa.Column('nom_fichier', sa.String(length=255), nullable=False),
    sa.Column('texte_extrait', sa.Text(), nullable=True),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('est_actif', sa.Boolean(), nullable=False),
    sa.Column('date_import', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['etudiant_id'], ['etudiant.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_cv_etudiant_id'), 'cv', ['etudiant_id'], unique=False)
    op.create_table('organisme',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('raison_sociale', sa.String(length=200), nullable=False),
    sa.Column('secteur', sa.String(length=100), nullable=True),
    sa.Column('adresse', sa.String(length=255), nullable=True),
    sa.Column('site_web', sa.String(length=255), nullable=True),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('justificatif', sa.String(length=255), nullable=True),
    sa.Column('statut', sa.String(length=30), nullable=False),
    sa.Column('motif_refus', sa.Text(), nullable=True),
    sa.Column('date_creation', sa.DateTime(timezone=True), nullable=False),
    sa.Column('date_verification', sa.DateTime(timezone=True), nullable=True),
    sa.Column('verifie_par_id', sa.Integer(), nullable=True),
    sa.CheckConstraint("statut IN ('EN_ATTENTE_VERIFICATION', 'VERIFIE', 'REFUSE')", name='ck_organisme_statut'),
    sa.ForeignKeyConstraint(['verifie_par_id'], ['administrateur.id'], ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('preference_etudiant',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('etudiant_id', sa.Integer(), nullable=False),
    sa.Column('mode_stage', sa.String(length=20), nullable=True),
    sa.Column('duree_souhaitee', sa.Integer(), nullable=True),
    sa.Column('date_debut_dispo', sa.Date(), nullable=True),
    sa.Column('date_fin_dispo', sa.Date(), nullable=True),
    sa.Column('domaine_id', sa.Integer(), nullable=True),
    sa.Column('ville_id', sa.Integer(), nullable=True),
    sa.CheckConstraint("mode_stage IN ('PRESENTIEL', 'HYBRIDE', 'DISTANCIEL')", name='ck_preference_mode'),
    sa.ForeignKeyConstraint(['domaine_id'], ['domaine.id'], ),
    sa.ForeignKeyConstraint(['etudiant_id'], ['etudiant.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['ville_id'], ['ville.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('etudiant_id')
    )
    op.create_table('signalement',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('auteur_id', sa.Integer(), nullable=True),
    sa.Column('cible_type', sa.String(length=20), nullable=False),
    sa.Column('cible_id', sa.Integer(), nullable=False),
    sa.Column('motif', sa.Text(), nullable=False),
    sa.Column('date_signalement', sa.DateTime(timezone=True), nullable=False),
    sa.Column('statut', sa.String(length=20), nullable=False),
    sa.Column('decision', sa.Text(), nullable=True),
    sa.Column('traite_par_id', sa.Integer(), nullable=True),
    sa.Column('date_traitement', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("cible_type IN ('OFFRE', 'ORGANISME', 'UTILISATEUR')", name='ck_signalement_cible'),
    sa.CheckConstraint("statut IN ('OUVERT', 'TRAITE', 'REJETE')", name='ck_signalement_statut'),
    sa.ForeignKeyConstraint(['auteur_id'], ['utilisateur.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['traite_par_id'], ['administrateur.id'], ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_signalement_auteur_id'), 'signalement', ['auteur_id'], unique=False)
    op.create_table('analyse_cv',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('cv_id', sa.Integer(), nullable=False),
    sa.Column('statut_ia', sa.String(length=20), nullable=False),
    sa.Column('erreur_ia', sa.Text(), nullable=True),
    sa.Column('score_ats', sa.Integer(), nullable=True),
    sa.Column('label', sa.String(length=20), nullable=True),
    sa.Column('rapport', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=True),
    sa.Column('plan', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=True),
    sa.Column('recommandations', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=True),
    sa.Column('recommandations_cle', sa.String(length=64), nullable=True),
    sa.Column('explications_organisme', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=True),
    sa.Column('lacunes', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=True),
    sa.Column('lacunes_cle', sa.String(length=64), nullable=True),
    sa.Column('date_analyse', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("statut_ia IN ('OK', 'INDISPONIBLE')", name='ck_analyse_statut_ia'),
    sa.ForeignKeyConstraint(['cv_id'], ['cv.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('cv_id')
    )
    op.create_table('cv_competence',
    sa.Column('cv_id', sa.Integer(), nullable=False),
    sa.Column('competence_id', sa.Integer(), nullable=False),
    sa.Column('ordre', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['competence_id'], ['competence.id'], ),
    sa.ForeignKeyConstraint(['cv_id'], ['cv.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('cv_id', 'competence_id')
    )
    op.create_table('offre_stage',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('organisme_id', sa.Integer(), nullable=False),
    sa.Column('titre', sa.String(length=200), nullable=False),
    sa.Column('description', sa.Text(), nullable=False),
    sa.Column('duree', sa.Integer(), nullable=True),
    sa.Column('remuneration', sa.Integer(), nullable=True),
    sa.Column('date_publication', sa.DateTime(timezone=True), nullable=True),
    sa.Column('date_limite', sa.Date(), nullable=True),
    sa.Column('statut', sa.String(length=20), nullable=False),
    sa.Column('ville_id', sa.Integer(), nullable=True),
    sa.Column('domaine_id', sa.Integer(), nullable=True),
    sa.Column('date_creation', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("statut IN ('BROUILLON', 'PUBLIEE', 'SUSPENDUE', 'CLOTUREE')", name='ck_offre_statut'),
    sa.ForeignKeyConstraint(['domaine_id'], ['domaine.id'], ),
    sa.ForeignKeyConstraint(['organisme_id'], ['organisme.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['ville_id'], ['ville.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_offre_stage_organisme_id'), 'offre_stage', ['organisme_id'], unique=False)
    op.create_table('representant_organisme',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('utilisateur_id', sa.Integer(), nullable=False),
    sa.Column('organisme_id', sa.Integer(), nullable=False),
    sa.Column('nom', sa.String(length=100), nullable=False),
    sa.Column('prenom', sa.String(length=100), nullable=False),
    sa.Column('fonction', sa.String(length=100), nullable=True),
    sa.ForeignKeyConstraint(['organisme_id'], ['organisme.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['utilisateur_id'], ['utilisateur.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('utilisateur_id')
    )
    op.create_index(op.f('ix_representant_organisme_organisme_id'), 'representant_organisme', ['organisme_id'], unique=False)
    op.create_table('candidature',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('etudiant_id', sa.Integer(), nullable=False),
    sa.Column('offre_id', sa.Integer(), nullable=False),
    sa.Column('cv_id', sa.Integer(), nullable=False),
    sa.Column('date_depot', sa.DateTime(timezone=True), nullable=False),
    sa.Column('lettre_motivation', sa.Text(), nullable=True),
    sa.Column('statut', sa.String(length=20), nullable=False),
    sa.Column('date_maj', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("statut IN ('EN_ATTENTE', 'PRESELECTIONNEE', 'ACCEPTEE', 'REFUSEE', 'RETIREE')", name='ck_candidature_statut'),
    sa.ForeignKeyConstraint(['cv_id'], ['cv.id'], ),
    sa.ForeignKeyConstraint(['etudiant_id'], ['etudiant.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['offre_id'], ['offre_stage.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('etudiant_id', 'offre_id', name='uq_candidature_etudiant_offre')
    )
    op.create_index(op.f('ix_candidature_etudiant_id'), 'candidature', ['etudiant_id'], unique=False)
    op.create_index(op.f('ix_candidature_offre_id'), 'candidature', ['offre_id'], unique=False)
    op.create_table('critere_matching',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('offre_id', sa.Integer(), nullable=True),
    sa.Column('critere', sa.String(length=20), nullable=False),
    sa.Column('poids', sa.Float(), nullable=False),
    sa.Column('niveau_requis', sa.Float(), nullable=False),
    sa.CheckConstraint("critere IN ('SEMANTIQUE', 'COMPETENCES')", name='ck_critere_matching_critere'),
    sa.ForeignKeyConstraint(['offre_id'], ['offre_stage.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('offre_id', 'critere', name='uq_critere_offre')
    )
    op.create_table('favori',
    sa.Column('etudiant_id', sa.Integer(), nullable=False),
    sa.Column('offre_id', sa.Integer(), nullable=False),
    sa.Column('date_ajout', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['etudiant_id'], ['etudiant.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['offre_id'], ['offre_stage.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('etudiant_id', 'offre_id')
    )
    op.create_table('offre_competence',
    sa.Column('offre_id', sa.Integer(), nullable=False),
    sa.Column('competence_id', sa.Integer(), nullable=False),
    sa.Column('ordre', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['competence_id'], ['competence.id'], ),
    sa.ForeignKeyConstraint(['offre_id'], ['offre_stage.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('offre_id', 'competence_id')
    )
    op.create_table('entretien',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('candidature_id', sa.Integer(), nullable=False),
    sa.Column('date_heure', sa.DateTime(timezone=True), nullable=False),
    sa.Column('lieu', sa.String(length=255), nullable=True),
    sa.Column('lien', sa.String(length=500), nullable=True),
    sa.Column('statut', sa.String(length=20), nullable=False),
    sa.Column('commentaire', sa.Text(), nullable=True),
    sa.Column('annule_par', sa.String(length=20), nullable=True),
    sa.Column('date_creation', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("statut IN ('PLANIFIE', 'CONFIRME', 'ANNULE', 'TERMINE')", name='ck_entretien_statut'),
    sa.ForeignKeyConstraint(['candidature_id'], ['candidature.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_entretien_candidature_id'), 'entretien', ['candidature_id'], unique=False)
    op.create_table('historique_candidature',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('candidature_id', sa.Integer(), nullable=False),
    sa.Column('ancien_statut', sa.String(length=20), nullable=True),
    sa.Column('nouveau_statut', sa.String(length=20), nullable=False),
    sa.Column('acteur', sa.String(length=20), nullable=False),
    sa.Column('date', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['candidature_id'], ['candidature.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_historique_candidature_candidature_id'), 'historique_candidature', ['candidature_id'], unique=False)
    op.create_table('message',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('candidature_id', sa.Integer(), nullable=False),
    sa.Column('auteur_id', sa.Integer(), nullable=True),
    sa.Column('contenu', sa.Text(), nullable=False),
    sa.Column('date_envoi', sa.DateTime(timezone=True), nullable=False),
    sa.Column('lu', sa.Boolean(), nullable=False),
    sa.ForeignKeyConstraint(['auteur_id'], ['utilisateur.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['candidature_id'], ['candidature.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_message_candidature_id'), 'message', ['candidature_id'], unique=False)
    op.create_table('proposition_pfe',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('candidature_id', sa.Integer(), nullable=False),
    sa.Column('sujet', sa.Text(), nullable=False),
    sa.Column('date_envoi', sa.DateTime(timezone=True), nullable=False),
    sa.Column('date_expiration', sa.DateTime(timezone=True), nullable=False),
    sa.Column('date_reponse', sa.DateTime(timezone=True), nullable=True),
    sa.Column('statut', sa.String(length=20), nullable=False),
    sa.CheckConstraint("statut IN ('ENVOYEE', 'ACCEPTEE', 'REFUSEE', 'EXPIREE')", name='ck_proposition_statut'),
    sa.ForeignKeyConstraint(['candidature_id'], ['candidature.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('candidature_id')
    )
    op.create_table('score_matching',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('candidature_id', sa.Integer(), nullable=False),
    sa.Column('valeur', sa.Float(), nullable=True),
    sa.Column('detail', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=True),
    sa.Column('date_calcul', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['candidature_id'], ['candidature.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('candidature_id')
    )


def downgrade() -> None:
    raise NotImplementedError("The STAGI schema is not restored: check out an older commit and reseed instead")
