/**
 * Step-by-step Booking (Calendar strip + Slots), Simulated Payment, and Printable Receipt.
 */
document.addEventListener('DOMContentLoaded', async () => {
  const page = document.body.getAttribute('data-page');
  const required = page === 'receipt' ? ['user', 'admin', 'trainer'] : ['user'];
  const currentUser = await window.FTBS.auth.initNavbar(required);
  if (!currentUser) return;

  const esc = window.FTBS.ui.escapeHtml;
  const params = new URLSearchParams(window.location.search);

  if (page === 'booking') {
    const trainerId = params.get('trainer_id');
    const preselectedSlotId = params.get('slot_id');
    const mount = document.getElementById('bookingWorkspace');

    if (!trainerId) {
      mount.innerHTML = `<div class="alert alert-warning">Please choose a trainer first. <a href="/pages/trainers.html" class="btn btn-primary btn-sm" style="margin-left:0.5rem;">Browse Trainers</a></div>`;
      return;
    }

    try {
      const res = await window.FTBS.api.get(`/api/trainers/${encodeURIComponent(trainerId)}`);
      const trainer = res.trainer;
      const slots = trainer.slots || [];

      if (!slots.length) {
        mount.innerHTML = `<div class="empty-state"><h3>No upcoming slots available</h3><p>${esc(trainer.name)} has not published upcoming slots yet.</p><a class="btn btn-secondary" href="/pages/trainers.html">Choose Another Trainer</a></div>`;
        return;
      }

      // Group slots by date
      const dates = [...new Set(slots.map((s) => s.slot_date))];
      let selectedDate = dates[0];
      let selectedSlot = null;

      if (preselectedSlotId) {
        const match = slots.find((s) => String(s.id) === String(preselectedSlotId) && s.status === 'Available');
        if (match) {
          selectedDate = match.slot_date;
          selectedSlot = match;
        }
      }

      const modeOptions = trainer.training_mode === 'Both'
        ? `<option value="Online">Online</option><option value="In-person">In-person</option>`
        : `<option value="${esc(trainer.training_mode)}">${esc(trainer.training_mode)}</option>`;

      mount.innerHTML = `
        <div class="grid-2" style="grid-template-columns:1.5fr 1fr;align-items:start;">
          <div class="card">
            <h2 style="font-size:1.65rem;margin-bottom:0.5rem;">1. Select Date</h2>
            <div class="calendar-strip" id="calendarStrip"></div>

            <h2 style="font-size:1.65rem;margin:1rem 0 0.5rem;">2. Select Time Slot</h2>
            <p class="trainer-meta" style="margin-top:0;">Greyed-out slots are already booked or blocked.</p>
            <div class="slots-grid" id="slotsChipGrid"></div>

            <div class="grid-2" style="margin-top:1.35rem;">
              <div class="form-group">
                <label class="form-label" for="bookingModeSelect">Training Mode</label>
                <select class="form-control" id="bookingModeSelect">${modeOptions}</select>
              </div>
              <div class="form-group">
                <label class="form-label" for="bookingNotes">Session Goal / Notes (Optional)</label>
                <input class="form-control" id="bookingNotes" type="text" placeholder="e.g. Beginner posture & core">
              </div>
            </div>
          </div>

          <aside class="card" id="bookingSummaryCard">
            <h2 style="font-size:1.65rem;margin-bottom:0.75rem;">Booking Summary</h2>
            <div style="display:flex;gap:0.85rem;align-items:center;margin-bottom:1rem;">
              <img src="${esc(trainer.photo_url || '/assets/default-avatar.svg')}" alt="${esc(trainer.name)}"
                   style="width:64px;height:64px;border-radius:12px;object-fit:cover;"
                   onerror="this.src='/assets/default-avatar.svg'">
              <div>
                <strong>${esc(trainer.name)}</strong>
                <div class="trainer-meta">${esc(trainer.specialization)} • ${esc(trainer.qualifications)}</div>
              </div>
            </div>
            <div style="border-top:1px solid var(--border-color);padding-top:0.85rem;display:flex;flex-direction:column;gap:0.5rem;">
              <div style="display:flex;justify-content:space-between;"><span>Selected Date</span><strong id="sumDate">-</strong></div>
              <div style="display:flex;justify-content:space-between;"><span>Selected Time</span><strong id="sumTime">-</strong></div>
              <div style="display:flex;justify-content:space-between;"><span>Session Fee</span><strong class="trainer-fee" style="font-size:1.2rem;">${window.FTBS.ui.formatCurrency(trainer.session_fee)}</strong></div>
            </div>
            <div class="form-error" id="bookingError" style="margin-top:0.75rem;"></div>
            <button type="button" class="btn btn-primary btn-block" id="confirmBookingBtn" style="margin-top:0.75rem;" disabled>
              Confirm Booking & Proceed to Payment →
            </button>
          </aside>
        </div>
      `;

      const stripEl = document.getElementById('calendarStrip');
      const slotsEl = document.getElementById('slotsChipGrid');
      const sumDateEl = document.getElementById('sumDate');
      const sumTimeEl = document.getElementById('sumTime');
      const confirmBtn = document.getElementById('confirmBookingBtn');
      const errEl = document.getElementById('bookingError');

      function renderCalendar() {
        stripEl.innerHTML = dates.map((d) => {
          const dt = new Date(`${d}T00:00:00`);
          const dayLabel = dt.toLocaleDateString('en-US', { weekday: 'short' });
          const dateLabel = dt.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
          const hasAvail = slots.some((s) => s.slot_date === d && s.status === 'Available');
          return `
            <button type="button" class="date-chip ${d === selectedDate ? 'selected' : ''}" data-date="${d}">
              <div style="font-size:0.75rem;opacity:0.8;">${dayLabel}</div>
              <div>${dateLabel}</div>
              <div style="font-size:0.7rem;opacity:0.8;">${hasAvail ? 'Open' : 'Full'}</div>
            </button>`;
        }).join('');

        stripEl.querySelectorAll('.date-chip').forEach((btn) => {
          btn.addEventListener('click', () => {
            selectedDate = btn.getAttribute('data-date');
            if (selectedSlot && selectedSlot.slot_date !== selectedDate) {
              selectedSlot = null;
            }
            renderCalendar();
            renderSlots();
            updateSummary();
          });
        });
      }

      function renderSlots() {
        const daySlots = slots.filter((s) => s.slot_date === selectedDate);
        if (!daySlots.length) {
          slotsEl.innerHTML = `<div class="trainer-meta">No slots for this date.</div>`;
          return;
        }
        slotsEl.innerHTML = daySlots.map((s) => {
          const isAvail = s.status === 'Available';
          const isSel = selectedSlot && selectedSlot.id === s.id;
          return `
            <button type="button"
                    class="slot-chip ${!isAvail ? 'unavailable' : ''} ${isSel ? 'selected' : ''}"
                    data-slot-id="${s.id}" ${!isAvail ? 'disabled' : ''}>
              ${esc(s.start_time)} – ${esc(s.end_time)} ${!isAvail ? `(${esc(s.status)})` : ''}
            </button>`;
        }).join('');

        slotsEl.querySelectorAll('.slot-chip:not(:disabled)').forEach((btn) => {
          btn.addEventListener('click', () => {
            const sid = Number(btn.getAttribute('data-slot-id'));
            selectedSlot = slots.find((s) => s.id === sid) || null;
            renderSlots();
            updateSummary();
          });
        });
      }

      function updateSummary() {
        sumDateEl.textContent = selectedSlot ? selectedSlot.slot_date : selectedDate;
        sumTimeEl.textContent = selectedSlot ? `${selectedSlot.start_time} – ${selectedSlot.end_time}` : 'Choose a slot';
        confirmBtn.disabled = !selectedSlot;
      }

      confirmBtn.addEventListener('click', async () => {
        if (!selectedSlot) return;
        errEl.textContent = '';
        confirmBtn.disabled = true;
        try {
          const resCreate = await window.FTBS.api.post('/api/bookings', {
            trainer_id: trainer.id,
            slot_id: selectedSlot.id,
            training_mode: document.getElementById('bookingModeSelect').value,
            notes: document.getElementById('bookingNotes').value.trim(),
          });
          window.FTBS.ui.toast(`Booked! ID: ${resCreate.booking.booking_code}`, 'success');
          window.location.href = `/pages/payment.html?booking_id=${resCreate.booking.id}`;
        } catch (err) {
          errEl.textContent = err.message;
          window.FTBS.ui.toast(err.message, 'error');
          confirmBtn.disabled = false;
        }
      });

      renderCalendar();
      renderSlots();
      updateSummary();
    } catch (err) {
      mount.innerHTML = `<div class="alert alert-danger">${esc(err.message)}</div>`;
    }
  }

  if (page === 'payment') {
    const bookingId = params.get('booking_id');
    const mount = document.getElementById('paymentContainer');
    if (!bookingId) {
      mount.innerHTML = `<div class="alert alert-danger">No booking ID provided. <a href="/pages/my-bookings.html">Go to My Bookings</a>.</div>`;
      return;
    }

    try {
      const res = await window.FTBS.api.get(`/api/bookings/${encodeURIComponent(bookingId)}`);
      const b = res.booking;

      mount.innerHTML = `
        <div class="alert alert-warning">
          <strong>College Demo Payment Simulation:</strong> No real money is transferred. Do not enter real card numbers, CVVs, or UPI PINs.
        </div>
        <div class="grid-2" style="grid-template-columns:1.3fr 1fr;align-items:start;">
          <form class="card" id="paymentForm">
            <h2 style="font-size:1.65rem;margin-bottom:0.75rem;">Select Payment Method</h2>
            <div class="form-group">
              <label class="form-label" for="payMethod">Payment Option</label>
              <select class="form-control" id="payMethod">
                <option value="UPI">UPI (Simulated)</option>
                <option value="Credit/Debit Card">Credit/Debit Card (Simulated)</option>
                <option value="Net Banking">Net Banking (Simulated)</option>
                <option value="Cash">Cash</option>
                <option value="Pay After Session">Pay After Session</option>
              </select>
            </div>
            <div class="form-group">
              <label class="form-label" for="demoOutcome">Simulated Gateway Outcome</label>
              <select class="form-control" id="demoOutcome">
                <option value="Success">Demo: Success (Marks as Paid)</option>
                <option value="Pending">Demo: Pending (Marks as Pending)</option>
                <option value="Failed">Demo: Failed (Marks as Failed, never Paid)</option>
              </select>
            </div>
            <div class="form-error" id="paymentError"></div>
            <button type="submit" class="btn btn-primary btn-block" id="paySubmitBtn">
              Complete Simulated Payment (${window.FTBS.ui.formatCurrency(b.session_fee)})
            </button>
          </form>

          <div class="card">
            <h2 style="font-size:1.65rem;margin-bottom:0.75rem;">Booking Confirmation</h2>
            <div style="display:flex;flex-direction:column;gap:0.55rem;">
              <div>Booking ID: <strong class="badge badge-lime">${esc(b.booking_code)}</strong></div>
              <div>Trainer: <strong>${esc(b.trainer_name)}</strong> (${esc(b.specialization)})</div>
              <div>Date & Time: <strong>${esc(b.booking_date)} • ${esc(b.start_time)}–${esc(b.end_time)}</strong></div>
              <div>Mode: <strong>${esc(b.training_mode)}</strong></div>
              <div>Booking Status: ${window.FTBS.ui.statusBadge(b.status)}</div>
              <hr style="border-color:var(--border-color);width:100%;">
              <div style="display:flex;justify-content:space-between;align-items:center;">
                <span>Trainer Session Fee</span>
                <strong>${window.FTBS.ui.formatCurrency(b.session_fee)}</strong>
              </div>
              <div style="display:flex;justify-content:space-between;align-items:center;">
                <span>Total Amount</span>
                <strong class="trainer-fee">${window.FTBS.ui.formatCurrency(b.session_fee)}</strong>
              </div>
            </div>
          </div>
        </div>
      `;

      document.getElementById('paymentForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const errEl = document.getElementById('paymentError');
        const btn = document.getElementById('paySubmitBtn');
        errEl.textContent = '';
        btn.disabled = true;
        try {
          const payRes = await window.FTBS.api.post('/api/payments/simulate', {
            booking_id: b.id,
            payment_method: document.getElementById('payMethod').value,
            demo_outcome: document.getElementById('demoOutcome').value,
          });
          window.FTBS.ui.toast(payRes.message, payRes.payment.payment_status === 'Failed' ? 'error' : 'success');
          window.location.href = `/pages/receipt.html?booking_id=${b.id}`;
        } catch (err) {
          errEl.textContent = err.message;
          window.FTBS.ui.toast(err.message, 'error');
          btn.disabled = false;
        }
      });
    } catch (err) {
      mount.innerHTML = `<div class="alert alert-danger">${esc(err.message)}</div>`;
    }
  }

  if (page === 'receipt') {
    const bookingId = params.get('booking_id');
    const mount = document.getElementById('receiptContainer');
    if (!bookingId) {
      mount.innerHTML = `<div class="alert alert-danger">No booking ID provided.</div>`;
      return;
    }

    try {
      const res = await window.FTBS.api.get(`/api/payments/receipt/${encodeURIComponent(bookingId)}`);
      const r = res.receipt;
      mount.innerHTML = `
        <div class="card" style="max-width:720px;margin:0 auto;">
          <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:1rem;border-bottom:1px solid var(--border-color);padding-bottom:1rem;margin-bottom:1rem;">
            <div>
              <span class="badge badge-info">SIMULATED PAYMENT RECEIPT</span>
              <h1 style="font-size:2.2rem;margin:0.4rem 0 0;">FTBS Receipt</h1>
              <div class="trainer-meta">Receipt Code: <strong>${esc(r.payment_code)}</strong></div>
            </div>
            <div style="text-align:right;">
              <div>Status: ${window.FTBS.ui.statusBadge(r.payment_status)}</div>
              <div class="trainer-meta" style="margin-top:0.35rem;">Ref: ${esc(r.transaction_ref || '-')}</div>
            </div>
          </div>

          <div class="grid-2">
            <div>
              <div class="form-label">Client Details</div>
              <div><strong>${esc(r.user_name)}</strong></div>
              <div class="trainer-meta">${esc(r.user_email)} • ${esc(r.user_phone)}</div>
            </div>
            <div>
              <div class="form-label">Session Details</div>
              <div>Booking ID: <strong>${esc(r.booking_code)}</strong></div>
              <div class="trainer-meta">${esc(r.trainer_name)} (${esc(r.specialization)})</div>
              <div class="trainer-meta">${esc(r.booking_date)} • ${esc(r.start_time)}–${esc(r.end_time)} (${esc(r.training_mode)})</div>
            </div>
          </div>

          <div style="margin:1.25rem 0;padding:1rem;background:var(--bg-elevated);border-radius:10px;display:flex;justify-content:space-between;align-items:center;">
            <div>
              <div class="trainer-meta">Payment Method</div>
              <strong>${esc(r.payment_method)} (Simulated)</strong>
            </div>
            <div style="text-align:right;">
              <div class="trainer-meta">Total Amount</div>
              <div class="trainer-fee">${window.FTBS.ui.formatCurrency(r.amount)}</div>
            </div>
          </div>

          <p class="trainer-meta" style="font-size:0.82rem;">
            Note: This receipt is generated by the FTBS college-project payment simulator. No real financial transaction occurred.
          </p>

          <div class="no-print" style="display:flex;gap:0.75rem;flex-wrap:wrap;margin-top:1.25rem;">
            <button type="button" class="btn btn-primary" onclick="window.print()">🖨 Print Receipt</button>
            <a class="btn btn-secondary" href="/pages/my-bookings.html">Go to My Bookings</a>
            ${r.payment_status !== 'Paid' ? `<a class="btn btn-outline" href="/pages/payment.html?booking_id=${r.booking_id}">Retry Simulated Payment</a>` : ''}
          </div>
        </div>
      `;
    } catch (err) {
      mount.innerHTML = `<div class="alert alert-danger">${esc(err.message)}</div>`;
    }
  }
});
