/* La Tour des Nombres / Number Tower (quiz/tower_views.py, quiz/tower.py).
 *
 * Each floor is a challenge: a target and a tray of blocks. The child taps blocks to build (tap a built block to
 * take it back), then checks. The server decides: every construction that reaches the target counts. A first miss
 * says how far off the build is; a second miss shows a solution and builds a cracked floor. Challenge mode: 3
 * hearts (a missed floor costs one) and the running total stays hidden; explore mode: no hearts, total shown.
 * 10 floors; a flag at 3 good floors, turrets at 6, a crown at 9. No libraries.
 */
(function () {
  'use strict';
  const CFG = JSON.parse(document.getElementById('tw-config').textContent);
  const FR = CFG.lang === 'fr';
  const T = (fr, en) => (FR ? fr : en);
  const HEARTS = 3;
  const $ = (id) => document.getElementById(id);
  const els = {
    level: $('tw-level'), hearts: $('tw-hearts'), stars: $('tw-stars'), progress: $('tw-progress'),
    castle: $('tw-castle'), floors: $('tw-floors'), sky: $('tw-sky'), banner: $('tw-banner'),
    prompt: $('tw-prompt'), target: $('tw-target'), start: $('tw-start'), build: $('tw-build'), tray: $('tw-tray'),
    clear: $('tw-clear'), check: $('tw-check'), feedback: $('tw-feedback'), intro: $('tw-intro'), end: $('tw-end'),
    mute: $('tw-mute'),
  };
  const OPS = { '+': (x, n) => x + n, '−': (x, n) => x - n, '×': (x, n) => x * n, '÷': (x, n) => (n && x % n === 0 ? x / n : null) };

  let level = CFG.level, mode = 'challenge', running = false;
  const S = { hearts: HEARTS, n: 0, good: 0, first: 0, stars: 0, c: null, picks: [], busy: false, settled: false };

  // ── sound ──
  let audio = null, muted = localStorage.getItem('leap-muted') === '1';
  function tone(f, d, type = 'sine', v = 0.12) {
    if (muted || !audio) return;
    const t0 = audio.currentTime, o = audio.createOscillator(), g = audio.createGain();
    o.type = type; o.frequency.setValueAtTime(f, t0);
    g.gain.setValueAtTime(v, t0); g.gain.exponentialRampToValueAtTime(0.001, t0 + d);
    o.connect(g).connect(audio.destination); o.start(t0); o.stop(t0 + d);
  }
  const sfx = {
    tap: () => tone(520, 0.06, 'triangle', 0.06),
    good: () => [523, 659, 784].forEach((f, i) => setTimeout(() => tone(f, 0.14, 'square', 0.06), i * 90)),
    bad: () => tone(200, 0.3, 'sawtooth', 0.07),
    fanfare: () => [523, 659, 784, 1046, 1318].forEach((f, i) => setTimeout(() => tone(f, 0.18, 'square', 0.06), i * 110)),
  };
  function paintMute() { els.mute.textContent = muted ? '🔇' : '🔊'; }
  els.mute.addEventListener('click', () => { muted = !muted; localStorage.setItem('leap-muted', muted ? '1' : '0'); paintMute(); });
  paintMute();

  // ── server ──
  function post(url, data) {
    return fetch(url, {
      method: 'POST', credentials: 'same-origin', body: new URLSearchParams(data),
      headers: { 'X-CSRFToken': CFG.csrf, 'Content-Type': 'application/x-www-form-urlencoded' },
    }).then((r) => r.json());
  }

  // ── castle ──
  function fitCastle() {
    const need = els.castle.scrollHeight + 60, have = els.sky.clientHeight;
    const k = Math.min(1, have / need);
    els.castle.style.transform = `translateX(-50%) scale(${k})`;
  }
  function addFloor(text, cracked) {
    const f = document.createElement('div');
    f.className = 'tw-floor' + (cracked ? ' cracked' : '');
    f.textContent = text.length > 22 ? '' : text;
    f.title = text;
    els.floors.appendChild(f);
    els.castle.classList.toggle('f3', S.good >= 3);
    els.castle.classList.toggle('f6', S.good >= 6);
    els.castle.classList.toggle('f9', S.good >= 9);
    fitCastle();
  }
  let bannerTimer = null;
  function banner(text) {
    els.banner.textContent = text;
    els.banner.classList.remove('is-hidden');
    clearTimeout(bannerTimer);
    bannerTimer = setTimeout(() => els.banner.classList.add('is-hidden'), 1800);
  }

  // ── HUD ──
  function hud() {
    els.hearts.textContent = mode === 'explore' ? '🌿' : '❤️'.repeat(Math.max(0, S.hearts)) + '🤍'.repeat(Math.max(0, HEARTS - S.hearts));
    els.level.textContent = CFG.levels[level];
    els.progress.style.width = `${(100 * S.n) / CFG.floors}%`;
  }

  // ── the puzzle ──
  function value() {
    const c = S.c;
    if (!c || !S.picks.length) return null;
    const vals = S.picks.map((i) => c.values[i]);
    if (c.kind === 'sum') return vals.reduce((a, b) => a + b, 0);
    if (c.kind === 'product') return vals.reduce((a, b) => a * b, 1);
    let x = c.start;
    const path = [];
    for (const [sym, n] of vals) {
      x = OPS[sym](x, n);
      if (x === null || x < 0) return { path, bad: true };
      path.push(x);
    }
    return { path, x };
  }
  function opSign() { return S.c.kind === 'sum' ? '+' : S.c.kind === 'product' ? '×' : '→'; }

  function render() {
    const c = S.c;
    els.build.innerHTML = '';
    if (!S.picks.length) {
      const ph = document.createElement('span');
      ph.className = 'ph';
      ph.textContent = c.kind === 'chain' ? T(`Départ : ${c.start} → touche les opérations dans l’ordre`, `Start: ${c.start} → tap the operations in order`)
        : T('Touche des blocs pour construire', 'Tap blocks to build');
      els.build.appendChild(ph);
    } else {
      if (c.kind === 'chain') {
        const s0 = document.createElement('span'); s0.className = 'tw-op'; s0.textContent = String(c.start); els.build.appendChild(s0);
      }
      S.picks.forEach((i, k) => {
        if (k > 0 || c.kind === 'chain') { const o = document.createElement('span'); o.className = 'tw-op'; o.textContent = opSign(); els.build.appendChild(o); }
        const b = document.createElement('button');
        b.type = 'button'; b.className = 'tw-chip'; b.textContent = c.labels[i];
        b.setAttribute('aria-label', T(`Retirer ${c.labels[i]}`, `Remove ${c.labels[i]}`));
        b.addEventListener('click', () => { if (S.settled || S.busy) return; S.picks.splice(k, 1); sfx.tap(); render(); });
        els.build.appendChild(b);
      });
    }
    const v = document.createElement('span');
    v.className = 'tw-value';
    if (S.picks.length) {
      if (mode === 'explore') {
        const val = value();
        if (c.kind === 'chain') v.textContent = val.bad ? T('impossible ici', 'not allowed here') : `= ${val.x}`;
        else v.textContent = `= ${val}`;
      } else v.textContent = '= ?';
    }
    els.build.appendChild(v);
    els.tray.querySelectorAll('.tw-block').forEach((b) => { b.disabled = S.settled || S.picks.includes(Number(b.dataset.i)); });
    const min = c.kind === 'chain' ? 1 : 2;
    els.check.disabled = S.settled || S.busy || S.picks.length < min;
  }

  function show(c) {
    S.c = c; S.picks = []; S.settled = false;
    els.prompt.textContent = c.prompt;
    els.target.textContent = c.target;
    els.start.textContent = c.kind === 'chain' ? T(`départ : ${c.start}`, `start: ${c.start}`) : '';
    els.tray.innerHTML = '';
    c.labels.forEach((lab, i) => {
      const b = document.createElement('button');
      b.type = 'button'; b.className = 'tw-block'; b.textContent = lab; b.dataset.i = i;
      b.addEventListener('click', () => pick(i));
      els.tray.appendChild(b);
    });
    feedback('', '');
    els.check.textContent = T('Construire l’étage ✓', 'Build the floor ✓');
    render();
  }

  function pick(i) {
    if (!S.c || S.settled || S.busy || S.picks.includes(i)) return;
    S.picks.push(i);
    sfx.tap();
    render();
  }
  function feedback(text, tone_) { els.feedback.textContent = text; els.feedback.className = 'tw-feedback ' + tone_; }

  async function nextFloor() {
    if (S.n >= CFG.floors || S.hearts <= 0) return finish();
    S.busy = true;
    let c;
    try {
      const res = await fetch(`${CFG.floor_url}?topic=${encodeURIComponent(CFG.topic)}&level=${level}&lang=${CFG.lang}`, { credentials: 'same-origin' });
      c = await res.json();
    } catch (e) { S.busy = false; feedback(T('Connexion perdue, réessaie.', 'Connection lost, try again.'), 'bad'); return; }
    S.busy = false;
    if (c.limit_reached) return finish('limit');
    if (c.level && c.level !== level) { level = c.level; hud(); }
    show(c);
  }

  function describe(r) {
    if (r.reason === 'not_allowed') return T('Cette suite d’opérations ne marche pas ici (pas sous zéro, divisions exactes).', 'That sequence does not work here (no going below zero, exact divisions only).');
    const diff = Math.abs(r.value - S.c.target);
    if (S.c.kind === 'product') {
      return r.reason === 'too_big' ? T(`Ta construction donne ${r.value} : c’est trop grand.`, `Your build makes ${r.value}: too big.`)
        : T(`Ta construction donne ${r.value} : c’est trop petit.`, `Your build makes ${r.value}: too small.`);
    }
    return r.reason === 'too_big' ? T(`Ta construction donne ${r.value} : ${diff} de trop.`, `Your build makes ${r.value}: ${diff} too many.`)
      : T(`Ta construction donne ${r.value} : il manque ${diff}.`, `Your build makes ${r.value}: ${diff} short.`);
  }

  async function check() {
    if (els.check.disabled) return;
    S.busy = true; render();
    let r;
    try { r = await post(CFG.check_url, { id: S.c.id, picks: S.picks.join(',') }); } catch (e) { r = { error: 'net' }; }
    S.busy = false;
    if (r.error) { render(); feedback(T('Oups, réessaie.', 'Oops, try again.'), 'bad'); return; }
    if (r.total_stars !== undefined) els.stars.textContent = r.total_stars;
    if (!r.settled) {
      sfx.bad();
      feedback(describe(r) + ' ' + T('Change tes blocs et réessaie !', 'Change your blocks and try again!'), 'bad');
      render();
      return;
    }
    S.settled = true;
    S.n += 1;
    if (r.correct) {
      S.good += 1; S.stars += r.stars; if (r.first) S.first += 1;
      sfx.good();
      addFloor(r.built, false);
      feedback(`${T('Bravo !', 'Well done!')} ${r.built} = ${S.c.target}  +${r.stars} ⭐`, 'good');
      if (S.good === 3) banner(T('🚩 Drapeau planté !', '🚩 Flag raised!'));
      else if (S.good === 6) banner(T('🏯 Tourelles construites !', '🏯 Turrets built!'));
      else if (S.good === 9) { banner(T('👑 Une tour royale !', '👑 A royal tower!')); sfx.fanfare(); }
    } else {
      sfx.bad();
      if (mode !== 'explore') S.hearts -= 1;
      addFloor('', true);
      feedback(`${describe(r)} ${T('Une solution', 'One solution')} : ${r.solution}`, 'info');
    }
    if (r.level_change) {
      level = r.level;
      banner(r.level_change === 'up' ? T(`Niveau ${CFG.levels[level]} ! ⬆️`, `${CFG.levels[level]} level! ⬆️`)
        : T(`On passe à ${CFG.levels[level]} 🌿`, `Switching to ${CFG.levels[level]} 🌿`));
    } else if (r.mastered) {
      S.mastered = true;
      banner(T('Niveau maîtrisé ! 🏆', 'Level mastered! 🏆'));
    }
    hud();
    render();
    if (r.correct) setTimeout(nextFloor, 1300);
    else {                                    // time to read the solution
      els.check.disabled = false;
      els.check.textContent = T('Continuer →', 'Continue →');
      els.check.onclick = () => { els.check.onclick = null; nextFloor(); };
    }
  }
  els.check.addEventListener('click', () => { if (!els.check.onclick && !S.settled) check(); });
  els.clear.addEventListener('click', () => { if (S.c && !S.settled && !S.busy) { S.picks = []; render(); } });

  async function finish(why) {
    if (!running) return;
    running = false;
    const won = S.n >= CFG.floors && S.hearts > 0;
    const outcome = why === 'limit' ? 'limit' : won ? 'crossed' : 'hearts';
    const box = els.end;
    box.querySelector('[data-title]').textContent = won ? T('Tour terminée ! 🏰', 'Tower complete! 🏰')
      : outcome === 'limit' ? T('C’est tout pour aujourd’hui', 'That’s all for today') : T('Plus de cœurs !', 'Out of hearts!');
    box.querySelector('[data-floors]').textContent = `${S.good} / ${S.n}`;
    box.querySelector('[data-stars]').textContent = `+${S.stars}`;
    box.querySelector('[data-first]').textContent = S.first;
    box.querySelector('[data-best]').textContent = '';
    const nextBox = box.querySelector('[data-next]');
    nextBox.innerHTML = '';
    try {
      const d = await post(CFG.end_url, { outcome });
      box.querySelector('[data-best]').textContent = (d.new_best
        ? T(`Nouveau record : ${d.score} ⭐ ! 🎉`, `New record: ${d.score} ⭐! 🎉`)
        : T(`Ton record : ${Math.max(d.best_before, d.score)} ⭐`, `Your record: ${Math.max(d.best_before, d.score)} ⭐`))
        + ' · ' + T(`Niveau atteint : ${d.level_name}`, `Level reached: ${d.level_name}`);
      if (d.level) level = d.level;
      if (d.next) {
        const a = document.createElement('a');
        a.className = 'tw-go'; a.style.display = 'inline-flex'; a.style.alignItems = 'center'; a.style.padding = '0 1.2rem';
        a.href = d.next.url;
        a.textContent = T(`Prêt pour la suite : ${d.next.label} →`, `Ready for more: ${d.next.label} →`);
        nextBox.appendChild(a);
      }
    } catch (e) { /* the summary is a bonus */ }
    if (won) sfx.fanfare();
    box.classList.remove('is-hidden');
  }

  async function start(chosen) {
    if (chosen) mode = chosen;
    if (!audio) { try { audio = new (window.AudioContext || window.webkitAudioContext)(); } catch (e) { audio = null; } }
    els.intro.classList.add('is-hidden');
    els.end.classList.add('is-hidden');
    Object.assign(S, { hearts: HEARTS, n: 0, good: 0, first: 0, stars: 0, c: null, picks: [], busy: false, settled: false, mastered: false });
    els.floors.innerHTML = '';
    els.castle.classList.remove('f3', 'f6', 'f9');
    els.check.onclick = null;
    fitCastle();
    try { const r = await post(CFG.start_url, { topic: CFG.topic, level, mode }); if (r.level) level = r.level; } catch (e) { /* the floors open a run */ }
    running = true;
    hud();
    nextFloor();
  }
  document.querySelectorAll('[data-tw-start]').forEach((b) => b.addEventListener('click', () => start(b.dataset.twStart || null)));

  window.addEventListener('keydown', (e) => {
    if (!running || !S.c) return;
    if (/^[1-9]$/.test(e.key)) { const b = els.tray.children[Number(e.key) - 1]; if (b) pick(Number(b.dataset.i)); }
    else if (e.key === 'Backspace') { if (!S.settled && S.picks.length) { S.picks.pop(); render(); } }
    else if (e.key === 'Enter') { if (els.check.onclick) els.check.onclick(); else check(); }
  });
  window.addEventListener('pagehide', () => {
    if (!running || !navigator.sendBeacon) return;
    const fd = new FormData();
    fd.append('outcome', 'quit');
    fd.append('csrfmiddlewaretoken', CFG.csrf);
    navigator.sendBeacon(CFG.end_url, fd);
    running = false;
  });
  window.addEventListener('resize', fitCastle);
  hud();
  fitCastle();
})();
