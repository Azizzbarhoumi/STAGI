"""CU05 Consulter les offres et organismes publics (Visiteur), CU09 Consulter les offres, CU38 Rechercher et filtrer les offres."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import optional_user
from app.etats import StatutOffre, StatutOrganisme
from app.models import Competence, Domaine, Favori, OffreCompetence, OffreStage, Organisme, Utilisateur, Ville
from app.queries import get_visible_offer, visible_offers_query
from app.schemas import OffreOut, OrganismePublicOut, ReferentielOut, ReferentielsOut
from app.views import offre_out

router = APIRouter(tags=["CU05 public", "CU38 recherche"])


def _favoris(db: Session, user: Utilisateur | None) -> set[int] | None:
    if user is None or user.etudiant is None:
        return None
    return set(db.scalars(select(Favori.offre_id).where(Favori.etudiant_id == user.etudiant.id)))


@router.get("/offres", response_model=list[OffreOut], summary="CU05 / CU09 / CU38 Offres publiées, avec filtres")
def list_offres(
    q: str | None = Query(None, description="mot dans le titre, la description ou l'organisme"),
    ville: str | None = None,
    domaine: str | None = None,
    competence: str | None = Query(None, description="une compétence requise, ex. Python"),
    duree_max: int | None = Query(None, ge=1, le=12, description="durée maximale en mois"),
    organisme_id: int | None = None,
    user: Utilisateur | None = Depends(optional_user),
    db: Session = Depends(get_db),
):
    stmt = visible_offers_query()
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(OffreStage.titre.ilike(like), OffreStage.description.ilike(like),
                              Organisme.raison_sociale.ilike(like)))
    if ville:
        stmt = stmt.where(OffreStage.ville_id.in_(select(Ville.id).where(Ville.nom.ilike(ville))))
    if domaine:
        stmt = stmt.where(OffreStage.domaine_id.in_(select(Domaine.id).where(Domaine.libelle.ilike(domaine))))
    if competence:
        stmt = stmt.where(OffreStage.id.in_(
            select(OffreCompetence.offre_id).join(Competence).where(Competence.libelle.ilike(competence))))
    if duree_max:
        stmt = stmt.where(OffreStage.duree <= duree_max)
    if organisme_id:
        stmt = stmt.where(OffreStage.organisme_id == organisme_id)
    fav = _favoris(db, user)
    return [offre_out(o, est_favori=(o.id in fav) if fav is not None else None) for o in db.scalars(stmt)]


@router.get("/offres/{offre_id}", response_model=OffreOut, summary="CU05 Détail public d'une offre publiée")
def get_offre(offre_id: int, user: Utilisateur | None = Depends(optional_user), db: Session = Depends(get_db)):
    o = get_visible_offer(db, offre_id)
    fav = _favoris(db, user)
    return offre_out(o, est_favori=(o.id in fav) if fav is not None else None)


def _orgs_publics(db: Session):
    nb = (select(OffreStage.organisme_id, func.count().label("n")).where(OffreStage.statut == StatutOffre.PUBLIEE)
          .group_by(OffreStage.organisme_id).subquery())
    return db.execute(select(Organisme, func.coalesce(nb.c.n, 0)).outerjoin(nb, nb.c.organisme_id == Organisme.id)
                      .where(Organisme.statut == StatutOrganisme.VERIFIE).order_by(Organisme.raison_sociale)).all()


def _org_public(o: Organisme, n: int) -> OrganismePublicOut:
    return OrganismePublicOut(id=o.id, raison_sociale=o.raison_sociale, secteur=o.secteur, adresse=o.adresse,
                              site_web=o.site_web, description=o.description, nb_offres=n)


@router.get("/organismes", response_model=list[OrganismePublicOut], summary="CU05 Organismes vérifiés")
def list_organismes(db: Session = Depends(get_db)):
    return [_org_public(o, n) for o, n in _orgs_publics(db)]


@router.get("/organismes/{org_id}", response_model=OrganismePublicOut, summary="CU05 Fiche publique d'un organisme")
def get_organisme(org_id: int, db: Session = Depends(get_db)):
    for o, n in _orgs_publics(db):
        if o.id == org_id:
            return _org_public(o, n)
    raise HTTPException(status.HTTP_404_NOT_FOUND, "Organisme introuvable")


@router.get("/referentiels", response_model=ReferentielsOut, summary="Listes des compétences, domaines et villes")
def referentiels(db: Session = Depends(get_db)):
    return ReferentielsOut(
        competences=[ReferentielOut(id=c.id, libelle=c.libelle)
                     for c in db.scalars(select(Competence).order_by(Competence.libelle))],
        domaines=[ReferentielOut(id=d.id, libelle=d.libelle) for d in db.scalars(select(Domaine).order_by(Domaine.libelle))],
        villes=[ReferentielOut(id=v.id, libelle=v.nom) for v in db.scalars(select(Ville).order_by(Ville.nom))],
    )
