/**
 * Session management, navbar rendering, and role-based page guards.
 */
window.FTBS = window.FTBS || {};

(function () {
  let cachedUser = null;

  async function initNavbar(requiredRoles = null) {
    const navMount = document.getElementById('siteNavbar');
    let me = { user: null, unread_notifications: 0 };
    try {
      me = await window.FTBS.api.get('/api/auth/me');
      cachedUser = me.user;
    } catch (err) {
      cachedUser = null;
    }

    if (requiredRoles && (!cachedUser || !requiredRoles.includes(cachedUser.role))) {
      window.FTBS.ui.toast('Please sign in with the appropriate account to access this page.', 'error');
      const next = encodeURIComponent(window.location.pathname + window.location.search);
      setTimeout(() => {
        window.location.href = `/pages/login.html?next=${next}`;
      }, 450);
      return null;
    }

    if (navMount) {
      const u = cachedUser;
      const unread = Number(me.unread_notifications || 0);
      const currentTheme = document.documentElement.getAttribute('data-theme') || 'dark';
      let roleLinks = '';

      if (!u) {
        roleLinks = `
          <a class="nav-link" href="/pages/trainers.html">Find Trainers</a>
          <a class="nav-link" href="/pages/trainer-register.html">Become a Trainer</a>
          <a class="nav-link" href="/pages/login.html">Login</a>
          <a class="btn btn-primary btn-sm" href="/pages/register.html">Sign Up</a>
        `;
      } else if (u.role === 'user') {
        roleLinks = `
          <a class="nav-link" href="/pages/trainers.html">Find Trainers</a>
          <a class="nav-link" href="/pages/user-dashboard.html">Dashboard</a>
          <a class="nav-link" href="/pages/my-bookings.html">My Bookings</a>
          <a class="nav-link" href="/pages/reviews.html">Reviews</a>
          <a class="nav-link notif-pill" href="/pages/notifications.html">
            Alerts <span class="notif-count" id="navUnreadBadge">${unread}</span>
          </a>
          <a class="nav-link" href="/pages/user-profile.html">Profile</a>
          <button class="btn btn-outline btn-sm" id="logoutBtn" type="button">Logout</button>
        `;
      } else if (u.role === 'trainer') {
        roleLinks = `
          <a class="nav-link" href="/pages/trainer-dashboard.html">Trainer Dashboard</a>
          <a class="nav-link" href="/pages/trainer-availability.html">Availability</a>
          <a class="nav-link" href="/pages/trainer-bookings.html">Sessions</a>
          <a class="nav-link" href="/pages/trainer-profile.html">My Profile</a>
          <a class="nav-link notif-pill" href="/pages/notifications.html">
            Alerts <span class="notif-count" id="navUnreadBadge">${unread}</span>
          </a>
          <button class="btn btn-outline btn-sm" id="logoutBtn" type="button">Logout</button>
        `;
      } else if (u.role === 'admin') {
        roleLinks = `
          <a class="nav-link" href="/pages/admin-dashboard.html">Admin Dashboard</a>
          <a class="nav-link" href="/pages/admin-trainers.html">Trainers</a>
          <a class="nav-link" href="/pages/admin-users.html">Users</a>
          <a class="nav-link" href="/pages/admin-bookings.html">Bookings</a>
          <a class="nav-link" href="/pages/admin-reports.html">Reports</a>
          <button class="btn btn-outline btn-sm" id="logoutBtn" type="button">Logout</button>
        `;
      }

      navMount.innerHTML = `
        <header class="navbar">
          <div class="container nav-inner">
            <a class="brand" href="/">
              <span class="brand-mark">FT</span>
              <span>FTBS</span>
            </a>
            <button class="nav-toggle" type="button" id="mobileNavToggle" aria-label="Toggle Menu">☰ Menu</button>
            <nav class="nav-links" id="navLinksList">
              ${roleLinks}
              <button class="btn btn-secondary btn-sm" id="themeToggleBtn" type="button" aria-label="Toggle Light/Dark Mode">
                ${currentTheme === 'dark' ? '☀ Light' : '🌙 Dark'}
              </button>
            </nav>
          </div>
        </header>
      `;

      const toggleBtn = document.getElementById('themeToggleBtn');
      if (toggleBtn) toggleBtn.addEventListener('click', window.FTBS.ui.toggleTheme);

      const mobileBtn = document.getElementById('mobileNavToggle');
      const linksList = document.getElementById('navLinksList');
      if (mobileBtn && linksList) {
        mobileBtn.addEventListener('click', () => linksList.classList.toggle('open'));
      }

      const logoutBtn = document.getElementById('logoutBtn');
      if (logoutBtn) {
        logoutBtn.addEventListener('click', async () => {
          try {
            await window.FTBS.api.post('/api/auth/logout', {});
            window.location.href = '/pages/login.html';
          } catch (err) {
            window.FTBS.ui.toast(err.message, 'error');
          }
        });
      }
    }

    window.FTBS.ui.renderFooter();
    return cachedUser;
  }

  function redirectAfterLogin(user) {
    const params = new URLSearchParams(window.location.search);
    const next = params.get('next');
    if (next && next.startsWith('/')) {
      window.location.href = next;
      return;
    }
    if (user.role === 'admin') window.location.href = '/pages/admin-dashboard.html';
    else if (user.role === 'trainer') window.location.href = '/pages/trainer-dashboard.html';
    else window.location.href = '/pages/user-dashboard.html';
  }

  window.FTBS.auth = {
    initNavbar,
    redirectAfterLogin,
    getUser: () => cachedUser,
  };
})();
