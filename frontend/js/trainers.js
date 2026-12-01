/**
 * Trainer search, filter, sort, and trainer profile detail controllers.
 */
document.addEventListener('DOMContentLoaded', async () => {
  await window.FTBS.auth.initNavbar();
  const page = document.body.getAttribute('data-page');

  if (page === 'trainers') {
    const params = new URLSearchParams(window.location.search);
    const qEl = document.getElementById('filterQuery');
    const specEl = document.getElementById('filterSpec');
    const modeEl = document.getElementById('filterMode');
    const minFeeEl = document.getElementById('filterMinFee');
    const maxFeeEl = document.getElementById('filterMaxFee');
    const expEl = document.getElementById('filterExp');
    const dateEl = document.getElementById('filterDate');
    const sortEl = document.getElementById('filterSort');

    qEl.value = params.get('q') || '';
    specEl.value = params.get('specialization') || '';
    modeEl.value = params.get('training_mode') || '';
    minFeeEl.value = params.get('min_fee') || '';
    maxFeeEl.value = params.get('max_fee') || '';
    expEl.value = params.get('min_experience') || '';
    dateEl.value = params.get('availability_date') || '';
    sortEl.value = params.get('sort') || 'rating_desc';

    async function loadTrainers() {
      const grid = document.getElementById('trainersGrid');
      const countEl = document.getElementById('trainerResultCount');
      grid.innerHTML = '<div class="skeleton"></div><div class="skeleton"></div><div class="skeleton"></div>';

      const q = new URLSearchParams();
      if (qEl.value.trim()) q.set('q', qEl.value.trim());
      if (specEl.value) q.set('specialization', specEl.value);
      if (modeEl.value) q.set('training_mode', modeEl.value);
      if (minFeeEl.value) q.set('min_fee', minFeeEl.value);
      if (maxFeeEl.value) q.set('max_fee', maxFeeEl.value);
      if (expEl.value) q.set('min_experience', expEl.value);
      if (dateEl.value) q.set('availability_date', dateEl.value);
      if (sortEl.value) q.set('sort', sortEl.value);

      try {
        const res = await window.FTBS.api.get(`/api/trainers?${q.toString()}`);
        const list = res.trainers || [];
        countEl.textContent = `${list.length} trainer${list.length === 1 ? '' : 's'} found`;
        if (!list.length) {
          grid.innerHTML = `
            <div class="empty-state" style="grid-column:1 / -1;">
              <h3>No trainers found</h3>
              <p>Try widening your fee range, clearing the availability date, or switching training mode.</p>
              <button type="button" class="btn btn-secondary" id="clearEmptyFiltersBtn">Reset All Filters</button>
            </div>`;
          const clearBtn = document.getElementById('clearEmptyFiltersBtn');
          if (clearBtn) clearBtn.addEventListener('click', resetFilters);
        } else {
          grid.innerHTML = list.map(window.FTBS.ui.trainerCardHtml).join('');
        }
      } catch (err) {
        grid.innerHTML = `<div class="alert alert-danger" style="grid-column:1/-1;">${window.FTBS.ui.escapeHtml(err.message)}</div>`;
      }
    }

    function resetFilters() {
      document.getElementById('trainerFilterForm').reset();
      sortEl.value = 'rating_desc';
      loadTrainers();
    }

    document.getElementById('trainerFilterForm').addEventListener('submit', (e) => {
      e.preventDefault();
      loadTrainers();
    });
    document.getElementById('resetFiltersBtn').addEventListener('click', resetFilters);
    sortEl.addEventListener('change', loadTrainers);

    await loadTrainers();
  }

  if (page === 'trainer-detail') {
    const params = new URLSearchParams(window.location.search);
    const id = params.get('id');
    const mount = document.getElementById('trainerDetailContainer');
    if (!id) {
      mount.innerHTML = `<div class="alert alert-danger">No trainer ID specified. <a href="/pages/trainers.html">Browse trainers</a>.</div>`;
      return;
    }

    try {
      const res = await window.FTBS.api.get(`/api/trainers/${encodeURIComponent(id)}`);
      const t = res.trainer;
      const esc = window.FTBS.ui.escapeHtml;
      const availableSlots = (t.slots || []).filter((s) => s.status === 'Available').slice(0, 8);
      const reviews = t.reviews || [];

      mount.innerHTML = `
        <div class="grid-2" style="grid-template-columns:1.1fr 1.6fr;align-items:start;">
          <div class="card">
            <img src="${esc(t.photo_url || '/assets/default-avatar.svg')}" alt="${esc(t.name)}"
                 style="width:100%;height:300px;object-fit:cover;border-radius:12px;margin-bottom:1rem;"
                 onerror="this.src='/assets/default-avatar.svg'">
            <div style="display:flex;gap:0.5rem;flex-wrap:wrap;margin-bottom:0.75rem;">
              <span class="badge badge-lime">${esc(t.specialization)}</span>
              ${window.FTBS.ui.modeBadge(t.training_mode)}
              ${window.FTBS.ui.statusBadge(t.verification_status)}
            </div>
            <h1 style="font-size:2.2rem;margin-bottom:0.35rem;">${esc(t.name)}</h1>
            <p class="trainer-meta">${esc(t.location || 'India')} • <strong>${Number(t.experience_years)} years experience</strong></p>
            <div style="display:flex;justify-content:space-between;align-items:center;padding:0.85rem 0;border-top:1px solid var(--border-color);border-bottom:1px solid var(--border-color);margin:0.85rem 0;">
              <div>
                <div style="color:var(--accent-amber);font-weight:700;font-size:1.1rem;">★ ${Number(t.rating_avg).toFixed(1)}</div>
                <div class="trainer-meta">${t.review_count} verified review(s)</div>
              </div>
              <div style="text-align:right;">
                <div class="trainer-fee">${window.FTBS.ui.formatCurrency(t.session_fee)}</div>
                <div class="trainer-meta">per session</div>
              </div>
            </div>
            <a class="btn btn-primary btn-block" href="/pages/booking.html?trainer_id=${t.id}">Select Date & Book Session</a>
          </div>

          <div style="display:flex;flex-direction:column;gap:1.25rem;">
            <div class="card">
              <h2 style="font-size:1.6rem;margin-bottom:0.6rem;">About & Credentials</h2>
              <p style="margin-top:0;">${esc(t.bio || 'Dedicated fitness coach committed to sustainable progress.')}</p>
              <div class="grid-2" style="margin-top:1rem;">
                <div>
                  <div class="form-label">Qualifications</div>
                  <div>${esc(t.qualifications)}</div>
                </div>
                <div>
                  <div class="form-label">Certifications</div>
                  <div>${esc(t.certifications || 'Certified Fitness Professional')}</div>
                </div>
              </div>
            </div>

            <div class="card">
              <div style="display:flex;justify-content:space-between;align-items:center;gap:0.75rem;flex-wrap:wrap;margin-bottom:0.8rem;">
                <h2 style="font-size:1.6rem;margin:0;">Upcoming Open Slots</h2>
                <a class="btn btn-outline btn-sm" href="/pages/booking.html?trainer_id=${t.id}">Full Booking Calendar →</a>
              </div>
              ${
                availableSlots.length
                  ? `<div class="slots-grid">${availableSlots.map((s) => `
                      <a class="slot-chip" href="/pages/booking.html?trainer_id=${t.id}&slot_id=${s.id}">
                        ${esc(s.slot_date)} • ${esc(s.start_time)}–${esc(s.end_time)}
                      </a>`).join('')}</div>`
                  : `<div class="empty-state">No open upcoming slots posted yet.</div>`
              }
            </div>

            <div class="card">
              <h2 style="font-size:1.6rem;margin-bottom:0.8rem;">Client Reviews (${reviews.length})</h2>
              ${
                reviews.length
                  ? reviews.map((r) => `
                    <div style="padding:0.85rem 0;border-bottom:1px solid var(--border-color);">
                      <div style="display:flex;justify-content:space-between;align-items:center;">
                        <strong>${esc(r.user_name)}</strong>
                        <span style="color:var(--accent-amber);">${window.FTBS.ui.renderStars(r.rating)}</span>
                      </div>
                      <p style="margin:0.35rem 0 0.25rem;">${esc(r.comment)}</p>
                      <div class="trainer-meta">${esc(r.created_at)}</div>
                    </div>`).join('')
                  : `<div class="empty-state">No reviews yet for this trainer.</div>`
              }
            </div>
          </div>
        </div>
      `;
    } catch (err) {
      mount.innerHTML = `<div class="alert alert-danger">${window.FTBS.ui.escapeHtml(err.message)}</div>`;
    }
  }
});
