let currentUser = null;
let specialistsList = [];

const STATUS_BADGES = {
  new: 'bg-blue-100 text-blue-700',
  confirmed: 'bg-purple-100 text-purple-700',
  in_progress: 'bg-amber-100 text-amber-800',
  completed: 'bg-emerald-100 text-emerald-700',
  cancelled: 'bg-red-100 text-red-700',
};

function isStaff() {
  return (
    currentUser.role === 'admin' ||
    currentUser.role === 'manager' ||
    currentUser.is_staff
  );
}

document.addEventListener('DOMContentLoaded', async () => {
  if (!TechHubAPI.getAccessToken()) {
    window.location.href = 'login.html';
    return;
  }

  // Joriy profilni serverdan yangilab olamiz (token yaroqliligini ham tekshiradi)
  const meRes = await TechHubAPI.request('/auth/me/', { method: 'GET' });
  if (!meRes.ok) {
    TechHubAPI.clearSession();
    window.location.href = 'login.html';
    return;
  }

  currentUser = await meRes.json();
  localStorage.setItem('techhub_user', JSON.stringify(currentUser));
  TechHubAPI.renderNavbarAuth('navbar-auth');

  setupRoleBanner();

  if (isStaff()) {
    await loadSpecialists();
  }

  document.getElementById('order-status-filter').addEventListener('change', loadOrders);
  document.getElementById('refresh-orders-btn').addEventListener('click', loadOrders);

  await loadOrders();
});

function setupRoleBanner() {
  const titleEl = document.getElementById('cabinet-title');
  const subtitleEl = document.getElementById('cabinet-subtitle');
  const actionsEl = document.getElementById('cabinet-actions');

  if (currentUser.role === 'specialist') {
    titleEl.textContent = `Usta Paneli — ${currentUser.full_name || currentUser.phone_number}`;
    subtitleEl.textContent = "Sizga biriktirilgan ta'mirlash va servis buyurtmalarini boshqaring.";
  } else if (isStaff()) {
    titleEl.textContent = `Boshqaruv Paneli (${currentUser.role_display})`;
    subtitleEl.textContent = "Barcha mijoz buyurtmalarini nazorat qiling, usta biriktiring yoki Django Admin (SSR) ga o'ting.";
    actionsEl.innerHTML = `
      <a href="${TechHubAPI.backendOrigin}/admin/" target="_blank" class="px-4 py-2.5 rounded-xl bg-amber-500 text-white text-sm font-semibold hover:bg-amber-600 transition">
        Django Admin (SSR) ni ochish &rarr;
      </a>
    `;
  } else {
    titleEl.textContent = `Mening Buyurtmalarim — ${currentUser.full_name || currentUser.phone_number}`;
    subtitleEl.textContent = "Buyurtmalaringiz holatini kuzating va rasmiy PDF kvitansiyalarni yuklab oling.";
  }
}

async function loadSpecialists() {
  try {
    const res = await TechHubAPI.request('/auth/specialists/', { method: 'GET' });
    if (res.ok) {
      specialistsList = await res.json();
    }
  } catch {
    specialistsList = [];
  }
}

async function loadOrders() {
  const container = document.getElementById('orders-container');
  container.innerHTML = '<div class="text-center py-12 text-slate-400">Buyurtmalar yuklanmoqda...</div>';

  const statusFilter = document.getElementById('order-status-filter').value;
  const query = statusFilter ? `?status=${encodeURIComponent(statusFilter)}` : '';

  try {
    const res = await TechHubAPI.request(`/orders/${query}`, { method: 'GET' });
    if (!res.ok) {
      container.innerHTML = '<div class="text-center py-12 text-red-500">Buyurtmalarni yuklab bo\'lmadi.</div>';
      return;
    }

    const data = await res.json();
    const orders = data.results || [];

    if (orders.length === 0) {
      container.innerHTML = `
        <div class="bg-white rounded-2xl border border-slate-200 p-10 text-center text-slate-500">
          Hozircha buyurtmalar mavjud emas.
        </div>
      `;
      return;
    }

    container.innerHTML = orders.map(renderOrderCard).join('');
  } catch {
    container.innerHTML = '<div class="text-center py-12 text-red-500">Serverga ulanib bo\'lmadi.</div>';
  }
}

