const API_BASE = '/api/v1';

export async function apiFetch(url, { token, method = 'GET', body } = {}) {
  const headers = { 'Content-Type': 'application/json' };
  if (token) headers.Authorization = `Bearer ${token}`;
  
  const options = {
    method,
    headers,
  };
  
  if (body) {
    if (body instanceof URLSearchParams) {
      options.headers['Content-Type'] = 'application/x-www-form-urlencoded';
      options.body = body;
    } else {
      options.body = JSON.stringify(body);
    }
  }
  
  const resp = await fetch(url, options);
  const text = await resp.text();
  let data = null;
  
  try {
    data = text ? JSON.parse(text) : null;
  } catch (e) {
    data = null;
  }
  
  if (!resp.ok) {
    const message = (data && data.detail) || resp.statusText;
    throw new Error(message);
  }
  
  return data;
}

export const authApi = {
  login: (phone, password) =>
    apiFetch(`${API_BASE}/auth/token`, {
      method: 'POST',
      body: new URLSearchParams({ username: phone, password }),
    }),
  register: (phone, password, nickname) =>
    apiFetch(`${API_BASE}/users`, {
      method: 'POST',
      body: { phone, password, nickname },
    }),
};

export const userApi = {
  getProfile: (token) => apiFetch(`${API_BASE}/auth/me`, { token }),
  updateLevel: (userId, levelId, token) =>
    apiFetch(`${API_BASE}/users/${userId}`, {
      token,
      method: 'PATCH',
      body: { level_id: levelId },
    }),
};

export const groupEventApi = {
  list: (token) => apiFetch(`${API_BASE}/group-events`, { token }),
  get: (id, token) => apiFetch(`${API_BASE}/group-events/${id}`, { token }),
  join: (id, qty, token) =>
    apiFetch(`${API_BASE}/group-events/${id}/join`, {
      token,
      method: 'POST',
      body: { qty },
    }),
  create: (data, token) =>
    apiFetch(`${API_BASE}/group-events`, {
      token,
      method: 'POST',
      body: data,
    }),
  getOrders: (eventId, token) =>
    apiFetch(`${API_BASE}/group-events/${eventId}/orders`, { token }),
};

export const orderApi = {
  list: (token) => apiFetch(`${API_BASE}/orders`, { token }),
  pay: (id, channel, reference, token) =>
    apiFetch(`${API_BASE}/orders/${id}/pay`, {
      token,
      method: 'POST',
      body: { channel, reference },
    }),
  cancel: (id, token) =>
    apiFetch(`${API_BASE}/orders/${id}/cancel`, {
      token,
      method: 'POST',
    }),
};

export const catalogApi = {
  list: (token) => apiFetch(`${API_BASE}/catalog/products`, { token }),
  create: (data, token) =>
    apiFetch(`${API_BASE}/catalog/products`, {
      token,
      method: 'POST',
      body: data,
    }),
  update: (id, data, token) =>
    apiFetch(`${API_BASE}/catalog/products/${id}`, {
      token,
      method: 'PUT',
      body: data,
    }),
  getCategories: (token) => apiFetch(`${API_BASE}/catalog/categories`, { token }),
};

export const leaderApi = {
  apply: (data, token) =>
    apiFetch(`${API_BASE}/leaders/apply`, {
      token,
      method: 'POST',
      body: data,
    }),
  verify: (leaderId, verified, token) =>
    apiFetch(`${API_BASE}/leaders/${leaderId}/verify`, {
      token,
      method: 'POST',
      body: { verified },
    }),
};

export const alertApi = {
  list: (token) => apiFetch(`${API_BASE}/alerts`, { token }),
  handle: (alertId, token) =>
    apiFetch(`${API_BASE}/alerts/${alertId}/handle`, {
      token,
      method: 'POST',
    }),
};

export const reviewApi = {
  list: (targetType, targetId, token) => 
    apiFetch(`${API_BASE}/reviews?target_type=${targetType}&target_id=${targetId}`, { token }),
  create: (data, token) =>
    apiFetch(`${API_BASE}/reviews`, {
      token,
      method: 'POST',
      body: data,
    }),
};

export const pickupApi = {
  verify: (orderId, token) =>
    apiFetch(`${API_BASE}/pickups/${orderId}/verify`, {
      token,
      method: 'POST',
    }),
};

export const analyticsApi = {
  sales: (token) => apiFetch(`${API_BASE}/analytics/sales`, { token }),
};
