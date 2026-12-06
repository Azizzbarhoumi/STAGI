"""Student space: CU06 profil, CU07 CV versionnés, CU08 recherche et disponibilités, CU10 favoris,
CU11/CU12 recommandations et « Pourquoi ? », CU37 une offre, CU13 à CU15 candidatures,
CU41/CU16 propositions et invitations, CU39/CU40 entretiens."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import ai_service, services
from app.config import get_settings
from app.db import get_db
from app.deps import current_etudiant
from app.etats import StatutCandidature, TransitionInterdite, detail_erreur
from app.models import (
    CV, Candidature, Domaine, Entretien, Etudiant, Favori, PreferenceEtudiant, PropositionPFE, Ville,
)
from app.queries import get_visible_offer, visible_offers
from app.regles import politique, recevabilite
from app.schemas import (
    CandidatureEtudiantOut, CandidatureIn, ChoixCreneauIn, CVOut, EntretienOut, InvitationOut, EtudiantOut, EtudiantUpdate, FavoriOut, LacunesOut,
    Ok, OffreEtudiantOut, PreferenceIn, PreferenceOut, PropositionOut, RecommandationOut, RecommandationsOut,
    ReponsePropositionIn,
)
from app.views import (
    candidature_etudiant_out, cv_out, entretien_out, ia_statut, invitation_out, offre_out, preference_out,
    proposition_out,
)

router = APIRouter(prefix="/etudiant", tags=["étudiant"])


def _conflit(e: Exception) -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, detail_erreur(str(e), getattr(e, "code", None)))


# --- CU06 profil -----------------------------------------------------------------------------------------
@router.get("/profil", response_model=EtudiantOut, summary="CU06 Mon profil")
def get_profil(et: Etudiant = Depends(current_etudiant)):
    return et


@router.patch("/profil", response_model=EtudiantOut, summary="CU06 Modifier mon profil (gererProfil)")
def update_profil(body: EtudiantUpdate, et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    et.gererProfil(**body.model_dump(exclude_unset=True))
    db.commit()
    return et


# --- CU08 recherche et disponibilités --------------------------------------------------------------------
@router.get("/preferences", response_model=PreferenceOut, summary="CU08 Ma recherche et mes disponibilités")
def get_preferences(et: Etudiant = Depends(current_etudiant)):
    return preference_out(et.preference) or PreferenceOut()


@router.put("/preferences", response_model=PreferenceOut, summary="CU08 Définir ma recherche et mes disponibilités")
def set_preferences(body: PreferenceIn, et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    p = et.preference or PreferenceEtudiant()
    et.preference = p
    data = body.model_dump()
    dom, ville = data.pop("domaine"), data.pop("ville")
    data["domaine"] = db.scalar(select(Domaine).where(Domaine.libelle == dom)) if dom else None
    data["ville"] = db.scalar(select(Ville).where(Ville.nom == ville)) if ville else None
    p.definir(**data)
    db.commit()
    return preference_out(p)


# --- CU07 CV versionnés ---------------------------------------------------------------------------------------
def _own_cv(db: Session, et: Etudiant, cv_id: int) -> CV:
    cv = db.get(CV, cv_id)
    if cv is None or cv.etudiant_id != et.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "CV introuvable")
    return cv


def _nb_candidatures(db: Session, cv_id: int) -> int:
    return db.scalar(select(func.count()).select_from(Candidature).where(Candidature.cv_id == cv_id)) or 0


@router.post("/cvs", response_model=CVOut, status_code=201,
             summary="CU07 Importer un CV PDF (nouvelle version, devient le CV actif ; texte lu par le module IA)")
async def upload_cv(file: UploadFile = File(...), et: Etudiant = Depends(current_etudiant),
                    db: Session = Depends(get_db)):
    s = get_settings()
    pdf = await file.read()
    if not CV.verifierFormat(pdf, s.max_upload_mb):
        raise HTTPException(422, f"Le fichier doit être un PDF de {s.max_upload_mb} Mo au plus")
    rel = f"cv/{et.id}/{uuid.uuid4().hex}.pdf"
    path = s.upload_dir / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(pdf)
    cv = et.importerCV(rel, file.filename or "cv.pdf")
    db.flush()
    try:
        ai_service.analyse_cv(db, cv, pdf)
    except ai_service.AIInvalidFile as e:
        db.rollback()
        path.unlink(missing_ok=True)
        raise HTTPException(422, f"Le PDF est illisible : {e.detail}")
    db.commit()
    db.refresh(cv)
    ai_service.traduire_analyse(db, cv)
    return cv_out(cv)


@router.get("/cvs", response_model=list[CVOut], summary="CU07 Mes CV, version la plus récente d'abord")
def list_cvs(et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    for cv in et.cvs:
        ai_service.traduire_analyse(db, cv)
    return [cv_out(cv, _nb_candidatures(db, cv.id)) for cv in et.cvs]


@router.get("/cvs/{cv_id}", response_model=CVOut, summary="CU07 Un CV et son analyse")
def get_cv(cv_id: int, et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    cv = _own_cv(db, et, cv_id)
    ai_service.traduire_analyse(db, cv)
    return cv_out(cv, _nb_candidatures(db, cv.id))


@router.post("/cvs/{cv_id}/activer", response_model=CVOut, summary="CU07 Choisir le CV actif (utilisé par les recommandations)")
def activate_cv(cv_id: int, et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    cv = _own_cv(db, et, cv_id)
    for other in et.cvs:
        other.est_actif = other.id == cv.id
    db.commit()
    ai_service.traduire_analyse(db, cv)
    return cv_out(cv, _nb_candidatures(db, cv.id))


@router.delete("/cvs/{cv_id}", response_model=Ok, summary="CU07 Supprimer un CV (pas s'il sert à une candidature)")
def delete_cv(cv_id: int, et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    cv = _own_cv(db, et, cv_id)
    if _nb_candidatures(db, cv.id):
        raise HTTPException(status.HTTP_409_CONFLICT, "Ce CV accompagne une candidature : il est conservé")
    etait_actif = cv.est_actif
    rel = cv.fichier_pdf
    et.cvs.remove(cv)
    db.flush()
    if etait_actif and et.cvs:
        et.cvs[0].est_actif = True  # the latest remaining version
    db.commit()
    (get_settings().upload_dir / rel).unlink(missing_ok=True)
    return Ok(message="CV supprimé")


@router.get("/cvs/{cv_id}/pdf", response_class=FileResponse, summary="CU07 Le fichier PDF")
def get_cv_pdf(cv_id: int, et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    cv = _own_cv(db, et, cv_id)
    return FileResponse(get_settings().upload_dir / cv.fichier_pdf, media_type="application/pdf", filename=cv.nom_fichier)


@router.post("/cvs/{cv_id}/analyser", response_model=CVOut,
             summary="CU07 Relancer la lecture du CV (utile si le module IA était indisponible à l'import)")
def reanalyse_cv(cv_id: int, et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    cv = _own_cv(db, et, cv_id)
    if cv.analyse is None or cv.analyse.statut_ia != "OK":
        pdf = (get_settings().upload_dir / cv.fichier_pdf).read_bytes()
        try:
            ai_service.analyse_cv(db, cv, pdf)
        except ai_service.AIInvalidFile as e:
            raise HTTPException(422, f"Le PDF est illisible : {e.detail}")
        db.commit()
        db.refresh(cv)
    ai_service.traduire_analyse(db, cv)
    return cv_out(cv, _nb_candidatures(db, cv.id))


# --- CU11 / CU12 recommandations ------------------------------------------------------------------------------
def _applied(db: Session, et: Etudiant) -> dict[int, int]:
    return dict(db.execute(select(Candidature.offre_id, Candidature.id).where(Candidature.etudiant_id == et.id)).all())


def _favoris(db: Session, et: Etudiant) -> set[int]:
    return set(db.scalars(select(Favori.offre_id).where(Favori.etudiant_id == et.id)))


@router.get("/recommandations", response_model=RecommandationsOut,
            summary="CU11 Offres recommandées (CU34 : calculées ou relues), meilleur score d'abord")
def get_recommandations(et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    cv = et.cv_actif
    applied, fav = _applied(db, et), _favoris(db, et)
    offers = {o.id: o for o in visible_offers(db)}
    results, error = ai_service.recommandations(db, et)
    if results is None:
        recs = [RecommandationOut(offre=offre_out(o, est_favori=o.id in fav), score=None, deja_postule=o.id in applied)
                for o in offers.values()]
        return RecommandationsOut(cv_id=cv.id if cv else None, ia=ia_statut(False, error), recommandations=recs)
    recs = []
    for r in results:
        o = offers.get(r["offer_id"])
        if o is None:
            continue
        pol = politique(db, o)
        if not pol.recommandable(r):
            continue
        recs.append(RecommandationOut(
            offre=offre_out(o, est_favori=o.id in fav), score=pol.score(r), s_sem=r["s_sem"], c_comp=r["c_comp"],
            competences_communes=r["matching_skills"], competences_manquantes=r["missing_skills"],
            conseil=r.get("conseil"), deja_postule=o.id in applied,
        ))
    recs.sort(key=lambda r: -(r.score or 0))
    return RecommandationsOut(cv_id=cv.id, ia=ia_statut(True), recommandations=recs)


@router.get("/offres/{offre_id}", response_model=OffreEtudiantOut,
            summary="CU37 / CU12 / CU13 Détail d'une offre avec mon score, « Pourquoi ? » et la recevabilité (CU33)")
def offer_detail(offre_id: int, et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    offre = get_visible_offer(db, offre_id)
    cand_id = _applied(db, et).get(offre_id)
    echecs = [{"code": e.code, "message": e.message} for e in recevabilite(et, offre, et.cv_actif)]
    base = dict(offre=offre_out(offre, est_favori=offre_id in _favoris(db, et)), deja_postule=cand_id is not None,
                candidature_id=cand_id, recevabilite=echecs)
    r, error = ai_service.conseil(db, et, offre)
    if r is None:
        return OffreEtudiantOut(**base, score=None, ia=ia_statut(False, error))
    return OffreEtudiantOut(
        **base, score=politique(db, offre).score(r), s_sem=r["s_sem"], c_comp=r["c_comp"],
        competences_communes=r["matching_skills"], competences_manquantes=r["missing_skills"],
        conseil=r.get("conseil"), ia=ia_statut(error is None, error),
    )


@router.get("/competences-a-travailler", response_model=LacunesOut,
            summary="Extra IA (FEATURE_AI_EXTRAS) : compétences à apprendre pour plus d'offres")
def get_lacunes(et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    report, error = ai_service.lacunes(db, et)
    cv = et.cv_actif
    return LacunesOut(cv_id=cv.id if cv else None, ia=ia_statut(report is not None, error), lacunes=report)


# --- CU10 favoris -------------------------------------------------------------------------------------------
@router.get("/favoris", response_model=list[FavoriOut], summary="CU10 Mes offres favorites")
def list_favoris(et: Etudiant = Depends(current_etudiant)):
    favs = sorted(et.favoris, key=lambda f: f.date_ajout, reverse=True)
    return [FavoriOut(offre=offre_out(f.offre, est_favori=True), date_ajout=f.date_ajout) for f in favs]


@router.post("/favoris/{offre_id}", response_model=FavoriOut, status_code=201, summary="CU10 ajouterFavori(offre)")
def add_favori(offre_id: int, et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    f = et.ajouterFavori(get_visible_offer(db, offre_id))
    db.commit()
    return FavoriOut(offre=offre_out(f.offre, est_favori=True), date_ajout=f.date_ajout)


@router.delete("/favoris/{offre_id}", response_model=Ok, summary="CU10 Retirer une offre des favoris")
def delete_favori(offre_id: int, et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    f = next((f for f in et.favoris if f.offre_id == offre_id), None)
    if f is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Cette offre n'est pas dans vos favoris")
    et.favoris.remove(f)
    db.commit()
    return Ok(message="Offre retirée des favoris")


# --- CU13 à CU15 candidatures -------------------------------------------------------------------------------------
@router.post("/candidatures", response_model=CandidatureEtudiantOut, status_code=201,
             summary="CU13 Déposer une candidature (CU33 recevabilité, score de matching, CU35 notification)")
def apply(body: CandidatureIn, et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    offre = get_visible_offer(db, body.offre_id)
    cv = _own_cv(db, et, body.cv_id) if body.cv_id else et.cv_actif
    try:
        c = services.deposer_candidature(db, et, offre, cv, body.lettre_motivation)
    except services.NonRecevable as e:
        raise HTTPException(status.HTTP_409_CONFLICT, {"message": str(e), "echecs": [
            {"code": x.code, "message": x.message} for x in e.echecs]})
    db.commit()
    db.refresh(c)
    return candidature_etudiant_out(c)


def _own_application(db: Session, et: Etudiant, cand_id: int) -> Candidature:
    c = db.get(Candidature, cand_id)
    if c is None or c.etudiant_id != et.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Candidature introuvable")
    return c


@router.get("/candidatures", response_model=list[CandidatureEtudiantOut], summary="CU14 Mes candidatures")
def my_applications(et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    cands = sorted(et.candidatures, key=lambda c: (c.date_depot, c.id), reverse=True)
    services.expirer_propositions(db, [c.proposition for c in cands if c.proposition])
    db.commit()
    return [candidature_etudiant_out(c) for c in cands]


@router.get("/candidatures/{cand_id}", response_model=CandidatureEtudiantOut,
            summary="CU14 Une candidature et son historique")
def application_detail(cand_id: int, et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    return candidature_etudiant_out(_own_application(db, et, cand_id))


@router.post("/candidatures/{cand_id}/retirer", response_model=CandidatureEtudiantOut,
             summary="CU15 Retirer une candidature (EN_ATTENTE ou PRESELECTIONNEE)")
def withdraw(cand_id: int, et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    c = _own_application(db, et, cand_id)
    try:
        services.retirer_candidature(db, et, c)
    except TransitionInterdite as e:
        raise _conflit(e)
    db.commit()
    return candidature_etudiant_out(c)


# --- CU39 / CU40 entretiens (côté étudiant) -------------------------------------------------------------------
def _own_interview(db: Session, et: Etudiant, ent_id: int) -> Entretien:
    e = db.get(Entretien, ent_id)
    if e is None or e.candidature.etudiant_id != et.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Entretien introuvable")
    return e


@router.get("/entretiens", response_model=list[EntretienOut],
            summary="CU39 Mes demandes d'entretien (créneaux proposés) et mes entretiens")
def my_interviews(et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    rows = db.scalars(select(Entretien).join(Candidature).where(Candidature.etudiant_id == et.id)
                      .order_by(Entretien.date_heure))
    return [entretien_out(e) for e in rows]


@router.post("/entretiens/{ent_id}/choisir", response_model=EntretienOut,
             summary="CU40 confirmerEntretien(e, créneau) : choisir un des créneaux proposés (organisme notifié)")
def choose_slot(ent_id: int, body: ChoixCreneauIn, et: Etudiant = Depends(current_etudiant),
                db: Session = Depends(get_db)):
    e = _own_interview(db, et, ent_id)
    try:
        services.confirmer_entretien(db, et, e, body.creneau)
    except TransitionInterdite as err:
        raise _conflit(err)
    db.commit()
    return entretien_out(e)


@router.post("/entretiens/{ent_id}/decliner", response_model=EntretienOut,
             summary="CU40 Décliner tous les créneaux : l'entretien est annulé (organisme notifié)")
def decline_slots(ent_id: int, et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    e = _own_interview(db, et, ent_id)
    try:
        services.decliner_creneaux(db, et, e)
    except TransitionInterdite as err:
        raise _conflit(err)
    db.commit()
    return entretien_out(e)


@router.post("/entretiens/{ent_id}/annuler", response_model=EntretienOut,
             summary="CU39 Annuler un entretien confirmé (organisme notifié)")
def cancel_interview(ent_id: int, et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    e = _own_interview(db, et, ent_id)
    try:
        services.annuler_entretien(db, e, "etudiant")
    except TransitionInterdite as err:
        raise _conflit(err)
    db.commit()
    return entretien_out(e)


# --- CU41 / CU16 propositions de PFE et invitations à postuler -----------------------------------------------------
@router.get("/propositions", response_model=list[PropositionOut], summary="CU41 Mes propositions de PFE")
def my_propositions(et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    props = list(db.scalars(select(PropositionPFE).join(Candidature).where(Candidature.etudiant_id == et.id,
                                                                           PropositionPFE.type == "PFE")
                            .order_by(PropositionPFE.date_envoi.desc())))
    services.expirer_propositions(db, props)
    db.commit()
    return [proposition_out(p) for p in props]


@router.post("/propositions/{prop_id}/repondre", response_model=PropositionOut,
             summary="CU16 Répondre à une proposition de PFE (accepter ou refuser)")
def answer_proposition(prop_id: int, body: ReponsePropositionIn, et: Etudiant = Depends(current_etudiant),
                       db: Session = Depends(get_db)):
    p = db.get(PropositionPFE, prop_id)
    if p is None or p.type != "PFE" or p.candidature.etudiant_id != et.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Proposition introuvable")
    try:
        services.repondre_proposition(db, et, p, body.accepte)
    except TransitionInterdite as err:
        db.commit()  # an expired proposition is saved as EXPIREE
        raise _conflit(err)
    db.commit()
    return proposition_out(p)


def _invitation_out(db: Session, et: Etudiant, p: PropositionPFE) -> InvitationOut:
    """CU41: the invitation with the offer and the student's matching score for it (stored recommendations)."""
    cv = et.cv_actif
    recs = (cv.analyse.recommandations or []) if cv and cv.analyse and cv.analyse.statut_ia == "OK" else []
    r = next((r for r in recs if r["offer_id"] == p.offre_id), None)
    cand = next((c.id for c in et.candidatures if c.offre_id == p.offre_id), None)
    return invitation_out(p, score=politique(db, p.offre).score(r) if r else None, candidature_id=cand)


@router.get("/invitations", response_model=list[InvitationOut],
            summary="CU41 Mes invitations à postuler (offre, organisme, mon score) ; on accepte en postulant (CU13)")
def my_invitations(et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    invs = list(db.scalars(select(PropositionPFE).where(PropositionPFE.type == "INVITATION",
                                                        PropositionPFE.etudiant_id == et.id)
                           .order_by(PropositionPFE.date_envoi.desc())))
    services.expirer_propositions(db, invs)
    db.commit()
    return [_invitation_out(db, et, p) for p in invs]


@router.post("/invitations/{inv_id}/decliner", response_model=InvitationOut,
             summary="CU16 Décliner une invitation à postuler (organisme notifié)")
def decline_invitation(inv_id: int, et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    p = db.get(PropositionPFE, inv_id)
    if p is None or p.type != "INVITATION" or p.etudiant_id != et.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Invitation introuvable")
    try:
        services.decliner_invitation(db, et, p)
    except TransitionInterdite as err:
        db.commit()  # an expired invitation is saved as EXPIREE
        raise _conflit(err)
    db.commit()
    return _invitation_out(db, et, p)
