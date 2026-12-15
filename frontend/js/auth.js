document.addEventListener('DOMContentLoaded', () => {
  // Agar foydalanuvchi allaqachon tizimga kirgan bo'lsa, kabinetga yo'naltiramiz
  if (TechHubAPI.getAccessToken() && TechHubAPI.getUser()) {
    window.location.href = 'orders.html';
    return;
  }

  const $ = (id) => document.getElementById(id);
  const loginForm = $('login-form');
  const registerForm = $('register-form');
  const errorBox = $('auth-error');
  let active = loginForm;

  // --- Telefon: maydonlar to'lgan sari qismlar yig'iladi ---
  const stage = $('auth-stage');
  const pose = () => {
    const w = stage.clientWidth;
    const h = stage.clientHeight;
    const wide = window.innerWidth > 760;
    const tag = wide ? 110 : 96;
    const k = Math.max(0.34, Math.min(1.05, (w - tag - 60) / 440, h / 620));
    return { k: k.toFixed(3), rz: -28, x: `${-tag / 2}px`, y: wide ? '-20px' : '8px' };
  };
  const device = UI.mountDevice(stage, pose());
  const assemble = () => {
    const inputs = [...active.querySelectorAll('input')];
    const filled = inputs.filter((i) => i.value.trim()).length;
    const s = 1 - filled / inputs.length;
    device.aim({ s, rx: 44 + s * 12, rz: -12 - s * 18 });
  };
  setTimeout(assemble, UI.calm ? 0 : 350);
  window.addEventListener('resize', () => device.place(pose()));
  document.addEventListener('input', assemble);

  function showError(msg) {
    errorBox.hidden = true;
    void errorBox.offsetWidth; // silkinish animatsiyasi har safar qaytadan boshlansin
    errorBox.textContent = msg;
    errorBox.hidden = false;
  }

  function showTab(register) {
    active = register ? registerForm : loginForm;
    errorBox.hidden = true;
    registerForm.hidden = !register;
    loginForm.hidden = register;
    active.style.setProperty('--from', register ? '28px' : '-28px');
    $('auth-tabs').style.setProperty('--i', register ? 1 : 0);
    $('tab-login').setAttribute('aria-selected', !register);
    $('tab-register').setAttribute('aria-selected', register);
    $('auth-title').textContent = register ? 'Yangi hisob oching' : 'Hisobingizga kiring';
    assemble();
  }
  $('tab-login').addEventListener('click', () => showTab(false));
  $('tab-register').addEventListener('click', () => showTab(true));
  $('auth-tabs').addEventListener('keydown', (e) => {
    if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
    const register = e.key === 'ArrowRight';
    showTab(register);
    $(register ? 'tab-register' : 'tab-login').focus();
  });

  document.querySelectorAll('[data-eye]').forEach((btn) => {
    btn.innerHTML = UI.icon('eye');
    btn.addEventListener('click', () => {
      const input = $(btn.dataset.eye);
      const show = input.type === 'password';
      input.type = show ? 'text' : 'password';
      btn.setAttribute('aria-pressed', show);
      btn.setAttribute('aria-label', show ? 'Parolni yashirish' : 'Parolni ko‘rsatish');
    });
  });

  // "90 123 45 67", "998901234567" -> "+998901234567"
  function phoneOf(id) {
    const raw = $(id).value.trim().replace(/[\s()-]/g, '');
    if (/^\d{9}$/.test(raw)) return `+998${raw}`;
    if (/^998\d{9}$/.test(raw)) return `+${raw}`;
    return raw;
  }

  async function submit(btn, endpoint, payload) {
    errorBox.hidden = true;
    btn.disabled = true;
    btn.classList.add('is-busy');
    try {
      const res = await TechHubAPI.request(endpoint, { method: 'POST', body: JSON.stringify(payload) }, false);
      if (!res.ok) {
        showError(res.status === 401 ? 'Telefon raqami yoki parol noto‘g‘ri.' : await TechHubAPI.extractErrorMessage(res));
        return;
      }
      const data = await res.json();
      TechHubAPI.saveSession({ access: data.access, refresh: data.refresh, user: data.user });
      // Telefon to'liq yig'iladi, savatchada narsa qolgan bo'lsa do'konga qaytamiz
      device.aim({ s: 0, rx: 38, rz: -8 });
      const hasCart = JSON.parse(localStorage.getItem('techhub_cart') || '[]').length > 0;
      setTimeout(() => { window.location.href = hasCart ? 'index.html' : 'orders.html'; }, UI.calm ? 0 : 450);
    } catch {
      showError('Serverga ulanib bo‘lmadi. Internetni tekshirib, qayta urinib ko‘ring.');
    } finally {
      btn.disabled = false;
      btn.classList.remove('is-busy');
    }
  }

  loginForm.addEventListener('submit', (e) => {
    e.preventDefault();
    submit($('login-btn'), '/auth/login/', {
      phone_number: phoneOf('login-phone'),
      password: $('login-password').value,
    });
  });

  registerForm.addEventListener('submit', (e) => {
    e.preventDefault();
    if ($('reg-password').value !== $('reg-password-confirm').value) {
      showError('Parollar bir xil emas.');
      $('reg-password-confirm').focus();
      return;
    }
    submit($('register-btn'), '/auth/register/', {
      full_name: $('reg-name').value.trim(),
      phone_number: phoneOf('reg-phone'),
      password: $('reg-password').value,
      password_confirm: $('reg-password-confirm').value,
    });
  });
});