function renderOrderCard(order) {
  const badgeClass = STATUS_BADGES[order.status] || 'bg-slate-100 text-slate-700';

  const itemsHtml = (order.items || [])
    .map(
      (oi) => `
      <li class="flex items-center justify-between text-sm py-1.5 border-b border-slate-100 last:border-0">
        <span>
          <strong class="text-slate-800">${TechHubAPI.escapeHtml(oi.item_name)}</strong>
          <span class="text-slate-400 text-xs">(${oi.quantity} dona)</span>
        </span>
        <span class="font-semibold text-slate-700">${TechHubAPI.formatPrice(oi.subtotal)}</span>
      </li>
    `
    )
    .join('');

  const attachmentHtml = order.attachment
    ? `<a href="${TechHubAPI.escapeHtml(order.attachment)}" target="_blank" class="inline-flex items-center gap-1 text-xs font-semibold text-blue-600 hover:underline mt-2">Ilova rasmni ko'rish &rarr;</a>`
    : '';

  let actionButtons = `
    <button onclick="handleDownloadPdf(${order.id})" class="px-3.5 py-2 rounded-xl bg-blue-50 text-blue-700 text-xs font-semibold hover:bg-blue-100 transition">
      PDF chekni yuklab olish
    </button>
  `;

  if (currentUser.role === 'client' && order.status === 'new') {
    actionButtons += `
      <button onclick="handleCancelOrder(${order.id})" class="px-3.5 py-2 rounded-xl bg-red-50 text-red-600 text-xs font-semibold hover:bg-red-100 transition">
        Bekor qilish
      </button>
    `;
  }

  if (currentUser.role === 'specialist' && order.status !== 'cancelled' && order.status !== 'completed') {
    actionButtons += `
      <button onclick="handleUpdateOrder(${order.id}, { status: 'in_progress' })" class="px-3.5 py-2 rounded-xl bg-amber-500 text-white text-xs font-semibold hover:bg-amber-600 transition">
        Jarayonga olish
      </button>
      <button onclick="handleUpdateOrder(${order.id}, { status: 'completed' })" class="px-3.5 py-2 rounded-xl bg-emerald-600 text-white text-xs font-semibold hover:bg-emerald-700 transition">
        Yakunlash
      </button>
    `;
  }

  let staffControlHtml = '';
  if (isStaff()) {
    const specOptions = specialistsList
      .map(
        (sp) =>
          `<option value="${sp.id}" ${order.specialist === sp.id ? 'selected' : ''}>${TechHubAPI.escapeHtml(sp.full_name || sp.phone_number)}</option>`
      )
      .join('');

    staffControlHtml = `
      <div class="mt-4 pt-4 border-t border-slate-200 flex flex-col sm:flex-row sm:flex-wrap sm:items-center gap-2 [&>select]:w-full sm:[&>select]:w-auto">
        <select id="spec-select-${order.id}" class="px-3 py-1.5 rounded-lg border border-slate-300 text-xs bg-white">
          <option value="">Usta biriktirilmagan</option>
          ${specOptions}
        </select>
        <select id="status-select-${order.id}" class="px-3 py-1.5 rounded-lg border border-slate-300 text-xs bg-white">
          <option value="new" ${order.status === 'new' ? 'selected' : ''}>Yangi</option>
          <option value="confirmed" ${order.status === 'confirmed' ? 'selected' : ''}>Tasdiqlangan</option>
          <option value="in_progress" ${order.status === 'in_progress' ? 'selected' : ''}>Jarayonda</option>
          <option value="completed" ${order.status === 'completed' ? 'selected' : ''}>Yakunlangan</option>
          <option value="cancelled" ${order.status === 'cancelled' ? 'selected' : ''}>Bekor qilingan</option>
        </select>
        <button onclick="handleStaffSave(${order.id})" class="px-3.5 py-1.5 rounded-lg bg-slate-900 text-white text-xs font-semibold hover:bg-slate-800 transition">
          Saqlash
        </button>
      </div>
    `;
  }

  return `
    <div class="bg-white rounded-2xl border border-slate-200 shadow-sm p-4 sm:p-5">
      <div class="flex flex-wrap items-start justify-between gap-3 pb-4 border-b border-slate-100">
        <div class="min-w-0">

          <div class="flex items-center gap-2.5">
            <h3 class="text-lg font-extrabold text-slate-900">Buyurtma #${order.id}</h3>
            <span class="px-3 py-1 rounded-full text-xs font-bold ${badgeClass}">
              ${TechHubAPI.escapeHtml(order.status_display)}
            </span>
          </div>
          <p class="text-xs text-slate-500 mt-1">
            Sana: ${TechHubAPI.formatDate(order.created_at)} | Mijoz: ${TechHubAPI.escapeHtml(order.client_name || order.client_phone)} (${TechHubAPI.escapeHtml(order.client_phone)})
          </p>
        </div>
        <div class="sm:text-right">
          <div class="text-xs text-slate-400">Umumiy summa</div>
          <div class="text-xl font-extrabold text-blue-700">${TechHubAPI.formatPrice(order.total_price)}</div>
        </div>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-4 py-4">
        <div class="text-xs text-slate-600 space-y-1.5">
          <p><strong class="text-slate-800">Manzil:</strong> ${TechHubAPI.escapeHtml(order.address)}</p>
          <p><strong class="text-slate-800">Biriktirilgan usta:</strong> ${TechHubAPI.escapeHtml(order.specialist_name || 'Hali biriktirilmagan')}</p>
          <p><strong class="text-slate-800">Belgilangan vaqt:</strong> ${TechHubAPI.formatDate(order.scheduled_at)}</p>
          ${order.comment ? `<p><strong class="text-slate-800">Izoh:</strong> ${TechHubAPI.escapeHtml(order.comment)}</p>` : ''}
          ${attachmentHtml}
        </div>

        <div class="bg-slate-50 rounded-xl p-3">
          <div class="text-xs font-bold text-slate-500 uppercase mb-2">Tarkibi</div>
          <ul>${itemsHtml}</ul>
        </div>
      </div>

      <div class="flex flex-wrap items-center gap-2 pt-2">
        ${actionButtons}
      </div>

      ${staffControlHtml}
    </div>
  `;
}

