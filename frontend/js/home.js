/**
 * Home page controller: animated counters, featured trainers, testimonials, quick search.
 */
document.addEventListener('DOMContentLoaded', async () => {
  await window.FTBS.auth.initNavbar();

  const searchForm = document.getElementById('heroSearchForm');
  if (searchForm) {
    searchForm.addEventListener('submit', (e) => {
      e.preventDefault();
      const q = document.getElementById('heroQuery').value.trim();
      const spec = document.getElementById('heroSpec').value;
      const mode = document.getElementById('heroMode').value;
      const params = new URLSearchParams();
      if (q) params.set('q', q);
      if (spec) params.set('specialization', spec);
      if (mode) params.set('training_mode', mode);
      window.location.href = `/pages/trainers.html?${params.toString()}`;
    });
  }

  document.querySelectorAll('.interest-chip').forEach((chip) => {
    chip.addEventListener('click', () => {
      const spec = chip.getAttribute('data-spec');
      window.location.href = `/pages/trainers.html?specialization=${encodeURIComponent(spec)}`;
    });
  });

  // Load featured trainers from backend
  const featuredGrid = document.getElementById('featuredTrainersGrid');
  try {
    const res = await window.FTBS.api.get('/api/trainers?sort=rating_desc');
    const trainers = (res.trainers || []).slice(0, 6);
    if (!trainers.length) {
      featuredGrid.innerHTML = `<div class="empty-state">No verified trainers available yet.</div>`;
    } else {
      featuredGrid.innerHTML = trainers.map(window.FTBS.ui.trainerCardHtml).join('');
    }
    const trainerCountEl = document.getElementById('counterTrainers');
    if (trainerCountEl) {
      trainerCountEl.textContent = String((res.trainers || []).length);
    }
  } catch (err) {
    featuredGrid.innerHTML = `<div class="alert alert-danger">${window.FTBS.ui.escapeHtml(err.message)}</div>`;
  }

  // Load public testimonials
  const testimonialsGrid = document.getElementById('testimonialsGrid');
  try {
    const revRes = await window.FTBS.api.get('/api/reviews/public');
    const reviews = (revRes.reviews || []).slice(0, 3);
    if (!reviews.length) {
      testimonialsGrid.innerHTML = `<div class="empty-state">No client reviews published yet.</div>`;
    } else {
      testimonialsGrid.innerHTML = reviews.map((r) => `
        <article class="card">
          <div style="color:var(--accent-amber);font-size:1.05rem;margin-bottom:0.4rem;">
            ${window.FTBS.ui.renderStars(r.rating)}
          </div>
          <p style="margin-top:0;">"${window.FTBS.ui.escapeHtml(r.comment)}"</p>
          <div class="trainer-meta" style="margin-top:0.8rem;">
            <strong>${window.FTBS.ui.escapeHtml(r.user_name)}</strong> • Trained with ${window.FTBS.ui.escapeHtml(r.trainer_name)} (${window.FTBS.ui.escapeHtml(r.specialization)})
          </div>
        </article>
      `).join('');
    }
  } catch (err) {
    testimonialsGrid.innerHTML = '';
  }
});
