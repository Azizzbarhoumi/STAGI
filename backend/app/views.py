"""Build the response objects from the ORM rows (one place, so every route returns the same shape)."""
from __future__ import annotations

from app.models import CV, AnalyseCV, Candidature, Entretien, OffreStage
from app.schemas import (
    AnalyseOut, CandidatureEntrepriseOut, CandidatureEtudiantOut, CVOut, EntrepriseMini, EntretienOut,
    EtudiantMini, IAStatut, OffreOut,
)

AI_UNAVAILABLE = "AI analysis unavailable"


def ia_statut(ok: bool, reason: str | None = None) -> IAStatut:
    if ok:
        return IAStatut(disponible=True)
    return IAStatut(disponible=False, message=f"{AI_UNAVAILABLE}: {reason}" if reason else AI_UNAVAILABLE)


def offre_out(o: OffreStage, nb_candidatures: int | None = None) -> OffreOut:
    return OffreOut(
        id=o.id, titre=o.titre, description=o.description, duree=o.duree, ville=o.ville, statut=o.statut,
        date_limite=o.date_limite, date_publication=o.date_publication,
        competences=[oc.competence.libelle for oc in o.competences],
        entreprise=EntrepriseMini(id=o.entreprise.id, nom=o.entreprise.nom, ville=o.entreprise.ville),
        nb_candidatures=nb_candidatures, motif_signalement=o.motif_signalement,
    )


def entretien_out(e: Entretien) -> EntretienOut:
    c = e.candidature
    out = EntretienOut.model_validate(e)
    out.offre_id, out.offre_titre = c.offre_id, c.offre.titre
    out.etudiant_nom = f"{c.etudiant.prenom} {c.etudiant.nom}"
    out.entreprise_nom = c.offre.entreprise.nom
    return out


def analyse_out(a: AnalyseCV | None) -> AnalyseOut | None:
    if a is None or a.statut_ia != "ok" or a.rapport is None:
        return None
    r = a.rapport
    lost = [
        {k: it.get(k) for k in ("block", "id", "label", "earned", "max", "evidence", "fix")}
        for it in r.get("items", []) if it.get("earned", 0) < it.get("max", 0)
    ]
    lost.sort(key=lambda it: it["earned"] - it["max"])  # biggest loss first
    return AnalyseOut(score_ats=a.score_ats, label=a.label, blocs=r.get("blocks"), points_perdus=lost,
                      rapport=r, plan=a.plan, date_analyse=a.date_analyse)


def cv_out(cv: CV) -> CVOut:
    a = cv.analyse
    ok = a is not None and a.statut_ia == "ok"
    return CVOut(
        id=cv.id, nom_fichier=cv.nom_fichier, date_import=cv.date_import, pdf_url=f"/etudiant/cv/{cv.id}/pdf",
        competences=cv.competences or [], texte_extrait=cv.texte_extrait,
        ia=ia_statut(ok, a.erreur_ia if a else "not analysed yet"), analyse=analyse_out(a),
    )


def candidature_etudiant_out(c: Candidature) -> CandidatureEtudiantOut:
    return CandidatureEtudiantOut(
        id=c.id, statut=c.statut, date_depot=c.date_depot, date_maj=c.date_maj, offre=offre_out(c.offre),
        score_matching=c.score_matching, message=c.message, entretiens=[entretien_out(e) for e in c.entretiens],
    )


def candidature_entreprise_out(c: Candidature, rang: int | None = None, detail: bool = False) -> CandidatureEntrepriseOut:
    et = c.etudiant
    dm = c.detail_matching or {}
    ok = c.score_matching is not None and dm.get("disponible", True)
    analyse = c.cv.analyse
    return CandidatureEntrepriseOut(
        id=c.id, rang=rang, statut=c.statut, date_depot=c.date_depot, message=c.message,
        etudiant=EtudiantMini(id=et.id, prenom=et.prenom, nom=et.nom, email=et.utilisateur.email,
                              universite=et.universite, niveau_etude=et.niveau_etude),
        cv_id=c.cv_id, cv_pdf_url=f"/entreprise/candidatures/{c.id}/cv",
        score_matching=c.score_matching, detail_matching=c.detail_matching,
        score_ats=analyse.score_ats if analyse else None,
        ia=ia_statut(ok, dm.get("erreur")), entretiens=[entretien_out(e) for e in c.entretiens],
        texte_cv=c.cv.texte_extrait if detail else None,
    )
