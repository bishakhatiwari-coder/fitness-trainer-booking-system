/**
 * FTBS Fetch API client using relative URLs and automatic CSRF protection.
 */
window.FTBS = window.FTBS || {};

(function () {
  let csrfToken = null;

  async function ensureCsrfToken() {
    if (csrfToken) return csrfToken;
    const res = await fetch('/api/auth/csrf', { credentials: 'same-origin' });
    const data = await res.json();
    if (data && data.csrf_token) {
      csrfToken = data.csrf_token;
    }
    return csrfToken;
  }

  function setCsrfToken(token) {
    if (token) csrfToken = token;
  }

  async function request(path, options = {}) {
    const method = (options.method || 'GET').toUpperCase();
    const headers = Object.assign({}, options.headers || {});
    const isFormData = options.body instanceof FormData;

    if (!isFormData && !headers['Content-Type'] && method !== 'GET') {
      headers['Content-Type'] = 'application/json';
    }

    if (['POST', 'PUT', 'PATCH', 'DELETE'].includes(method)) {
      const token = await ensureCsrfToken();
      if (token) headers['X-CSRF-Token'] = token;
    }

    const res = await fetch(path, {
      method,
      headers,
      body: options.body && !isFormData && typeof options.body !== 'string'
        ? JSON.stringify(options.body)
        : options.body,
      credentials: 'same-origin',
    });

    const contentType = res.headers.get('content-type') || '';
    const payload = contentType.includes('application/json') ? await res.json() : await res.text();

    if (payload && typeof payload === 'object' && payload.csrf_token) {
      setCsrfToken(payload.csrf_token);
    }

    if (!res.ok || (payload && typeof payload === 'object' && payload.success === false)) {
      const msg = (payload && payload.message) ? payload.message : `Request failed (${res.status})`;
      const err = new Error(msg);
      err.status = res.status;
      err.payload = payload;
      throw err;
    }

    return payload;
  }

  window.FTBS.api = {
    get: (path) => request(path, { method: 'GET' }),
    post: (path, body) => request(path, { method: 'POST', body }),
    put: (path, body) => request(path, { method: 'PUT', body }),
    patch: (path, body) => request(path, { method: 'PATCH', body }),
    del: (path) => request(path, { method: 'DELETE' }),
    upload: (path, formData) => request(path, { method: 'POST', body: formData }),
    setCsrfToken,
    ensureCsrfToken,
  };
})();
