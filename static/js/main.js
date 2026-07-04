/* ============================================================
   NutriAI — main.js
   Global utilities: auth token injection, toasts, ring animator
   ============================================================ */

// ── Auth token helpers ───────────────────────────────────────
function getToken()  { return localStorage.getItem('nutriai_access_token'); }
function getUser()   { try { return JSON.parse(localStorage.getItem('nutriai_user') || 'null'); } catch(e) { return null; } }

function isLoggedIn() { return !!getToken(); }

// Redirect to login if not authenticated (call on protected pages)
function requireAuth() {
  if (!isLoggedIn()) { window.location.href = '/login'; }
}

// ── Active nav link ──────────────────────────────────────────
document.querySelectorAll('#main-nav .nav-link').forEach(link => {
  if (link.getAttribute('href') === window.location.pathname) link.classList.add('active');
});

// ── Auth nav items ───────────────────────────────────────────
// Add logout link to nav when user is logged in
document.addEventListener('DOMContentLoaded', () => {
  const navList = document.querySelector('#navMenu .navbar-nav');
  if (!navList) return;

  if (isLoggedIn()) {
    const user = getUser();
    const li = document.createElement('li');
    li.className = 'nav-item';
    li.innerHTML = `<a class="nav-link" href="#" onclick="doLogout(event)" style="color:rgba(183,255,0,0.7)!important;">Sign out</a>`;
    navList.appendChild(li);
  } else {
    // Show login/signup links if not on those pages
    if (!['/login','/signup','/'].includes(window.location.pathname)) {
      const li = document.createElement('li');
      li.className = 'nav-item';
      li.innerHTML = `<a class="nav-link" href="/login" style="color:rgba(183,255,0,0.7)!important;">Sign in</a>`;
      navList.appendChild(li);
    }
  }
});

async function doLogout(e) {
  e.preventDefault();
  try {
    await apiPost('/auth/logout', {});
  } catch(_) {}
  localStorage.removeItem('nutriai_access_token');
  localStorage.removeItem('nutriai_refresh_token');
  localStorage.removeItem('nutriai_user');
  window.location.href = '/login';
}

// ── Toast notifications ──────────────────────────────────────
function showToast(msg, duration = 3000) {
  let container = document.getElementById('toast-container');
  if (!container) {
    container = document.createElement('div');
    container.id = 'toast-container';
    document.body.appendChild(container);
  }
  const el = document.createElement('div');
  el.className = 'toast-msg';
  el.textContent = msg;
  container.appendChild(el);
  setTimeout(() => el.remove(), duration);
}

// ── Calorie ring animator ────────────────────────────────────
function animateRing(consumed, goal) {
  const circle = document.querySelector('.ring-fill');
  if (!circle) return;
  const offset = 440 - Math.min(consumed / goal, 1) * 440;
  setTimeout(() => { circle.style.strokeDashoffset = offset; }, 100);
}

// ── API helpers (auto-inject JWT) ────────────────────────────
function _authHeaders() {
  const token = getToken();
  return {
    'Content-Type': 'application/json',
    ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
  };
}

async function apiPost(url, body) {
  const res = await fetch(url, {
    method:  'POST',
    headers: _authHeaders(),
    body:    JSON.stringify(body),
  });

  // Handle auth expiry globally
  if (res.status === 401 && url !== '/auth/login') {
    showToast('Session expired — please sign in again.');
    setTimeout(() => { window.location.href = '/login'; }, 1500);
    return {};
  }

  return res.json();
}

async function apiGet(url) {
  const res = await fetch(url, { headers: _authHeaders() });

  if (res.status === 401 && url !== '/auth/login') {
    showToast('Session expired — please sign in again.');
    setTimeout(() => { window.location.href = '/login'; }, 1500);
    return {};
  }

  return res.json();
}
