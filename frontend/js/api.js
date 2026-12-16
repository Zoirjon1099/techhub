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
  // Sahifa bir nechta so'rovni birga yuboradi. Eski refresh token birinchi yangilashdan
  // keyin bekor bo'ladi, shuning uchun hammasi bitta yangilashni kutadi.
  refreshAccessToken() {
    if (!this.refreshing) {
      this.refreshing = this.renewTokens().finally(() => { this.refreshing = null; });
    }
    return this.refreshing;
  },

  async renewTokens() {
    const refresh = this.getRefreshToken();

    if (refresh) {
      let res;
      try {
        res = await fetch(`${API_BASE}/auth/token/refresh/`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ refresh }),
        });
      } catch {
        return false; // Internet uzildi: seans saqlanib qoladi
      }

      if (res.ok) {
        const data = await res.json();
        // ROTATE_REFRESH_TOKENS=True bo'lgani uchun yangi refresh token ham qaytadi
        this.saveSession({ access: data.access, refresh: data.refresh });
        return true;
      }
      if (res.status !== 401) return false; // Vaqtinchalik xato (429, 5xx): seans hali yaroqli bo'lishi mumkin
      // Shu payt boshqa oyna tokenni yangilab qo'ygan bo'lsa, o'shanisi ishlatiladi
      if (this.getRefreshToken() !== refresh) return Boolean(this.getAccessToken());
    }

    this.clearSession();
    this.renderNavbarAuth('navbar-auth');
    return false;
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

    // Token eskirgan bo'lsa, yangilab qayta urinamiz
    if (response.status === 401 && retryOn401 && access) {
      if (await this.refreshAccessToken()) {
        return this.request(endpoint, options, false);
      }
      // Seans tugagan: katalog kabi ochiq ma'lumot kirmasdan ham ko'rinishi kerak
      if (!options.method || options.method === 'GET') {
        delete headers['Authorization'];
        return fetch(url, { ...options, headers });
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
    // Uzilmas bo'shliq: narx ikki qatorga bo'linmaydi
    return `${Math.round(num).toString().replace(/\B(?=(\d{3})+(?!\d))/g, '\u00a0')}\u00a0so‘m`;
  },

  formatDate(isoString) {
    if (!isoString) return '—';
    const d = new Date(isoString);
    const two = (n) => String(n).padStart(2, '0');
    return `${two(d.getDate())}.${two(d.getMonth() + 1)}.${d.getFullYear()}, ${two(d.getHours())}:${two(d.getMinutes())}`;
  },

  escapeHtml(str) {
    if (str === null || str === undefined) return '';
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
  },

  // --- Yuqori panel: kirish tugmasi yoki foydalanuvchi menyusi ---
  renderNavbarAuth(containerId) {
    const container = document.getElementById(containerId);
    if (!container) return;

    const user = this.getUser();
    if (!user) {
      container.innerHTML = `<a href="login.html" class="bar__btn bar__btn--show">${UI.icon('user')}<span class="txt">Kirish</span></a>`;
      return;
    }

    const name = user.full_name || user.phone_number || '';
    const initials = /^[+\d]/.test(name)
      ? name.slice(-2)
      : name.trim().split(/\s+/).slice(0, 2).map((w) => w[0]).join('').toUpperCase();
    const isStaff = user.role === 'admin' || user.role === 'manager' || user.is_staff;

    container.innerHTML = `
      <button class="bar__btn" popovertarget="user-menu" aria-label="Hisob menyusi">
        <span class="avatar">${this.escapeHtml(initials)}</span><span class="txt">Hisobim</span>
      </button>
      <div class="menu" id="user-menu" popover>
        <p class="menu__who"><b>${this.escapeHtml(name)}</b><span>${this.escapeHtml(user.role_display || user.phone_number)}</span></p>
        <a href="orders.html">${isStaff ? 'Buyurtmalar' : 'Buyurtmalarim'}</a>
        ${isStaff ? `<a href="${BACKEND_ORIGIN}/admin/" target="_blank" rel="noopener">Admin panel</a>` : ''}
        <button type="button" onclick="TechHubAPI.logout()">Chiqish</button>
      </div>
    `;
  },

  // --- Bildirishnoma (Toast). popover: ochiq dialoglar ustida ham ko'rinadi ---
  showToast(message, type = 'success') {
    document.getElementById('techhub-toast')?.remove();

    const toast = document.createElement('div');
    toast.id = 'techhub-toast';
    toast.className = `toast toast--${type}`;
    toast.setAttribute('role', type === 'success' ? 'status' : 'alert');
    toast.textContent = message;
    const host = [...document.querySelectorAll('dialog[open]')].pop() || document.body;
    host.appendChild(toast);
    if (toast.showPopover) {
      toast.popover = 'manual';
      toast.showPopover();
    }

    setTimeout(() => {
      toast.classList.add('bye');
      setTimeout(() => toast.remove(), 300);
    }, 3800);
  },
};
