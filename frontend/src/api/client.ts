/**
 * Typed API client of PFE Connect, generated from the backend's OpenAPI schema (src/api/schema.d.ts,
 * regenerate with `npm run gen:api`). The token is added to every request.
 */
import createClient, {type Middleware} from 'openapi-fetch';
import type {components, paths} from './schema';
import {API_URL} from '../lib/env';
import {t} from '../lib/i18n';

export type Schemas = components['schemas'];

const TOKEN_KEY = 'pfe-connect.token';

export const tokenStore = {
  get: (): string | null => localStorage.getItem(TOKEN_KEY),
  set: (token: string) => localStorage.setItem(TOKEN_KEY, token),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

let onUnauthorized: () => void = () => {};
export function setUnauthorizedHandler(handler: () => void) {
  onUnauthorized = handler;
}

const auth: Middleware = {
  onRequest({request}) {
    const token = tokenStore.get();
    if (token) request.headers.set('Authorization', `Bearer ${token}`);
    return request;
  },
  onResponse({response, request}) {
    if (response.status === 401 && !request.url.endsWith('/auth/login')) onUnauthorized();
    return response;
  },
};

export const api = createClient<paths>({baseUrl: API_URL});
api.use(auth);

/** One failed admissibility check of CU33 (code for the UI, French message). */
export interface Echec {
  code: string;
  message: string;
}

export class ApiError extends Error {
  readonly status: number;
  readonly echecs: Echec[];
  /** stable error code of the backend when it sends one (e.g. COMPTE_SUSPENDU), for a translated message */
  readonly code: string | null;
  constructor(status: number, message: string, echecs: Echec[] = [], code: string | null = null) {
    super(message);
    this.status = status;
    this.echecs = echecs;
    this.code = code;
  }
}

function detailMessage(error: unknown, status: number): string {
  const detail = (error as {detail?: unknown} | undefined)?.detail;
  if (typeof detail === 'string') return detail;
  if (detail && typeof detail === 'object' && 'message' in detail) return String((detail as {message: unknown}).message);
  if (Array.isArray(detail) && detail.length) {
    return detail
      .map(d => {
        const e = d as {loc?: (string | number)[]; msg?: string};
        const field = e.loc?.filter(p => p !== 'body').join('.');
        return field ? `${field}: ${e.msg}` : e.msg;
      })
      .join('; ');
  }
  if (status === 0) return t.common.serverDown;
  return t.common.requestFailed(status);
}

/** Resolves to the response data, or throws an ApiError with the backend's message. */
export async function call<T>(
  request: Promise<{data?: T; error?: unknown; response: Response}>,
): Promise<T> {
  let result: {data?: T; error?: unknown; response: Response};
  try {
    result = await request;
  } catch {
    throw new ApiError(0, detailMessage(undefined, 0));
  }
  if (!result.response.ok) {
    const detail = (result.error as {detail?: {echecs?: Echec[]; code?: string}} | undefined)?.detail;
    const isObject = !!detail && typeof detail === 'object' && !Array.isArray(detail);
    const echecs = isObject ? (detail.echecs ?? []) : [];
    const code = isObject && typeof detail.code === 'string' ? detail.code : null;
    throw new ApiError(result.response.status, detailMessage(result.error, result.response.status), echecs, code);
  }
  return result.data as T;
}

/** Downloads a protected file (a CV PDF) and returns an object URL for it. */
export async function fetchBlobUrl(path: string): Promise<string> {
  const token = tokenStore.get();
  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, {headers: token ? {Authorization: `Bearer ${token}`} : {}});
  } catch {
    throw new ApiError(0, detailMessage(undefined, 0));
  }
  if (!response.ok) throw new ApiError(response.status, t.common.requestFailed(response.status));
  return URL.createObjectURL(await response.blob());
}