async function handleDownloadPdf(orderId) {
  try {
    await TechHubAPI.downloadReceipt(orderId);
    TechHubAPI.showToast(`Buyurtma #${orderId} PDF cheki yuklab olindi.`);
  } catch (err) {
    TechHubAPI.showToast(err.message, 'error');
  }
}

async function handleCancelOrder(orderId) {
  if (!confirm(`Buyurtma #${orderId} ni bekor qilmoqchimisiz?`)) return;

  const res = await TechHubAPI.request(`/orders/${orderId}/cancel/`, { method: 'POST' });
  if (!res.ok) {
    const msg = await TechHubAPI.extractErrorMessage(res);
    TechHubAPI.showToast(msg, 'error');
    return;
  }
  TechHubAPI.showToast(`Buyurtma #${orderId} bekor qilindi.`);
  loadOrders();
}

async function handleUpdateOrder(orderId, payload) {
  const res = await TechHubAPI.request(`/orders/${orderId}/`, {
    method: 'PATCH',
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const msg = await TechHubAPI.extractErrorMessage(res);
    TechHubAPI.showToast(msg, 'error');
    return;
  }
  TechHubAPI.showToast(`Buyurtma #${orderId} yangilandi.`);
  loadOrders();
}

async function handleStaffSave(orderId) {
  const specVal = document.getElementById(`spec-select-${orderId}`).value;
  const statusVal = document.getElementById(`status-select-${orderId}`).value;
  await handleUpdateOrder(orderId, {
    specialist: specVal ? Number(specVal) : null,
    status: statusVal,
  });
}
