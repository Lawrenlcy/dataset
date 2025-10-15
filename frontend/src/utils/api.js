// 生产环境使用环境变量，开发环境使用代理
const API_BASE = import.meta.env.VITE_API_BASE_URL 
  ? `${import.meta.env.VITE_API_BASE_URL}/api/v1`
  : '/api/v1';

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
  changePassword: (currentPassword, newPassword, token) =>
    apiFetch(`${API_BASE}/users/change-password`, {
      token,
      method: 'POST',
      body: { current_password: currentPassword, new_password: newPassword },
    }),
};

export const groupEventApi = {
  list: (token, params = {}) => {
    const queryParams = new URLSearchParams();
    if (params.leader_id) queryParams.append('leader_id', params.leader_id);
    const queryString = queryParams.toString();
    return apiFetch(`${API_BASE}/group-events${queryString ? `?${queryString}` : ''}`, { token });
  },
  get: (id, token) => apiFetch(`${API_BASE}/group-events/${id}`, { token }),
  join: (id, { qty, pickup_point_id }, token) =>
    apiFetch(`${API_BASE}/group-events/${id}/join`, {
      token,
      method: 'POST',
      body: { qty, pickup_point_id },
    }),
  create: (data, token) =>
    apiFetch(`${API_BASE}/group-events`, {
      token,
      method: 'POST',
      body: data,
    }),
  getOrders: (eventId, token) =>
    apiFetch(`${API_BASE}/group-events/${eventId}/orders`, { token }),
  getPickupPoints: (eventId) =>
    apiFetch(`${API_BASE}/group-events/${eventId}/pickup-points`),
  dispatch: (eventId, token) =>
    apiFetch(`${API_BASE}/group-events/${eventId}/dispatch`, {
      token,
      method: 'POST',
    }),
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
  dispatch: (id, token) =>
    apiFetch(`${API_BASE}/orders/${id}/dispatch`, {
      token,
      method: 'POST',
    }),
  confirmPickup: (id, qrcode, token) =>
    apiFetch(`${API_BASE}/orders/${id}/confirm-pickup`, {
      token,
      method: 'POST',
      body: { qrcode },
    }),
};

export const catalogApi = {
  list: (token, params = {}) => {
    const queryParams = new URLSearchParams();
    if (params.leader_id) queryParams.append('leader_id', params.leader_id);
    if (params.category_id) queryParams.append('category_id', params.category_id);
    if (params.status) queryParams.append('status', params.status);
    const queryString = queryParams.toString();
    return apiFetch(`${API_BASE}/catalog/products${queryString ? `?${queryString}` : ''}`, { token });
  },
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
  review: (leaderId, body, token) =>
    apiFetch(`${API_BASE}/leaders/${leaderId}/review`, {
      token,
      method: 'PUT',
      body,
    }),
  me: (token) => apiFetch(`${API_BASE}/leaders/me`, { token }),
  list: (token, status) =>
    apiFetch(
      `${API_BASE}/leaders/applications${status ? `?status=${status}` : ''}`,
      { token },
    ),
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
