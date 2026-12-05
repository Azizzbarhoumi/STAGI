/**
 * Status values of the API (UPPERCASE, the enumerations of the class diagram) -> French labels and tones.
 * Tones: success = good (green), warning = waiting (amber), error = refused or blocked (red), neutral = gray.
 * The label always carries the meaning: never color alone.
 */
export type Tone = 'success' | 'warning' | 'error' | 'neutral' | 'info';
export interface StatusInfo {
  label: string;
  tone: Tone;
}

const OFFRE: Record<string, StatusInfo> = {
  BROUILLON: {label: 'Brouillon', tone: 'neutral'},
  PUBLIEE: {label: 'Publiée', tone: 'success'},
  SUSPENDUE: {label: 'Suspendue', tone: 'warning'},
  CLOTUREE: {label: 'Clôturée', tone: 'neutral'},
};

const CANDIDATURE: Record<string, StatusInfo> = {
  EN_ATTENTE: {label: 'En attente', tone: 'neutral'},
  PRESELECTIONNEE: {label: 'Présélectionnée', tone: 'info'},
  ACCEPTEE: {label: 'Acceptée', tone: 'success'},
  REFUSEE: {label: 'Refusée', tone: 'error'},
  RETIREE: {label: 'Retirée', tone: 'neutral'},
};

const ENTRETIEN: Record<string, StatusInfo> = {
  PLANIFIE: {label: 'Planifié', tone: 'warning'},
  CONFIRME: {label: 'Confirmé', tone: 'success'},
  ANNULE: {label: 'Annulé', tone: 'error'},
  TERMINE: {label: 'Terminé', tone: 'neutral'},
};

const PROPOSITION: Record<string, StatusInfo> = {
  ENVOYEE: {label: 'En attente de réponse', tone: 'warning'},
  ACCEPTEE: {label: 'Acceptée', tone: 'success'},
  REFUSEE: {label: 'Refusée', tone: 'error'},
  EXPIREE: {label: 'Expirée', tone: 'neutral'},
};

const ORGANISME: Record<string, StatusInfo> = {
  EN_ATTENTE_VERIFICATION: {label: 'En attente de vérification', tone: 'warning'},
  VERIFIE: {label: 'Vérifié', tone: 'success'},
  REFUSE: {label: 'Refusé', tone: 'error'},
};

const COMPTE: Record<string, StatusInfo> = {
  EN_ATTENTE: {label: 'Email à vérifier', tone: 'warning'},
  ACTIF: {label: 'Actif', tone: 'success'},
  SUSPENDU: {label: 'Suspendu', tone: 'error'},
};

const SIGNALEMENT: Record<string, StatusInfo> = {
  OUVERT: {label: 'Ouvert', tone: 'warning'},
  TRAITE: {label: 'Traité', tone: 'success'},
  REJETE: {label: 'Rejeté', tone: 'neutral'},
};

export const ROLE_LABEL: Record<string, string> = {
  etudiant: 'Étudiant',
  representant: "Représentant d'organisme",
  administrateur: 'Administrateur',
};

export const MODE_STAGE: Record<string, string> = {PRESENTIEL: 'Présentiel', HYBRIDE: 'Hybride', DISTANCIEL: 'À distance'};

export const NOTIFICATION_TYPE: Record<string, string> = {
  CANDIDATURE: 'Candidature',
  PRESELECTION: 'Présélection',
  DECISION: 'Décision',
  ENTRETIEN: 'Entretien',
  PROPOSITION: 'Proposition de PFE',
  MESSAGE: 'Message',
  VALIDATION_ORGANISME: 'Vérification',
  MODERATION: 'Modération',
};

export const CIBLE_SIGNALEMENT: Record<string, string> = {OFFRE: 'Offre', ORGANISME: 'Organisme', UTILISATEUR: 'Compte'};

function lookup(table: Record<string, StatusInfo>, value: string | null | undefined): StatusInfo {
  if (!value) return {label: '', tone: 'neutral'};
  return table[value] ?? {label: value, tone: 'neutral'};
}

export const offreStatut = (v: string | null | undefined) => lookup(OFFRE, v);
export const candidatureStatut = (v: string | null | undefined) => lookup(CANDIDATURE, v);
export const entretienStatut = (v: string | null | undefined) => lookup(ENTRETIEN, v);
export const propositionStatut = (v: string | null | undefined) => lookup(PROPOSITION, v);
export const organismeStatut = (v: string | null | undefined) => lookup(ORGANISME, v);
export const compteStatut = (v: string | null | undefined) => lookup(COMPTE, v);
export const signalementStatut = (v: string | null | undefined) => lookup(SIGNALEMENT, v);
/** Any status of the history of an application. */
export const libelleStatut = (v: string | null | undefined) => (v ? (CANDIDATURE[v]?.label ?? v) : 'Dépôt');

/** Level of a match score: strong 75+, good 60-74, partial below. */
export function niveauMatching(score: number | null | undefined): StatusInfo {
  if (score == null) return {label: 'Non calculé', tone: 'neutral'};
  if (score >= 75) return {label: 'Très compatible', tone: 'success'};
  if (score >= 60) return {label: 'Compatible', tone: 'warning'};
  return {label: 'Partiellement compatible', tone: 'neutral'};
}

/** Level of an ATS score (AI extras): strong 75+, good 60-74, weak below. */
export function niveauAts(score: number | null | undefined): StatusInfo {
  if (score == null) return {label: 'Non calculé', tone: 'neutral'};
  if (score >= 75) return {label: 'Solide', tone: 'success'};
  if (score >= 60) return {label: 'Correct', tone: 'warning'};
  return {label: 'À renforcer', tone: 'error'};
}
