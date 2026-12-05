"""Organisation space (Représentant d'organisme): CU17 organisme, CU18 membres, CU19/CU20 offres,
CU21 profils, CU22/CU36 candidats recommandés, CU23 décisions, CU24 entretiens, CU25 propositions,
CU32 indicateurs de l'organisme."""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app import ai_service, services
from app.config import get_settings
from app.db import SessionLocal, get_db
from app.deps import current_representant, representant_verifie
from app.etats import StatutCompte, TransitionInterdite
from app.indicateurs import indicateurs
from app.models import (
    Candidature, ChampsManquants, CVCompetence, Competence, Domaine, Entretien, Etudiant, OffreStage,
    RepresentantOrganisme, Utilisateur, Ville,
)
from app.notify import envoyer_email
from app.queries import set_offer_skills
from app.regles import politique
from app.schemas import (
    CandidatRecommandeOut, CandidatureOrganismeOut, DecisionIn, EntretienIn, EntretienOut, ExplicationOut,
    IndicateursOut, MembreAjouteOut, MembreIn, OffreIn, OffreOut, OffreUpdate, Ok, OrganismeOut, OrganismeUpdate,
    ProfilEtudiantOut, PropositionIn, PropositionOut, RepresentantOut,
)
from app.security import create_purpose_token, hash_password
from app.views import (
    candidature_organisme_out, entretien_out, etudiant_mini, ia_statut, offre_out, preference_out, proposition_out,
    representant_out,
)

router = APIRouter(prefix="/organisme", tags=["représentant d'organisme"])


def _conflit(e: Exception) -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, str(e))


# --- CU17 organisme --------------------------------------------------------------------------------------------
@router.get("/profil", response_model=OrganismeOut, summary="CU17 Mon organisme")
def get_profil(rep: RepresentantOrganisme = Depends(current_representant)):
    return rep.organisme


@router.patch("/profil", response_model=OrganismeOut, summary="CU17 Mettre à jour l'organisme")
def update_profil(body: OrganismeUpdate, rep: RepresentantOrganisme = Depends(current_representant),
                  db: Session = Depends(get_db)):
    org = rep.organisme
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(org, k, v.strip() if isinstance(v, str) else v)
    db.commit()
    return org


# --- CU18 membres ----------------------------------------------------------------------------------------------
@router.get("/membres", response_model=list[RepresentantOut], summary="CU18 Les représentants de mon organisme")
def list_members(rep: RepresentantOrganisme = Depends(current_representant)):
    return [representant_out(r) for r in rep.organisme.representants]


@router.post("/membres", response_model=MembreAjouteOut, status_code=201,
             summary="CU18 Ajouter un représentant (il reçoit un lien pour choisir son mot de passe)")
def add_member(body: MembreIn, rep: RepresentantOrganisme = Depends(current_representant), db: Session = Depends(get_db)):
    if db.scalar(select(Utilisateur.id).where(Utilisateur.email == body.email.lower())):
        raise HTTPException(status.HTTP_409_CONFLICT, "Cet email est déjà utilisé")
    user = Utilisateur(email=body.email.lower(), mot_de_passe_hash=hash_password(f"!{datetime.now().timestamp()}"),
                       role="representant", statut=StatutCompte.EN_ATTENTE)
    user.representant = RepresentantOrganisme(organisme=rep.organisme, prenom=body.prenom, nom=body.nom,
                                              fonction=body.fonction)
    db.add(user)
    db.flush()
    lien = (f"{get_settings().app_url}/reinitialiser-mot-de-passe?jeton="
            f"{create_purpose_token(user.id, 'reinitialisation', user.version_jeton, minutes=60 * 72)}")
    envoyer_email(db, user.email, f"STAGI : {rep.prenom} {rep.nom} vous ajoute à {rep.organisme.raison_sociale}",
                  f"Pour activer votre compte de représentant, choisissez votre mot de passe : {lien}")
    db.commit()
    return MembreAjouteOut(membre=representant_out(user.representant),
                           lien_activation=lien if get_settings().demo_liens_email else None)


