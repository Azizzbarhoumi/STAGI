"""Build the response objects from the ORM rows (one place, so every route returns the same shape)."""
from __future__ import annotations

from app.etats import evenements_possibles
from app.langue import langue, langue_defaut
from app.traduction import traduire
from app.models import (
    MESSAGE_ENTRETIEN_NON_TERMINE, CV, aware, AnalyseCV, Candidature, Entretien, Etudiant, Message, OffreStage, Organisme, PreferenceEtudiant,
    PropositionPFE, RepresentantOrganisme, Utilisateur,
)
from app.schemas import (
    AnalyseOut, CandidatureEtudiantOut, CandidatureOrganismeOut, CVOut, EntretienOut, EtudiantMini, HistoriqueOut,
    IAStatut, InvitationOut, MessageOut, OffreOut, OrganismeMini, PreferenceOut, PropositionOut, RepresentantOut,
)

AI_UNAVAILABLE = "Analyse IA indisponible"


def ia_statut(ok: bool, reason: str | None = None) -> IAStatut:
    if ok:
        return IAStatut(disponible=True)
    if langue() == "en":
        return IAStatut(disponible=False, message=f"AI analysis unavailable: {traduire(reason)}" if reason
                        else "AI analysis unavailable")
    return IAStatut(disponible=False, message=f"{AI_UNAVAILABLE} : {reason}" if reason else AI_UNAVAILABLE)


def offre_out(o: OffreStage, nb_candidatures: int | None = None, est_favori: bool | None = None,
              avec_actions: bool = False) -> OffreOut:
    org = o.organisme
    return OffreOut(
        id=o.id, titre=o.titre, description=o.description, duree=o.duree, remuneration=o.remuneration,
        ville=o.ville.nom if o.ville else None, domaine=o.domaine.libelle if o.domaine else None, statut=o.statut,
        date_limite=o.date_limite, date_publication=o.date_publication, est_ouverte=o.estOuverte(),
        competences=o.libelles_competences,
        organisme=OrganismeMini(id=org.id, raison_sociale=org.raison_sociale, secteur=org.secteur, adresse=org.adresse),
        nb_candidatures=nb_candidatures, est_favori=est_favori,
        actions_possibles=(evenements_possibles("OffreStage", o.statut)
                           + (["modifier"] if o.statut in ("BROUILLON", "SUSPENDUE") else [])) if avec_actions else [],
    )


def entretien_out(e: Entretien) -> EntretienOut:
    c = e.candidature
    return EntretienOut(
        id=e.id, candidature_id=c.id, date_heure=aware(e.date_heure), creneaux=e.liste_creneaux, lieu=e.lieu, lien=e.lien,
        statut=e.statut,
        commentaire=e.commentaire, annule_par=e.annule_par, offre_id=c.offre_id, offre_titre=c.offre.titre,
        etudiant_nom=f"{c.etudiant.prenom} {c.etudiant.nom}", organisme_nom=c.offre.organisme.raison_sociale,
        actions_possibles=_actions_entretien(e),
    )


def _actions_entretien(e: Entretien) -> list[str]:
    """The state machine's events, as the UI names them: a PLANIFIE interview is answered by choosing a slot or
    declining them all (CU40); a CONFIRME one is marked « terminé » only after its date."""
    actions = []
    for ev in evenements_possibles("Entretien", e.statut):
        if ev == "confirmer":
            actions += ["choisirCreneau", "declinerCreneaux"]
        elif ev == "terminer":
            if e.estPasse():
                actions.append("terminer")
        else:
            actions.append(ev)
    return actions


def proposition_out(p: PropositionPFE | None) -> PropositionOut | None:
    if p is None:
        return None
    c = p.candidature
    return PropositionOut(
        id=p.id, candidature_id=c.id, sujet=p.sujet, statut=p.statut, date_envoi=p.date_envoi,
        date_expiration=p.date_expiration, date_reponse=p.date_reponse, offre_titre=c.offre.titre,
        organisme_nom=c.offre.organisme.raison_sociale, etudiant_nom=f"{c.etudiant.prenom} {c.etudiant.nom}",
    )


def message_out(m: Message, moi: Utilisateur) -> MessageOut:
    a = m.auteur
    return MessageOut(id=m.id, contenu=m.contenu, date_envoi=m.date_envoi, lu=m.lu,
                      auteur_nom=a.nom_affiche if a else "Compte supprimé", auteur_role=a.role if a else None,
                      est_moi=a is not None and a.id == moi.id)


def analyse_out(a: AnalyseCV | None) -> AnalyseOut | None:
    if a is None or a.statut_ia != "OK" or a.rapport is None:
        return None
    r, plan, score, label = a.rapport, a.plan, a.score_ats, a.label
    tr = (a.traductions or {}).get(langue()) or {}
    if langue() != langue_defaut() and tr.get("rapport"):  # the same analysis written in the request's language
        r, plan = tr["rapport"], tr.get("plan")
        score, label = r.get("score_ats", score), r.get("label", label)
    lost = [
        {k: it.get(k) for k in ("block", "id", "label", "earned", "max", "evidence", "fix")}
        for it in r.get("items", []) if it.get("earned", 0) < it.get("max", 0)
    ]
    lost.sort(key=lambda it: it["earned"] - it["max"])  # biggest loss first
    return AnalyseOut(score_ats=score, label=label, blocs=r.get("blocks"), points_perdus=lost,
                      rapport=r, plan=plan, date_analyse=a.date_analyse)


