/**
 * Status values of the API (UPPERCASE, the enumerations of the class diagram) -> translated labels and tones.
 * Labels come from the active dictionary (t.status); the stored values never change.
 * Tones: success = good (green), warning = waiting (amber), error = refused or blocked (red), neutral = gray.
 * The label always carries the meaning: never color alone.
 */
import {t} from './i18n';

export type Tone = 'success' | 'warning' | 'error' | 'neutral' | 'info';
export interface StatusInfo {
  label: string;
  tone: Tone;
}
type Tones = Record<string, Tone>;

const OFFRE: Tones = {BROUILLON: 'neutral', PUBLIEE: 'success', SUSPENDUE: 'warning', CLOTUREE: 'neutral'};
const CANDIDATURE: Tones = {EN_ATTENTE: 'neutral', PRESELECTIONNEE: 'info', ACCEPTEE: 'success', REFUSEE: 'error', RETIREE: 'neutral'};
const ENTRETIEN: Tones = {PLANIFIE: 'warning', CONFIRME: 'success', ANNULE: 'error', TERMINE: 'neutral'};
const PROPOSITION: Tones = {ENVOYEE: 'warning', ACCEPTEE: 'success', REFUSEE: 'error', EXPIREE: 'neutral'};
const ORGANISME: Tones = {EN_ATTENTE_VERIFICATION: 'warning', VERIFIE: 'success', REFUSE: 'error'};
const COMPTE: Tones = {EN_ATTENTE: 'warning', ACTIF: 'success', SUSPENDU: 'error'};
const SIGNALEMENT: Tones = {OUVERT: 'warning', TRAITE: 'success', REJETE: 'neutral'};

/** Label maps that follow the active language: `ROLE_LABEL.etudiant` reads t.status.roles each time. */
function live(pick: () => Record<string, string>): Record<string, string> {
  return new Proxy({} as Record<string, string>, {get: (_t, key) => pick()[key as string]});
}
export const ROLE_LABEL = live(() => t.status.roles);
export const MODE_STAGE = live(() => t.status.modes);
export const NOTIFICATION_TYPE = live(() => t.status.notifications);
export const CIBLE_SIGNALEMENT = live(() => t.status.cibles);

function lookup(tones: Tones, labels: () => Record<string, string>, value: string | null | undefined): StatusInfo {
  if (!value) return {label: '', tone: 'neutral'};
  return {label: labels()[value] ?? value, tone: tones[value] ?? 'neutral'};
}

export const offreStatut = (v: string | null | undefined) => lookup(OFFRE, () => t.status.offre, v);
export const candidatureStatut = (v: string | null | undefined) => lookup(CANDIDATURE, () => t.status.candidature, v);
export const entretienStatut = (v: string | null | undefined) => lookup(ENTRETIEN, () => t.status.entretien, v);
export const propositionStatut = (v: string | null | undefined) => lookup(PROPOSITION, () => t.status.proposition, v);
export const organismeStatut = (v: string | null | undefined) => lookup(ORGANISME, () => t.status.organisme, v);
export const compteStatut = (v: string | null | undefined) => lookup(COMPTE, () => t.status.compte, v);
export const signalementStatut = (v: string | null | undefined) => lookup(SIGNALEMENT, () => t.status.signalement, v);
/** Any status of the history of an application. */
export const libelleStatut = (v: string | null | undefined) => (v ? (t.status.candidature[v] ?? v) : t.status.deposit);

/** Level of a match score: strong 75+, good 60-74, partial below. */
export function niveauMatching(score: number | null | undefined): StatusInfo {
  if (score == null) return {label: t.status.notComputed, tone: 'neutral'};
  if (score >= 75) return {label: t.status.matching.strong, tone: 'success'};
  if (score >= 60) return {label: t.status.matching.good, tone: 'warning'};
  return {label: t.status.matching.partial, tone: 'neutral'};
}

/** Level of an ATS score (AI extras): strong 75+, good 60-74, weak below. */
export function niveauAts(score: number | null | undefined): StatusInfo {
  if (score == null) return {label: t.status.notComputed, tone: 'neutral'};
  if (score >= 75) return {label: t.status.ats.strong, tone: 'success'};
  if (score >= 60) return {label: t.status.ats.good, tone: 'warning'};
  return {label: t.status.ats.weak, tone: 'error'};
}
