/**
 * FTBS Shared UI helpers: theme toggle, toasts, modals, escaping, badges, header/footer.
 */
window.FTBS = window.FTBS || {};

(function () {
  function escapeHtml(str) {
    if (str === null || str === undefined) return '';
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
  }

  function formatCurrency(amount) {
    const num = Number(amount || 0);
    return `₹${num.toLocaleString('en-IN', { minimumFractionDigits: 0, maximumFractionDigits: 2 })}`;
  }

  function statusBadge(status) {
    const s = String(status || '').toLowerCase();
    let cls = 'badge-muted';
    if (['verified', 'confirmed', 'completed', 'paid', 'resolved', 'visible', 'available'].includes(s)) {
      cls = 'badge-success';
    } else if (['pending', 'rescheduled', 'in progress'].includes(s)) {
      cls = 'badge-warning';
    } else if (['cancelled', 'rejected', 'failed', 'hidden', 'dismissed', 'booked'].includes(s)) {
      cls = 'badge-danger';
    } else if (s === 'open') {
      cls = 'badge-info';
    }
    return `<span class="badge ${cls}">${escapeHtml(status)}</span>`;
  }

  function modeBadge(mode) {
    if (mode === 'Online') return `<span class="badge badge-info">Online</span>`;
    if (mode === 'In-person') return `<span class="badge badge-coral">In-person</span>`;
    return `<span class="badge badge-lime">Online & In-person</span>`;
  }

  function renderStars(rating) {
    const r = Math.round(Number(rating || 0));
    return '★'.repeat(Math.max(0, Math.min(5, r))) + '☆'.repeat(Math.max(0, 5 - r));
  }

  function initTheme() {
    const saved = localStorage.getItem('ftbs_theme') || 'dark';
    document.documentElement.setAttribute('data-theme', saved);
  }

  function toggleTheme() {
    const current = document.documentElement.getAttribute('data-theme') || 'dark';
    const next = current === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', next);
    localStorage.setItem('ftbs_theme', next);
    const btn = document.getElementById('themeToggleBtn');
    if (btn) btn.textContent = next === 'dark' ? '☀ Light' : '🌙 Dark';
  }

  function toast(message, type = 'info') {
    let container = document.getElementById('toastContainer');
    if (!container) {
      container = document.createElement('div');
      container.id = 'toastContainer';
      container.className = 'toast-container';
      document.body.appendChild(container);
    }
    const el = document.createElement('div');
    el.className = `toast ${type}`;
    el.textContent = message;
    container.appendChild(el);
    setTimeout(() => el.remove(), 4200);
  }

  function confirmModal({ title, message, confirmText = 'Confirm', confirmClass = 'btn-primary' }) {
    return new Promise((resolve) => {
      let backdrop = document.getElementById('ftbsConfirmModal');
      if (!backdrop) {
        backdrop = document.createElement('div');
        backdrop.id = 'ftbsConfirmModal';
        backdrop.className = 'modal-backdrop';
        backdrop.innerHTML = `
          <div class="modal-dialog" role="dialog" aria-modal="true" aria-labelledby="modalTitle">
            <h3 id="modalTitle" style="margin-bottom:0.5rem;"></h3>
            <p id="modalMessage" style="color:var(--text-secondary);margin-bottom:1.25rem;"></p>
            <div style="display:flex;justify-content:flex-end;gap:0.65rem;">
              <button type="button" class="btn btn-secondary" id="modalCancelBtn">Cancel</button>
              <button type="button" class="btn" id="modalOkBtn"></button>
            </div>
          </div>`;
        document.body.appendChild(backdrop);
      }
      backdrop.querySelector('#modalTitle').textContent = title;
      backdrop.querySelector('#modalMessage').textContent = message;
      const okBtn = backdrop.querySelector('#modalOkBtn');
      const cancelBtn = backdrop.querySelector('#modalCancelBtn');
      okBtn.className = `btn ${confirmClass}`;
      okBtn.textContent = confirmText;

      const close = (val) => {
        backdrop.classList.remove('open');
        okBtn.onclick = null;
        cancelBtn.onclick = null;
        resolve(val);
      };
      okBtn.onclick = () => close(true);
      cancelBtn.onclick = () => close(false);
      backdrop.classList.add('open');
    });
  }

  function trainerCardHtml(t) {
    const img = escapeHtml(t.photo_url || '/assets/default-avatar.svg');
    const slots = Number(t.slots_this_week || 0);
    const slotText = slots > 0 ? `${slots} slot${slots === 1 ? '' : 's'} this week` : 'Check upcoming slots';
    const ratingVal = Number(t.rating_avg || 0).toFixed(1);
    const revCount = Number(t.review_count || 0);

    return `
      <article class="trainer-card">
        <div class="trainer-photo-wrap">
          <img class="trainer-photo" src="${img}" alt="${escapeHtml(t.name)}" onerror="this.src='/assets/default-avatar.svg'">
          <div class="trainer-badges-top">
            <span class="badge badge-dark">${escapeHtml(t.specialization)}</span>
            ${modeBadge(t.training_mode)}
          </div>
        </div>
        <div class="trainer-body">
          <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:0.5rem;">
            <h3 class="trainer-name">${escapeHtml(t.name)}</h3>
            <span class="badge badge-success" title="Admin Verified">✓ Verified</span>
          </div>
          <div class="trainer-meta">${escapeHtml(t.qualifications)}</div>
          <div class="trainer-meta">
            <strong>${Number(t.experience_years)} yrs exp</strong> • ${escapeHtml(t.location || 'India')}
          </div>
          <div class="trainer-meta" style="display:flex;justify-content:space-between;align-items:center;">
            <span><strong style="color:var(--accent-amber);">★ ${ratingVal}</strong> (${revCount} review${revCount === 1 ? '' : 's'})</span>
            <span class="badge badge-info">${escapeHtml(slotText)}</span>
          </div>
          <div class="trainer-stats-row">
            <div>
              <span class="trainer-fee">${formatCurrency(t.session_fee)}</span>
              <span class="trainer-meta">/ session</span>
            </div>
          </div>
          <div class="trainer-actions">
            <a class="btn btn-outline btn-sm" href="/pages/trainer-detail.html?id=${t.id}">View Profile</a>
            <a class="btn btn-primary btn-sm" href="/pages/booking.html?trainer_id=${t.id}">Book Session</a>
          </div>
        </div>
      </article>
    `;
  }

  function renderFooter() {
    const target = document.getElementById('siteFooter');
    if (!target) return;
    target.innerHTML = `
      <footer class="footer">
        <div class="container" style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:1.5rem;">
          <div>
            <div class="brand" style="margin-bottom:0.5rem;">
              <span class="brand-mark">FT</span>
              <span>FTBS</span>
            </div>
            <p style="margin:0;max-width:360px;">Fitness Trainer Booking System — College Mini-Project featuring verified trainers, atomic slot booking, simulated payments, and analytics.</p>
          </div>
          <div style="display:flex;gap:2.5rem;flex-wrap:wrap;">
            <div>
              <strong style="color:var(--text-primary);">Explore</strong><br>
              <a href="/pages/trainers.html">Find Trainers</a><br>
              <a href="/pages/register.html">User Sign Up</a><br>
              <a href="/pages/trainer-register.html">Become a Trainer</a>
            </div>
            <div>
              <strong style="color:var(--text-primary);">System Notes</strong><br>
              <span>Simulated Payments Only</span><br>
              <span>Simulated Email/Phone Reset</span><br>
              <span>Simulated 24h Reminders</span>
            </div>
          </div>
        </div>
      </footer>
    `;
  }

  initTheme();

  window.FTBS.ui = {
    escapeHtml,
    formatCurrency,
    statusBadge,
    modeBadge,
    renderStars,
    toggleTheme,
    toast,
    confirmModal,
    trainerCardHtml,
    renderFooter,
  };
})();
