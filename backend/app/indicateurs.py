"""CU32 Consulter les indicateurs de suivi: global (administrateur) or for one organisation."""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    Candidature, Competence, Entretien, HistoriqueCandidature, OffreCompetence, OffreStage, Organisme, PropositionPFE,
    ScoreMatching, Utilisateur, aware,
)
from app.schemas import IndicateursOut


def _by(db: Session, column, *where) -> dict[str, int]:
    stmt = select(column, func.count()).group_by(column)
    for w in where:
        stmt = stmt.where(w)
    return {k: v for k, v in db.execute(stmt).all()}


def indicateurs(db: Session, org: Organisme | None = None) -> IndicateursOut:
    """Every figure counts only the organisation's offers when ``org`` is given."""
    off = (OffreStage.organisme_id == org.id,) if org else ()
    cand_join = lambda stmt: stmt.join(OffreStage, Candidature.offre_id == OffreStage.id)  # noqa: E731

    def by_cand(column):
        stmt = cand_join(select(column, func.count()).select_from(Candidature)).group_by(column)
        for w in off:
            stmt = stmt.where(w)
        return {k: v for k, v in db.execute(stmt).all()}

    def by_join(model, column):
        stmt = (select(column, func.count()).select_from(model).join(Candidature)
                .join(OffreStage, Candidature.offre_id == OffreStage.id).group_by(column))
        for w in off:
            stmt = stmt.where(w)
        return {k: v for k, v in db.execute(stmt).all()}

    candidatures = by_cand(Candidature.statut)
    decided = candidatures.get("ACCEPTEE", 0) + candidatures.get("REFUSEE", 0)
    placed_stmt = cand_join(select(func.count(func.distinct(Candidature.etudiant_id))).select_from(Candidature)) \
        .where(Candidature.statut == "ACCEPTEE", *off)
    avg_stmt = select(func.avg(ScoreMatching.valeur)).join(Candidature).join(OffreStage, Candidature.offre_id == OffreStage.id)
    for w in off:
        avg_stmt = avg_stmt.where(w)
    avg = db.scalar(avg_stmt)

    # time from application to a final decision (ACCEPTEE or REFUSEE by the organisation)
    rows = db.execute(cand_join(select(Candidature.date_depot, HistoriqueCandidature.date).select_from(Candidature)
                                .join(HistoriqueCandidature, HistoriqueCandidature.candidature_id == Candidature.id))
                      .where(HistoriqueCandidature.nouveau_statut.in_(("ACCEPTEE", "REFUSEE")),
                             HistoriqueCandidature.acteur == "organisme", *off)).all()
    delais = [(aware(d) - aware(dep)).total_seconds() / 86400 for dep, d in rows]

    top_skills_stmt = (select(Competence.libelle, func.count()).join(OffreCompetence).join(OffreStage)
                       .where(OffreStage.statut == "PUBLIEE", *off).group_by(Competence.libelle)
                       .order_by(func.count().desc(), Competence.libelle).limit(10))
    top_offers_stmt = (select(OffreStage.id, OffreStage.titre, func.count(Candidature.id)).join(Candidature)
                       .where(*off).group_by(OffreStage.id, OffreStage.titre)
                       .order_by(func.count(Candidature.id).desc(), OffreStage.id).limit(5))
    return IndicateursOut(
        perimetre=org.raison_sociale if org else "global",
        utilisateurs=None if org else _by(db, Utilisateur.role),
        organismes=None if org else _by(db, Organisme.statut),
        offres=_by(db, OffreStage.statut, *off),
        candidatures=candidatures,
        entretiens=by_join(Entretien, Entretien.statut),
        propositions=by_join(PropositionPFE, PropositionPFE.statut),
        etudiants_places=db.scalar(placed_stmt) or 0,
        taux_acceptation=round(100 * candidatures.get("ACCEPTEE", 0) / decided, 1) if decided else None,
        score_matching_moyen=round(float(avg), 1) if avg is not None else None,
        delai_moyen_decision_jours=round(sum(delais) / len(delais), 1) if delais else None,
        top_competences_demandees=[{"competence": k, "offres": n} for k, n in db.execute(top_skills_stmt).all()],
        offres_les_plus_demandees=[{"offre_id": i, "titre": t, "candidatures": n}
                                   for i, t, n in db.execute(top_offers_stmt).all()],
    )
