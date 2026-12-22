
import axios from 'axios';

const API_URL = import.meta.env.VITE_API_URL || '/api';

// Access token is kept in memory only.
let accessToken = null;

export function setAccessToken(token) {
  accessToken = token;
}

export function getAccessToken() {
  return accessToken;
}

export function clearAccessToken() {
  accessToken = null;
}

// Read Laravel's CSRF cookie.
function getCsrfToken() {
  const cookie = document.cookie
    .split('; ')
    .find((row) => row.startsWith('XSRF-TOKEN='));

  if (!cookie) return null;

  return decodeURIComponent(
    cookie.split('=').slice(1).join('=')
  );
}

// Main API instance.
const api = axios.create({
  baseURL: API_URL,
  withCredentials: true,
  withXSRFToken: true,
  headers: {
    Accept: 'application/json',
  },
});

// Attach the access token to requests.
api.interceptors.request.use((config) => {
  if (accessToken) {
    config.headers.Authorization = `Bearer ${accessToken}`;
  }

  return config;
});

// Prevent multiple simultaneous refresh requests.
let refreshPromise = null;

async function refreshAccessToken() {
  if (!refreshPromise) {
    refreshPromise = (async () => {
      const csrfToken = getCsrfToken();

      if (!csrfToken) {
        throw new Error('CSRF token is missing.');
      }

      const response = await axios.post(
        `${API_URL}/refresh`,
        {},
        {
          withCredentials: true,
          headers: {
            Accept: 'application/json',
            'X-XSRF-TOKEN': csrfToken,
          },
        }
      );

      const newToken = response.data.access_token;

      if (!newToken) {
        throw new Error(
          'Refresh response contains no access token.'
        );
      }

      setAccessToken(newToken);

      return newToken;
    })().finally(() => {
      refreshPromise = null;
    });
  }

  return refreshPromise;
}

api.interceptors.response.use(
  (response) => response,

  async (error) => {
    const originalRequest = error.config;
    const status = error.response?.status;

    if (!error.response) {
      error.userMessage = 'Unable to connect to the server.';
      return Promise.reject(error);
    }

    const requestUrl = originalRequest?.url || '';

    const isLoginRequest = requestUrl.includes('/login');
    const isRefreshRequest = requestUrl.includes('/refresh');

    // Attempt token refresh before displaying a 401 error.
    if (
      status === 401 &&
      originalRequest &&
      !originalRequest._retry &&
      !originalRequest.skipAuthRefresh &&
      !isLoginRequest &&
      !isRefreshRequest
    ) {
      originalRequest._retry = true;

      try {
        const newToken = await refreshAccessToken();

        originalRequest.headers =
          originalRequest.headers || {};

        originalRequest.headers.Authorization =
          `Bearer ${newToken}`;

        return api(originalRequest);
      } catch (refreshError) {
        clearAccessToken();

        window.dispatchEvent(
          new Event('auth:session-expired')
        );

        if (!originalRequest.suppressGlobalError) {
          window.dispatchEvent(
            new CustomEvent('api:error', {
              detail: { status: 401 },
            })
          );
        }

        refreshError.userMessage =
          'Your session has expired. Please log in again.';

        return Promise.reject(refreshError);
      }
    }

    // Friendly error messages.
    if (status === 401) {
      error.userMessage =
        'Authentication is required.';
    }

    if (status === 403) {
      error.userMessage =
        'You do not have permission to perform this action.';
    }

    if (status === 429) {
      error.userMessage =
        'Too many requests. Please try again later.';

      error.retryAfter =
        error.response.headers['retry-after'] || null;
    }

    // Send global error events only after refresh has been handled.
    const shouldShowGlobalError =
      !originalRequest?.suppressGlobalError &&
      !isLoginRequest &&
      !isRefreshRequest &&
      (
        status === 401 ||
        status === 403 ||
        status === 404 ||
        status >= 500
      );

    if (shouldShowGlobalError) {
      window.dispatchEvent(
        new CustomEvent('api:error', {
          detail: { status },
        })
      );
    }

    return Promise.reject(error);
  }
);

export default api;
