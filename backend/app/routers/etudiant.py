"""Student space: profile, CV + ATS analysis, recommendations, skill gaps, applications, interviews."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import ai_service
from app.config import get_settings
from app.db import get_db
from app.deps import current_etudiant
from app.models import CV, Candidature, Entretien, Etudiant
from app.notify import notify
from app.queries import get_visible_offer, latest_cv, visible_offers
from app.schemas import (
    CandidatureEtudiantOut, CandidatureIn, CandidatureUpdate, CVOut, EntretienOut, EtudiantOut, EtudiantUpdate, LacunesOut,
    OffreEtudiantOut, RecommandationOut, RecommandationsOut,
)
from app.views import candidature_etudiant_out, cv_out, entretien_out, ia_statut, offre_out

router = APIRouter(prefix="/etudiant", tags=["etudiant"])


# --- profile -----------------------------------------------------------------
@router.get("/profil", response_model=EtudiantOut)
def get_profil(et: Etudiant = Depends(current_etudiant)):
    return et


@router.patch("/profil", response_model=EtudiantOut)
def update_profil(body: EtudiantUpdate, et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(et, k, v)
    db.commit()
    return et


# --- CV ------------------------------------------------------------------------
def _own_cv(db: Session, et: Etudiant, cv_id: int) -> CV:
    cv = db.get(CV, cv_id)
    if cv is None or cv.etudiant_id != et.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "CV not found")
    return cv


@router.post("/cv", response_model=CVOut, status_code=201,
             summary="Upload a PDF CV: stored, then analysed by the AI module (ATS report + improvement plan)")
async def upload_cv(file: UploadFile = File(...), et: Etudiant = Depends(current_etudiant),
                    db: Session = Depends(get_db)):
    s = get_settings()
    pdf = await file.read()
    if not pdf.startswith(b"%PDF"):
        raise HTTPException(422, "The file is not a PDF")
    if len(pdf) > s.max_upload_mb * 1024 * 1024:
        raise HTTPException(422, f"PDF larger than {s.max_upload_mb} MB")
    rel = f"cv/{et.id}/{uuid.uuid4().hex}.pdf"
    path = s.upload_dir / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(pdf)
    cv = CV(etudiant_id=et.id, fichier_pdf=rel, nom_fichier=file.filename or "cv.pdf")
    db.add(cv)
    db.flush()
    try:
        ai_service.analyse_cv(db, cv, pdf)
    except ai_service.AIInvalidFile as e:
        db.rollback()
        path.unlink(missing_ok=True)
        raise HTTPException(422, f"The PDF cannot be read: {e.detail}")
    db.commit()
    db.refresh(cv)
    return cv_out(cv)


@router.get("/cv", response_model=CVOut, summary="Latest CV with its stored ATS analysis and plan")
def get_cv(et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    cv = latest_cv(db, et)
    if cv is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No CV uploaded yet")
    return cv_out(cv)


@router.get("/cvs", response_model=list[CVOut], summary="Every CV uploaded, newest first")
def list_cvs(et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    cvs = db.scalars(select(CV).where(CV.etudiant_id == et.id).order_by(CV.date_import.desc(), CV.id.desc()))
    return [cv_out(cv) for cv in cvs]


@router.get("/cv/{cv_id}/pdf", response_class=FileResponse)
def get_cv_pdf(cv_id: int, et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    cv = _own_cv(db, et, cv_id)
    return FileResponse(get_settings().upload_dir / cv.fichier_pdf, media_type="application/pdf", filename=cv.nom_fichier)


@router.post("/cv/{cv_id}/analyser", response_model=CVOut,
             summary="Run the AI analysis again (only useful when it was unavailable at upload time)")
def reanalyse_cv(cv_id: int, et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    cv = _own_cv(db, et, cv_id)
    if cv.analyse is not None and cv.analyse.statut_ia == "ok":
        return cv_out(cv)
    pdf = (get_settings().upload_dir / cv.fichier_pdf).read_bytes()
    try:
        ai_service.analyse_cv(db, cv, pdf)
    except ai_service.AIInvalidFile as e:
        raise HTTPException(422, f"The PDF cannot be read: {e.detail}")
    db.commit()
    db.refresh(cv)
    return cv_out(cv)


# --- recommendations and skill gaps ---------------------------------------------
def _applied_offer_ids(db: Session, et: Etudiant) -> set[int]:
    return set(db.scalars(select(Candidature.offre_id).where(Candidature.etudiant_id == et.id)))


@router.get("/recommandations", response_model=RecommandationsOut,
            summary="Published offers sorted by match score with the latest CV (stored per CV and offer set)")
def get_recommandations(et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    cv = latest_cv(db, et)
    applied = _applied_offer_ids(db, et)
    offers = {o.id: o for o in visible_offers(db)}
    results, error = ai_service.recommandations(db, et, cv)
    if results is None:
        # AI unavailable (or no CV): the offers are still listed, without scores
        recs = [RecommandationOut(offre=offre_out(o), score=None, deja_postule=o.id in applied) for o in offers.values()]
        return RecommandationsOut(cv_id=cv.id if cv else None, ia=ia_statut(False, error), recommandations=recs)
    recs = []
    for r in results:
        o = offers.get(r["offer_id"])
        if o is None:
            continue
        recs.append(RecommandationOut(
            offre=offre_out(o), score=r["score"], s_sem=r["s_sem"], c_comp=r["c_comp"],
            competences_communes=r["matching_skills"], competences_manquantes=r["missing_skills"],
            conseil=r.get("conseil"), deja_postule=o.id in applied,
        ))
    return RecommandationsOut(cv_id=cv.id, ia=ia_statut(True), recommandations=recs)


@router.get("/offres/{offre_id}", response_model=OffreEtudiantOut,
            summary="Offer detail with my match score, matching/missing skills and the advice (Apply button)")
def offer_detail(offre_id: int, et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    offre = get_visible_offer(db, offre_id)
    cand_id = db.scalar(select(Candidature.id).where(Candidature.etudiant_id == et.id, Candidature.offre_id == offre_id))
    r, error = ai_service.conseil(db, et, latest_cv(db, et), offre)
    if r is None:
        return OffreEtudiantOut(offre=offre_out(offre), score=None, ia=ia_statut(False, error),
                                deja_postule=cand_id is not None, candidature_id=cand_id)
    return OffreEtudiantOut(
        offre=offre_out(offre), score=r["score"], s_sem=r["s_sem"], c_comp=r["c_comp"],
        competences_communes=r["matching_skills"], competences_manquantes=r["missing_skills"],
        conseil=r.get("conseil"), ia=ia_statut(error is None, error), deja_postule=cand_id is not None,
        candidature_id=cand_id,
    )


@router.get("/competences-a-travailler", response_model=LacunesOut,
            summary="Skills to learn to match more offers (/ai/skill-gaps, stored per CV and offer set)")
def get_lacunes(et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    cv = latest_cv(db, et)
    report, error = ai_service.lacunes(db, et, cv)
    return LacunesOut(cv_id=cv.id if cv else None, ia=ia_statut(report is not None, error), lacunes=report)


# --- applications ----------------------------------------------------------------
@router.post("/candidatures", response_model=CandidatureEtudiantOut, status_code=201,
             summary="Apply to a published offer with the latest CV (match + company explanation stored)")
def apply(body: CandidatureIn, et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    offre = get_visible_offer(db, body.offre_id)
    cv = latest_cv(db, et)
    if cv is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Upload a CV before applying")
    if db.scalar(select(Candidature.id).where(Candidature.etudiant_id == et.id, Candidature.offre_id == offre.id)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Already applied to this offer")
    cand = Candidature(etudiant_id=et.id, offre_id=offre.id, cv_id=cv.id, message=body.message)
    db.add(cand)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Already applied to this offer")
    db.refresh(cand)
    ai_service.score_candidature(db, cand)
    notify(db, offre.entreprise.utilisateur_id, "nouvelle_candidature",
           f"New application from {et.prenom} {et.nom} for '{offre.titre}'",
           f"/entreprise/candidatures/{cand.id}")
    db.commit()
    db.refresh(cand)
    return candidature_etudiant_out(cand)


@router.get("/candidatures", response_model=list[CandidatureEtudiantOut])
def my_applications(et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    cands = db.scalars(select(Candidature).where(Candidature.etudiant_id == et.id)
                       .order_by(Candidature.date_depot.desc(), Candidature.id.desc()))
    return [candidature_etudiant_out(c) for c in cands]


@router.patch("/candidatures/{cand_id}", response_model=CandidatureEtudiantOut,
              summary="Edit the motivation message while the application is still pending")
def update_application(cand_id: int, body: CandidatureUpdate, et: Etudiant = Depends(current_etudiant),
                       db: Session = Depends(get_db)):
    cand = db.get(Candidature, cand_id)
    if cand is None or cand.etudiant_id != et.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Application not found")
    if cand.statut != "soumise":
        raise HTTPException(status.HTTP_409_CONFLICT, f"Application already {cand.statut}: it can no longer be edited")
    cand.message = body.message
    cand.date_maj = datetime.now(timezone.utc)
    db.commit()
    db.refresh(cand)
    return candidature_etudiant_out(cand)


@router.post("/candidatures/{cand_id}/retirer", response_model=CandidatureEtudiantOut)
def withdraw(cand_id: int, et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    cand = db.get(Candidature, cand_id)
    if cand is None or cand.etudiant_id != et.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Application not found")
    if cand.statut in ("acceptee", "refusee", "retiree"):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Application already {cand.statut}")
    cand.statut = "retiree"
    cand.date_maj = datetime.now(timezone.utc)
    notify(db, cand.offre.entreprise.utilisateur_id, "candidature_retiree",
           f"{et.prenom} {et.nom} withdrew the application for '{cand.offre.titre}'",
           f"/entreprise/candidatures/{cand.id}")
    db.commit()
    return candidature_etudiant_out(cand)


# --- interviews ----------------------------------------------------------------------
def _own_interview(db: Session, et: Etudiant, ent_id: int) -> Entretien:
    e = db.get(Entretien, ent_id)
    if e is None or e.candidature.etudiant_id != et.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Interview not found")
    return e


@router.get("/entretiens", response_model=list[EntretienOut])
def my_interviews(et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    rows = db.scalars(select(Entretien).join(Candidature).where(Candidature.etudiant_id == et.id)
                      .order_by(Entretien.date_heure))
    return [entretien_out(e) for e in rows]


def _answer_interview(db: Session, et: Etudiant, ent_id: int, new: str) -> Entretien:
    e = _own_interview(db, et, ent_id)
    if e.statut != "propose" and not (new == "annule" and e.statut == "confirme"):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Interview already {e.statut}")
    e.statut = new
    word = "confirmed" if new == "confirme" else "cancelled"
    notify(db, e.candidature.offre.entreprise.utilisateur_id, f"entretien_{new}",
           f"{et.prenom} {et.nom} {word} the interview of {e.date_heure:%Y-%m-%d %H:%M} "
           f"for '{e.candidature.offre.titre}'", f"/entreprise/candidatures/{e.candidature_id}")
    db.commit()
    return e


@router.post("/entretiens/{ent_id}/confirmer", response_model=EntretienOut)
def confirm_interview(ent_id: int, et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    return entretien_out(_answer_interview(db, et, ent_id, "confirme"))


@router.post("/entretiens/{ent_id}/annuler", response_model=EntretienOut)
def cancel_interview(ent_id: int, et: Etudiant = Depends(current_etudiant), db: Session = Depends(get_db)):
    return entretien_out(_answer_interview(db, et, ent_id, "annule"))