def cv_out(cv: CV, nb_candidatures: int = 0) -> CVOut:
    a = cv.analyse
    ok = a is not None and a.statut_ia == "OK"
    return CVOut(
        id=cv.id, nom_fichier=cv.nom_fichier, version=cv.version, est_actif=cv.est_actif, date_import=cv.date_import,
        pdf_url=f"/etudiant/cvs/{cv.id}/pdf", competences=cv.libelles_competences, texte_extrait=cv.texte_extrait,
        nb_candidatures=nb_candidatures, ia=ia_statut(ok, a.erreur_ia if a else "CV pas encore analysé"),
        analyse=analyse_out(a),
    )


def etudiant_mini(et: Etudiant) -> EtudiantMini:
    return EtudiantMini(id=et.id, prenom=et.prenom, nom=et.nom, email=et.utilisateur.email, filiere=et.filiere,
                        niveau=et.niveau, etablissement=et.etablissement, ville=et.ville)


def preference_out(p: PreferenceEtudiant | None) -> PreferenceOut | None:
    if p is None:
        return None
    return PreferenceOut(mode_stage=p.mode_stage, duree_souhaitee=p.duree_souhaitee, date_debut_dispo=p.date_debut_dispo,
                         date_fin_dispo=p.date_fin_dispo, domaine=p.domaine.libelle if p.domaine else None,
                         ville=p.ville.nom if p.ville else None)


def _historique(c: Candidature) -> list[HistoriqueOut]:
    return [HistoriqueOut.model_validate(h) for h in c.historique]


ACTIONS_ETUDIANT = {"retirer"}
ACTIONS_ORGANISME = {"preselectionner", "accepter", "refuser"}


def candidature_etudiant_out(c: Candidature) -> CandidatureEtudiantOut:
    return CandidatureEtudiantOut(
        id=c.id, statut=c.statut, date_depot=c.date_depot, date_maj=c.date_maj, offre=offre_out(c.offre),
        cv_id=c.cv_id, cv_nom=c.cv.nom_fichier, cv_version=c.cv.version, lettre_motivation=c.lettre_motivation,
        score_matching=c.score.valeur if c.score else None, entretiens=[entretien_out(e) for e in c.entretiens],
        historique=_historique(c), proposition=proposition_out(c.proposition), nb_messages=len(c.messages),
        actions_possibles=[a for a in evenements_possibles("Candidature", c.statut) if a in ACTIONS_ETUDIANT],
    )


def candidature_organisme_out(c: Candidature, rang: int | None = None, detail: bool = False) -> CandidatureOrganismeOut:
    sm = c.score
    dm = (sm.detail if sm else None) or {}
    if langue() != langue_defaut() and (dm.get("explications") or {}).get(langue()):
        dm = {**dm, "explication": dm["explications"][langue()]}
    dm = {k: v for k, v in dm.items() if k != "explications"}
    ok = sm is not None and sm.valeur is not None and dm.get("disponible", True)
    analyse = c.cv.analyse
    actions = [a for a in evenements_possibles("Candidature", c.statut) if a in ACTIONS_ORGANISME]
    bloquee = None
    if c.statut == "PRESELECTIONNEE":
        actions.append("planifierEntretien")
        if not c.aEntretienTermine():  # CU52 guard: the button stays, disabled, with the reason
            bloquee = traduire(MESSAGE_ENTRETIEN_NON_TERMINE)
    if c.statut == "ACCEPTEE" and c.proposition is None:
        actions.append("envoyerProposition")
    return CandidatureOrganismeOut(
        id=c.id, rang=rang, statut=c.statut, date_depot=c.date_depot, lettre_motivation=c.lettre_motivation,
        offre_id=c.offre_id, offre_titre=c.offre.titre, etudiant=etudiant_mini(c.etudiant), cv_id=c.cv_id,
        cv_pdf_url=f"/organisme/candidatures/{c.id}/cv", score_matching=sm.valeur if sm else None,
        detail_matching=dm or None, score_ats=analyse.score_ats if analyse else None,
        ia=ia_statut(ok, dm.get("erreur")), entretiens=[entretien_out(e) for e in c.entretiens],
        historique=_historique(c), proposition=proposition_out(c.proposition), nb_messages=len(c.messages),
        texte_cv=c.cv.texte_extrait if detail else None, actions_possibles=actions, acceptation_bloquee=bloquee,
    )


def invitation_out(p: PropositionPFE, score: float | None = None, candidature_id: int | None = None) -> InvitationOut:
    et = p.etudiant
    return InvitationOut(id=p.id, statut=p.statut, message=p.sujet, date_envoi=p.date_envoi,
                         date_expiration=p.date_expiration, date_reponse=p.date_reponse, offre=offre_out(p.offre),
                         etudiant_id=et.id, etudiant_nom=f"{et.prenom} {et.nom}", score=score,
                         candidature_id=candidature_id)


def representant_out(r: RepresentantOrganisme) -> RepresentantOut:
    return RepresentantOut(id=r.id, utilisateur_id=r.utilisateur_id, prenom=r.prenom, nom=r.nom, fonction=r.fonction,
                           email=r.utilisateur.email, statut_compte=r.utilisateur.statut)


def organisme_nom(o: Organisme) -> str:
    return o.raison_sociale
