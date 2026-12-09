document.addEventListener('DOMContentLoaded', () => {
  // Agar foydalanuvchi allaqachon tizimga kirgan bo'lsa, kabinetga yo'naltiramiz
  if (TechHubAPI.getAccessToken() && TechHubAPI.getUser()) {
    window.location.href = 'orders.html';
    return;
  }

  const tabLogin = document.getElementById('tab-login');
  const tabRegister = document.getElementById('tab-register');
  const loginForm = document.getElementById('login-form');
  const registerForm = document.getElementById('register-form');
  const errorBox = document.getElementById('auth-error');

  function showError(msg) {
    errorBox.textContent = msg;
    errorBox.classList.remove('hidden');
  }

  function hideError() {
    errorBox.classList.add('hidden');
  }

  tabLogin.addEventListener('click', () => {
    hideError();
    loginForm.classList.remove('hidden');
    registerForm.classList.add('hidden');
    tabLogin.className = 'py-3.5 text-sm font-bold text-blue-600 border-b-2 border-blue-600 bg-blue-50/40';
    tabRegister.className = 'py-3.5 text-sm font-semibold text-slate-500 hover:text-slate-800';
  });

  tabRegister.addEventListener('click', () => {
    hideError();
    registerForm.classList.remove('hidden');
    loginForm.classList.add('hidden');
    tabRegister.className = 'py-3.5 text-sm font-bold text-emerald-600 border-b-2 border-emerald-600 bg-emerald-50/40';
    tabLogin.className = 'py-3.5 text-sm font-semibold text-slate-500 hover:text-slate-800';
  });

  // --- Kirish (Login) ---
  loginForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    hideError();
    const btn = document.getElementById('login-btn');
    btn.disabled = true;
    btn.textContent = 'Tekshirilmoqda...';

    const payload = {
      phone_number: document.getElementById('login-phone').value.trim(),
      password: document.getElementById('login-password').value,
    };

    try {
      const res = await TechHubAPI.request(
        '/auth/login/',
        {
          method: 'POST',
          body: JSON.stringify(payload),
        },
        false
      );

      if (!res.ok) {
        const msg = await TechHubAPI.extractErrorMessage(res);
        showError(msg);
        return;
      }

      const data = await res.json();
      TechHubAPI.saveSession({
        access: data.access,
        refresh: data.refresh,
        user: data.user,
      });

      window.location.href = 'orders.html';
    } catch {
      showError("Serverga ulanib bo'lmadi.");
    } finally {
      btn.disabled = false;
      btn.textContent = 'Kirish';
    }
  });

  // --- Ro'yxatdan o'tish (Register) ---
  registerForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    hideError();
    const btn = document.getElementById('register-btn');
    btn.disabled = true;
    btn.textContent = 'Yaratilmoqda...';

    const payload = {
      full_name: document.getElementById('reg-name').value.trim(),
      phone_number: document.getElementById('reg-phone').value.trim(),
      password: document.getElementById('reg-password').value,
      password_confirm: document.getElementById('reg-password-confirm').value,
    };

    try {
      const res = await TechHubAPI.request(
        '/auth/register/',
        {
          method: 'POST',
          body: JSON.stringify(payload),
        },
        false
      );

      if (!res.ok) {
        const msg = await TechHubAPI.extractErrorMessage(res);
        showError(msg);
        return;
      }

      const data = await res.json();
      TechHubAPI.saveSession({
        access: data.access,
        refresh: data.refresh,
        user: data.user,
      });

      window.location.href = 'orders.html';
    } catch {
      showError("Serverga ulanib bo'lmadi.");
    } finally {
      btn.disabled = false;
      btn.textContent = "Ro'yxatdan o'tish";
    }
  });
});