@router.delete("/membres/{membre_id}", response_model=Ok, summary="CU18 Retirer un représentant")
def remove_member(membre_id: int, rep: RepresentantOrganisme = Depends(current_representant),
                  db: Session = Depends(get_db)):
    m = db.get(RepresentantOrganisme, membre_id)
    if m is None or m.organisme_id != rep.organisme_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Membre introuvable")
    if m.id == rep.id:
        raise HTTPException(status.HTTP_409_CONFLICT, "Vous ne pouvez pas vous retirer vous-même (CU04 pour supprimer votre compte)")
    if len(rep.organisme.representants) <= 1:
        raise HTTPException(status.HTTP_409_CONFLICT, "Un organisme garde au moins un représentant")
    db.delete(m.utilisateur)
    db.commit()
    return Ok(message="Représentant retiré")


# --- CU19 / CU20 offres -----------------------------------------------------------------------------------------
def _own_offer(db: Session, rep: RepresentantOrganisme, offre_id: int) -> OffreStage:
    o = db.get(OffreStage, offre_id)
    if o is None or o.organisme_id != rep.organisme_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Offre introuvable")
    return o


def _counts(db: Session, rep: RepresentantOrganisme) -> dict[int, int]:
    rows = db.execute(select(Candidature.offre_id, func.count()).join(OffreStage)
                      .where(OffreStage.organisme_id == rep.organisme_id).group_by(Candidature.offre_id))
    return dict(rows.all())


def _out(db: Session, rep: RepresentantOrganisme, o: OffreStage) -> OffreOut:
    return offre_out(o, _counts(db, rep).get(o.id, 0), avec_actions=True)


def _refs(db: Session, data: dict) -> dict:
    out = dict(data)
    if "ville" in out:
        nom = out.pop("ville")
        out["ville"] = db.scalar(select(Ville).where(Ville.nom == nom)) if nom else None
        if nom and out["ville"] is None:
            raise HTTPException(422, f"Ville inconnue : {nom} (l'administrateur gère la liste)")
    if "domaine" in out:
        lib = out.pop("domaine")
        out["domaine"] = db.scalar(select(Domaine).where(Domaine.libelle == lib)) if lib else None
        if lib and out["domaine"] is None:
            raise HTTPException(422, f"Domaine inconnu : {lib} (l'administrateur gère la liste)")
    return out


@router.get("/offres", response_model=list[OffreOut], summary="CU20 Mes offres (tous statuts)")
def my_offers(rep: RepresentantOrganisme = Depends(current_representant), db: Session = Depends(get_db)):
    counts = _counts(db, rep)
    offers = db.scalars(select(OffreStage).where(OffreStage.organisme_id == rep.organisme_id).order_by(OffreStage.id))
    return [offre_out(o, counts.get(o.id, 0), avec_actions=True) for o in offers]


@router.post("/offres", response_model=OffreOut, status_code=201, summary="CU19 Rédiger une offre (BROUILLON)")
def create_offer(body: OffreIn, rep: RepresentantOrganisme = Depends(current_representant), db: Session = Depends(get_db)):
    data = _refs(db, body.model_dump(exclude={"competences"}))
    o = rep.creerOffre(**data)
    db.flush()
    set_offer_skills(db, o, body.competences)
    db.commit()
    db.refresh(o)
    return _out(db, rep, o)


@router.get("/offres/{offre_id}", response_model=OffreOut, summary="CU19 Une de mes offres")
def get_offer(offre_id: int, rep: RepresentantOrganisme = Depends(current_representant), db: Session = Depends(get_db)):
    return _out(db, rep, _own_offer(db, rep, offre_id))


@router.patch("/offres/{offre_id}", response_model=OffreOut,
              summary="CU19 Modifier une offre (BROUILLON ou SUSPENDUE seulement)")
def update_offer(offre_id: int, body: OffreUpdate, rep: RepresentantOrganisme = Depends(current_representant),
                 db: Session = Depends(get_db)):
    o = _own_offer(db, rep, offre_id)
    data = _refs(db, body.model_dump(exclude_unset=True))
    skills = data.pop("competences", None)
    try:
        o.modifier(**data)
    except TransitionInterdite as e:
        raise HTTPException(status.HTTP_409_CONFLICT, f"{e} Suspendez-la d'abord pour la modifier.")
    if skills is not None:
        set_offer_skills(db, o, skills)
    db.commit()
    db.refresh(o)
    return _out(db, rep, o)


