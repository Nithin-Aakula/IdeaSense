const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api';

interface ApiRequestOptions extends RequestInit {
  skipAuth?: boolean;
  _retried?: boolean;
}

async function tryRefreshToken(): Promise<string | null> {
  const refresh = localStorage.getItem('refresh_token');
  if (!refresh) return null;

  try {
    const resp = await fetch(`${API_BASE_URL}/auth/token/refresh/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh }),
    });
    if (!resp.ok) {
      return null;
    }
    const data = await resp.json();
    if (data.access) {
      localStorage.setItem('access_token', data.access);
      return data.access;
    }
  } catch {
    return null;
  }
  return null;
}

export async function apiRequest<T>(endpoint: string, options: ApiRequestOptions = {}): Promise<T> {
  const { skipAuth = false, _retried = false, ...fetchOptions } = options;
  const token = skipAuth ? null : localStorage.getItem('access_token');
  const headers = new Headers(fetchOptions.headers || {});

  headers.set('Content-Type', 'application/json');
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...fetchOptions,
    headers,
  });

  if (response.status === 401 && !skipAuth && !_retried) {
    const newAccess = await tryRefreshToken();
    if (newAccess) {
      return apiRequest<T>(endpoint, { ...options, _retried: true });
    }
    // Clear stale/expired tokens so the UI falls back cleanly
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
  }

  if (!response.ok) {
    const errorBody = await response.json().catch(() => ({}));
    throw new Error(errorBody.detail || `Request failed with status ${response.status}`);
  }

  return response.json();
}
