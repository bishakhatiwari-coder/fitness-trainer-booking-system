/**
 * Trainer portal controllers: dashboard, profile + photo upload, availability CRUD, bookings + mark completed.
 */
document.addEventListener('DOMContentLoaded', async () => {
  const currentUser = await window.FTBS.auth.initNavbar(['trainer']);
  if (!currentUser) return;

  const page = document.body.getAttribute('data-page');
  const esc = window.FTBS.ui.escapeHtml;

  if (page === 'trainer-dashboard') {
    try {
      const res = await window.FTBS.api.get('/api/trainers/me/dashboard');
      const { trainer, stats, upcoming_bookings, reviews } = res;
      document.getElementById('tDashName').textContent = trainer.name;
      document.getElementById('tVerificationBadge').innerHTML = window.FTBS.ui.statusBadge(trainer.verification_status);

      if (trainer.verification_status === 'Pending') {
        document.getElementById('tPendingBanner').style.display = 'block';
      }

      document.getElementById('tKpiUpcoming').textContent = stats.upcoming_count;
      document.getElementById('tKpiCompleted').textContent = stats.completed_count;
      document.getElementById('tKpiSlots').textContent = stats.available_slots;
      document.getElementById('tKpiRating').textContent = `${stats.rating_avg.toFixed(1)} (${stats.review_count})`;

      const upMount = document.getElementById('tUpcomingMount');
      upMount.innerHTML = upcoming_bookings.length
        ? upcoming_bookings.map((b) => `
          <div class="card" style="margin-bottom:0.75rem;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.65rem;">
            <div>
              <strong>${esc(b.booking_code)}</strong> — ${esc(b.client_name)}
              <div class="trainer-meta">${esc(b.booking_date)} • ${esc(b.start_time)}–${esc(b.end_time)} • ${esc(b.training_mode)}</div>
            </div>
            <div>${window.FTBS.ui.statusBadge(b.status)}</div>
          </div>`).join('')
        : `<div class="empty-state">No upcoming bookings yet.</div>`;

      const revMount = document.getElementById('tReviewsMount');
      revMount.innerHTML = reviews.length
        ? reviews.map((r) => `
          <div style="padding:0.75rem 0;border-bottom:1px solid var(--border-color);">
            <div style="display:flex;justify-content:space-between;">
              <strong>${esc(r.user_name)}</strong>
              <span style="color:var(--accent-amber);">${window.FTBS.ui.renderStars(r.rating)}</span>
            </div>
            <p style="margin:0.35rem 0;">${esc(r.comment)}</p>
            <div class="trainer-meta">${esc(r.booking_code)} • ${esc(r.created_at)}</div>
          </div>`).join('')
        : `<div class="empty-state">No reviews received yet.</div>`;
    } catch (err) {
      window.FTBS.ui.toast(err.message, 'error');
    }
  }

  if (page === 'trainer-profile') {
    const form = document.getElementById('trainerProfileForm');
    const photoForm = document.getElementById('trainerPhotoForm');

    async function loadProfile() {
      const res = await window.FTBS.api.get('/api/trainers/me/profile');
      const t = res.trainer;
      document.getElementById('tpName').value = t.name || '';
      document.getElementById('tpPhone').value = t.phone || '';
      document.getElementById('tpSpec').value = t.specialization || 'Yoga';
      document.getElementById('tpMode').value = t.training_mode || 'Both';
      document.getElementById('tpExp').value = t.experience_years ?? 0;
      document.getElementById('tpFee').value = t.session_fee ?? 500;
      document.getElementById('tpQual').value = t.qualifications || '';
      document.getElementById('tpCerts').value = t.certifications || '';
      document.getElementById('tpLocation').value = t.location || '';
      document.getElementById('tpPhotoUrl').value = t.photo_url || '';
      document.getElementById('tpBio').value = t.bio || '';
      document.getElementById('tpPhotoPreview').src = t.photo_url || '/assets/default-avatar.svg';
      document.getElementById('tpVerifStatus').innerHTML = window.FTBS.ui.statusBadge(t.verification_status);
    }

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await window.FTBS.api.put('/api/trainers/me/profile', {
          name: document.getElementById('tpName').value.trim(),
          phone: document.getElementById('tpPhone').value.trim(),
          specialization: document.getElementById('tpSpec').value,
          training_mode: document.getElementById('tpMode').value,
          experience_years: document.getElementById('tpExp').value,
          session_fee: document.getElementById('tpFee').value,
          qualifications: document.getElementById('tpQual').value.trim(),
          certifications: document.getElementById('tpCerts').value.trim(),
          location: document.getElementById('tpLocation').value.trim(),
          photo_url: document.getElementById('tpPhotoUrl').value.trim(),
          bio: document.getElementById('tpBio').value.trim(),
        });
        window.FTBS.ui.toast('Trainer profile updated!', 'success');
        await loadProfile();
      } catch (err) {
        window.FTBS.ui.toast(err.message, 'error');
      }
    });

    photoForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const fileInput = document.getElementById('tpPhotoFile');
      if (!fileInput.files.length) {
        window.FTBS.ui.toast('Select an image file first.', 'error');
        return;
      }
      const fd = new FormData();
      fd.append('photo', fileInput.files[0]);
      try {
        const res = await window.FTBS.api.upload('/api/trainers/me/photo', fd);
        window.FTBS.ui.toast('Photo uploaded!', 'success');
        document.getElementById('tpPhotoPreview').src = res.photo_url;
        document.getElementById('tpPhotoUrl').value = res.photo_url;
      } catch (err) {
        window.FTBS.ui.toast(err.message, 'error');
      }
    });

    await loadProfile();
  }

  if (page === 'trainer-availability') {
    const addForm = document.getElementById('addSlotForm');
    const tableBody = document.getElementById('slotsTableBody');
    const editModal = document.getElementById('editSlotModal');
    let editingSlotId = null;

    async function loadSlots() {
      const res = await window.FTBS.api.get('/api/trainers/me/slots');
      const slots = res.slots || [];
      if (!slots.length) {
        tableBody.innerHTML = `<tr><td colspan="5" style="text-align:center;color:var(--text-secondary);">No availability slots created yet.</td></tr>`;
        return;
      }
      tableBody.innerHTML = slots.map((s) => `
        <tr>
          <td>${esc(s.slot_date)}</td>
          <td>${esc(s.start_time)} – ${esc(s.end_time)}</td>
          <td>${window.FTBS.ui.statusBadge(s.status)}</td>
          <td>${s.booking_code ? esc(s.booking_code) : '-'}</td>
          <td>
            ${s.status !== 'Booked' ? `
              <button type="button" class="btn btn-secondary btn-sm" data-edit-slot='${JSON.stringify(s)}'>Edit</button>
              <button type="button" class="btn btn-danger btn-sm" data-del-slot="${s.id}">Delete</button>
            ` : `<span class="trainer-meta">Locked (Booked)</span>`}
          </td>
        </tr>
      `).join('');

      tableBody.querySelectorAll('[data-edit-slot]').forEach((btn) => {
        btn.addEventListener('click', () => {
          const s = JSON.parse(btn.getAttribute('data-edit-slot'));
          editingSlotId = s.id;
          document.getElementById('editSlotDate').value = s.slot_date;
          document.getElementById('editSlotStart').value = s.start_time;
          document.getElementById('editSlotEnd').value = s.end_time;
          document.getElementById('editSlotStatus').value = s.status;
          editModal.classList.add('open');
        });
      });

      tableBody.querySelectorAll('[data-del-slot]').forEach((btn) => {
        btn.addEventListener('click', async () => {
          const ok = await window.FTBS.ui.confirmModal({
            title: 'Delete Slot',
            message: 'Remove this availability slot?',
            confirmText: 'Delete',
            confirmClass: 'btn-coral',
          });
          if (!ok) return;
          try {
            await window.FTBS.api.del(`/api/trainers/me/slots/${btn.getAttribute('data-del-slot')}`);
            window.FTBS.ui.toast('Slot deleted.', 'success');
            await loadSlots();
          } catch (err) {
            window.FTBS.ui.toast(err.message, 'error');
          }
        });
      });
    }

    addForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await window.FTBS.api.post('/api/trainers/me/slots', {
          slot_date: document.getElementById('slotDate').value,
          start_time: document.getElementById('slotStart').value,
          end_time: document.getElementById('slotEnd').value,
        });
        window.FTBS.ui.toast('Slot added!', 'success');
        addForm.reset();
        await loadSlots();
      } catch (err) {
        window.FTBS.ui.toast(err.message, 'error');
      }
    });

    document.getElementById('editSlotCancel').addEventListener('click', () => editModal.classList.remove('open'));
    document.getElementById('editSlotSave').addEventListener('click', async () => {
      if (!editingSlotId) return;
      try {
        await window.FTBS.api.put(`/api/trainers/me/slots/${editingSlotId}`, {
          slot_date: document.getElementById('editSlotDate').value,
          start_time: document.getElementById('editSlotStart').value,
          end_time: document.getElementById('editSlotEnd').value,
          status: document.getElementById('editSlotStatus').value,
        });
        editModal.classList.remove('open');
        window.FTBS.ui.toast('Slot updated!', 'success');
        await loadSlots();
      } catch (err) {
        window.FTBS.ui.toast(err.message, 'error');
      }
    });

    await loadSlots();
  }

  if (page === 'trainer-bookings') {
    const upMount = document.getElementById('tBookingsUpcoming');
    const prevMount = document.getElementById('tBookingsPrevious');

    async function loadBookings() {
      const res = await window.FTBS.api.get('/api/trainers/me/bookings');
      const all = res.bookings || [];
      const upcoming = all.filter((b) => ['Confirmed', 'Rescheduled'].includes(b.status));
      const previous = all.filter((b) => ['Completed', 'Cancelled'].includes(b.status));

      const renderRow = (b, allowComplete) => `
        <div class="card" style="margin-bottom:0.85rem;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.75rem;">
          <div>
            <div style="display:flex;gap:0.5rem;align-items:center;flex-wrap:wrap;">
              <strong>${esc(b.booking_code)}</strong>
              ${window.FTBS.ui.statusBadge(b.status)}
              ${b.payment_status ? window.FTBS.ui.statusBadge(`Pay: ${b.payment_status}`) : ''}
            </div>
            <div style="margin-top:0.35rem;"><strong>Client:</strong> ${esc(b.client_name)} (${esc(b.client_phone)})</div>
            <div class="trainer-meta">${esc(b.booking_date)} • ${esc(b.start_time)}–${esc(b.end_time)} • ${esc(b.training_mode)} • ${window.FTBS.ui.formatCurrency(b.session_fee)}</div>
            ${b.notes ? `<div class="trainer-meta">Notes: ${esc(b.notes)}</div>` : ''}
          </div>
          ${allowComplete ? `<button type="button" class="btn btn-primary btn-sm" data-complete-id="${b.id}">Mark Completed</button>` : ''}
        </div>
      `;

      upMount.innerHTML = upcoming.length ? upcoming.map((b) => renderRow(b, true)).join('') : `<div class="empty-state">No upcoming sessions.</div>`;
      prevMount.innerHTML = previous.length ? previous.map((b) => renderRow(b, false)).join('') : `<div class="empty-state">No previous sessions.</div>`;

      upMount.querySelectorAll('[data-complete-id]').forEach((btn) => {
        btn.addEventListener('click', async () => {
          const bid = btn.getAttribute('data-complete-id');
          try {
            await window.FTBS.api.post(`/api/trainers/me/bookings/${bid}/complete`, {});
            window.FTBS.ui.toast('Session marked as Completed!', 'success');
            await loadBookings();
          } catch (err) {
            window.FTBS.ui.toast(err.message, 'error');
          }
        });
      });
    }

    await loadBookings();
  }
});
