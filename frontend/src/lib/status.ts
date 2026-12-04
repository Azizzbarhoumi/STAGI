/**
 * Backend status values -> English badge labels and tones (see docs/use_case_coverage.md for the
 * mapping to the class-diagram enums). Tones: success = good (green), warning = medium (amber),
 * error = critical (red), neutral = pending (gray). The label always says it: never color alone.
 */
export type Tone = 'success' | 'warning' | 'error' | 'neutral' | 'info';
export interface StatusInfo {
  label: string;
  tone: Tone;
}

const OFFER: Record<string, StatusInfo> = {
  brouillon: {label: 'Draft', tone: 'neutral'},
  publiee: {label: 'Published', tone: 'success'},
  fermee: {label: 'Closed', tone: 'neutral'},
  signalee: {label: 'Flagged', tone: 'error'},
};

const APPLICATION: Record<string, StatusInfo> = {
  soumise: {label: 'Pending', tone: 'neutral'},
  preselectionnee: {label: 'Shortlisted', tone: 'info'},
  entretien: {label: 'Interview', tone: 'info'},
  acceptee: {label: 'Accepted', tone: 'success'},
  refusee: {label: 'Refused', tone: 'error'},
  retiree: {label: 'Withdrawn', tone: 'neutral'},
};

const INTERVIEW: Record<string, StatusInfo> = {
  propose: {label: 'Planned', tone: 'warning'},
  confirme: {label: 'Confirmed', tone: 'success'},
  annule: {label: 'Cancelled', tone: 'error'},
  termine: {label: 'Completed', tone: 'neutral'},
};

const COMPANY: Record<string, StatusInfo> = {
  en_attente: {label: 'Pending', tone: 'warning'},
  validee: {label: 'Active', tone: 'success'},
  rejetee: {label: 'Refused', tone: 'error'},
};

const USER: Record<string, StatusInfo> = {
  actif: {label: 'Active', tone: 'success'},
  suspendu: {label: 'Suspended', tone: 'error'},
};

export const ROLE_LABEL: Record<string, string> = {etudiant: 'Student', entreprise: 'Company', admin: 'Administrator'};

export const INTERVIEW_MODE: Record<string, string> = {presentiel: 'On site', visio: 'Video call', telephone: 'Phone'};

function lookup(table: Record<string, StatusInfo>, value: string | null | undefined): StatusInfo {
  if (!value) return {label: '', tone: 'neutral'};
  return table[value] ?? {label: value, tone: 'neutral'};
}

export const offerStatus = (v: string | null | undefined) => lookup(OFFER, v);
export const applicationStatus = (v: string | null | undefined) => lookup(APPLICATION, v);
export const interviewStatus = (v: string | null | undefined) => lookup(INTERVIEW, v);
export const companyStatus = (v: string | null | undefined) => lookup(COMPANY, v);
export const userStatus = (v: string | null | undefined) => lookup(USER, v);

/** Match and ATS scores (0-100): >= 70 good, 40-69 medium, < 40 low. */
/** Level of a match score (CV against an offer), as in the mockups: strong 75+, good 60-74, partial below. */
export function matchLevel(score: number | null | undefined): StatusInfo {
  if (score == null) return {label: 'Not scored', tone: 'neutral'};
  if (score >= 75) return {label: 'Strong match', tone: 'success'};
  if (score >= 60) return {label: 'Good match', tone: 'warning'};
  return {label: 'Partial match', tone: 'neutral'};
}

/** Level of an ATS score: strong 75+ (green), good 60-74 (amber), weak below (red). */
export function atsLevel(score: number | null | undefined): StatusInfo {
  if (score == null) return {label: 'Not scored', tone: 'neutral'};
  if (score >= 75) return {label: 'Strong', tone: 'success'};
  if (score >= 60) return {label: 'Good', tone: 'warning'};
  return {label: 'Weak', tone: 'error'};
}

export function scoreLevel(score: number | null | undefined): StatusInfo {
  if (score == null) return {label: 'Not scored', tone: 'neutral'};
  if (score >= 70) return {label: 'Good', tone: 'success'};
  if (score >= 40) return {label: 'Medium', tone: 'warning'};
  return {label: 'Low', tone: 'error'};
}
