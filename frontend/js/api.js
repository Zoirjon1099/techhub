/**
 * TechHub Markaziy API Moduli
 * - Lokal muhitda (5500/8080 portlar) -> http://127.0.0.1:8000 ga ulanadi
 * - Production serverda (80/443 port, Nginx) -> joriy domen (window.location.origin) ga ulanadi
 */
const BACKEND_ORIGIN =
  ['5500', '5501', '8080', '3000'].includes(window.location.port) ||
  window.location.protocol === 'file:'
    ? 'http://127.0.0.1:8000'
    : window.location.origin;

const API_BASE = `${BACKEND_ORIGIN}/api`;

const TechHubAPI = {
  backendOrigin: BACKEND_ORIGIN,
  apiBase: API_BASE,

  // --- Token va Foydalanuvchi xotirasi (localStorage) ---
  getAccessToken() {
    return localStorage.getItem('techhub_access');
  },

  getRefreshToken() {
    return localStorage.getItem('techhub_refresh');
  },

  getUser() {
    const raw = localStorage.getItem('techhub_user');
    if (!raw) return null;
    try {
      return JSON.parse(raw);
    } catch {
      return null;
    }
  },

  saveSession({ access, refresh, user }) {
    if (access) localStorage.setItem('techhub_access', access);
    if (refresh) localStorage.setItem('techhub_refresh', refresh);
    if (user) localStorage.setItem('techhub_user', JSON.stringify(user));
  },

  clearSession() {
    localStorage.removeItem('techhub_access');
    localStorage.removeItem('techhub_refresh');
    localStorage.removeItem('techhub_user');
  },

  // --- JWT Tokenni avtomatik yangilash (Auto-Refresh) ---
  async refreshAccessToken() {
    const refresh = this.getRefreshToken();
    if (!refresh) return false;

    try {
      const res = await fetch(`${API_BASE}/auth/token/refresh/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh }),
      });

      if (!res.ok) {
        this.clearSession();
        return false;
      }

      const data = await res.json();
      if (data.access) {
        localStorage.setItem('techhub_access', data.access);
      }
      // ROTATE_REFRESH_TOKENS=True bo'lgani uchun yangi refresh token ham qaytadi
      if (data.refresh) {
        localStorage.setItem('techhub_refresh', data.refresh);
      }
      return true;
    } catch {
      this.clearSession();
      return false;
    }
  },

  // --- Asosiy markaziy fetch wrapper ---
  async request(endpoint, options = {}, retryOn401 = true) {
    const url = endpoint.startsWith('http') ? endpoint : `${API_BASE}${endpoint}`;
    const headers = { ...(options.headers || {}) };

    // FormData bo'lmasa avtomatik application/json qo'shamiz
    const isFormData = options.body instanceof FormData;
    if (!isFormData && options.body && !headers['Content-Type']) {
      headers['Content-Type'] = 'application/json';
    }

    const access = this.getAccessToken();
    if (access) {
      headers['Authorization'] = `Bearer ${access}`;
    }

    const response = await fetch(url, {
      ...options,
      headers,
    });

    // Agar 401 qaytsa va bizda refresh token bo'lsa — avtomatik yangilab qayta urinamiz
    if (response.status === 401 && retryOn401 && this.getRefreshToken()) {
      const refreshed = await this.refreshAccessToken();
      if (refreshed) {
        return this.request(endpoint, options, false);
      }
    }

    return response;
  },

  // --- Tizimdan xavfsiz chiqish (Logout + Blacklist) ---
  async logout() {
    const refresh = this.getRefreshToken();
    if (refresh && this.getAccessToken()) {
      try {
        await this.request(
          '/auth/logout/',
          {
            method: 'POST',
            body: JSON.stringify({ refresh }),
          },
          false
        );
      } catch {
        // Tarmoq xatosi bo'lsa ham lokal sessiyani tozalaymiz
      }
    }
    this.clearSession();
    window.location.href = 'login.html';
  },

  // --- PDF Kvitansiyani Bearer token bilan yuklab olish ---
  async downloadReceipt(orderId) {
    const response = await this.request(`/orders/${orderId}/receipt/`, {
      method: 'GET',
    });

    if (!response.ok) {
      const errText = await this.extractErrorMessage(response);
      throw new Error(errText || "PDF kvitansiyani yuklab olib bo'lmadi.");
    }

    const blob = await response.blob();
    const blobUrl = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = blobUrl;
    link.download = `techhub_chek_${orderId}.pdf`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(blobUrl);
  },

  // --- DRF xato xabarlarini o'zbekcha tushunarli matnga aylantirish ---
  async extractErrorMessage(response) {
    try {
      const data = await response.json();
      if (typeof data === 'string') return data;
      if (data.detail) return data.detail;
      const messages = [];
      for (const [key, value] of Object.entries(data)) {
        if (Array.isArray(value)) {
          messages.push(`${key}: ${value.join(' ')}`);
        } else if (typeof value === 'string') {
          messages.push(value);
        }
      }
      return messages.join(' | ') || `Xatolik yuz berdi (Kod: ${response.status})`;
    } catch {
      return `Server xatosi (HTTP ${response.status})`;
    }
  },

  // --- Yordamchi formatlovchilar ---
  formatPrice(amount) {
    const num = Number(amount || 0);
    return `${Math.round(num).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ' ')} so'm`;
  },

  formatDate(isoString) {
    if (!isoString) return '—';
    const d = new Date(isoString);
    return d.toLocaleString('uz-UZ', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
    });
  },

  escapeHtml(str) {
    if (!str) return '';
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
  },

  // --- Yuqori menyu (Navbar) dagi Auth tugmalarini chizish ---
  renderNavbarAuth(containerId) {
    const container = document.getElementById(containerId);
    if (!container) return;

    const user = this.getUser();
    if (!user) {
      container.innerHTML = `
        <a href="login.html" class="px-3 sm:px-4 py-2 rounded-lg bg-blue-600 text-white text-sm font-medium hover:bg-blue-700 transition whitespace-nowrap">
          Kirish<span class="hidden sm:inline"> / Ro'yxatdan o'tish</span>
        </a>
      `;
      return;
    }

    const adminLink =
      user.role === 'admin' || user.role === 'manager' || user.is_staff
        ? `<a href="${BACKEND_ORIGIN}/admin/" target="_blank" class="px-3 py-2 rounded-lg bg-amber-100 text-amber-800 text-sm font-medium hover:bg-amber-200 transition">Admin (SSR)</a>`
        : '';

    container.innerHTML = `
      ${adminLink}
      <a href="orders.html" class="px-3 py-2 rounded-lg bg-slate-100 text-slate-800 text-sm font-medium hover:bg-slate-200 transition max-w-[11rem] sm:max-w-xs truncate">
        Kabinet<span class="hidden sm:inline"> (${this.escapeHtml(user.full_name || user.phone_number)})</span>
      </a>
      <button onclick="TechHubAPI.logout()" class="px-3 py-2 rounded-lg border border-red-200 text-red-600 text-sm font-medium hover:bg-red-50 transition">
        Chiqish
      </button>
    `;
  },

  // --- Bildirishnoma (Toast) ---
  showToast(message, type = 'success') {
    const existing = document.getElementById('techhub-toast');
    if (existing) existing.remove();

    const bg =
      type === 'error'
        ? 'bg-red-600'
        : type === 'warning'
        ? 'bg-amber-600'
        : 'bg-emerald-600';

    const toast = document.createElement('div');
    toast.id = 'techhub-toast';
    toast.className = `fixed bottom-4 left-4 right-4 sm:left-auto sm:bottom-5 sm:right-5 z-[60] ${bg} text-white px-4 sm:px-5 py-3 rounded-xl shadow-xl text-sm font-medium sm:max-w-md transition-opacity`;
    toast.textContent = message;
    document.body.appendChild(toast);

    setTimeout(() => {
      toast.style.opacity = '0';
      setTimeout(() => toast.remove(), 300);
    }, 3500);
  },
};
