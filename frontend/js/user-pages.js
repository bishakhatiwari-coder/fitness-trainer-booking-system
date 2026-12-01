/**
 * User dashboard, profile & complaints, my-bookings (cancel/reschedule), reviews, and notifications.
 */
document.addEventListener('DOMContentLoaded', async () => {
  const page = document.body.getAttribute('data-page');
  const allowedRoles = page === 'notifications' ? ['user', 'trainer', 'admin'] : ['user'];
  const currentUser = await window.FTBS.auth.initNavbar(allowedRoles);
  if (!currentUser) return;

  const esc = window.FTBS.ui.escapeHtml;

  if (page === 'user-dashboard') {
    document.getElementById('dashUserName').textContent = currentUser.name;
    try {
      const [bRes, nRes, rRes] = await Promise.all([
        window.FTBS.api.get('/api/bookings/my'),
        window.FTBS.api.get('/api/users/notifications'),
        window.FTBS.api.get('/api/reviews/my'),
      ]);
      const bookings = bRes.bookings || [];
      const upcoming = bookings.filter((b) => ['Confirmed', 'Rescheduled'].includes(b.status));
      const completed = bookings.filter((b) => b.status === 'Completed');

      document.getElementById('kpiUpcoming').textContent = upcoming.length;
      document.getElementById('kpiCompleted').textContent = completed.length;
      document.getElementById('kpiUnread').textContent = nRes.unread_count || 0;
      document.getElementById('kpiPendingReviews').textContent = (rRes.eligible_bookings || []).length;

      const upcomingList = document.getElementById('dashUpcomingList');
      if (!upcoming.length) {
        upcomingList.innerHTML = `<div class="empty-state">No upcoming bookings. <a href="/pages/trainers.html" class="btn btn-primary btn-sm" style="margin-left:0.5rem;">Find a Trainer</a></div>`;
      } else {
        upcomingList.innerHTML = upcoming.slice(0, 5).map((b) => `
          <div class="card" style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.75rem;margin-bottom:0.75rem;">
            <div>
              <strong>${esc(b.booking_code)}</strong> — ${esc(b.trainer_name)} (${esc(b.specialization)})
              <div class="trainer-meta">${esc(b.booking_date)} • ${esc(b.start_time)}–${esc(b.end_time)} • ${esc(b.training_mode)}</div>
            </div>
            <div style="display:flex;gap:0.5rem;align-items:center;">
              ${window.FTBS.ui.statusBadge(b.status)}
              ${b.payment_status ? window.FTBS.ui.statusBadge(b.payment_status) : `<a class="btn btn-primary btn-sm" href="/pages/payment.html?booking_id=${b.id}">Pay</a>`}
            </div>
          </div>
        `).join('');
      }
    } catch (err) {
      window.FTBS.ui.toast(err.message, 'error');
    }
  }

  if (page === 'user-profile') {
    const form = document.getElementById('userProfileForm');
    const cForm = document.getElementById('complaintForm');

    async function loadProfileAndComplaints() {
      const [pRes, cRes, bRes] = await Promise.all([
        window.FTBS.api.get('/api/users/profile'),
        window.FTBS.api.get('/api/users/complaints'),
        window.FTBS.api.get('/api/bookings/my'),
      ]);
      const p = pRes.profile;
      document.getElementById('profName').value = p.name || '';
      document.getElementById('profEmail').value = p.email || '';
      document.getElementById('profPhone').value = p.phone || '';
      document.getElementById('profGoal').value = p.fitness_goal || '';
      document.getElementById('profBio').value = p.profile_bio || '';

      const bSelect = document.getElementById('compBookingId');
      bSelect.innerHTML = `<option value="">-- Optional: Related Booking --</option>` +
        (bRes.bookings || []).map((b) => `<option value="${b.id}">${esc(b.booking_code)} (${esc(b.trainer_name)})</option>`).join('');

      const listEl = document.getElementById('complaintsList');
      const complaints = cRes.complaints || [];
      if (!complaints.length) {
        listEl.innerHTML = `<div class="empty-state">No complaints submitted.</div>`;
      } else {
        listEl.innerHTML = complaints.map((c) => `
          <div class="card" style="margin-bottom:0.75rem;">
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <strong>${esc(c.subject)}</strong>
              ${window.FTBS.ui.statusBadge(c.status)}
            </div>
            <p style="margin:0.4rem 0;">${esc(c.description)}</p>
            ${c.admin_response ? `<div class="alert alert-info" style="margin-bottom:0.4rem;">Admin Response: ${esc(c.admin_response)}</div>` : ''}
            <div class="trainer-meta">${c.booking_code ? `Booking: ${esc(c.booking_code)} • ` : ''}${esc(c.created_at)}</div>
          </div>
        `).join('');
      }
    }

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await window.FTBS.api.put('/api/users/profile', {
          name: document.getElementById('profName').value.trim(),
          phone: document.getElementById('profPhone').value.trim(),
          fitness_goal: document.getElementById('profGoal').value.trim(),
          profile_bio: document.getElementById('profBio').value.trim(),
        });
        window.FTBS.ui.toast('Profile updated!', 'success');
      } catch (err) {
        window.FTBS.ui.toast(err.message, 'error');
      }
    });

    cForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await window.FTBS.api.post('/api/users/complaints', {
          booking_id: document.getElementById('compBookingId').value || null,
          subject: document.getElementById('compSubject').value.trim(),
          description: document.getElementById('compDesc').value.trim(),
        });
        cForm.reset();
        window.FTBS.ui.toast('Complaint submitted.', 'success');
        await loadProfileAndComplaints();
      } catch (err) {
        window.FTBS.ui.toast(err.message, 'error');
      }
    });

    await loadProfileAndComplaints();
  }

  if (page === 'my-bookings') {
    const upMount = document.getElementById('upcomingBookingsMount');
    const prevMount = document.getElementById('previousBookingsMount');
    const reschedModal = document.getElementById('rescheduleModal');
    let reschedBookingId = null;

    async function loadBookings() {
      const res = await window.FTBS.api.get('/api/bookings/my');
      const all = res.bookings || [];
      const upcoming = all.filter((b) => ['Confirmed', 'Rescheduled'].includes(b.status));
      const previous = all.filter((b) => ['Completed', 'Cancelled'].includes(b.status));

      upMount.innerHTML = upcoming.length
        ? upcoming.map((b) => bookingCard(b, true)).join('')
        : `<div class="empty-state">No upcoming bookings. <a href="/pages/trainers.html" class="btn btn-primary btn-sm">Book a Trainer</a></div>`;

      prevMount.innerHTML = previous.length
        ? previous.map((b) => bookingCard(b, false)).join('')
        : `<div class="empty-state">No previous bookings yet.</div>`;

      document.querySelectorAll('[data-cancel-id]').forEach((btn) => {
        btn.addEventListener('click', async () => {
          const bid = btn.getAttribute('data-cancel-id');
          const ok = await window.FTBS.ui.confirmModal({
            title: 'Cancel Booking',
            message: 'Are you sure you want to cancel this booking? Note: Cancellations within 2 hours of session start are blocked.',
            confirmText: 'Yes, Cancel Booking',
            confirmClass: 'btn-coral',
          });
          if (!ok) return;
          try {
            await window.FTBS.api.post(`/api/bookings/${bid}/cancel`, { reason: 'Cancelled by user' });
            window.FTBS.ui.toast('Booking cancelled.', 'success');
            await loadBookings();
          } catch (err) {
            window.FTBS.ui.toast(err.message, 'error');
          }
        });
      });

      document.querySelectorAll('[data-resched-id]').forEach((btn) => {
        btn.addEventListener('click', async () => {
          reschedBookingId = btn.getAttribute('data-resched-id');
          const trainerId = btn.getAttribute('data-trainer-id');
          const selectEl = document.getElementById('reschedSlotSelect');
          selectEl.innerHTML = '<option value="">Loading available slots...</option>';
          reschedModal.classList.add('open');
          try {
            const tRes = await window.FTBS.api.get(`/api/trainers/${trainerId}`);
            const avail = (tRes.trainer.slots || []).filter((s) => s.status === 'Available');
            if (!avail.length) {
              selectEl.innerHTML = '<option value="">No available slots found</option>';
            } else {
              selectEl.innerHTML = avail.map((s) => `<option value="${s.id}">${esc(s.slot_date)} • ${esc(s.start_time)}–${esc(s.end_time)}</option>`).join('');
            }
          } catch (err) {
            window.FTBS.ui.toast(err.message, 'error');
            reschedModal.classList.remove('open');
          }
        });
      });
    }

    function bookingCard(b, isUpcoming) {
      const payAction = !b.payment_status || b.payment_status === 'Failed'
        ? `<a class="btn btn-primary btn-sm" href="/pages/payment.html?booking_id=${b.id}">Pay Now</a>`
        : `<a class="btn btn-outline btn-sm" href="/pages/receipt.html?booking_id=${b.id}">Receipt</a>`;

      const reviewAction = b.status === 'Completed' && !b.review_id
        ? `<a class="btn btn-primary btn-sm" href="/pages/reviews.html?booking_id=${b.id}">Write Review</a>`
        : '';

      return `
        <article class="card" style="margin-bottom:0.9rem;">
          <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:0.75rem;">
            <div>
              <div style="display:flex;gap:0.5rem;align-items:center;flex-wrap:wrap;">
                <strong>${esc(b.booking_code)}</strong>
                ${window.FTBS.ui.statusBadge(b.status)}
                ${b.payment_status ? window.FTBS.ui.statusBadge(`Payment: ${b.payment_status}`) : `<span class="badge badge-warning">Unpaid</span>`}
              </div>
              <h3 style="margin:0.4rem 0 0.2rem;font-size:1.35rem;">${esc(b.trainer_name)} (${esc(b.specialization)})</h3>
              <div class="trainer-meta">
                ${esc(b.booking_date)} • ${esc(b.start_time)}–${esc(b.end_time)} • ${esc(b.training_mode)} • ${window.FTBS.ui.formatCurrency(b.session_fee)}
              </div>
            </div>
            <div style="display:flex;gap:0.5rem;flex-wrap:wrap;">
              ${b.status !== 'Cancelled' ? payAction : ''}
              ${reviewAction}
              ${isUpcoming ? `
                <button type="button" class="btn btn-secondary btn-sm" data-resched-id="${b.id}" data-trainer-id="${b.trainer_id}">Reschedule</button>
                <button type="button" class="btn btn-danger btn-sm" data-cancel-id="${b.id}">Cancel</button>
              ` : ''}
            </div>
          </div>
        </article>`;
    }

    document.getElementById('reschedCancelBtn').addEventListener('click', () => reschedModal.classList.remove('open'));
    document.getElementById('reschedConfirmBtn').addEventListener('click', async () => {
      const slotId = document.getElementById('reschedSlotSelect').value;
      if (!slotId || !reschedBookingId) return;
      try {
        await window.FTBS.api.post(`/api/bookings/${reschedBookingId}/reschedule`, { new_slot_id: Number(slotId) });
        reschedModal.classList.remove('open');
        window.FTBS.ui.toast('Booking rescheduled!', 'success');
        await loadBookings();
      } catch (err) {
        window.FTBS.ui.toast(err.message, 'error');
      }
    });

    await loadBookings();
  }

  if (page === 'reviews') {
    const params = new URLSearchParams(window.location.search);
    const preBooking = params.get('booking_id');
    const form = document.getElementById('reviewForm');

    async function loadReviews() {
      const res = await window.FTBS.api.get('/api/reviews/my');
      const eligible = res.eligible_bookings || [];
      const submitted = res.submitted || [];

      const selectEl = document.getElementById('revBookingSelect');
      if (!eligible.length) {
        selectEl.innerHTML = `<option value="">No completed bookings awaiting review</option>`;
        document.getElementById('revSubmitBtn').disabled = true;
      } else {
        selectEl.innerHTML = eligible.map((b) => `<option value="${b.booking_id}">${esc(b.booking_code)} — ${esc(b.trainer_name)} (${esc(b.booking_date)})</option>`).join('');
        if (preBooking) selectEl.value = preBooking;
        document.getElementById('revSubmitBtn').disabled = false;
      }

      const subMount = document.getElementById('submittedReviewsList');
      subMount.innerHTML = submitted.length
        ? submitted.map((r) => `
            <div class="card" style="margin-bottom:0.75rem;">
              <div style="display:flex;justify-content:space-between;">
                <strong>${esc(r.trainer_name)} (${esc(r.specialization)})</strong>
                <span style="color:var(--accent-amber);">${window.FTBS.ui.renderStars(r.rating)}</span>
              </div>
              <p style="margin:0.4rem 0;">${esc(r.comment)}</p>
              <div class="trainer-meta">Booking ${esc(r.booking_code)} • ${esc(r.created_at)}</div>
            </div>`).join('')
        : `<div class="empty-state">You have not submitted any reviews yet.</div>`;
    }

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await window.FTBS.api.post('/api/reviews', {
          booking_id: Number(document.getElementById('revBookingSelect').value),
          rating: Number(document.getElementById('revRating').value),
          comment: document.getElementById('revComment').value.trim(),
        });
        form.reset();
        window.FTBS.ui.toast('Review submitted!', 'success');
        await loadReviews();
      } catch (err) {
        window.FTBS.ui.toast(err.message, 'error');
      }
    });

    await loadReviews();
  }

  if (page === 'notifications') {
    const mount = document.getElementById('notificationsList');

    async function loadNotifications() {
      const res = await window.FTBS.api.get('/api/users/notifications');
      const items = res.notifications || [];
      const badge = document.getElementById('navUnreadBadge');
      if (badge) badge.textContent = res.unread_count || 0;

      if (!items.length) {
        mount.innerHTML = `<div class="empty-state">No notifications yet.</div>`;
        return;
      }
      mount.innerHTML = items.map((n) => `
        <div class="card" style="margin-bottom:0.75rem;border-left:4px solid ${n.is_read ? 'var(--border-color)' : 'var(--accent-lime)'};">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:0.75rem;flex-wrap:wrap;">
            <div>
              <strong>${esc(n.title)}</strong>
              ${n.is_simulated ? `<span class="badge badge-info" style="margin-left:0.4rem;">Simulated</span>` : ''}
              ${!n.is_read ? `<span class="badge badge-lime" style="margin-left:0.4rem;">Unread</span>` : ''}
            </div>
            ${!n.is_read ? `<button type="button" class="btn btn-outline btn-sm" data-read-id="${n.id}">Mark Read</button>` : ''}
          </div>
          <p style="margin:0.45rem 0;">${esc(n.message)}</p>
          <div class="trainer-meta">${esc(n.created_at)}</div>
        </div>
      `).join('');

      mount.querySelectorAll('[data-read-id]').forEach((btn) => {
        btn.addEventListener('click', async () => {
          await window.FTBS.api.patch(`/api/users/notifications/${btn.getAttribute('data-read-id')}/read`, {});
          await loadNotifications();
        });
      });
    }

    document.getElementById('markAllReadBtn').addEventListener('click', async () => {
      await window.FTBS.api.post('/api/users/notifications/read-all', {});
      window.FTBS.ui.toast('All notifications marked as read.', 'success');
      await loadNotifications();
    });

    document.getElementById('checkRemindersBtn').addEventListener('click', async () => {
      const res = await window.FTBS.api.post('/api/users/notifications/check-reminders', {});
      window.FTBS.ui.toast(res.message, 'info');
      await loadNotifications();
    });

    await loadNotifications();
  }
});
