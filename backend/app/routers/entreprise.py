"""Company space: profile, offers (create, edit, publish, close), ranked applications, interviews."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import ai_service
from app.config import get_settings
from app.db import get_db
from app.deps import current_entreprise, validated_entreprise
from app.models import Candidature, Entreprise, Entretien, OffreStage
from app.notify import notify
from app.queries import set_offer_skills
from app.schemas import (
    CandidatureEntrepriseOut, EntrepriseOut, EntrepriseUpdate, EntretienIn, EntretienOut, EntretienUpdate, OffreIn,
    OffreOut, OffreUpdate, StatutCandidatureIn,
)
from app.views import candidature_entreprise_out, entretien_out, offre_out

router = APIRouter(prefix="/entreprise", tags=["entreprise"])

STATUS_TEXT = {"preselectionnee": "shortlisted", "acceptee": "accepted", "refusee": "rejected",
               "entretien": "invited to an interview"}


def _now() -> datetime:
    return datetime.now(timezone.utc)


@router.get("/profil", response_model=EntrepriseOut)
def get_profil(ent: Entreprise = Depends(current_entreprise)):
    return ent


@router.patch("/profil", response_model=EntrepriseOut, summary="Edit the company profile")
def update_profil(body: EntrepriseUpdate, ent: Entreprise = Depends(current_entreprise), db: Session = Depends(get_db)):
    for k, v in body.model_dump(exclude_unset=True).items():
        if k == "nom" and not (v or "").strip():
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "The company name cannot be empty")
        setattr(ent, k, v)
    db.commit()
    db.refresh(ent)
    return ent


# --- offers ----------------------------------------------------------------------
def _own_offer(db: Session, ent: Entreprise, offre_id: int) -> OffreStage:
    o = db.get(OffreStage, offre_id)
    if o is None or o.entreprise_id != ent.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Offer not found")
    return o


def _counts(db: Session, ent: Entreprise) -> dict[int, int]:
    rows = db.execute(select(Candidature.offre_id, func.count()).join(OffreStage)
                      .where(OffreStage.entreprise_id == ent.id).group_by(Candidature.offre_id))
    return dict(rows.all())


@router.get("/offres", response_model=list[OffreOut], summary="My offers, every status, with the number of applications")
def my_offers(ent: Entreprise = Depends(current_entreprise), db: Session = Depends(get_db)):
    counts = _counts(db, ent)
    offers = db.scalars(select(OffreStage).where(OffreStage.entreprise_id == ent.id).order_by(OffreStage.id))
    return [offre_out(o, counts.get(o.id, 0)) for o in offers]


@router.post("/offres", response_model=OffreOut, status_code=201, summary="Create an offer (draft)")
def create_offer(body: OffreIn, ent: Entreprise = Depends(current_entreprise), db: Session = Depends(get_db)):
    o = OffreStage(entreprise_id=ent.id, **body.model_dump(exclude={"competences"}), statut="brouillon")
    db.add(o)
    db.flush()
    set_offer_skills(db, o, body.competences)
    db.commit()
    db.refresh(o)
    return offre_out(o, 0)


@router.get("/offres/{offre_id}", response_model=OffreOut)
def get_offer(offre_id: int, ent: Entreprise = Depends(current_entreprise), db: Session = Depends(get_db)):
    return offre_out(_own_offer(db, ent, offre_id), _counts(db, ent).get(offre_id, 0))


@router.patch("/offres/{offre_id}", response_model=OffreOut)
def update_offer(offre_id: int, body: OffreUpdate, ent: Entreprise = Depends(current_entreprise),
                 db: Session = Depends(get_db)):
    o = _own_offer(db, ent, offre_id)
    data = body.model_dump(exclude_unset=True)
    skills = data.pop("competences", None)
    for k, v in data.items():
        setattr(o, k, v)
    if skills is not None:
        set_offer_skills(db, o, skills)
    db.commit()
    db.refresh(o)
    return offre_out(o, _counts(db, ent).get(offre_id, 0))


@router.delete("/offres/{offre_id}", status_code=204,
               summary="Delete an offer that has no application (close it otherwise)")
def delete_offer(offre_id: int, ent: Entreprise = Depends(current_entreprise), db: Session = Depends(get_db)):
    o = _own_offer(db, ent, offre_id)
    if _counts(db, ent).get(offre_id, 0):
        raise HTTPException(status.HTTP_409_CONFLICT, "This offer has applications: close it instead of deleting it")
    db.delete(o)
    db.commit()


def _set_offer_status(db: Session, ent: Entreprise, offre_id: int, new: str) -> OffreStage:
    o = _own_offer(db, ent, offre_id)
    if o.statut == new:
        return o
    if o.statut == "signalee" and new == "publiee":
        raise HTTPException(status.HTTP_409_CONFLICT,
                            "This offer was flagged by the administrator: edit it and wait for the moderation")
    o.statut = new
    if new == "publiee":
        o.date_publication = _now()
    word = {"publiee": "published", "fermee": "closed"}[new]
    notify(db, ent.utilisateur_id, f"offre_{new}", f"Your offer '{o.titre}' is now {word}", f"/entreprise/offres/{o.id}")
    db.commit()
    return o


@router.post("/offres/{offre_id}/publier", response_model=OffreOut,
             summary="Publish an offer (the company must be validated by the administrator)")
def publish_offer(offre_id: int, ent: Entreprise = Depends(validated_entreprise), db: Session = Depends(get_db)):
    o = _set_offer_status(db, ent, offre_id, "publiee")
    return offre_out(o, _counts(db, ent).get(offre_id, 0))


@router.post("/offres/{offre_id}/fermer", response_model=OffreOut)
def close_offer(offre_id: int, ent: Entreprise = Depends(current_entreprise), db: Session = Depends(get_db)):
    o = _set_offer_status(db, ent, offre_id, "fermee")
    return offre_out(o, _counts(db, ent).get(offre_id, 0))


# --- applications ------------------------------------------------------------------
def _own_application(db: Session, ent: Entreprise, cand_id: int) -> Candidature:
    c = db.get(Candidature, cand_id)
    if c is None or c.offre.entreprise_id != ent.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Application not found")
    return c


def _ranked(cands: list[Candidature]) -> list[Candidature]:
    # best match first; applications without a score (AI unavailable) last, oldest first
    return sorted(cands, key=lambda c: (c.score_matching is None, -(c.score_matching or 0), c.date_depot, c.id))


@router.get("/offres/{offre_id}/candidatures", response_model=list[CandidatureEntrepriseOut],
            summary="Applications for an offer, ranked by match score, with the score breakdown and explanation")
def offer_applications(offre_id: int, ent: Entreprise = Depends(validated_entreprise), db: Session = Depends(get_db)):
    o = _own_offer(db, ent, offre_id)
    cands = list(db.scalars(select(Candidature).where(Candidature.offre_id == o.id)))
    return [candidature_entreprise_out(c, rang=i + 1) for i, c in enumerate(_ranked(cands))]


@router.get("/candidatures/{cand_id}", response_model=CandidatureEntrepriseOut,
            summary="One application with the CV text, the match breakdown and the 'why this score' text")
def application_detail(cand_id: int, ent: Entreprise = Depends(validated_entreprise), db: Session = Depends(get_db)):
    c = _own_application(db, ent, cand_id)
    ranked = _ranked(list(db.scalars(select(Candidature).where(Candidature.offre_id == c.offre_id))))
    return candidature_entreprise_out(c, rang=ranked.index(c) + 1, detail=True)


@router.get("/candidatures/{cand_id}/cv", response_class=FileResponse, summary="The candidate's PDF CV")
def application_cv(cand_id: int, ent: Entreprise = Depends(validated_entreprise), db: Session = Depends(get_db)):
    c = _own_application(db, ent, cand_id)
    return FileResponse(get_settings().upload_dir / c.cv.fichier_pdf, media_type="application/pdf",
                        filename=c.cv.nom_fichier)


@router.post("/candidatures/{cand_id}/statut", response_model=CandidatureEntrepriseOut,
             summary="Shortlist, accept or reject (the student is notified)")
def set_application_status(cand_id: int, body: StatutCandidatureIn, ent: Entreprise = Depends(validated_entreprise),
                           db: Session = Depends(get_db)):
    c = _own_application(db, ent, cand_id)
    if c.statut == "retiree":
        raise HTTPException(status.HTTP_409_CONFLICT, "The student withdrew this application")
    if c.statut != body.statut:
        c.statut = body.statut
        c.date_maj = _now()
        msg = f"Your application for '{c.offre.titre}' at {ent.nom} was {STATUS_TEXT[body.statut]}"
        if body.commentaire:
            msg += f": {body.commentaire}"
        notify(db, c.etudiant.utilisateur_id, f"candidature_{body.statut}", msg, f"/etudiant/candidatures/{c.id}")
        db.commit()
    return candidature_entreprise_out(c)


@router.post("/candidatures/{cand_id}/recalculer", response_model=CandidatureEntrepriseOut,
             summary="Compute the match and explanation again (only useful when the AI was unavailable)")
def rescore_application(cand_id: int, ent: Entreprise = Depends(validated_entreprise), db: Session = Depends(get_db)):
    c = _own_application(db, ent, cand_id)
    if c.score_matching is None or not (c.detail_matching or {}).get("explication"):
        ai_service.score_candidature(db, c)
        db.commit()
    return candidature_entreprise_out(c)


# --- interviews ---------------------------------------------------------------------
@router.post("/candidatures/{cand_id}/entretiens", response_model=EntretienOut, status_code=201,
             summary="Schedule an interview (application moves to 'entretien', the student is notified)")
def schedule_interview(cand_id: int, body: EntretienIn, ent: Entreprise = Depends(validated_entreprise),
                       db: Session = Depends(get_db)):
    c = _own_application(db, ent, cand_id)
    if c.statut in ("refusee", "retiree"):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Application {c.statut}")
    e = Entretien(candidature_id=c.id, **body.model_dump(), statut="propose")
    db.add(e)
    c.statut = "entretien"
    c.date_maj = _now()
    where = f" ({body.mode}{', ' + body.lieu if body.lieu else ''})"
    notify(db, c.etudiant.utilisateur_id, "entretien_propose",
           f"{ent.nom} invites you to an interview for '{c.offre.titre}' on {body.date_heure:%Y-%m-%d %H:%M}{where}. "
           "Please confirm or cancel.", "/etudiant/entretiens")
    db.commit()
    db.refresh(e)
    return entretien_out(e)


@router.get("/entretiens", response_model=list[EntretienOut])
def my_interviews(ent: Entreprise = Depends(current_entreprise), db: Session = Depends(get_db)):
    rows = db.scalars(select(Entretien).join(Candidature).join(OffreStage)
                      .where(OffreStage.entreprise_id == ent.id).order_by(Entretien.date_heure))
    return [entretien_out(e) for e in rows]


def _own_interview(db: Session, ent: Entreprise, ent_id: int) -> Entretien:
    e = db.get(Entretien, ent_id)
    if e is None or e.candidature.offre.entreprise_id != ent.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Interview not found")
    return e


@router.patch("/entretiens/{ent_id}", response_model=EntretienOut,
              summary="Edit an interview (date, mode, place); the student is notified and asked to confirm again")
def update_interview(ent_id: int, body: EntretienUpdate, ent: Entreprise = Depends(current_entreprise),
                     db: Session = Depends(get_db)):
    e = _own_interview(db, ent, ent_id)
    if e.statut in ("annule", "termine"):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Interview already {e.statut}")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(e, k, v)
    e.statut = "propose"  # changed: the student confirms the new slot
    notify(db, e.candidature.etudiant.utilisateur_id, "entretien_modifie",
           f"{ent.nom} changed the interview for '{e.candidature.offre.titre}': now on {e.date_heure:%Y-%m-%d %H:%M}"
           f" ({e.mode}{', ' + e.lieu if e.lieu else ''}). Please confirm or cancel.", "/etudiant/entretiens")
    db.commit()
    db.refresh(e)
    return entretien_out(e)


@router.post("/entretiens/{ent_id}/annuler", response_model=EntretienOut)
def cancel_interview(ent_id: int, ent: Entreprise = Depends(current_entreprise), db: Session = Depends(get_db)):
    e = _own_interview(db, ent, ent_id)
    if e.statut in ("annule", "termine"):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Interview already {e.statut}")
    e.statut = "annule"
    notify(db, e.candidature.etudiant.utilisateur_id, "entretien_annule",
           f"{ent.nom} cancelled the interview of {e.date_heure:%Y-%m-%d %H:%M} for '{e.candidature.offre.titre}'",
           "/etudiant/entretiens")
    db.commit()
    return entretien_out(e)


@router.post("/entretiens/{ent_id}/terminer", response_model=EntretienOut)
def finish_interview(ent_id: int, ent: Entreprise = Depends(current_entreprise), db: Session = Depends(get_db)):
    e = _own_interview(db, ent, ent_id)
    if e.statut != "confirme":
        raise HTTPException(status.HTTP_409_CONFLICT, f"Interview is {e.statut}, not confirmed")
    e.statut = "termine"
    notify(db, e.candidature.etudiant.utilisateur_id, "entretien_termine",
           f"Interview for '{e.candidature.offre.titre}' marked as done", "/etudiant/entretiens")
    db.commit()
    return entretien_out(e)
