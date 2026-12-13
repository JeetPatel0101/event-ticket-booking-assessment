/** Thin fetch wrapper for the REST API. Adds the JWT and normalises errors to Error(message). */
const TOKEN_KEY = 'tb_token';
export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (t) => localStorage.setItem(TOKEN_KEY, t),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

async function request(path, { method = 'GET', body } = {}) {
  const token = tokenStore.get();
  const res = await fetch(`/api${path}`, {
    method,
    headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}) },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (res.status === 204) return null;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    // An expired session on a protected call sends the user back to the login screen.
    if (res.status === 401 && token) window.dispatchEvent(new Event('auth:expired'));
    throw new Error(data.error || 'Something went wrong. Please try again.');
  }
  return data;
}

const qs = (params) => {
  const p = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => v !== '' && v != null && p.set(k, v));
  return p.toString();
};

export const api = {
  register: (body) => request('/auth/register', { method: 'POST', body }),
  login: (body) => request('/auth/login', { method: 'POST', body }),
  adminLinkLogin: (secret, credentials) =>
    request('/auth/admin-link', { method: 'POST', body: { secret, ...credentials } }),
  forgotPassword: (email) => request('/auth/forgot-password', { method: 'POST', body: { email } }),
  resetPassword: (token, password) =>
    request('/auth/reset-password', { method: 'POST', body: { token, password } }),
  searchEvents: (filters) => request(`/events/search?${qs(filters)}`),
  createEvent: (body) => request('/events', { method: 'POST', body }),
  updateEvent: (id, body) => request(`/events/${id}`, { method: 'PUT', body }),
  deleteEvent: (id) => request(`/events/${id}`, { method: 'DELETE' }),
  addSeats: (id, seats) => request(`/events/${id}/add-seats`, { method: 'POST', body: { seats } }),
  book: (id, tickets, promoCode) =>
    request(`/events/${id}/book`, { method: 'POST', body: { tickets, promoCode } }),
  myBookings: () => request('/bookings/me'),
  cancelBooking: (id) => request(`/bookings/${id}/cancel`, { method: 'POST' }),
  listUsers: () => request('/users'),
  setUserRole: (id, role) => request(`/users/${id}/role`, { method: 'PUT', body: { role } }),
  updateUser: (id, body) => request(`/users/${id}`, { method: 'PUT', body }),
  deleteUser: (id) => request(`/users/${id}`, { method: 'DELETE' }),
  myProfile: () => request('/users/me'),
  updateProfile: (body) => request('/users/me', { method: 'PUT', body }),
  analytics: () => request('/admin/analytics'),
  auditLog: () => request('/admin/audit'),
  listPromos: () => request('/admin/promos'),
  createPromo: (body) => request('/admin/promos', { method: 'POST', body }),
  validatePromo: (code, subtotal) =>
    request('/promos/validate', { method: 'POST', body: { code, subtotal } }),
  verifyTicket: (code) => request('/tickets/verify', { method: 'POST', body: { code } }),
  eventReviews: (id) => request(`/events/${id}/reviews`),
  addReview: (id, body) => request(`/events/${id}/reviews`, { method: 'POST', body }),
};
