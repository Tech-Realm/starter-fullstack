// The only file that talks to the network. Every call goes through api().
// VITE_API_URL is empty in dev (Vite proxies /api) and when the backend serves the UI;
// the deploy tool sets it when the frontend and backend live on different sites.
const BASE = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '');
const KEY = 'sf_token';

export const token = {
  get: () => localStorage.getItem(KEY),
  set: (t) => localStorage.setItem(KEY, t),
  clear: () => localStorage.removeItem(KEY),
};

// The backend always answers errors as {error:{code,message}}; we keep exactly that.
export class ApiError extends Error {
  constructor(status, code, message, retryAfter) {
    super(message);
    Object.assign(this, { status, code, retryAfter });
  }
  get limited() { return this.status === 429 || this.status === 413; } // the UI styles these as "limits", not "bugs"
}

let onUnauthorized = () => {};
export const setUnauthorizedHandler = (fn) => { onUnauthorized = fn; };

export async function api(path, { method = 'GET', body } = {}) {
  const headers = {};
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  if (token.get()) headers.Authorization = `Bearer ${token.get()}`;
  let res;
  try {
    res = await fetch(`${BASE}/api${path}`, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
  } catch {
    throw new ApiError(0, 'network', 'Cannot reach the server. Check your connection and try again.');
  }
  const data = await res.json().catch(() => ({}));
  if (res.ok) return data;
  const e = data.error || {};
  const err = new ApiError(res.status, e.code || 'error', e.message || 'Something went wrong.', res.headers.get('Retry-After'));
  if (res.status === 401 && token.get() && !path.startsWith('/auth/login')) onUnauthorized(); // session expired or revoked
  throw err;
}
