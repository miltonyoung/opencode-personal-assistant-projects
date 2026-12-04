(() => {
  // Configuration
  const API_BASE = '';
  const REFRESH_MS = 5000;
  const DEFAULT_BOOTH = 'booth-1';

  // State
  let parties = [];
  let booths = [];
  let activeSession = null;
  let activePartyId = null;
  let refreshTimer = null;
  let currentBooth = localStorage.getItem('sunday_album_booth') || DEFAULT_BOOTH;

  // DOM refs
  const partiesList = document.getElementById('party-list');
  const walkupList = document.getElementById('walkup-list');
  const walkupToggle = document.getElementById('walkup-toggle');
  const walkupCard = document.querySelector('.walkup-card');
  const activeStatus = document.getElementById('active-status');
  const activePartyName = document.getElementById('active-party-name');
  const activeHint = document.getElementById('active-hint');
  const activeSessionCard = document.getElementById('active-session-card');
  const endSessionBtn = document.getElementById('end-session-btn');
  const activeOverlay = document.getElementById('active-overlay');
  const mainGrid = document.getElementById('main-grid');
  const overlayPartyName = document.getElementById('overlay-party-name');
  const overlayPartyId = document.getElementById('overlay-party-id');
  const overlayAlbumUrl = document.getElementById('overlay-album-url');
  const overlayEndBtn = document.getElementById('overlay-end-btn');
  const refreshBtn = document.getElementById('refresh-btn');
  const partySearch = document.getElementById('party-search');
  const boothSelect = document.getElementById('booth-select');
  const toasts = document.getElementById('toasts');
  const modalOverlay = document.getElementById('modal-overlay');
  const modalTitle = document.getElementById('modal-title');
  const modalBody = document.getElementById('modal-body');

  // Helpers
  function boothQuery(path) {
    const sep = path.includes('?') ? '&' : '?';
    return `${path}${sep}booth_id=${encodeURIComponent(currentBooth)}`;
  }

  async function api(method, path, body) {
    const url = `${API_BASE}${boothQuery(path)}`;
    const options = { method, headers: {} };
    if (body) {
      options.headers['Content-Type'] = 'application/json';
      options.body = JSON.stringify(body);
    }
    const response = await fetch(url, options);
    let data = null;
    const text = await response.text();
    if (text) {
      try { data = JSON.parse(text); } catch { data = text; }
    }
    if (!response.ok) {
      const detail = data?.detail || data?.message || text || `HTTP ${response.status}`;
      throw new Error(detail);
    }
    return data;
  }

  async function apiNoBooth(method, path, body) {
    const url = `${API_BASE}${path}`;
    const options = { method, headers: {} };
    if (body) {
      options.headers['Content-Type'] = 'application/json';
      options.body = JSON.stringify(body);
    }
    const response = await fetch(url, options);
    let data = null;
    const text = await response.text();
    if (text) {
      try { data = JSON.parse(text); } catch { data = text; }
    }
    if (!response.ok) {
      const detail = data?.detail || data?.message || text || `HTTP ${response.status}`;
      throw new Error(detail);
    }
    return data;
  }

  function setBooth(boothId) {
    if (!boothId) return;
    currentBooth = boothId;
    localStorage.setItem('sunday_album_booth', boothId);
    boothSelect.value = boothId;
    loadData();
  }

  function initBoothSelector() {
    boothSelect.onchange = (e) => setBooth(e.target.value);
  }

  async function loadBooths() {
    try {
      booths = await apiNoBooth('GET', '/booths') || [];
    } catch (err) {
      console.error('Failed to load booths:', err);
      booths = [];
    }

    boothSelect.innerHTML = '';

    if (booths.length === 0) {
      const opt = document.createElement('option');
      opt.value = '';
      opt.textContent = 'No booths configured';
      opt.disabled = true;
      opt.selected = true;
      boothSelect.appendChild(opt);
      return;
    }

    // If current booth is not in the list, fall back to the first booth.
    const validIds = booths.map(b => b.id);
    if (!validIds.includes(currentBooth)) {
      currentBooth = validIds[0];
      localStorage.setItem('sunday_album_booth', currentBooth);
    }

    booths.forEach(b => {
      const opt = document.createElement('option');
      opt.value = b.id;
      opt.textContent = b.name || b.id;
      boothSelect.appendChild(opt);
    });

    boothSelect.value = currentBooth;
  }

  function toast(message, type = 'error') {
    const el = document.createElement('div');
    el.className = `toast ${type}`;
    el.textContent = message;
    toasts.appendChild(el);
    requestAnimationFrame(() => el.classList.add('show'));
    setTimeout(() => {
      el.classList.remove('show');
      setTimeout(() => el.remove(), 200);
    }, 3000);
  }

  function showModal(title, contentHtml) {
    modalTitle.textContent = title;
    modalBody.innerHTML = contentHtml;
    modalOverlay.classList.add('open');
  }

  function closeModal() {
    modalOverlay.classList.remove('open');
    modalBody.innerHTML = '';
  }

  function setLoading(btn, loading) {
    if (!btn) return;
    btn.disabled = loading;
    const original = btn.dataset.label || btn.textContent;
    if (loading) {
      btn.dataset.label = original;
      btn.innerHTML = '<span class="spinner" aria-hidden="true"></span> <span class="sr-only">Loading</span>';
    } else {
      btn.textContent = original;
    }
  }

  function formatPhone(value) {
    // Strip non-digits
    const digits = value.replace(/\D/g, '');
    if (digits.length === 10) {
      return `(${digits.slice(0, 3)}) ${digits.slice(3, 6)}-${digits.slice(6)}`;
    }
    return value;
  }

  function partySubtitle(p) {
    const parts = [];
    if (p.contact_name) parts.push(p.contact_name);
    if (p.contact_email) parts.push(p.contact_email);
    if (p.contact_phone) parts.push(formatPhone(p.contact_phone));
    return parts.join(' · ') || 'No contact info';
  }

  function findParty(id) {
    return parties.find(p => p.id === id);
  }

  // Render
  function getAlbumUrl(partyId) {
    return `${window.location.origin}/album/${encodeURIComponent(partyId)}`;
  }

  function renderQrCode(url) {
    const container = document.getElementById('qr-code');
    if (!container || typeof QRCode === 'undefined') return;
    container.innerHTML = '';
    new QRCode(container, {
      text: url,
      width: 280,
      height: 280,
      colorDark: '#000000',
      colorLight: '#ffffff',
      correctLevel: QRCode.CorrectLevel.M,
    });
  }

  function getAlbumUrl(partyId) {
    const party = findParty(partyId);
    if (party?.album_url) return party.album_url;
    return `${window.location.origin}/album/${encodeURIComponent(partyId)}`;
  }

  function renderActiveStatus() {
    if (activeSession) {
      const party = findParty(activeSession.party_id);
      const name = party ? party.party_name : activeSession.party_id;
      const albumUrl = getAlbumUrl(activeSession.party_id);

      activeStatus.className = 'status-pill active';
      activeStatus.innerHTML = '<span class="dot" aria-hidden="true"></span> Session active';
      activePartyName.textContent = name;
      activeHint.textContent = activeSession.party_id;
      activeSessionCard.classList.add('session-active');
      endSessionBtn.style.display = 'inline-flex';
      endSessionBtn.onclick = () => endSession(endSessionBtn);

      activeOverlay.classList.remove('hidden');
      mainGrid.classList.add('hidden');
      overlayPartyName.textContent = name;
      overlayPartyId.textContent = activeSession.party_id;
      overlayAlbumUrl.textContent = albumUrl;
      overlayEndBtn.onclick = () => endSession(overlayEndBtn);
      renderQrCode(albumUrl);
    } else {
      activeStatus.className = 'status-pill';
      activeStatus.innerHTML = '<span class="dot" aria-hidden="true"></span> No active session';
      activePartyName.textContent = 'No active session';
      activeHint.textContent = 'Select a party below to start';
      activeSessionCard.classList.remove('session-active');
      endSessionBtn.style.display = 'none';
      endSessionBtn.onclick = null;

      activeOverlay.classList.add('hidden');
      mainGrid.classList.remove('hidden');
    }
  }

  function renderPartyList(filter = '') {
    const term = filter.trim().toLowerCase();
    const regularParties = parties.filter(p =>
      !p.is_walkup && (
        p.party_name.toLowerCase().includes(term) ||
        (p.contact_name || '').toLowerCase().includes(term) ||
        (p.contact_email || '').toLowerCase().includes(term) ||
        (p.contact_phone || '').includes(term)
      )
    );

    if (regularParties.length === 0) {
      partiesList.innerHTML = `
        <div class="empty-state">
          <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"></path><circle cx="9" cy="7" r="4"></circle><path d="M23 21v-2a4 4 0 0 0-3-3.87"></path><path d="M16 3.13a4 4 0 0 1 0 7.75"></path></svg>
          <p>No parties found.</p>
        </div>
      `;
      return;
    }

    partiesList.innerHTML = regularParties.map(p => {
      const isActive = activeSession && activeSession.party_id === p.id;
      return `
        <div class="party-item ${isActive ? 'active-party' : ''}" data-id="${escapeHtml(p.id)}">
          <div class="party-info">
            <p class="party-name">${escapeHtml(p.party_name)}${isActive ? ' <span style="color:var(--success);font-size:.85rem;">● ACTIVE</span>' : ''}</p>
            <p class="party-meta">${escapeHtml(partySubtitle(p))}</p>
          </div>
          <div class="party-actions">
            ${isActive
              ? `<button class="btn btn-danger btn-sm end-party" data-id="${escapeHtml(p.id)}">End</button>`
              : `<button class="btn btn-primary btn-sm start-party" data-id="${escapeHtml(p.id)}">Start</button>`
            }
            <button class="btn btn-secondary btn-sm qr-party" data-id="${escapeHtml(p.id)}">QR</button>
            <button class="btn btn-secondary btn-sm edit-party" data-id="${escapeHtml(p.id)}">Edit</button>
            <button class="btn btn-secondary btn-sm delete-party" data-id="${escapeHtml(p.id)}">Delete</button>
          </div>
        </div>
      `;
    }).join('');

    // Bind buttons
    partiesList.querySelectorAll('.start-party').forEach(btn => {
      btn.onclick = () => startSession(btn.dataset.id, btn);
    });
    partiesList.querySelectorAll('.end-party').forEach(btn => {
      btn.onclick = () => endSession(endSessionBtn);
    });
    partiesList.querySelectorAll('.qr-party').forEach(btn => {
      btn.onclick = () => openPartyQr(btn.dataset.id);
    });
    partiesList.querySelectorAll('.edit-party').forEach(btn => {
      btn.onclick = () => openEditParty(btn.dataset.id);
    });
    partiesList.querySelectorAll('.delete-party').forEach(btn => {
      btn.onclick = () => confirmDeleteParty(btn.dataset.id);
    });
  }

  function renderWalkupList() {
    const walkups = parties.filter(p => p.is_walkup);

    if (walkups.length === 0) {
      walkupList.innerHTML = `
        <div class="empty-state">
          <p>No walk-ups yet.</p>
        </div>
      `;
      return;
    }

    walkupList.innerHTML = walkups.map(p => `
      <div class="party-item walkup-item" data-id="${escapeHtml(p.id)}">
        <div class="party-info">
          <p class="party-name">${escapeHtml(p.party_name)}</p>
          <p class="party-meta">${escapeHtml(partySubtitle(p))}</p>
        </div>
        <div class="party-actions">
          <button class="btn btn-secondary btn-sm delete-party" data-id="${escapeHtml(p.id)}">Delete</button>
        </div>
      </div>
    `).join('');

    walkupList.querySelectorAll('.delete-party').forEach(btn => {
      btn.onclick = () => confirmDeleteParty(btn.dataset.id);
    });
  }

  function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }

  // Data ops
  async function loadData() {
    try {
      await loadBooths();
      const [partiesData, activeData, health] = await Promise.all([
        api('GET', '/parties'),
        api('GET', '/sessions/active'),
        api('GET', '/health'),
      ]);
      parties = partiesData || [];
      activeSession = activeData;
      activePartyId = health?.active_party || null;
      document.getElementById('event-name').textContent = health?.booth_id || currentBooth;
      renderActiveStatus();
      renderPartyList(partySearch.value);
      renderWalkupList();
    } catch (err) {
      console.error(err);
      toast(`Failed to load data: ${err.message}`, 'error');
    }
  }

  async function refreshPartyAlbumUrl(partyId) {
    try {
      const result = await api('POST', `/album/${encodeURIComponent(partyId)}/link`);
      return result?.album_url || null;
    } catch (err) {
      console.error('Failed to create album link:', err);
      return null;
    }
  }

  async function startSession(partyId, btn = null) {
    setLoading(btn, true);
    try {
      const session = await api('POST', `/sessions/start?party_id=${encodeURIComponent(partyId)}`);
      activeSession = session;

      // Generate the DSM share link so the QR code points at the public NAS URL.
      const albumUrl = await refreshPartyAlbumUrl(partyId);
      if (albumUrl) {
        const party = findParty(partyId);
        if (party) party.album_url = albumUrl;
      }

      renderActiveStatus();
      renderPartyList(partySearch.value);
      renderWalkupList();
      toast('Session started', 'success');
    } catch (err) {
      toast(err.message, 'error');
    } finally {
      setLoading(btn, false);
    }
  }

  async function endSession(btn = endSessionBtn) {
    setLoading(btn, true);
    try {
      const session = await api('POST', '/sessions/active/end');
      activeSession = session;
      renderActiveStatus();
      renderPartyList(partySearch.value);
      renderWalkupList();
      toast('Session ended', 'success');
    } catch (err) {
      toast(err.message, 'error');
    } finally {
      setLoading(btn, false);
    }
  }

  function openNewParty() {
    showModal('New Party', `
      <form id="party-form">
        <div class="form-group">
          <label for="party-name">Party Name</label>
          <input id="party-name" type="text" placeholder="e.g. Johnson Family" required>
        </div>
        <div class="form-group">
          <label for="contact-email">Email <span style="color:var(--danger)">*</span></label>
          <input id="contact-email" type="email" placeholder="host@example.com" required>
        </div>
        <div class="form-group">
          <label for="contact-name">Contact Name</label>
          <input id="contact-name" type="text" placeholder="Jane Johnson">
        </div>
        <div class="form-group">
          <label for="contact-phone">Phone</label>
          <input id="contact-phone" type="tel" placeholder="(555) 123-4567">
        </div>
        <div class="form-actions">
          <button type="button" class="btn btn-secondary" id="cancel-btn">Cancel</button>
          <button type="submit" class="btn btn-primary">Create</button>
        </div>
      </form>
    `);
    document.getElementById('cancel-btn').onclick = closeModal;
    document.getElementById('party-form').onsubmit = async (e) => {
      e.preventDefault();
      const body = {
        party_name: document.getElementById('party-name').value.trim(),
        contact_email: document.getElementById('contact-email').value.trim(),
        contact_name: document.getElementById('contact-name').value.trim() || null,
        contact_phone: document.getElementById('contact-phone').value.trim() || null,
      };
      const submit = e.submitter;
      setLoading(submit, true);
      try {
        const party = await api('POST', '/parties', body);
        closeModal();
        await loadData();
        toast(`Party created: ${party.id}`, 'success');
      } catch (err) {
        toast(err.message, 'error');
      } finally {
        setLoading(submit, false);
      }
    };
  }

  function openWalkUp() {
    showModal('Walk-Up Party', `
      <form id="walkup-form">
        <div class="form-group">
          <label for="walkup-name">First Name / Party Name</label>
          <input id="walkup-name" type="text" placeholder="e.g. Sarah">
        </div>
        <div class="form-group">
          <label for="walkup-email">Email <span style="color:var(--danger)">*</span></label>
          <input id="walkup-email" type="email" placeholder="guest@example.com" required>
        </div>
        <div class="form-group">
          <label for="walkup-phone">Phone</label>
          <input id="walkup-phone" type="tel" placeholder="(555) 123-4567">
        </div>
        <div class="form-actions">
          <button type="button" class="btn btn-secondary" id="cancel-walkup">Cancel</button>
          <button type="submit" class="btn btn-primary">Create & Start</button>
        </div>
      </form>
    `);
    document.getElementById('cancel-walkup').onclick = closeModal;
    document.getElementById('walkup-form').onsubmit = async (e) => {
      e.preventDefault();
      const body = {
        party_name: document.getElementById('walkup-name').value.trim() || null,
        contact_email: document.getElementById('walkup-email').value.trim(),
        contact_phone: document.getElementById('walkup-phone').value.trim() || null,
      };
      const submit = e.submitter;
      setLoading(submit, true);
      try {
        const party = await api('POST', '/parties/walk-up', body);
        closeModal();
        await loadData();
        toast(`Walk-up started: ${party.id}`, 'success');
      } catch (err) {
        toast(err.message, 'error');
      } finally {
        setLoading(submit, false);
      }
    };
  }

  async function openPartyQr(id) {
    const p = findParty(id);
    if (!p) return;

    showModal('Party Album Link', `
      <p>Generating link for <strong>${escapeHtml(p.party_name)}</strong>...</p>
      <div id="qr-modal-loading" class="empty-state"><div class="spinner" style="border-color:rgba(0,0,0,0.2);border-top-color:var(--primary)"></div></div>
      <div id="qr-modal-content" style="display:none;text-align:center">
        <div class="qr-frame"><div id="qr-modal-code"></div></div>
        <p id="qr-modal-url" style="word-break:break-all;color:var(--muted);"></p>
      </div>
    `);

    try {
      const result = await api('POST', `/album/${encodeURIComponent(id)}/link`);
      const albumUrl = result?.album_url || getAlbumUrl(id);
      p.album_url = albumUrl;

      document.getElementById('qr-modal-loading').style.display = 'none';
      const content = document.getElementById('qr-modal-content');
      content.style.display = 'block';
      document.getElementById('qr-modal-url').textContent = albumUrl;

      const container = document.getElementById('qr-modal-code');
      container.innerHTML = '';
      new QRCode(container, {
        text: albumUrl,
        width: 280,
        height: 280,
        colorDark: '#000000',
        colorLight: '#ffffff',
        correctLevel: QRCode.CorrectLevel.M,
      });
    } catch (err) {
      toast(err.message, 'error');
      closeModal();
    }
  }

  function openEditParty(id) {
    const p = findParty(id);
    if (!p) return;
    showModal('Edit Party', `
      <form id="edit-form" data-id="${escapeHtml(id)}">
        <div class="form-group">
          <label>Party ID</label>
          <input type="text" value="${escapeHtml(p.id)}" disabled>
        </div>
        <div class="form-group">
          <label for="edit-party-name">Party Name</label>
          <input id="edit-party-name" type="text" value="${escapeHtml(p.party_name)}" required>
        </div>
        <div class="form-group">
          <label for="edit-contact-email">Email</label>
          <input id="edit-contact-email" type="email" value="${escapeHtml(p.contact_email || '')}" required>
        </div>
        <div class="form-group">
          <label for="edit-contact-name">Contact Name</label>
          <input id="edit-contact-name" type="text" value="${escapeHtml(p.contact_name || '')}">
        </div>
        <div class="form-group">
          <label for="edit-contact-phone">Phone</label>
          <input id="edit-contact-phone" type="tel" value="${escapeHtml(p.contact_phone || '')}">
        </div>
        <div class="form-actions">
          <button type="button" class="btn btn-secondary" id="cancel-edit">Cancel</button>
          <button type="submit" class="btn btn-primary">Save Changes</button>
        </div>
      </form>
    `);
    document.getElementById('cancel-edit').onclick = closeModal;
    document.getElementById('edit-form').onsubmit = async (e) => {
      e.preventDefault();
      const partyId = e.target.dataset.id;
      const body = {
        party_name: document.getElementById('edit-party-name').value.trim(),
        contact_email: document.getElementById('edit-contact-email').value.trim(),
        contact_name: document.getElementById('edit-contact-name').value.trim() || null,
        contact_phone: document.getElementById('edit-contact-phone').value.trim() || null,
      };
      const submit = e.submitter;
      setLoading(submit, true);
      try {
        await api('PUT', `/parties/${encodeURIComponent(partyId)}`, body);
        closeModal();
        await loadData();
        toast('Party updated', 'success');
      } catch (err) {
        toast(err.message, 'error');
      } finally {
        setLoading(submit, false);
      }
    };
  }

  function confirmDeleteParty(id) {
    const p = findParty(id);
    const name = p ? p.party_name : id;
    showModal('Delete Party?', `
      <p>This will permanently delete <strong>${escapeHtml(name)}</strong>.</p>
      <p style="color:var(--muted);font-size:.95rem;">If this party has sessions, you must force-delete them too.</p>
      <div class="form-actions">
        <button class="btn btn-secondary" id="cancel-delete">Cancel</button>
        <button class="btn btn-danger" id="confirm-delete">Delete</button>
        <button class="btn btn-danger" id="force-delete">Force Delete</button>
      </div>
    `);
    document.getElementById('cancel-delete').onclick = closeModal;
    document.getElementById('confirm-delete').onclick = async () => {
      await doDelete(id, false);
    };
    document.getElementById('force-delete').onclick = async () => {
      await doDelete(id, true);
    };
  }

  async function doDelete(id, force) {
    try {
      await api('DELETE', `/parties/${encodeURIComponent(id)}${force ? '?force=true' : ''}`);
      closeModal();
      await loadData();
      toast(force ? 'Party and sessions deleted' : 'Party deleted', 'success');
    } catch (err) {
      toast(err.message, 'error');
    }
  }

  // Walk-up panel toggle
  function initWalkupToggle() {
    walkupToggle.onclick = () => {
      const expanded = walkupCard.classList.toggle('collapsed');
      walkupToggle.setAttribute('aria-expanded', String(!expanded));
    };
  }

  // Event bindings
  document.getElementById('new-party-btn').onclick = openNewParty;
  document.getElementById('walkup-btn').onclick = openWalkUp;
  refreshBtn.onclick = () => {
    refreshBtn.disabled = true;
    loadData().finally(() => {
      refreshBtn.disabled = false;
    });
  };
  partySearch.oninput = () => renderPartyList(partySearch.value);
  modalOverlay.onclick = (e) => {
    if (e.target === modalOverlay) closeModal();
  };
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closeModal();
  });

  // Polling
  function scheduleRefresh() {
    if (refreshTimer) clearInterval(refreshTimer);
    refreshTimer = setInterval(loadData, REFRESH_MS);
  }

  // Init
  initBoothSelector();
  initWalkupToggle();
  loadData().then(scheduleRefresh);
})();