@router.delete("/offres/{offre_id}", response_model=Ok, summary="CU19 Supprimer un brouillon")
def delete_offer(offre_id: int, rep: RepresentantOrganisme = Depends(current_representant), db: Session = Depends(get_db)):
    o = _own_offer(db, rep, offre_id)
    if o.statut != "BROUILLON":
        raise HTTPException(status.HTTP_409_CONFLICT, "Seul un brouillon se supprime : clôturez l'offre")
    db.delete(o)
    db.commit()
    return Ok(message="Brouillon supprimé")


def _recalcul(background: BackgroundTasks) -> None:
    if get_settings().recalcul_arriere_plan:
        background.add_task(ai_service.recalculer_recommandations, SessionLocal)


@router.post("/offres/{offre_id}/publier", response_model=OffreOut,
             summary="CU20 Publier (organisme VERIFIE, champs obligatoires) puis CU34 en arrière-plan")
def publish_offer(offre_id: int, background: BackgroundTasks,
                  rep: RepresentantOrganisme = Depends(current_representant), db: Session = Depends(get_db)):
    o = _own_offer(db, rep, offre_id)
    try:
        services.publier_offre(db, rep, o)
    except ChampsManquants as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, {"message": str(e), "champs": e.champs})
    except TransitionInterdite as e:
        raise _conflit(e)
    db.commit()
    _recalcul(background)
    return _out(db, rep, o)


@router.post("/offres/{offre_id}/suspendre", response_model=OffreOut,
             summary="CU20 Suspendre (les candidats en cours sont notifiés)")
def suspend_offer(offre_id: int, rep: RepresentantOrganisme = Depends(current_representant), db: Session = Depends(get_db)):
    o = _own_offer(db, rep, offre_id)
    try:
        services.suspendre_offre(db, o)
    except TransitionInterdite as e:
        raise _conflit(e)
    db.commit()
    return _out(db, rep, o)


@router.post("/offres/{offre_id}/cloturer", response_model=OffreOut,
             summary="CU20 Clôturer (candidatures EN_ATTENTE refusées si AUTO_REFUSE_ON_CLOSE, candidats notifiés)")
def close_offer(offre_id: int, rep: RepresentantOrganisme = Depends(current_representant), db: Session = Depends(get_db)):
    o = _own_offer(db, rep, offre_id)
    try:
        services.cloturer_offre(db, o)
    except TransitionInterdite as e:
        raise _conflit(e)
    db.commit()
    return _out(db, rep, o)


# --- CU23 candidatures -------------------------------------------------------------------------------------------
def _own_application(db: Session, rep: RepresentantOrganisme, cand_id: int) -> Candidature:
    c = db.get(Candidature, cand_id)
    if c is None or c.offre.organisme_id != rep.organisme_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Candidature introuvable")
    return c


def _ranked(cands: list[Candidature]) -> list[Candidature]:
    # best matching score first; applications without a score (AI unavailable) last, oldest first
    def key(c: Candidature):
        v = c.score.valeur if c.score else None
        return (v is None, -(v or 0), c.date_depot, c.id)
    return sorted(cands, key=key)


@router.get("/offres/{offre_id}/candidatures", response_model=list[CandidatureOrganismeOut],
            summary="CU23 consulterCandidatures(o) : triées par score de matching")
def offer_applications(offre_id: int, rep: RepresentantOrganisme = Depends(representant_verifie),
                       db: Session = Depends(get_db)):
    o = _own_offer(db, rep, offre_id)
    return [candidature_organisme_out(c, rang=i + 1) for i, c in enumerate(_ranked(rep.consulterCandidatures(o)))]


@router.get("/candidatures/{cand_id}", response_model=CandidatureOrganismeOut,
            summary="CU23 ouvrirCandidature : profil, CV, lettre, score et explication")
def application_detail(cand_id: int, rep: RepresentantOrganisme = Depends(representant_verifie),
                       db: Session = Depends(get_db)):
    c = _own_application(db, rep, cand_id)
    services.expirer_propositions(db, [c.proposition] if c.proposition else [])
    db.commit()
    ai_service.traduire_explication(db, c)
    ranked = _ranked(list(c.offre.candidatures))
    return candidature_organisme_out(c, rang=ranked.index(c) + 1, detail=True)


