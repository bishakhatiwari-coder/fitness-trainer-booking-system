/**
 * Controllers for login, user registration, trainer registration, and simulated password reset.
 */
document.addEventListener('DOMContentLoaded', async () => {
  const user = await window.FTBS.auth.initNavbar();
  const page = document.body.getAttribute('data-page');

  if (user && (page === 'login' || page === 'register' || page === 'trainer-register')) {
    window.FTBS.auth.redirectAfterLogin(user);
    return;
  }

  if (page === 'login') {
    const form = document.getElementById('loginForm');
    document.querySelectorAll('[data-demo-email]').forEach((btn) => {
      btn.addEventListener('click', () => {
        document.getElementById('loginEmail').value = btn.getAttribute('data-demo-email');
        document.getElementById('loginPassword').value = btn.getAttribute('data-demo-password');
      });
    });

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const errEl = document.getElementById('loginError');
      errEl.textContent = '';
      const email = document.getElementById('loginEmail').value.trim();
      const password = document.getElementById('loginPassword').value;
      if (!email || !password) {
        errEl.textContent = 'Please enter both email and password.';
        return;
      }
      const btn = form.querySelector('button[type="submit"]');
      btn.disabled = true;
      try {
        const res = await window.FTBS.api.post('/api/auth/login', { email, password });
        window.FTBS.ui.toast('Signed in successfully!', 'success');
        window.FTBS.auth.redirectAfterLogin(res.user);
      } catch (err) {
        errEl.textContent = err.message;
        window.FTBS.ui.toast(err.message, 'error');
      } finally {
        btn.disabled = false;
      }
    });
  }

  if (page === 'register') {
    const form = document.getElementById('registerForm');
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const errEl = document.getElementById('registerError');
      errEl.textContent = '';
      const payload = {
        name: document.getElementById('regName').value.trim(),
        email: document.getElementById('regEmail').value.trim(),
        phone: document.getElementById('regPhone').value.trim(),
        fitness_goal: document.getElementById('regGoal').value.trim(),
        password: document.getElementById('regPassword').value,
      };
      if (!payload.name || !payload.email || !payload.phone || payload.password.length < 6) {
        errEl.textContent = 'Please complete all required fields (password min 6 chars).';
        return;
      }
      const btn = form.querySelector('button[type="submit"]');
      btn.disabled = true;
      try {
        const res = await window.FTBS.api.post('/api/auth/register', payload);
        window.FTBS.ui.toast('Account created! Welcome to FTBS.', 'success');
        window.FTBS.auth.redirectAfterLogin(res.user);
      } catch (err) {
        errEl.textContent = err.message;
        window.FTBS.ui.toast(err.message, 'error');
      } finally {
        btn.disabled = false;
      }
    });
  }

  if (page === 'trainer-register') {
    const form = document.getElementById('trainerRegisterForm');
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const errEl = document.getElementById('trainerRegError');
      errEl.textContent = '';
      const payload = {
        name: document.getElementById('tName').value.trim(),
        email: document.getElementById('tEmail').value.trim(),
        phone: document.getElementById('tPhone').value.trim(),
        password: document.getElementById('tPassword').value,
        specialization: document.getElementById('tSpec').value,
        qualifications: document.getElementById('tQual').value.trim(),
        certifications: document.getElementById('tCerts').value.trim(),
        experience_years: document.getElementById('tExp').value,
        session_fee: document.getElementById('tFee').value,
        training_mode: document.getElementById('tMode').value,
        location: document.getElementById('tLocation').value.trim(),
        photo_url: document.getElementById('tPhotoUrl').value.trim(),
        bio: document.getElementById('tBio').value.trim(),
      };
      if (!payload.name || !payload.email || !payload.phone || !payload.qualifications || payload.password.length < 6) {
        errEl.textContent = 'Please complete all required fields (password min 6 chars).';
        return;
      }
      const btn = form.querySelector('button[type="submit"]');
      btn.disabled = true;
      try {
        const res = await window.FTBS.api.post('/api/auth/trainer-register', payload);
        window.FTBS.ui.toast('Trainer account created! Verification is Pending admin review.', 'success');
        window.FTBS.auth.redirectAfterLogin(res.user);
      } catch (err) {
        errEl.textContent = err.message;
        window.FTBS.ui.toast(err.message, 'error');
      } finally {
        btn.disabled = false;
      }
    });
  }

  if (page === 'reset-password') {
    const form = document.getElementById('resetForm');
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const errEl = document.getElementById('resetError');
      const okEl = document.getElementById('resetSuccess');
      errEl.textContent = '';
      okEl.style.display = 'none';

      const payload = {
        email: document.getElementById('rpEmail').value.trim(),
        phone: document.getElementById('rpPhone').value.trim(),
        new_password: document.getElementById('rpPassword').value,
      };
      if (!payload.email || !payload.phone || payload.new_password.length < 6) {
        errEl.textContent = 'Enter matching email, phone number, and a new password (min 6 chars).';
        return;
      }
      const btn = form.querySelector('button[type="submit"]');
      btn.disabled = true;
      try {
        const res = await window.FTBS.api.post('/api/auth/reset-password', payload);
        okEl.textContent = res.message;
        okEl.style.display = 'block';
        form.reset();
        window.FTBS.ui.toast('Password updated!', 'success');
      } catch (err) {
        errEl.textContent = err.message;
        window.FTBS.ui.toast(err.message, 'error');
      } finally {
        btn.disabled = false;
      }
    });
  }
});
