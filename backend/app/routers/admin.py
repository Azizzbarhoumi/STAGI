"""Administrateur: CU29 vérifier les organismes, CU30 modérer signalements et comptes,
CU31 référentiels et politique de matching, CU32 indicateurs globaux."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import services
from app.db import get_db
from app.deps import current_admin
from app.etats import ErreurMetier, TransitionInterdite
from app.indicateurs import indicateurs
from app.models import (
    CV, Administrateur, Candidature, Competence, CritereMatching, CVCompetence, Domaine, OffreCompetence, OffreStage,
    Organisme, PreferenceEtudiant, ScoreMatching, Signalement, Utilisateur, Ville,
)
from app.regles import POIDS_MODULE_IA, politique
from app.routers.signalements import signalement_out
from app.schemas import (
    CritereOut, IndicateursOut, MotifIn, OffreOut, Ok, OrganismeOut, PolitiqueIn, PolitiqueOut, ReferentielIn,
    ReferentielOut, ReferentielsOut, SignalementOut, TraitementSignalementIn, UtilisateurOut,
)
from app.views import offre_out

router = APIRouter(prefix="/admin", tags=["administrateur"])


def _conflit(e: Exception) -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, str(e))


# --- CU29 organismes -------------------------------------------------------------------------------------------
@router.get("/organismes", response_model=list[OrganismeOut],
            summary="CU29 Organismes, par statut (EN_ATTENTE_VERIFICATION : à vérifier)")
def list_organismes(statut: str | None = None, admin: Administrateur = Depends(current_admin),
                    db: Session = Depends(get_db)):
    stmt = select(Organisme).order_by(Organisme.id)
    if statut:
        stmt = stmt.where(Organisme.statut == statut)
    return list(db.scalars(stmt))


def _org(db: Session, org_id: int) -> Organisme:
    org = db.get(Organisme, org_id)
    if org is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Organisme introuvable")
    return org


@router.post("/organismes/{org_id}/valider", response_model=OrganismeOut,
             summary="CU29 Valider (VERIFIE) : notification interne et email au représentant")
def validate(org_id: int, admin: Administrateur = Depends(current_admin), db: Session = Depends(get_db)):
    org = _org(db, org_id)
    try:
        services.verifier_organisme(db, admin, org, True, None)
    except TransitionInterdite as e:
        raise _conflit(e)
    db.commit()
    return org


@router.post("/organismes/{org_id}/refuser", response_model=OrganismeOut, summary="CU29 Refuser avec un motif (REFUSE)")
def refuse(org_id: int, body: MotifIn, admin: Administrateur = Depends(current_admin), db: Session = Depends(get_db)):
    org = _org(db, org_id)
    try:
        services.verifier_organisme(db, admin, org, False, body.motif)
    except TransitionInterdite as e:
        raise _conflit(e)
    db.commit()
    return org


# --- CU30 comptes et signalements -----------------------------------------------------------------------------------
def _user_out(u: Utilisateur) -> UtilisateurOut:
    org = u.representant.organisme.raison_sociale if u.representant else None
    return UtilisateurOut(id=u.id, email=u.email, role=u.role, statut=u.statut, nom=u.nom_affiche, organisme=org,
                          date_inscription=u.date_inscription)


@router.get("/utilisateurs", response_model=list[UtilisateurOut], summary="CU30 Comptes, par rôle")
def list_users(role: str | None = None, admin: Administrateur = Depends(current_admin), db: Session = Depends(get_db)):
    stmt = select(Utilisateur).order_by(Utilisateur.id)
    if role:
        stmt = stmt.where(Utilisateur.role == role)
    return [_user_out(u) for u in db.scalars(stmt)]


def _user(db: Session, user_id: int) -> Utilisateur:
    u = db.get(Utilisateur, user_id)
    if u is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Compte introuvable")
    if u.role == "administrateur":
        raise HTTPException(status.HTTP_409_CONFLICT, "Un compte administrateur ne se modère pas ici")
    return u


@router.post("/utilisateurs/{user_id}/suspendre", response_model=UtilisateurOut, summary="CU30 Suspendre un compte")
def suspend(user_id: int, admin: Administrateur = Depends(current_admin), db: Session = Depends(get_db)):
    u = _user(db, user_id)
    try:
        services.suspendre_compte(db, u)
    except TransitionInterdite as e:
        raise _conflit(e)
    db.commit()
    return _user_out(u)


@router.post("/utilisateurs/{user_id}/reactiver", response_model=UtilisateurOut, summary="CU30 Réactiver un compte")
def reactivate(user_id: int, admin: Administrateur = Depends(current_admin), db: Session = Depends(get_db)):
    u = _user(db, user_id)
    try:
        services.reactiver_compte(db, u)
    except TransitionInterdite as e:
        raise _conflit(e)
    db.commit()
    return _user_out(u)


@router.get("/signalements", response_model=list[SignalementOut], summary="CU30 Signalements, par statut")
def list_reports(statut: str | None = None, admin: Administrateur = Depends(current_admin), db: Session = Depends(get_db)):
    stmt = select(Signalement).order_by(Signalement.statut != "OUVERT", Signalement.id.desc())
    if statut:
        stmt = stmt.where(Signalement.statut == statut)
    return [signalement_out(db, s) for s in db.scalars(stmt)]


@router.post("/signalements/{sig_id}/traiter", response_model=SignalementOut,
             summary="CU30 modererSignalement(s) : fondé (TRAITE, sanction éventuelle) ou non (REJETE)")
def handle_report(sig_id: int, body: TraitementSignalementIn, admin: Administrateur = Depends(current_admin),
                  db: Session = Depends(get_db)):
    s = db.get(Signalement, sig_id)
    if s is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Signalement introuvable")
    try:
        services.traiter_signalement(db, admin, s, body.fonde, body.decision)
        if body.fonde and body.sanction == "SUSPENDRE_OFFRE":
            o = db.get(OffreStage, s.cible_id) if s.cible_type == "OFFRE" else None
            if o is None:
                raise HTTPException(422, "La sanction « suspendre l'offre » vise une offre")
            services.suspendre_offre(db, o, par_admin=True)
        elif body.fonde and body.sanction == "SUSPENDRE_COMPTE":
            if s.cible_type != "UTILISATEUR":
                raise HTTPException(422, "La sanction « suspendre le compte » vise un compte")
            services.suspendre_compte(db, _user(db, s.cible_id))
    except TransitionInterdite as e:
        db.rollback()
        raise _conflit(e)
    db.commit()
    return signalement_out(db, s)


@router.get("/offres", response_model=list[OffreOut], summary="CU30 Toutes les offres (modération)")
def list_offers(statut: str | None = None, admin: Administrateur = Depends(current_admin), db: Session = Depends(get_db)):
    stmt = select(OffreStage).order_by(OffreStage.id)
    if statut:
        stmt = stmt.where(OffreStage.statut == statut)
    counts = dict(db.execute(select(Candidature.offre_id, func.count()).group_by(Candidature.offre_id)).all())
    return [offre_out(o, counts.get(o.id, 0)) for o in db.scalars(stmt)]


# --- CU31 référentiels ---------------------------------------------------------------------------------------------
REFS = {
    "competences": (Competence, Competence.libelle, "libelle"),
    "domaines": (Domaine, Domaine.libelle, "libelle"),
    "villes": (Ville, Ville.nom, "nom"),
}


def _usages(db: Session, kind: str, ref_id: int) -> int:
    if kind == "competences":
        return (db.scalar(select(func.count()).select_from(OffreCompetence).where(OffreCompetence.competence_id == ref_id))
                or 0) + (db.scalar(select(func.count()).select_from(CVCompetence)
                                   .where(CVCompetence.competence_id == ref_id)) or 0)
    col = "domaine_id" if kind == "domaines" else "ville_id"
    return (db.scalar(select(func.count()).select_from(OffreStage).where(getattr(OffreStage, col) == ref_id)) or 0) + \
        (db.scalar(select(func.count()).select_from(PreferenceEtudiant)
                   .where(getattr(PreferenceEtudiant, col) == ref_id)) or 0)


def _ref_out(db: Session, kind: str, row) -> ReferentielOut:
    return ReferentielOut(id=row.id, libelle=getattr(row, REFS[kind][2]), nb_utilisations=_usages(db, kind, row.id))


@router.get("/referentiels", response_model=ReferentielsOut, summary="CU31 gererReferentiel() : les trois listes")
def list_refs(admin: Administrateur = Depends(current_admin), db: Session = Depends(get_db)):
    return ReferentielsOut(**{k: [_ref_out(db, k, r) for r in db.scalars(select(m).order_by(col))]
                              for k, (m, col, _) in REFS.items()})


def _kind(kind: str):
    if kind not in REFS:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Référentiel inconnu")
    return REFS[kind]


@router.post("/referentiels/{kind}", response_model=ReferentielOut, status_code=201, summary="CU31 Ajouter un élément")
def add_ref(kind: str, body: ReferentielIn, admin: Administrateur = Depends(current_admin), db: Session = Depends(get_db)):
    model, col, attr = _kind(kind)
    label = body.libelle.strip()
    if db.scalar(select(model).where(func.lower(col) == label.lower())):
        raise HTTPException(status.HTTP_409_CONFLICT, f"« {label} » existe déjà")
    row = model(**{attr: label})
    db.add(row)
    db.commit()
    return _ref_out(db, kind, row)


@router.patch("/referentiels/{kind}/{ref_id}", response_model=ReferentielOut, summary="CU31 Renommer un élément")
def rename_ref(kind: str, ref_id: int, body: ReferentielIn, admin: Administrateur = Depends(current_admin),
               db: Session = Depends(get_db)):
    model, col, attr = _kind(kind)
    row = db.get(model, ref_id)
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Élément introuvable")
    if kind == "competences" or (kind == "villes" and _usages(db, kind, ref_id)):
        # skill labels and city names are part of what the AI module reads: renaming one would change the
        # matching inputs of published offers, so only unused ones can be renamed
        if _usages(db, kind, ref_id):
            raise HTTPException(status.HTTP_409_CONFLICT, "Élément utilisé par des offres ou des CV : il ne se renomme pas")
    setattr(row, attr, body.libelle.strip())
    db.commit()
    return _ref_out(db, kind, row)


@router.delete("/referentiels/{kind}/{ref_id}", response_model=Ok, summary="CU31 Supprimer un élément inutilisé")
def delete_ref(kind: str, ref_id: int, admin: Administrateur = Depends(current_admin), db: Session = Depends(get_db)):
    model, _, _ = _kind(kind)
    row = db.get(model, ref_id)
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Élément introuvable")
    if _usages(db, kind, ref_id):
        raise HTTPException(status.HTTP_409_CONFLICT, "Élément utilisé : il ne se supprime pas")
    db.delete(row)
    db.commit()
    return Ok(message="Élément supprimé")


# --- CU31 politique de matching -------------------------------------------------------------------------------------
FORMULE = ("score = score du module IA + 100 × ((poids sémantique − 0,6) × s_sem + (poids compétences − 0,4) × c_comp), "
           "soit 100 × (poids sémantique × s_sem + poids compétences × c_comp) ; une offre ou un candidat n'est "
           "recommandé que si s_sem et c_comp atteignent les niveaux requis")


def _politique_out(db: Session) -> PolitiqueOut:
    pol = politique(db)
    return PolitiqueOut(criteres=[CritereOut(critere=k, poids=pol.poids[k], niveau_requis=pol.niveaux[k])
                                  for k in ("SEMANTIQUE", "COMPETENCES")],
                        poids_module_ia=POIDS_MODULE_IA, formule=FORMULE)


@router.get("/politique-matching", response_model=PolitiqueOut, summary="CU31 Politique de matching")
def get_policy(admin: Administrateur = Depends(current_admin), db: Session = Depends(get_db)):
    return _politique_out(db)


@router.put("/politique-matching", response_model=PolitiqueOut,
            summary="CU31 parametrerMatching() : poids et niveaux requis (somme des poids = 1), scores recalculés")
def set_policy(body: PolitiqueIn, admin: Administrateur = Depends(current_admin), db: Session = Depends(get_db)):
    if abs(body.poids_semantique + body.poids_competences - 1.0) > 1e-6:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "La somme des deux poids doit être égale à 1")
    valeurs = {"SEMANTIQUE": (body.poids_semantique, body.niveau_requis_semantique),
               "COMPETENCES": (body.poids_competences, body.niveau_requis_competences)}
    for critere, (poids, niveau) in valeurs.items():
        row = db.scalar(select(CritereMatching).where(CritereMatching.offre_id.is_(None),
                                                      CritereMatching.critere == critere))
        if row is None:
            row = CritereMatching(critere=critere, poids=poids)
            db.add(row)
        try:
            row.modifierPoids(poids)
        except ErreurMetier as e:
            raise HTTPException(422, str(e))
        row.niveau_requis = niveau
    db.flush()
    # stored application scores follow the new policy (no AI call: the parts are stored)
    for sm in db.scalars(select(ScoreMatching)):
        sm.calculer(politique(db, sm.candidature.offre))
    db.commit()
    return _politique_out(db)


# --- CU32 indicateurs globaux ----------------------------------------------------------------------------------------
@router.get("/indicateurs", response_model=IndicateursOut, summary="CU32 consulterIndicateurs() : indicateurs globaux")
def global_indicators(admin: Administrateur = Depends(current_admin), db: Session = Depends(get_db)):
    return indicateurs(db)