@router.get("/candidatures/{cand_id}/cv", response_class=FileResponse, summary="CU23 Le CV PDF du candidat")
def application_cv(cand_id: int, rep: RepresentantOrganisme = Depends(representant_verifie),
                   db: Session = Depends(get_db)):
    c = _own_application(db, rep, cand_id)
    return FileResponse(get_settings().upload_dir / c.cv.fichier_pdf, media_type="application/pdf",
                        filename=c.cv.nom_fichier)


@router.post("/candidatures/{cand_id}/decision", response_model=CandidatureOrganismeOut,
             summary="CU23 decider(c, decision) : PRESELECTIONNEE, ACCEPTEE ou REFUSEE (étudiant notifié)")
def decide(cand_id: int, body: DecisionIn, rep: RepresentantOrganisme = Depends(representant_verifie),
           db: Session = Depends(get_db)):
    c = _own_application(db, rep, cand_id)
    try:
        services.decider(db, rep, c, body.decision, body.commentaire)
    except TransitionInterdite as e:
        raise _conflit(e)
    db.commit()
    return candidature_organisme_out(c)


@router.post("/candidatures/{cand_id}/recalculer", response_model=CandidatureOrganismeOut,
             summary="Recalculer le score et l'explication (utile si le module IA était indisponible)")
def rescore(cand_id: int, rep: RepresentantOrganisme = Depends(representant_verifie), db: Session = Depends(get_db)):
    c = _own_application(db, rep, cand_id)
    if c.score is None or c.score.valeur is None or not (c.score.detail or {}).get("explication"):
        ai_service.score_candidature(db, c)
        db.commit()
    return candidature_organisme_out(c)


# --- CU24 entretiens ---------------------------------------------------------------------------------------------
@router.post("/candidatures/{cand_id}/entretiens", response_model=EntretienOut, status_code=201,
             summary="CU24 planifierEntretien(c, dateHeure) : candidature PRESELECTIONNEE, date future")
def schedule(cand_id: int, body: EntretienIn, rep: RepresentantOrganisme = Depends(representant_verifie),
             db: Session = Depends(get_db)):
    c = _own_application(db, rep, cand_id)
    try:
        e = services.planifier_entretien(db, rep, c, body.date_heure, body.lieu, body.lien, body.commentaire)
    except TransitionInterdite as err:
        raise _conflit(err)
    db.commit()
    return entretien_out(e)


@router.get("/entretiens", response_model=list[EntretienOut], summary="CU24 Les entretiens de mon organisme")
def interviews(rep: RepresentantOrganisme = Depends(current_representant), db: Session = Depends(get_db)):
    rows = db.scalars(select(Entretien).join(Candidature).join(OffreStage)
                      .where(OffreStage.organisme_id == rep.organisme_id).order_by(Entretien.date_heure))
    return [entretien_out(e) for e in rows]


def _own_interview(db: Session, rep: RepresentantOrganisme, ent_id: int) -> Entretien:
    e = db.get(Entretien, ent_id)
    if e is None or e.candidature.offre.organisme_id != rep.organisme_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Entretien introuvable")
    return e


@router.post("/entretiens/{ent_id}/annuler", response_model=EntretienOut, summary="CU24 Annuler (étudiant notifié)")
def cancel(ent_id: int, rep: RepresentantOrganisme = Depends(representant_verifie), db: Session = Depends(get_db)):
    e = _own_interview(db, rep, ent_id)
    try:
        services.annuler_entretien(db, e, "organisme")
    except TransitionInterdite as err:
        raise _conflit(err)
    db.commit()
    return entretien_out(e)


@router.post("/entretiens/{ent_id}/terminer", response_model=EntretienOut, summary="CU24 Marquer comme terminé")
def finish(ent_id: int, rep: RepresentantOrganisme = Depends(representant_verifie), db: Session = Depends(get_db)):
    e = _own_interview(db, rep, ent_id)
    try:
        services.terminer_entretien(db, e)
    except TransitionInterdite as err:
        raise _conflit(err)
    db.commit()
    return entretien_out(e)


