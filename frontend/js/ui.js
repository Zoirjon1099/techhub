/**
 * TechHub umumiy UI: ikonkalar, qurilma illyustratsiyalari, 3D telefon, buyurtma yo'li.
 * api.js dan keyin, sahifa skriptidan oldin ulanadi.
 */
const UI = {
  calm: window.matchMedia('(prefers-reduced-motion: reduce)').matches,

  // --- Chiziqli ikonkalar ---
  icon(name) {
    const paths = {
      cart: '<path d="M3 4h2.2l2.3 11.2a1.6 1.6 0 0 0 1.6 1.3h7.9a1.6 1.6 0 0 0 1.6-1.2L20.5 8H6"/><circle cx="9.6" cy="20" r="1.3"/><circle cx="16.8" cy="20" r="1.3"/>',
      user: '<circle cx="12" cy="8" r="4"/><path d="M4.5 20.5c1-4 4-5.8 7.5-5.8s6.500 1.800 7.500 5.800"/>',
      close: '<path d="m5 5 14 14M19 5 5 19"/>',
      search: '<circle cx="10.500" cy="10.500" r="6.500"/><path d="m15.500 15.500 5 5"/>',
      photo: '<rect x="3" y="5" width="18" height="14" rx="3"/><circle cx="8.500" cy="10" r="1.600"/><path d="m4 17.500 5-4.500 3.500 3 3.500-4 5 5"/>',
      send: '<path d="M4 12h15M13 6l6 6-6 6"/>',
      check: '<path d="m5 12.500 4.500 4.500L19 7.500"/>',
      tool: '<path d="M14.500 6.500a4.500 4.500 0 0 1 5.600-1.200l-3 3 .6 2 2 .6 3-3a4.500 4.500 0 0 1-6 5.800L9.500 20.900a2.100 2.100 0 0 1-3-3l7.200-7.200a4.500 4.500 0 0 1 .8-4.200Z" transform="translate(-1.500 -.5)"/>',
      flag: '<path d="M6 21V4M6 5c4-2.500 7 2 12 0v9c-5 2-8-2.500-12 0"/>',
      file: '<path d="M6 3h8l5 5v13H6ZM14 3v5h5M9.500 13h6M9.500 17h6"/>',
      refresh: '<path d="M20 11a8 8 0 0 0-14.500-3.500L4 9M4 4v5h5M4 13a8 8 0 0 0 14.500 3.500L20 15M20 20v-5h-5"/>',
      ban: '<circle cx="12" cy="12" r="8.500"/><path d="m6.200 6.200 11.600 11.600"/>',
      eye: '<path d="M2.500 12S6 5.500 12 5.500 21.500 12 21.500 12 18 18.500 12 18.500 2.500 12 2.500 12Z"/><circle cx="12" cy="12" r="2.800"/><path class="slash" d="m3.500 3.500 17 17"/>',
    };
    return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths[name]}</svg>`;
  },

  // --- Qurilma illyustratsiyalari (rasm yo'q yoki yuklanmagan holat uchun) ---
  kindOf(item) {
    if (item.item_type === 'service') return 'tool';
    const t = `${item.category_name || ''} ${item.name || ''}`.toLowerCase();
    if (/protsessor|videokarta/.test(t)) return 'chip';
    if (/sichqoncha|mouse/.test(t)) return 'mouse';
    if (/klaviatura|keyboard/.test(t)) return 'keyboard';
    if (/konsol|playstation|nintendo|xbox/.test(t)) return 'gamepad';
    if (/internet|router/.test(t)) return 'router';
    if (/kolonka|karnay|speaker/.test(t)) return 'speaker';
    if (/ipad|planshet|tablet|galaxy tab/.test(t)) return 'tablet';
    if (/quloq|naushnik|air ?po[dt]|buds|headphone|earphone/.test(t)) return 'buds';
    if (/soat|watch|band\b/.test(t)) return 'watch';
    if (/power ?bank|zaryad|adapter|quvvat/.test(t)) return 'power';
    if (/noutbuk|laptop|macbook|notebook|kompyuter/.test(t)) return 'laptop';
    if (/telefon|smartfon|phone|samsung|honor|redmi|xiaomi|galaxy|poco/.test(t)) return 'phone';
    if (/ta.?mir|servis|xizmat/.test(t)) return 'tool';
    return 'box';
  },

  art(kind) {
    const I = '#0b2322', M = '#00625b', L = '#b9dcd7', C = '#f27b3a', W = '#fff', D = '#b4501b';
    const body = {
      phone: `<rect x="62" y="20" width="62" height="122" rx="13" fill="${D}"/><g class="a"><rect x="38" y="14" width="64" height="126" rx="14" fill="${I}"/><rect x="43" y="19" width="54" height="116" rx="10" fill="${M}"/><path d="M43 98c18-16 36 8 54-12v39a10 10 0 0 1-10 10H53a10 10 0 0 1-10-10Z" fill="${C}"/><path d="M43 84c18-14 36 10 54-10v14c-18 20-36-4-54 12Z" fill="${L}"/><rect x="60" y="24" width="20" height="5.500" rx="2.700" fill="${I}"/></g>`,
      tablet: `<rect x="30" y="32" width="112" height="100" rx="13" fill="${D}"/><g class="a"><rect x="18" y="24" width="116" height="102" rx="13" fill="${I}"/><rect x="25" y="31" width="102" height="88" rx="7" fill="${M}"/><circle cx="98" cy="58" r="13" fill="${C}"/><path d="M25 100 55 68l22 22 14-12 36 34a7 7 0 0 1-7 7H32a7 7 0 0 1-7-7Z" fill="${L}"/></g>`,
      watch: `<path d="M58 12h44l5 38H53ZM53 110h54l-5 38H58Z" fill="${C}"/><path d="M58 12h44l1.500 11h-47ZM56.500 137h47L102 148H58Z" fill="${D}"/><g class="a"><rect x="108" y="70" width="9" height="20" rx="4" fill="${M}"/><rect x="44" y="42" width="72" height="76" rx="21" fill="${I}"/><rect x="51" y="49" width="58" height="62" rx="15" fill="${M}"/><path d="M80 62v20l13 9" fill="none" stroke="${W}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/></g>`,
      buds: `<path d="M34 92h92v22a28 28 0 0 1-28 28H62a28 28 0 0 1-28-28Z" fill="${W}"/><path d="M34 92h92v9H34Z" fill="${L}"/><circle cx="80" cy="118" r="4" fill="${C}"/><g class="a"><path d="M42 34a17 17 0 0 1 34 0v46a7 7 0 0 1-14 0V51a17 17 0 0 1-20-17Z" fill="${I}"/><circle cx="55" cy="34" r="7" fill="${C}"/><path d="M118 34a17 17 0 0 0-34 0v46a7 7 0 0 0 14 0V51a17 17 0 0 0 20-17Z" fill="${M}"/><circle cx="105" cy="34" r="7" fill="${C}"/></g>`,
      power: `<path d="M100 40c32-10 40 24 22 34s-14 30 8 36" fill="none" stroke="${C}" stroke-width="7" stroke-linecap="round"/><rect x="122" y="101" width="21" height="17" rx="4" fill="${D}"/><g class="a"><rect x="34" y="26" width="70" height="116" rx="15" fill="${I}"/><rect x="43" y="37" width="52" height="26" rx="7" fill="${M}"/><path d="M50 50h8M63 50h8M76 50h8" stroke="${L}" stroke-width="7" stroke-linecap="round"/><path d="M73 74 55 103h13l-4 22 19-30H70Z" fill="${C}"/></g>`,
      laptop: `<g class="a"><rect x="30" y="30" width="100" height="72" rx="9" fill="${I}"/><rect x="37" y="37" width="86" height="58" rx="4" fill="${M}"/><path d="M37 80c22-22 44 12 86-18v29a4 4 0 0 1-4 4H41a4 4 0 0 1-4-4Z" fill="${C}"/></g><path d="M16 106h128v5a13 13 0 0 1-13 13H29a13 13 0 0 1-13-13Z" fill="${L}"/><path d="M62 106h36a6 6 0 0 1-6 6H68a6 6 0 0 1-6-6Z" fill="${I}"/>`,
      tool: `<rect x="60" y="22" width="64" height="120" rx="14" fill="${I}"/><rect x="66" y="28" width="52" height="108" rx="9" fill="${M}"/><path d="m92 28-9 30 17 16-21 26 9 36" fill="none" stroke="${L}" stroke-width="3.500" stroke-linejoin="round"/><g class="a"><path d="m26 132 44-44 10 10-44 44a7 7 0 0 1-10-10Z" fill="${C}"/><path d="m70 88 30-30 10 10-30 30Z" fill="${L}"/><path d="m100 58 10-12 12 12-12 10Z" fill="${W}"/></g>`,
      speaker: `<rect x="60" y="20" width="66" height="122" rx="18" fill="${D}"/><g class="a"><rect x="36" y="14" width="76" height="126" rx="18" fill="${I}"/><circle cx="74" cy="92" r="29" fill="${M}"/><circle cx="74" cy="92" r="14" fill="${C}"/><circle cx="74" cy="40" r="13" fill="${L}"/><circle cx="74" cy="40" r="5" fill="${I}"/></g>`,
      mouse: `<path d="M83 32c0-18 34-4 34-24" fill="none" stroke="${C}" stroke-width="7" stroke-linecap="round"/><g class="a"><rect x="44" y="30" width="78" height="116" rx="39" fill="${I}"/><path d="M44 80V69a39 39 0 0 1 36-38.900V80Z" fill="${M}"/><rect x="76" y="46" width="14" height="28" rx="7" fill="${C}"/><path d="M64 118c10 12 28 12 38 0" fill="none" stroke="${L}" stroke-width="6" stroke-linecap="round"/></g>`,
      keyboard: `<rect x="24" y="60" width="128" height="68" rx="13" fill="${D}"/><g class="a"><rect x="10" y="44" width="136" height="72" rx="13" fill="${I}"/><path d="M28 62h100M28 80h100" fill="none" stroke="${L}" stroke-width="10" stroke-dasharray="10 8"/><path d="M28 98h12M118 98h12" fill="none" stroke="${M}" stroke-width="10"/><path d="M50 98h58" fill="none" stroke="${C}" stroke-width="10"/></g>`,
      gamepad: `<path d="M80 46V30c0-10 24-4 24-18" fill="none" stroke="${C}" stroke-width="7" stroke-linecap="round"/><g class="a"><path d="M48 44h64a37 37 0 0 1 36 30l7 38a19 19 0 0 1-34 14l-13-18H52l-13 18a19 19 0 0 1-34-14l7-38a37 37 0 0 1 36-30Z" fill="${I}"/><path d="M52 64v26M39 77h26" stroke="${L}" stroke-width="10" stroke-linecap="round"/><circle cx="103" cy="84" r="8" fill="${C}"/><circle cx="119" cy="69" r="8" fill="${M}"/></g>`,
      router: `<path d="M42 92V36M118 92V36" stroke="${I}" stroke-width="9" stroke-linecap="round"/><path d="M59 50a30 30 0 0 1 42 0M69 63a16 16 0 0 1 22 0" fill="none" stroke="${C}" stroke-width="7" stroke-linecap="round"/><g class="a"><rect x="14" y="84" width="132" height="46" rx="14" fill="${M}"/><path d="M36 107h1M54 107h1M72 107h1" stroke="${L}" stroke-width="10" stroke-linecap="round"/><circle cx="122" cy="107" r="7" fill="${C}"/></g>`,
      chip: `<path d="M54 16v128M80 16v128M106 16v128M16 54h128M16 80h128M16 106h128" stroke="${C}" stroke-width="8" stroke-linecap="round"/><g class="a"><rect x="30" y="30" width="100" height="100" rx="15" fill="${I}"/><rect x="48" y="48" width="64" height="64" rx="8" fill="${M}"/><path d="M60 98h24" stroke="${L}" stroke-width="7" stroke-linecap="round"/></g>`,
      box: `<path d="m22 56 58 26v62l-58-26Z" fill="${C}"/><path d="m138 56-58 26v62l58-26Z" fill="${D}"/><g class="a"><path d="m80 28 58 26-58 26-58-26Z" fill="${I}"/><path d="m80 28 18 8-58 26-18-8Z" fill="${M}"/></g>`,
    };
    return `<svg viewBox="0 0 160 160" aria-hidden="true">${body[kind] || body.box}</svg>`;
  },

  // Rasm bo'lsa rasm, yo'q bo'lsa illyustratsiya. Yuklanmagan rasm ham illyustratsiyaga almashadi.
  shot(item) {
    const kind = this.kindOf(item);
    const inner = item.image
      ? `<img src="${TechHubAPI.escapeHtml(item.image)}" alt="" loading="lazy" decoding="async" data-kind="${kind}">`
      : this.art(kind);
    return `<span class="shot">${inner}</span>`;
  },

  empty(kind, title, text, action = '') {
    return `<div class="empty">${this.art(kind)}<b>${title}</b><p>${text}</p>${action}</div>`;
  },

  // --- Buyurtma yo'li: 4 bosqich (backend statuslari bilan bir xil) ---
  stages: [
    { key: 'new', label: 'Yangi', icon: 'send' },
    { key: 'confirmed', label: 'Tasdiqlangan', icon: 'check' },
    { key: 'in_progress', label: 'Jarayonda', icon: 'tool' },
    { key: 'completed', label: 'Yakunlangan', icon: 'flag' },
  ],

  track(status) {
    const at = this.stages.findIndex((s) => s.key === status);
    if (at < 0) return `<p class="void">${this.icon('ban')} Buyurtma bekor qilingan</p>`;
    const steps = this.stages
      .map((s, i) => {
        const cls = i < at ? 'past' : i === at ? `on${at < 3 ? ' live' : ''}` : '';
        return `<li style="--n:${i}" data-cls="${cls}"${i === at ? ' aria-current="step"' : ''}><span class="node">${this.icon(s.icon)}</span>${s.label}</li>`;
      })
      .join('');
    return `<ol class="track" data-p="${at / 3}">${steps}</ol>`;
  },

  // Ekranga kirganda yo'l to'ladi
  playTracks(root) {
    const run = (el) => {
      el.style.setProperty('--p', el.dataset.p);
      el.querySelectorAll('[data-cls]').forEach((li) => { li.className = li.dataset.cls; });
    };
    const io = new IntersectionObserver((list) => {
      list.forEach((e) => { if (e.isIntersecting) { run(e.target); io.unobserve(e.target); } });
    }, { threshold: 0.25 });
    root.querySelectorAll('.track').forEach((el) => io.observe(el));
  },

  // --- Tasdiq oynasi (brauzerning confirm() o'rniga) ---
  ask({ title, text, yes, no = 'Yo‘q, qolsin' }) {
    return new Promise((resolve) => {
      const d = document.createElement('dialog');
      d.className = 'ask';
      d.innerHTML = `<form method="dialog"><h2>${title}</h2><p>${text}</p><div class="ask__row"><button class="btn btn--soft" value="no">${no}</button><button class="btn btn--danger" value="yes">${yes}</button></div></form>`;
      document.body.append(d);
      d.addEventListener('close', () => {
        resolve(d.returnValue === 'yes');
        setTimeout(() => d.remove(), 400);
      });
      d.showModal();
    });
  },

  // Tashqariga bosilganda dialog yopiladi
  closeOnBackdrop(dialog) {
    dialog.addEventListener('click', (e) => { if (e.target === dialog) dialog.close(); });
  },

  // Narx sanalib o'zgaradi
  countTo(el, to) {
    const from = Number(el.dataset.v || 0);
    el.dataset.v = to;
    if (this.calm || from === to) { el.textContent = TechHubAPI.formatPrice(to); return; }
    const t0 = performance.now();
    const tick = (t) => {
      if (Number(el.dataset.v) !== to) return;
      const k = Math.min(1, (t - t0) / 450);
      el.textContent = TechHubAPI.formatPrice(from + (to - from) * (1 - (1 - k) ** 3));
      if (k < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  },

  // --- Qismlarga ajraladigan 3D telefon ---
  deviceMarkup() {
    const screw = (sx, sy, dx, dy) =>
      `<svg class="screw" style="--sx0:${sx}px;--sy0:${sy}px;--dx:${dx}px;--dy:${dy}px" viewBox="0 0 22 22"><circle cx="11" cy="11" r="10" fill="#dfeae7"/><circle cx="11" cy="11" r="7" fill="#b3c8c3"/><path d="M11 6v10M6.700 8.500l8.600 5M15.300 8.500l-8.600 5" stroke="#3d5a56" stroke-width="2"/></svg>`;
    const tag = (name, text) => `<span class="tag"><span><b>${name}</b><small>${text}</small></span></span>`;
    return `
      <div class="device">
        <div class="device__shadow"></div>
        ${screw(24, 24, -78, 20)}${screw(206, 24, 62, -46)}${screw(24, 446, -74, -40)}${screw(206, 446, -60, 74)}
        <div class="layer layer--back"><div class="layer__body"></div>
          <svg viewBox="0 0 230 470"><rect x="18" y="18" width="92" height="104" rx="28" fill="#d8662a"/><circle cx="46" cy="48" r="19" fill="#0b2322"/><circle cx="46" cy="48" r="8" fill="#2b817a"/><circle cx="46" cy="93" r="19" fill="#0b2322"/><circle cx="46" cy="93" r="8" fill="#2b817a"/><circle cx="88" cy="70" r="9" fill="#ffe0c9"/></svg>
          ${tag('Korpus', 'darz ketgan yoki egilgan')}
        </div>
        <div class="layer layer--power"><div class="layer__body"></div>
          <svg viewBox="0 0 230 470"><rect x="10" y="10" width="210" height="450" rx="30" fill="none" stroke="#2b817a" stroke-width="3"/><rect x="30" y="130" width="170" height="212" rx="16" fill="#eef5f3"/><g class="ring" fill="none" stroke="#f27b3a" stroke-width="4"><circle cx="115" cy="236" r="62"/><circle cx="115" cy="236" r="52"/><circle cx="115" cy="236" r="42"/></g><path d="M121 208 98 242h15l-6 24 25-35h-16Z" fill="#0b2322"/><rect x="30" y="362" width="170" height="78" rx="14" fill="#23504c"/><g stroke="#0b2322" stroke-width="6" stroke-linecap="round"><path d="M52 384h126M52 401h126M52 418h126"/></g></svg>
          ${tag('Batareya', 'tez tugaydi, shishgan')}
        </div>
        <div class="layer layer--board"><div class="layer__body"></div>
          <svg viewBox="0 0 230 470" fill="none"><g stroke="#8fc3b3" stroke-width="5"><path d="M60 160v60h50v90h-40v90"/><path d="M96 160v34h60v130h24v70"/><path d="M160 160v24h34v110"/><path d="M40 160v180h24v60"/><path d="M128 160v46"/></g><g stroke="#f27b3a" stroke-width="5" stroke-linecap="round"><path class="trace" d="M60 160v60h50v90h-40v90"/><path class="trace" d="M96 160v34h60v130h24v70"/><path class="trace" d="M160 160v24h34v110"/><path class="trace" d="M40 160v180h24v60"/></g><rect x="22" y="24" width="186" height="138" rx="16" fill="#00625b"/><rect x="38" y="42" width="66" height="66" rx="7" fill="#0b2322"/><rect x="49" y="53" width="44" height="44" rx="4" fill="#14433f"/><rect x="118" y="42" width="74" height="38" rx="6" fill="#0b2322"/><rect x="118" y="92" width="34" height="50" rx="5" fill="#b9dcd7"/><rect x="162" y="92" width="30" height="22" rx="4" fill="#f27b3a"/><rect x="162" y="122" width="30" height="20" rx="4" fill="#0b2322"/><path d="M40 122h62M40 134h44" stroke="#8fc3b3" stroke-width="5" stroke-linecap="round"/><rect x="34" y="398" width="162" height="46" rx="12" fill="#00625b"/><rect x="88" y="410" width="54" height="22" rx="8" fill="#0b2322"/><circle cx="56" cy="421" r="8" fill="#f27b3a"/><circle cx="174" cy="421" r="8" fill="#f27b3a"/></svg>
          ${tag('Plata', 'yoqilmaydi, zaryad olmaydi')}
        </div>
        <div class="layer layer--screen"><div class="layer__body"></div>
          <svg class="lit" viewBox="0 0 230 470"><rect width="230" height="470" rx="38" fill="#0b2322"/><rect x="9" y="9" width="212" height="452" rx="30" fill="#00746b"/><path d="M9 330c70-60 140 34 212-40v141a30 30 0 0 1-30 30H39a30 30 0 0 1-30-30Z" fill="#f27b3a"/><path d="M9 286c70-56 140 38 212-36v42c-72 74-142-20-212 40Z" fill="#b9dcd7"/><rect x="82" y="22" width="66" height="18" rx="9" fill="#0b2322"/><circle cx="115" cy="150" r="46" fill="#fff"/><path d="m94 151 15 15 28-31" fill="none" stroke="#00625b" stroke-width="11" stroke-linecap="round" stroke-linejoin="round"/></svg>
          ${tag('Ekran', 'singan, sensori ishlamaydi')}
        </div>
      </div>`;
  },

  /**
   * Telefonni sahnaga qo'yadi. Prujina fizikasi bilan harakatlanadi, tinchiganda sikl to'xtaydi.
   * pose: {k, rx, rz, x, y}; aim(next): yangi maqsad ({s, rx, rz}).
   */
  mountDevice(stage, pose) {
    stage.classList.add('device-stage');
    stage.innerHTML = this.deviceMarkup();
    const val = { s: 0, rx: 46, rz: -20 };
    const vel = { s: 0, rx: 0, rz: 0 };
    const goal = { s: 1, rx: 56, rz: -36 };
    let raf = 0;
    let last = 0;

    const place = (p) => {
      if (p.k) stage.style.setProperty('--k', p.k);
      if (p.x !== undefined) stage.style.setProperty('--x', p.x);
      if (p.y !== undefined) stage.style.setProperty('--y', p.y);
    };
    const paint = () => {
      stage.style.setProperty('--spread', Math.max(0, val.s).toFixed(4));
      stage.style.setProperty('--rx', `${val.rx.toFixed(2)}deg`);
      stage.style.setProperty('--rz', `${val.rz.toFixed(2)}deg`);
    };
    const step = (now) => {
      let dt = Math.min(64, now - last);
      last = now;
      let busy = false;
      while (dt > 0) {
        for (const key of ['s', 'rx', 'rz']) {
          vel[key] = (vel[key] + (goal[key] - val[key]) * 0.028) * 0.86;
          val[key] += vel[key];
        }
        dt -= 16.7;
      }
      for (const key of ['s', 'rx', 'rz']) {
        const eps = key === 's' ? 0.0006 : 0.02;
        if (Math.abs(goal[key] - val[key]) > eps || Math.abs(vel[key]) > eps) busy = true;
      }
      paint();
      raf = busy ? requestAnimationFrame(step) : 0;
    };
    const aim = (next) => {
      Object.assign(goal, next);
      if (this.calm) { Object.assign(val, goal); paint(); return; }
      if (!raf) { last = performance.now(); raf = requestAnimationFrame(step); }
    };

    place(pose);
    if (pose.rz !== undefined) val.rz = pose.rz + 16;
    paint();
    return { aim, place };
  },
};

// Yuklanmagan rasmni illyustratsiyaga almashtirish (hamma sahifada)
document.addEventListener('error', (e) => {
  const img = e.target;
  if (img instanceof HTMLImageElement && img.dataset.kind) {
    img.insertAdjacentHTML('afterend', UI.art(img.dataset.kind));
    img.remove();
  }
}, true);
