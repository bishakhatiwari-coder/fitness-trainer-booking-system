/**
 * Administrator portal controllers: KPIs, Chart.js analytics, verification, moderation, reports & CSV.
 */
document.addEventListener('DOMContentLoaded', async () => {
  const currentUser = await window.FTBS.auth.initNavbar(['admin']);
  if (!currentUser) return;

  const page = document.body.getAttribute('data-page');
  const esc = window.FTBS.ui.escapeHtml;

  if (page === 'admin-dashboard') {
    async function loadDashboard() {
      const res = await window.FTBS.api.get('/api/admin/dashboard');
      const m = res.metrics;
      document.getElementById('aTotalUsers').textContent = m.total_users;
      document.getElementById('aTotalTrainers').textContent = m.total_trainers;
      document.getElementById('aTotalBookings').textContent = m.total_bookings;
      document.getElementById('aTotalRevenue').textContent = window.FTBS.ui.formatCurrency(m.total_revenue);
      document.getElementById('aPendingVerif').textContent = m.pending_verifications;
      document.getElementById('aOpenComplaints').textContent = m.open_complaints;

      if (window.Chart) {
        const c = res.charts;
        new Chart(document.getElementById('chartStatus'), {
          type: 'doughnut',
          data: {
            labels: c.bookings_by_status.map((x) => x.status),
            datasets: [{
              data: c.bookings_by_status.map((x) => x.count),
              backgroundColor: ['#c8ff29', '#34d399', '#fbbf24', '#ff5a4e'],
            }],
          },
          options: { responsive: true, plugins: { legend: { position: 'bottom' } } },
        });

        new Chart(document.getElementById('chartSpecs'), {
          type: 'bar',
          data: {
            labels: c.bookings_by_specialization.map((x) => x.specialization),
            datasets: [{
              label: 'Bookings',
              data: c.bookings_by_specialization.map((x) => x.count),
              backgroundColor: '#4ea8ff',
            }],
          },
          options: { responsive: true, scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } },
        });

        new Chart(document.getElementById('chartTrend'), {
          type: 'line',
          data: {
            labels: c.bookings_trend.map((x) => x.booking_date),
            datasets: [{
              label: 'Daily Bookings',
              data: c.bookings_trend.map((x) => x.count),
              borderColor: '#c8ff29',
              backgroundColor: 'rgba(200, 255, 41, 0.2)',
              fill: true,
              tension: 0.3,
            }],
          },
          options: { responsive: true, scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } },
        });
      }
    }

    document.getElementById('adminSendRemindersBtn').addEventListener('click', async () => {
      try {
        const res = await window.FTBS.api.post('/api/admin/reminders/send', {});
        window.FTBS.ui.toast(res.message, 'success');
      } catch (err) {
        window.FTBS.ui.toast(err.message, 'error');
      }
    });

    await loadDashboard();
  }

  if (page === 'admin-users') {
    const tbody = document.getElementById('adminUsersBody');
    async function loadUsers() {
      const res = await window.FTBS.api.get('/api/admin/users');
      const users = res.users || [];
      tbody.innerHTML = users.length
        ? users.map((u) => `
          <tr>
            <td>#${u.id}</td>
            <td><strong>${esc(u.name)}</strong></td>
            <td>${esc(u.email)}</td>
            <td>${esc(u.phone)}</td>
            <td>${esc(u.fitness_goal || '-')}</td>
            <td>${u.is_active ? `<span class="badge badge-success">Active</span>` : `<span class="badge badge-danger">Inactive</span>`}</td>
            <td>
              <button type="button" class="btn btn-sm ${u.is_active ? 'btn-danger' : 'btn-primary'}"
                      data-toggle-user="${u.id}" data-next-active="${u.is_active ? '0' : '1'}">
                ${u.is_active ? 'Deactivate' : 'Activate'}
              </button>
            </td>
          </tr>`).join('')
        : `<tr><td colspan="7">No users found.</td></tr>`;

      tbody.querySelectorAll('[data-toggle-user]').forEach((btn) => {
        btn.addEventListener('click', async () => {
          const uid = btn.getAttribute('data-toggle-user');
          const next = btn.getAttribute('data-next-active') === '1';
          await window.FTBS.api.patch(`/api/admin/users/${uid}/status`, { is_active: next });
          window.FTBS.ui.toast('User status updated.', 'success');
          await loadUsers();
        });
      });
    }
    await loadUsers();
  }

  if (page === 'admin-trainers') {
    const tbody = document.getElementById('adminTrainersBody');
    async function loadTrainers() {
      const res = await window.FTBS.api.get('/api/admin/trainers');
      const trainers = res.trainers || [];
      tbody.innerHTML = trainers.length
        ? trainers.map((t) => `
          <tr>
            <td><strong>${esc(t.name)}</strong><br><span class="trainer-meta">${esc(t.email)}</span></td>
            <td>${esc(t.specialization)}<br><span class="trainer-meta">${esc(t.qualifications)}</span></td>
            <td>${t.experience_years} yrs • ${window.FTBS.ui.formatCurrency(t.session_fee)}</td>
            <td>${window.FTBS.ui.statusBadge(t.verification_status)}</td>
            <td>${t.is_active ? `<span class="badge badge-success">Active</span>` : `<span class="badge badge-danger">Inactive</span>`}</td>
            <td style="display:flex;gap:0.35rem;flex-wrap:wrap;">
              ${t.verification_status !== 'Verified' ? `<button class="btn btn-primary btn-sm" data-verify-id="${t.id}" data-status="Verified">Verify</button>` : ''}
              ${t.verification_status !== 'Rejected' ? `<button class="btn btn-danger btn-sm" data-verify-id="${t.id}" data-status="Rejected">Reject</button>` : ''}
              <button class="btn btn-secondary btn-sm" data-toggle-uid="${t.user_id}" data-next="${t.is_active ? '0' : '1'}">
                ${t.is_active ? 'Deactivate' : 'Activate'}
              </button>
            </td>
          </tr>`).join('')
        : `<tr><td colspan="6">No trainers found.</td></tr>`;

      tbody.querySelectorAll('[data-verify-id]').forEach((btn) => {
        btn.addEventListener('click', async () => {
          await window.FTBS.api.patch(`/api/admin/trainers/${btn.getAttribute('data-verify-id')}/verify`, {
            verification_status: btn.getAttribute('data-status'),
          });
          window.FTBS.ui.toast('Trainer verification updated.', 'success');
          await loadTrainers();
        });
      });

      tbody.querySelectorAll('[data-toggle-uid]').forEach((btn) => {
        btn.addEventListener('click', async () => {
          await window.FTBS.api.patch(`/api/admin/users/${btn.getAttribute('data-toggle-uid')}/status`, {
            is_active: btn.getAttribute('data-next') === '1',
          });
          window.FTBS.ui.toast('Trainer account status updated.', 'success');
          await loadTrainers();
        });
      });
    }
    await loadTrainers();
  }

  if (page === 'admin-bookings') {
    const tbody = document.getElementById('adminBookingsBody');
    async function loadBookings() {
      const res = await window.FTBS.api.get('/api/admin/bookings');
      const rows = res.bookings || [];
      tbody.innerHTML = rows.map((b) => `
        <tr>
          <td><strong>${esc(b.booking_code)}</strong></td>
          <td>${esc(b.user_name)}</td>
          <td>${esc(b.trainer_name)} (${esc(b.specialization)})</td>
          <td>${esc(b.booking_date)} ${esc(b.start_time)}–${esc(b.end_time)}</td>
          <td>${window.FTBS.ui.formatCurrency(b.session_fee)}</td>
          <td>${window.FTBS.ui.statusBadge(b.status)}</td>
          <td>${b.payment_status ? window.FTBS.ui.statusBadge(b.payment_status) : `<span class="badge badge-muted">Unpaid</span>`}</td>
          <td>
            <select class="form-control" data-booking-status="${b.id}" style="min-width:130px;padding:0.3rem;">
              ${['Confirmed', 'Rescheduled', 'Completed', 'Cancelled'].map((s) => `<option value="${s}" ${b.status === s ? 'selected' : ''}>${s}</option>`).join('')}
            </select>
          </td>
        </tr>
      `).join('');

      tbody.querySelectorAll('[data-booking-status]').forEach((sel) => {
        sel.addEventListener('change', async () => {
          await window.FTBS.api.patch(`/api/admin/bookings/${sel.getAttribute('data-booking-status')}/status`, {
            status: sel.value,
          });
          window.FTBS.ui.toast('Booking status updated.', 'success');
          await loadBookings();
        });
      });
    }
    await loadBookings();
  }

  if (page === 'admin-payments') {
    const tbody = document.getElementById('adminPaymentsBody');
    async function loadPayments() {
      const res = await window.FTBS.api.get('/api/admin/payments');
      const rows = res.payments || [];
      tbody.innerHTML = rows.length
        ? rows.map((p) => `
          <tr>
            <td><strong>${esc(p.payment_code)}</strong></td>
            <td>${esc(p.booking_code)}</td>
            <td>${esc(p.user_name)}</td>
            <td>${window.FTBS.ui.formatCurrency(p.amount)}</td>
            <td>${esc(p.payment_method)} <span class="badge badge-info">Sim</span></td>
            <td>${window.FTBS.ui.statusBadge(p.payment_status)}</td>
            <td>
              <select class="form-control" data-pay-status="${p.id}" style="min-width:120px;padding:0.3rem;">
                ${['Paid', 'Pending', 'Failed'].map((s) => `<option value="${s}" ${p.payment_status === s ? 'selected' : ''}>${s}</option>`).join('')}
              </select>
            </td>
          </tr>`).join('')
        : `<tr><td colspan="7">No simulated payments recorded.</td></tr>`;

      tbody.querySelectorAll('[data-pay-status]').forEach((sel) => {
        sel.addEventListener('change', async () => {
          await window.FTBS.api.patch(`/api/admin/payments/${sel.getAttribute('data-pay-status')}/status`, {
            payment_status: sel.value,
          });
          window.FTBS.ui.toast('Payment status updated.', 'success');
          await loadPayments();
        });
      });
    }
    await loadPayments();
  }

  if (page === 'admin-reviews') {
    const tbody = document.getElementById('adminReviewsBody');
    async function loadReviews() {
      const res = await window.FTBS.api.get('/api/admin/reviews');
      const rows = res.reviews || [];
      tbody.innerHTML = rows.length
        ? rows.map((r) => `
          <tr>
            <td>${esc(r.booking_code)}</td>
            <td>${esc(r.user_name)}</td>
            <td>${esc(r.trainer_name)}</td>
            <td style="color:var(--accent-amber);">${window.FTBS.ui.renderStars(r.rating)}</td>
            <td>${esc(r.comment)}</td>
            <td>${window.FTBS.ui.statusBadge(r.status)}</td>
            <td style="display:flex;gap:0.4rem;">
              <button class="btn btn-secondary btn-sm" data-mod-id="${r.id}" data-next="${r.status === 'Visible' ? 'Hidden' : 'Visible'}">
                ${r.status === 'Visible' ? 'Hide' : 'Restore'}
              </button>
              <button class="btn btn-danger btn-sm" data-del-rev="${r.id}">Delete</button>
            </td>
          </tr>`).join('')
        : `<tr><td colspan="7">No reviews found.</td></tr>`;

      tbody.querySelectorAll('[data-mod-id]').forEach((btn) => {
        btn.addEventListener('click', async () => {
          await window.FTBS.api.patch(`/api/admin/reviews/${btn.getAttribute('data-mod-id')}`, {
            status: btn.getAttribute('data-next'),
            moderation_note: 'Moderated by admin',
          });
          window.FTBS.ui.toast('Review visibility updated.', 'success');
          await loadReviews();
        });
      });

      tbody.querySelectorAll('[data-del-rev]').forEach((btn) => {
        btn.addEventListener('click', async () => {
          await window.FTBS.api.del(`/api/admin/reviews/${btn.getAttribute('data-del-rev')}`);
          window.FTBS.ui.toast('Review deleted.', 'success');
          await loadReviews();
        });
      });
    }
    await loadReviews();
  }

  if (page === 'admin-complaints') {
    const mount = document.getElementById('adminComplaintsMount');
    async function loadComplaints() {
      const res = await window.FTBS.api.get('/api/admin/complaints');
      const rows = res.complaints || [];
      mount.innerHTML = rows.length
        ? rows.map((c) => `
          <div class="card" style="margin-bottom:0.9rem;">
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;">
              <strong>${esc(c.subject)}</strong>
              ${window.FTBS.ui.statusBadge(c.status)}
            </div>
            <div class="trainer-meta" style="margin:0.3rem 0;">From: ${esc(c.user_name)} (${esc(c.user_email)}) ${c.booking_code ? `• Booking: ${esc(c.booking_code)}` : ''}</div>
            <p>${esc(c.description)}</p>
            <div class="grid-2" style="grid-template-columns:180px 1fr auto;align-items:end;gap:0.65rem;">
              <select class="form-control" id="cStatus_${c.id}">
                ${['Open', 'In Progress', 'Resolved', 'Dismissed'].map((s) => `<option value="${s}" ${c.status === s ? 'selected' : ''}>${s}</option>`).join('')}
              </select>
              <input class="form-control" id="cResp_${c.id}" type="text" placeholder="Admin response..." value="${esc(c.admin_response || '')}">
              <button type="button" class="btn btn-primary btn-sm" data-save-comp="${c.id}">Update</button>
            </div>
          </div>`).join('')
        : `<div class="empty-state">No complaints submitted.</div>`;

      mount.querySelectorAll('[data-save-comp]').forEach((btn) => {
        btn.addEventListener('click', async () => {
          const cid = btn.getAttribute('data-save-comp');
          await window.FTBS.api.patch(`/api/admin/complaints/${cid}`, {
            status: document.getElementById(`cStatus_${cid}`).value,
            admin_response: document.getElementById(`cResp_${cid}`).value,
          });
          window.FTBS.ui.toast('Complaint updated.', 'success');
          await loadComplaints();
        });
      });
    }
    await loadComplaints();
  }

  if (page === 'admin-reports') {
    const form = document.getElementById('reportFilterForm');
    const mount = document.getElementById('reportTableMount');
    const exportBtn = document.getElementById('exportCsvBtn');

    function buildQuery() {
      const q = new URLSearchParams();
      q.set('type', document.getElementById('repType').value);
      const s = document.getElementById('repStart').value;
      const e = document.getElementById('repEnd').value;
      if (s) q.set('start_date', s);
      if (e) q.set('end_date', e);
      return q.toString();
    }

    async function loadReport() {
      const qs = buildQuery();
      try {
        const res = await window.FTBS.api.get(`/api/admin/reports?${qs}`);
        const { columns, rows } = res.report;
        if (!rows.length) {
          mount.innerHTML = `<div class="empty-state">No report data found for the selected filter and date range.</div>`;
          exportBtn.disabled = true;
          return;
        }
        exportBtn.disabled = false;
        mount.innerHTML = `
          <div class="table-wrap">
            <table>
              <thead><tr>${columns.map((c) => `<th>${esc(c)}</th>`).join('')}</tr></thead>
              <tbody>
                ${rows.map((r) => `<tr>${columns.map((c) => `<td>${esc(r[c] ?? '-')}</td>`).join('')}</tr>`).join('')}
              </tbody>
            </table>
          </div>
        `;
      } catch (err) {
        mount.innerHTML = `<div class="alert alert-danger">${esc(err.message)}</div>`;
        exportBtn.disabled = true;
      }
    }

    form.addEventListener('submit', (e) => {
      e.preventDefault();
      loadReport();
    });

    exportBtn.addEventListener('click', () => {
      window.location.href = `/api/admin/reports/export?${buildQuery()}`;
    });

    await loadReport();
  }
});