# --- CU25 propositions ---------------------------------------------------------------------------------------------
@router.post("/candidatures/{cand_id}/proposition", response_model=PropositionOut, status_code=201,
             summary="CU25 envoyerProposition(c) : candidature ACCEPTEE, réponse attendue sous 7 jours")
def send_proposition(cand_id: int, body: PropositionIn, rep: RepresentantOrganisme = Depends(representant_verifie),
                     db: Session = Depends(get_db)):
    c = _own_application(db, rep, cand_id)
    try:
        p = services.envoyer_proposition(db, rep, c, body.sujet)
    except TransitionInterdite as err:
        raise _conflit(err)
    db.commit()
    return proposition_out(p)


# --- CU21 profils, CU22 / CU36 candidats recommandés ---------------------------------------------------------------
@router.get("/profils", response_model=list[ProfilEtudiantOut],
            summary="CU21 Rechercher des profils étudiants visibles (nom, filière, compétence, ville, niveau)")
def search_profiles(q: str | None = None, competence: str | None = None, ville: str | None = None,
                    niveau: str | None = None, rep: RepresentantOrganisme = Depends(representant_verifie),
                    db: Session = Depends(get_db)):
    stmt = select(Etudiant).join(Utilisateur).where(Etudiant.profil_visible.is_(True),
                                                    Utilisateur.statut == StatutCompte.ACTIF)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(Etudiant.nom.ilike(like), Etudiant.prenom.ilike(like), Etudiant.filiere.ilike(like),
                              Etudiant.etablissement.ilike(like)))
    if ville:
        stmt = stmt.where(Etudiant.ville.ilike(ville))
    if niveau:
        stmt = stmt.where(Etudiant.niveau.ilike(niveau))
    out = []
    for et in db.scalars(stmt.order_by(Etudiant.nom, Etudiant.prenom)):
        skills = et.cv_actif.libelles_competences if et.cv_actif else []
        if competence and competence.lower() not in (s.lower() for s in skills):
            continue
        out.append(ProfilEtudiantOut(etudiant=etudiant_mini(et), competences=skills,
                                     disponibilite=preference_out(et.preference)))
    return out


@router.get("/offres/{offre_id}/candidats-recommandes", response_model=list[CandidatRecommandeOut],
            summary="CU22 Candidats recommandés pour une offre (CU34, politique de matching CU31)")
def recommended_candidates(offre_id: int, rep: RepresentantOrganisme = Depends(representant_verifie),
                           db: Session = Depends(get_db)):
    o = _own_offer(db, rep, offre_id)
    pol = politique(db, o)
    applied = {c.etudiant_id: c.id for c in o.candidatures}
    out = []
    for et, r in ai_service.candidats_recommandes(db, o):
        if not pol.recommandable(r):
            continue
        out.append(CandidatRecommandeOut(
            etudiant=etudiant_mini(et), competences=et.cv_actif.libelles_competences, score=pol.score(r),
            s_sem=r["s_sem"], c_comp=r["c_comp"], competences_communes=r["matching_skills"],
            competences_manquantes=r["missing_skills"], candidature_id=applied.get(et.id),
            disponibilite=preference_out(et.preference)))
    out.sort(key=lambda x: -x.score)
    return out


@router.get("/offres/{offre_id}/candidats-recommandes/{etudiant_id}/explication", response_model=ExplicationOut,
            summary="CU36 Explication d'un candidat recommandé")
def recommended_explanation(offre_id: int, etudiant_id: int, rep: RepresentantOrganisme = Depends(representant_verifie),
                            db: Session = Depends(get_db)):
    o = _own_offer(db, rep, offre_id)
    et = db.get(Etudiant, etudiant_id)
    if et is None or not et.profil_visible:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Profil introuvable")
    texte, err = ai_service.explication_organisme(db, et, o)
    return ExplicationOut(ia=ia_statut(texte is not None, err), texte=texte)


# --- CU32 indicateurs ------------------------------------------------------------------------------------------------
@router.get("/indicateurs", response_model=IndicateursOut, summary="CU32 Indicateurs de mon organisme")
def org_indicators(rep: RepresentantOrganisme = Depends(current_representant), db: Session = Depends(get_db)):
    return indicateurs(db, rep.organisme)
