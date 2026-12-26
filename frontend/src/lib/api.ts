import axios, { AxiosError } from 'axios';

export const TOKEN_KEY = 'nutriai_token';

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (t: string) => localStorage.setItem(TOKEN_KEY, t),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

export const api = axios.create({ baseURL: '/api/v1', timeout: 90000 });

api.interceptors.request.use((config) => {
  const token = tokenStore.get();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (r) => r,
  (error: AxiosError) => {
    if (error.response?.status === 401 && tokenStore.get()) {
      tokenStore.clear();
      window.dispatchEvent(new Event('nutriai:signed-out'));
    }
    return Promise.reject(error);
  },
);

export interface ApiErrorInfo {
  status: number;
  code: string;
  message: string;
  details: Record<string, any>;
}

/** Normalises any request error into { status, code, message, details } from the backend's error envelope. */
export function apiError(err: unknown): ApiErrorInfo {
  const e = err as AxiosError<any>;
  if (!e?.response) {
    return { status: 0, code: 'NETWORK', message: 'errors.network', details: {} };
  }
  const body = e.response.data?.error;
  return {
    status: e.response.status,
    code: body?.code ?? 'UNKNOWN',
    message: body?.message ?? 'errors.generic',
    details: body?.details ?? {},
  };
}
