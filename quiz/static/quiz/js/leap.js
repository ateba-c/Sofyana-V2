/* Island Hop / Saute-Îles — Sofyana's first arcade game (quiz/game_views.py).
 *
 * The child stands on an island; three islands float ahead, each carrying an answer. Tap (or press 1/2/3) the
 * right one to jump. A wrong island crumbles, the child splashes into the sea, loses a heart and is shown the
 * full fact before swimming up onto the right island. The island under the child slowly sinks: waiting too long
 * counts as a miss. A run is 20 jumps or 3 hearts. Every pick is posted to the server, which checks and records it.
 * Two modes: challenge (hearts + sinking clock) and explore (no hearts, no clock). The server opens a run at
 * Play, adapts its level as the child answers (level_change in an answer) and closes it at the end.
 * No libraries, no external assets: canvas drawing, emoji and WebAudio blips.
 */
(function () {
  'use strict';
  const CFG = JSON.parse(document.getElementById('leap-config').textContent);
  const FR = CFG.lang === 'fr';
  const T = (fr, en) => (FR ? fr : en);
  const RUN_LENGTH = 20;
  const HEARTS = 3;
  let level = CFG.level;
  let mode = 'challenge';
  const sinkSeconds = () => CFG.sink[level] || 12;
  const explore = () => mode === 'explore';

  const stage = document.getElementById('leap-stage');
  const canvas = document.getElementById('leap-canvas');
  const ctx = canvas.getContext('2d');
  const qEl = document.getElementById('leap-question');
  const hudHearts = document.getElementById('leap-hearts');
  const hudStars = document.getElementById('leap-stars');
  const hudStreak = document.getElementById('leap-streak');
  const hudProgress = document.getElementById('leap-progress');
  const intro = document.getElementById('leap-intro');
  const endBox = document.getElementById('leap-end');
  const muteBtn = document.getElementById('leap-mute');
  const levelEl = document.getElementById('leap-level');
  let running = false;

  // ── Sound (synthesised, so nothing to download) ───────────────────────────
  let audio = null;
  let muted = localStorage.getItem('leap-muted') === '1';
  function tone(freq, dur, type = 'sine', vol = 0.15, slide = 0) {
    if (muted || !audio) return;
    const t0 = audio.currentTime;
    const o = audio.createOscillator();
    const g = audio.createGain();
    o.type = type;
    o.frequency.setValueAtTime(freq, t0);
    if (slide) o.frequency.exponentialRampToValueAtTime(Math.max(40, freq + slide), t0 + dur);
    g.gain.setValueAtTime(vol, t0);
    g.gain.exponentialRampToValueAtTime(0.001, t0 + dur);
    o.connect(g).connect(audio.destination);
    o.start(t0);
    o.stop(t0 + dur);
  }
  const sfx = {
    jump: () => tone(330, 0.25, 'triangle', 0.12, 330),
    good: () => { tone(660, 0.12, 'square', 0.07); setTimeout(() => tone(990, 0.2, 'square', 0.07), 110); },
    combo: () => [523, 659, 784, 1046].forEach((f, i) => setTimeout(() => tone(f, 0.15, 'square', 0.06), i * 90)),
    bad: () => tone(220, 0.35, 'sawtooth', 0.08, -120),
    splash: () => tone(140, 0.4, 'triangle', 0.14, -80),
  };
  function paintMute() { muteBtn.textContent = muted ? '🔇' : '🔊'; }
  muteBtn.addEventListener('click', () => {
    muted = !muted;
    localStorage.setItem('leap-muted', muted ? '1' : '0');
    paintMute();
  });
  paintMute();

  // ── Layout ────────────────────────────────────────────────────────────────
  let W = 0, H = 0, DPR = 1;
  function resize() {
    const r = stage.getBoundingClientRect();
    DPR = Math.min(2, window.devicePixelRatio || 1);
    W = r.width; H = r.height;
    canvas.width = Math.round(W * DPR);
    canvas.height = Math.round(H * DPR);
    canvas.style.width = W + 'px';
    canvas.style.height = H + 'px';
    ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
  }
  const islandW = () => Math.min(170, Math.max(92, W * 0.24));
  const homeX = () => W * 0.2;
  const aheadX = () => W * 0.74;
  const seaY = () => H * 0.88;
  const laneY = (i) => H * [0.29, 0.53, 0.77][i];
  const laneDX = (i) => W * [-0.04, 0.06, -0.04][i];   // zigzag, so the signs never sit on the island above

  // ── State ─────────────────────────────────────────────────────────────────
  const S = {
    phase: 'intro', cam: 0, camFrom: 0, camTo: 0, t: 0,
    home: null, targets: [], player: { x: 0, y: 0, vy: 0, squash: 0, swim: false },
    queue: [], current: null, askedAt: 0, picked: null, result: null, fetching: false, limit: false,
    hearts: HEARTS, done: 0, correct: 0, streak: 0, bestStreak: 0, starsEarned: 0,
    particles: [], banner: null, clouds: [],
  };

  function newIsland(x, y, label) {
    return { x, y, label, state: 'idle', dy: 0, alpha: 1, glow: 0, shake: 0 };
  }

  // ── Server ────────────────────────────────────────────────────────────────
  async function fetchBatch() {
    if (S.fetching || S.limit) return;
    S.fetching = true;
    try {
      const asked = level;
      const u = `${CFG.batch_url}?topic=${encodeURIComponent(CFG.topic)}&level=${level}&lang=${CFG.lang}`;
      const res = await fetch(u, { credentials: 'same-origin' });
      const data = await res.json();
      if (asked === level) S.queue.push(...data.questions);   // a batch from before a level change is dropped
      if (data.limit_reached) S.limit = true;
    } catch (e) {
      console.warn('[leap] batch failed', e);
    } finally {
      S.fetching = false;
    }
  }

  function postAnswer(q, choice, ms) {
    const body = new URLSearchParams({ id: q.id, choice: choice === null ? '' : String(choice), ms: String(ms) });
    return fetch(CFG.answer_url, {
      method: 'POST', credentials: 'same-origin', body,
      headers: { 'X-CSRFToken': CFG.csrf, 'Content-Type': 'application/x-www-form-urlencoded' },
    }).then((r) => r.json());
  }

  function post(url, data) {
    return fetch(url, {
      method: 'POST', credentials: 'same-origin', body: new URLSearchParams(data),
      headers: { 'X-CSRFToken': CFG.csrf, 'Content-Type': 'application/x-www-form-urlencoded' },
    }).then((r) => r.json());
  }

  function showLevel() { if (levelEl) levelEl.textContent = CFG.levels[level] + (explore() ? ' · 🌿' : ''); }

  // the server moved the level (8 fast right answers in a row, or misses in explore mode)
  function adapt(r) {
    if (r.mastered) {
      S.mastered = true;
      S.banner = { text: T('Niveau maîtrisé ! 🏆', 'Level mastered! 🏆'), life: 1.8 };
      return;
    }
    if (!r.level_change || r.level === level) return;
    level = r.level;
    S.queue = [];                       // the questions fetched ahead were for the old level
    fetchBatch();
    showLevel();
    S.banner = r.level_change === 'up'
      ? { text: T(`Niveau ${CFG.levels[level]} ! ⬆️`, `${CFG.levels[level]} level! ⬆️`), life: 1.8 }
      : { text: T(`On passe à ${CFG.levels[level]} 🌿`, `Switching to ${CFG.levels[level]} 🌿`), life: 1.8 };
    if (r.level_change === 'up') sfx.combo();
  }

  // ── Flow ──────────────────────────────────────────────────────────────────
  async function nextQuestion() {
    if (S.hearts <= 0 || S.done >= RUN_LENGTH) return finish();
    if (S.queue.length < 3) fetchBatch();
    if (!S.queue.length) {
      await fetchBatch();
      if (!S.queue.length) return finish();
    }
    const q = S.queue.shift();
    S.current = q;
    const baseX = S.home.x + (aheadX() - homeX());
    S.targets = q.choices.map((c, i) => newIsland(baseX + laneDX(i), laneY(i), c));
    S.targets.forEach((t, i) => { t.alpha = 0; t.dy = 30 + i * 12; });
    qEl.textContent = `${q.text} = ?`;
    qEl.classList.remove('is-hidden');
    S.picked = null; S.result = null;
    S.askedAt = performance.now();
    S.phase = 'ask';
    S.t = 0;
  }

  function pick(i) {
    if (S.phase !== 'ask') return;
    const target = S.targets[i];
    if (!target) return;
    S.picked = i;
    const ms = Math.round(performance.now() - S.askedAt);
    postAnswer(S.current, target.label, ms).then((r) => { S.result = r; adapt(r); }).catch(() => {
      S.result = { correct: false, answer: null, fact: '', error: true };
    });
    S.phase = 'jump';
    S.t = 0;
    S.jumpFrom = { x: S.player.x, y: S.player.y };
    sfx.jump();
  }

  function timeOut() {
    S.picked = null;
    postAnswer(S.current, null, sinkSeconds() * 1000).then((r) => { S.result = r; adapt(r); }).catch(() => {
      S.result = { correct: false, answer: null, fact: '', error: true };
    });
    S.phase = 'fall';
    S.t = 0;
    S.player.vy = 0;
    sfx.bad();
  }

  function resolveLanding() {
    const r = S.result;
    const target = S.targets[S.picked];
    S.done += 1;
    if (r.correct) {
      S.correct += 1; S.streak += 1; S.bestStreak = Math.max(S.bestStreak, S.streak);
      S.starsEarned += r.stars || 0;
      target.state = 'good'; target.glow = 1;
      burst(target.x - S.cam, target.y - 10, ['⭐', '✨'], 10);
      if (S.streak > 0 && S.streak % 5 === 0) {
        sfx.combo();
        S.banner = { text: T(`Série de ${S.streak} ! 🔥`, `${S.streak} in a row! 🔥`), life: 1.6 };
        burst(W / 2, H * 0.3, ['🎉', '⭐', '🌟'], 18);
      } else sfx.good();
      if (r.total_stars !== undefined) hudStars.textContent = r.total_stars;
      S.home = target;
      S.phase = 'scroll';
      S.camFrom = S.cam; S.camTo = target.x - homeX();
      S.t = 0;
      qEl.classList.add('is-hidden');
    } else {
      S.streak = 0;
      target.state = 'bad'; target.shake = 1;
      sfx.bad();
      S.phase = 'crumble';
      S.t = 0;
    }
    updateHud();
  }

  function startReveal() {
    const r = S.result || {};
    if (!explore()) S.hearts -= 1;
    if (S.picked === null) { S.done += 1; S.streak = 0; }
    updateHud();
    const right = S.targets.find((t) => String(t.label) === String(r.answer));
    if (right) right.glow = 1, right.state = 'good';
    S.banner = { text: r.fact ? r.fact : T('Oups !', 'Oops!'), life: 2.2, teach: true };
    qEl.classList.add('is-hidden');
    S.phase = 'reveal';
    S.t = 0;
    S.rightIsland = right || S.targets[1];
  }

  function updateHud() {
    hudHearts.textContent = explore() ? '🌿' : '❤️'.repeat(Math.max(0, S.hearts)) + '🤍'.repeat(Math.max(0, HEARTS - S.hearts));
    hudStreak.textContent = S.streak >= 2 ? `🔥 ${S.streak}` : '';
    hudProgress.style.width = `${(100 * S.done) / RUN_LENGTH}%`;
  }

  async function finish() {
    if (S.phase === 'end') return;
    S.phase = 'end';
    running = false;
    qEl.classList.add('is-hidden');
    const won = S.done >= RUN_LENGTH && S.hearts > 0;
    const outcome = won ? 'crossed' : S.limit && S.hearts > 0 ? 'limit' : 'hearts';
    endBox.querySelector('[data-title]').textContent = won
      ? T('Traversée réussie ! 🏁', 'You made it across! 🏁')
      : S.limit && S.hearts > 0 ? T('C’est tout pour aujourd’hui', 'That’s all for today')
      : T('Plus de cœurs !', 'Out of hearts!');
    endBox.querySelector('[data-correct]').textContent = `${S.correct} / ${S.done}`;
    endBox.querySelector('[data-stars]').textContent = `+${S.starsEarned}`;
    endBox.querySelector('[data-streak]').textContent = S.bestStreak;
    endBox.querySelector('[data-best]').textContent = '';
    const list = endBox.querySelector('[data-review]');
    list.innerHTML = '';
    const nextBox = endBox.querySelector('[data-next]');
    if (nextBox) nextBox.innerHTML = '';
    try {
      const data = await post(CFG.end_url, { outcome });
      const lvl = T(`Niveau atteint : ${data.level_name}`, `Level reached: ${data.level_name}`);
      endBox.querySelector('[data-best]').textContent = (data.new_best
        ? T(`Nouveau record : ${data.score} ⭐ ! 🎉`, `New record: ${data.score} ⭐! 🎉`)
        : T(`Ton record : ${Math.max(data.best_before, data.score)} ⭐`, `Your record: ${Math.max(data.best_before, data.score)} ⭐`)) + ' · ' + lvl;
      (data.review || []).forEach((f) => {
        const li = document.createElement('span');
        li.className = 'leap-chip';
        li.textContent = f;
        list.appendChild(li);
      });
      if (data.level) { level = data.level; showLevel(); }   // play again starts where the run ended
      if (data.next && nextBox) {
        const a = document.createElement('a');
        a.className = 'leap-go';
        a.href = data.next.url;
        a.textContent = T(`Prêt pour la suite : ${data.next.label} →`, `Ready for more: ${data.next.label} →`);
        nextBox.appendChild(a);
      }
    } catch (e) { /* the summary is a bonus */ }
    endBox.querySelector('[data-review-box]').style.display = list.children.length ? '' : 'none';
    endBox.classList.remove('is-hidden');
    if (won) burst(W / 2, H * 0.4, ['🎉', '⭐', '🌟', '🏝️'], 30);
  }

  async function start(chosen) {
    if (chosen) mode = chosen;
    if (!audio) {
      try { audio = new (window.AudioContext || window.webkitAudioContext)(); } catch (e) { audio = null; }
    }
    intro.classList.add('is-hidden');
    endBox.classList.add('is-hidden');
    Object.assign(S, {
      cam: 0, hearts: HEARTS, done: 0, correct: 0, streak: 0, bestStreak: 0, starsEarned: 0,
      particles: [], banner: null, limit: false, queue: [], mastered: false, phase: 'starting',
    });
    S.home = newIsland(homeX(), laneY(1), null);
    S.player = { x: S.home.x, y: S.home.y, vy: 0, squash: 0, swim: false };
    showLevel();
    updateHud();
    try {
      const r = await post(CFG.start_url, { topic: CFG.topic, level, mode });
      if (r.level) level = r.level;
    } catch (e) { console.warn('[leap] start failed', e); }
    running = true;
    showLevel();
    updateHud();
    await fetchBatch();
    nextQuestion();
  }

  // leaving in the middle of a run: close it as "quit" (a beacon survives the page closing)
  window.addEventListener('pagehide', () => {
    if (!running || !navigator.sendBeacon) return;
    const fd = new FormData();
    fd.append('outcome', 'quit');
    fd.append('csrfmiddlewaretoken', CFG.csrf);
    navigator.sendBeacon(CFG.end_url, fd);
    running = false;
  });

  // ── Particles ─────────────────────────────────────────────────────────────
  function burst(x, y, glyphs, n) {
    for (let i = 0; i < n; i++) {
      const a = Math.random() * Math.PI * 2;
      const sp = 80 + Math.random() * 220;
      S.particles.push({ x, y, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp - 120, life: 1 + Math.random() * 0.6,
                         g: glyphs[i % glyphs.length], size: 14 + Math.random() * 14 });
    }
  }
  function splash(x) {
    for (let i = 0; i < 16; i++) {
      S.particles.push({ x, y: seaY(), vx: (Math.random() - 0.5) * 260, vy: -150 - Math.random() * 260,
                         life: 0.8 + Math.random() * 0.4, drop: true, size: 3 + Math.random() * 4 });
    }
  }

  // ── Update ────────────────────────────────────────────────────────────────
  const ease = (t) => (t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2);

  function update(dt) {
    S.t += dt;
    const p = S.player;
    p.squash = Math.max(0, p.squash - dt * 4);
    for (const t of S.targets) {
      if (t.state !== 'fallen') { t.alpha = Math.min(1, t.alpha + dt * 3); t.dy *= Math.pow(0.02, dt); }
      t.glow = Math.max(0, t.glow - dt * 0.6);
      t.shake = Math.max(0, t.shake - dt * 2);
    }

    if (S.phase === 'ask') {
      // the home island slowly sinks: a gentle clock (not in explore mode)
      const frac = explore() ? 0 : (performance.now() - S.askedAt) / (sinkSeconds() * 1000);
      S.home.dy = Math.max(0, frac - 0.45) * 90;
      p.x = S.home.x; p.y = S.home.y + S.home.dy;
      if (frac >= 1) timeOut();
    } else if (S.phase === 'jump') {
      const target = S.targets[S.picked];
      const k = Math.min(1, S.t / 0.55);
      p.x = S.jumpFrom.x + (target.x - S.jumpFrom.x) * k;
      p.y = S.jumpFrom.y + (target.y - S.jumpFrom.y) * k - Math.sin(Math.PI * k) * H * 0.22;
      if (k >= 1) {
        p.squash = 1;
        if (S.result) resolveLanding();
      }
    } else if (S.phase === 'scroll') {
      S.home.dy = 0;
      const k = Math.min(1, S.t / 0.6);
      S.cam = S.camFrom + (S.camTo - S.camFrom) * ease(k);
      for (const t of S.targets) if (t !== S.home) { t.alpha = Math.max(0, 1 - k * 2); }
      p.x = S.home.x; p.y = S.home.y;
      if (k >= 1) { S.targets = []; nextQuestion(); }
    } else if (S.phase === 'crumble') {
      const target = S.targets[S.picked];
      if (S.t > 0.35) {
        target.state = 'fallen';
        target.dy += dt * 500; target.alpha = Math.max(0, target.alpha - dt * 2.5);
        p.vy += 1400 * dt; p.y += p.vy * dt;
      }
      if (p.y >= seaY()) { splash(p.x - S.cam); sfx.splash(); p.swim = true; p.y = seaY(); startReveal(); }
    } else if (S.phase === 'fall') {
      S.home.dy += dt * 120;
      p.vy += 900 * dt; p.y += p.vy * dt;
      if (p.y >= seaY()) {
        splash(p.x - S.cam); sfx.splash(); p.swim = true; p.y = seaY();
        if (S.result) startReveal(); else S.phase = 'waitreveal';
      }
    } else if (S.phase === 'waitreveal') {
      if (S.result) startReveal();
    } else if (S.phase === 'reveal') {
      // swim under the right island, then hop up onto it
      const right = S.rightIsland;
      if (S.t < 1.6) {
        p.x += (right.x - p.x) * Math.min(1, dt * 2.2);
        p.y = seaY() + Math.sin(S.t * 8) * 3;
      } else {
        const k = Math.min(1, (S.t - 1.6) / 0.5);
        p.swim = false;
        p.x = right.x;
        p.y = seaY() + (right.y - seaY()) * k - Math.sin(Math.PI * k) * 40;
        if (k >= 1) {
          p.squash = 1;
          if (S.hearts <= 0) { S.home = right; S.phase = 'over'; setTimeout(finish, 500); return; }
          S.home = right;
          S.phase = 'scroll';
          S.camFrom = S.cam; S.camTo = right.x - homeX();
          S.t = 0;
        }
      }
    }

    for (const q of S.particles) {
      q.life -= dt;
      q.vy += (q.drop ? 900 : 380) * dt;
      q.x += q.vx * dt; q.y += q.vy * dt;
    }
    S.particles = S.particles.filter((q) => q.life > 0);
    if (S.banner) { S.banner.life -= dt; if (S.banner.life <= 0) S.banner = null; }
  }

  // ── Draw ──────────────────────────────────────────────────────────────────
  if (!S.clouds.length) {
    for (let i = 0; i < 6; i++) S.clouds.push({ x: Math.random(), y: 0.06 + Math.random() * 0.2, s: 0.6 + Math.random() * 0.7 });
  }

  function drawSky(now) {
    const g = ctx.createLinearGradient(0, 0, 0, H);
    g.addColorStop(0, '#7DD3FC'); g.addColorStop(0.7, '#E0F2FE'); g.addColorStop(1, '#FEF3C7');
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = 'rgba(253, 224, 71, 0.9)';
    ctx.beginPath(); ctx.arc(W * 0.86, H * 0.12, Math.min(W, H) * 0.06, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = 'rgba(255,255,255,0.9)';
    for (const c of S.clouds) {
      const span = W + 200;
      const x = ((((c.x * span) - S.cam * 0.15 * c.s + now * 0.008 * c.s) % span) + span) % span - 100;
      const y = c.y * H, r = 22 * c.s;
      ctx.beginPath();
      ctx.arc(x, y, r, 0, Math.PI * 2); ctx.arc(x + r, y - r * 0.5, r * 1.2, 0, Math.PI * 2);
      ctx.arc(x + r * 2.2, y, r, 0, Math.PI * 2); ctx.fill();
    }
    // far hills (parallax)
    ctx.fillStyle = '#A7F3D0';
    ctx.beginPath(); ctx.moveTo(0, seaY());
    for (let x = 0; x <= W; x += 20) ctx.lineTo(x, seaY() - 40 - Math.sin((x + S.cam * 0.3) / 90) * 22);
    ctx.lineTo(W, seaY()); ctx.fill();
  }

  function drawSea(now) {
    const y0 = seaY();
    const g = ctx.createLinearGradient(0, y0, 0, H);
    g.addColorStop(0, '#38BDF8'); g.addColorStop(1, '#0369A1');
    ctx.fillStyle = g;
    ctx.beginPath(); ctx.moveTo(0, H);
    for (let x = 0; x <= W; x += 10) ctx.lineTo(x, y0 + Math.sin((x + S.cam) / 30 + now / 400) * 4);
    ctx.lineTo(W, H); ctx.fill();
  }

  function drawIsland(t, now, isHome) {
    const w = islandW();
    const bob = isHome ? 0 : Math.sin(now / 600 + t.x / 50) * 4;
    const x = t.x - S.cam + (t.shake ? Math.sin(now / 20) * 6 * t.shake : 0);
    const y = t.y + t.dy + bob;
    ctx.save();
    ctx.globalAlpha = t.alpha;
    if (t.glow > 0) {
      ctx.shadowColor = t.state === 'bad' ? 'rgba(244,63,94,0.9)' : 'rgba(250,204,21,0.95)';
      ctx.shadowBlur = 30 * t.glow;
    }
    // rock
    ctx.fillStyle = t.state === 'bad' || t.state === 'fallen' ? '#9F6B53' : '#B45309';
    ctx.beginPath();
    ctx.moveTo(x - w / 2, y); ctx.lineTo(x + w / 2, y);
    ctx.lineTo(x + w * 0.24, y + w * 0.24); ctx.lineTo(x, y + w * 0.34); ctx.lineTo(x - w * 0.26, y + w * 0.22);
    ctx.closePath(); ctx.fill();
    if (t.state === 'fallen' || t.state === 'bad') {
      ctx.strokeStyle = '#3F2A1E'; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.moveTo(x - 6, y); ctx.lineTo(x + 4, y + w * 0.14); ctx.lineTo(x - 3, y + w * 0.26); ctx.stroke();
    }
    // grass top
    ctx.fillStyle = t.state === 'good' && t.glow > 0 ? '#84CC16' : '#22C55E';
    ctx.beginPath(); ctx.ellipse(x, y, w / 2, w * 0.11, 0, 0, Math.PI * 2); ctx.fill();
    ctx.shadowBlur = 0;
    // answer sign
    if (!isHome && t.label !== null && t.label !== undefined) {   // the island the child stands on has done its job
      const fs = Math.round(Math.min(40, w * 0.3));
      ctx.font = `900 ${fs}px Nunito, system-ui, sans-serif`;
      const tw = ctx.measureText(String(t.label)).width + 26;
      const sy = y - w * 0.11 - fs - 14;
      ctx.fillStyle = '#FFFFFF';
      roundRect(x - tw / 2, sy, tw, fs + 14, 12); ctx.fill();
      ctx.strokeStyle = t.state === 'good' ? '#EAB308' : t.state === 'bad' || t.state === 'fallen' ? '#F43F5E' : '#F97316';
      ctx.lineWidth = 3; ctx.stroke();
      ctx.fillStyle = '#0F172A'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.fillText(String(t.label), x, sy + (fs + 14) / 2 + 1);
      if (S.phase === 'ask' && !isHome) {
        const i = S.targets.indexOf(t);
        ctx.font = `800 ${Math.round(fs * 0.4)}px Nunito, system-ui, sans-serif`;
        ctx.fillStyle = 'rgba(15,23,42,0.45)';
        ctx.fillText(String(i + 1), x + tw / 2 + 10, sy + 8);
      }
    }
    ctx.restore();
  }

  function drawPlayer(now) {
    const p = S.player;
    const size = Math.round(islandW() * 0.42);
    const sq = p.squash;
    ctx.save();
    ctx.translate(p.x - S.cam, p.y - islandW() * 0.08);
    ctx.scale(1 + sq * 0.25, 1 - sq * 0.25);
    ctx.font = `${size}px "Apple Color Emoji","Segoe UI Emoji","Noto Color Emoji",sans-serif`;
    ctx.textAlign = 'center'; ctx.textBaseline = 'bottom';
    if (p.swim) {
      ctx.fillText(CFG.avatar, 0, size * 0.55 + Math.sin(now / 150) * 2);
    } else {
      ctx.fillText(CFG.avatar, 0, 0);
    }
    ctx.restore();
    // sink clock: a small ring that empties above the child
    if (S.phase === 'ask' && !explore()) {
      const frac = Math.min(1, (performance.now() - S.askedAt) / (sinkSeconds() * 1000));
      const cx = p.x - S.cam + size * 0.6, cy = p.y - size * 1.25, r = 11;
      ctx.lineWidth = 5; ctx.strokeStyle = 'rgba(255,255,255,0.7)';
      ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.stroke();
      ctx.strokeStyle = frac > 0.7 ? '#F43F5E' : '#F97316';
      ctx.beginPath(); ctx.arc(cx, cy, r, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * (1 - frac)); ctx.stroke();
    }
  }

  function drawParticles() {
    for (const q of S.particles) {
      ctx.globalAlpha = Math.max(0, Math.min(1, q.life));
      if (q.drop) {
        ctx.fillStyle = '#E0F2FE';
        ctx.beginPath(); ctx.arc(q.x, q.y, q.size, 0, Math.PI * 2); ctx.fill();
      } else {
        ctx.font = `${q.size}px "Apple Color Emoji","Segoe UI Emoji","Noto Color Emoji",sans-serif`;
        ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.fillText(q.g, q.x, q.y);
      }
    }
    ctx.globalAlpha = 1;
  }

  function drawBanner() {
    const b = S.banner;
    if (!b) return;
    const a = Math.min(1, b.life * 3);
    const fs = Math.round(Math.min(44, W * 0.07));
    ctx.save();
    ctx.globalAlpha = a;
    ctx.font = `900 ${fs}px Nunito, system-ui, sans-serif`;
    const tw = ctx.measureText(b.text).width + 40;
    const y = H * 0.16;
    ctx.fillStyle = b.teach ? '#FFFFFF' : '#F97316';
    roundRect(W / 2 - tw / 2, y - fs * 0.85, tw, fs * 1.7, 18); ctx.fill();
    if (b.teach) { ctx.strokeStyle = '#EAB308'; ctx.lineWidth = 4; ctx.stroke(); }
    ctx.fillStyle = b.teach ? '#0F172A' : '#FFFFFF';
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillText(b.text, W / 2, y);
    ctx.restore();
  }

  function roundRect(x, y, w, h, r) {
    ctx.beginPath();
    ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath();
  }

  function draw(now) {
    drawSky(now);
    if (S.home) drawIsland(S.home, now, true);
    for (const t of S.targets) if (t !== S.home) drawIsland(t, now, false);
    if (S.home || S.phase !== 'intro') drawPlayer(now);
    drawSea(now);
    drawParticles();
    drawBanner();
  }

  // ── Loop & input ──────────────────────────────────────────────────────────
  let last = performance.now();
  function frame(now) {
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now;
    update(dt);
    draw(now);
    requestAnimationFrame(frame);
  }

  canvas.addEventListener('pointerdown', (e) => {
    if (S.phase !== 'ask') return;
    const r = canvas.getBoundingClientRect();
    const x = e.clientX - r.left, y = e.clientY - r.top;
    const w = islandW();
    let best = -1, bestD = Infinity;
    S.targets.forEach((t, i) => {
      const dx = (t.x - S.cam) - x, dy = (t.y - w * 0.2) - y;
      const d = Math.hypot(dx, dy * 1.4);
      if (d < bestD) { bestD = d; best = i; }
    });
    // anywhere on the right half picks the nearest island, so small fingers can't miss
    if (best >= 0 && (bestD < w * 0.9 || x > W * 0.45)) pick(best);
  });
  window.addEventListener('keydown', (e) => {
    if (['1', '2', '3'].includes(e.key)) pick(Number(e.key) - 1);
    if (e.key === 'Enter' && !intro.classList.contains('is-hidden')) start('challenge');
  });
  // intro buttons carry the mode; "play again" keeps the last one
  document.querySelectorAll('[data-leap-start]').forEach((b) => b.addEventListener('click', () => start(b.dataset.leapStart || null)));
  window.addEventListener('resize', () => {
    const oldH = H, oldHome = homeX();
    resize();
    // keep islands in their lanes after a rotation
    const ky = oldH ? H / oldH : 1;
    if (S.home) S.home.y *= ky;
    S.targets.forEach((t) => { t.y *= ky; });
    if (S.home) { S.cam = S.home.x - homeX(); S.player.y *= ky; }
    void oldHome;
  });

  resize();
  hudStars.textContent = CFG.stars;
  S.home = newIsland(homeX(), laneY(1), null);
  S.player = { x: S.home.x, y: S.home.y, vy: 0, squash: 0, swim: false };
  showLevel();
  updateHud();
  requestAnimationFrame(frame);
})();
