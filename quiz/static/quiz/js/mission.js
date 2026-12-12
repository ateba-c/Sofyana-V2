/* Missions — the Problem Solver page (quiz/mission_views.py).
   The browser never has the answers: every checkpoint is checked by the server. */
(function () {
  'use strict';
  const C = JSON.parse(document.getElementById('ms-config').textContent);
  const fr = C.lang === 'fr';
  const T = fr ? {
    step: 'Étape', locked: 'Étape à venir', send: 'Vérifier', hint: '💡 Un indice', tries: n => n > 1 ? `Encore ${n} essais` : 'Encore un essai',
    first: '✓ Réussi du premier coup', second: '✓ Réussi au 2e essai', shown: 'Voici la bonne réponse', yours: 'La réponse',
    a: 'A', b: 'B', guideBtn: '🧭 Aide-moi à démarrer', lookTitle: 'Que cherche-t-on ?', lookOk: 'Oui ! C’est le but de la mission.',
    lookNo: r => `Pas tout à fait. On cherche : ${r}`, pickTitle: 'Touche les nombres dont tu as besoin',
    pickHelp: 'Touche chaque nombre utile dans la situation, puis vérifie.', check: 'Vérifier mes nombres', next: 'Continuer',
    pickOk: 'Parfait ! Tu as tous les nombres utiles.', pickMiss: 'En jaune : des nombres utiles que tu n’as pas pris.',
    pickExtra: 'Barrés : des nombres qui ne servent pas. Attention aux pièges !', story: 'La situation',
    winTitle: 'Mission accomplie ! 🎉', doneTitle: 'Mission terminée', stars: n => `+${n} ⭐`, perfect: 'Parfait : tout du premier coup !',
    guided: 'Avec l’aide du guide', again: 'Nouvelle mission', back: 'Retour', solution: 'La solution', concept: 'Notion',
    empty: 'Écris une réponse.', error: 'Oups, la connexion a échoué. Réessaie.'
  } : {
    step: 'Step', locked: 'Next step', send: 'Check', hint: '💡 A hint', tries: n => n > 1 ? `${n} tries left` : 'One more try',
    first: '✓ Right the first time', second: '✓ Right on the 2nd try', shown: 'Here is the right answer', yours: 'The answer',
    a: 'A', b: 'B', guideBtn: '🧭 Help me get started', lookTitle: 'What are we looking for?', lookOk: 'Yes! That is the goal of the mission.',
    lookNo: r => `Not quite. We are looking for: ${r}`, pickTitle: 'Tap the numbers you need',
    pickHelp: 'Tap each useful number in the situation, then check.', check: 'Check my numbers', next: 'Continue',
    pickOk: 'Perfect! You have all the useful numbers.', pickMiss: 'In yellow: useful numbers you did not pick.',
    pickExtra: 'Crossed out: numbers you do not need. Watch out for traps!', story: 'The situation',
    winTitle: 'Mission accomplished! 🎉', doneTitle: 'Mission over', stars: n => `+${n} ⭐`, perfect: 'Perfect: all right the first time!',
    guided: 'With the guide’s help', again: 'New mission', back: 'Back', solution: 'The solution', concept: 'Concept',
    empty: 'Type an answer.', error: 'Oops, the connection failed. Try again.'
  };
  const SEP = fr ? ' : ' : ': ';
  const $ = id => document.getElementById(id);
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const md = s => esc(s).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>');
  const el = (tag, cls, html) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; };

  let current = C.current || 0;
  const settled = {};
  (C.progress || []).forEach(p => { settled[p.n] = p; });
  const pending = {};          // n -> {feedback, hint, triesLeft, wrongChoices:Set}
  let guideOpen = false, guideUsed = !!C.guided, busy = false;
  const N = C.checkpoints.length;

  async function post(url, body) {
    const r = await fetch(url, { method: 'POST', credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json', 'X-CSRFToken': C.csrf }, body: JSON.stringify(body) });
    if (!r.ok && r.status !== 409) throw new Error(String(r.status));
    return r.json();
  }

  // ── story ─────────────────────────────────────────────────────────────────
  $('ms-goal').textContent = C.goal;
  const body = $('ms-story-body');
  C.story.forEach(p => {
    if (p.n) { const s = el('span', 'ms-num', esc(p.t)); s.dataset.n = p.n; body.appendChild(s); }
    else body.appendChild(document.createTextNode(p.t));
  });
  const story = $('ms-story');
  function fold(f) { story.classList.toggle('folded', f); $('ms-fold').textContent = f ? '▸' : '▾'; $('ms-story-head').setAttribute('aria-expanded', String(!f)); }
  $('ms-story-head').addEventListener('click', () => fold(!story.classList.contains('folded')));
  $('ms-story-head').addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); fold(!story.classList.contains('folded')); } });
  body.addEventListener('click', e => {
    const n = e.target.closest('.ms-num');
    if (n && story.classList.contains('picking')) { n.classList.toggle('on'); n.classList.remove('miss', 'extra'); }
  });

  // ── progress bar ──────────────────────────────────────────────────────────
  function bar() {
    const b = $('ms-steps'); b.innerHTML = '';
    for (let i = 0; i < N; i++) { const s = el('i', settled[i] ? settled[i].result : (i === current ? 'now' : '')); b.appendChild(s); }
  }

  // ── guide ─────────────────────────────────────────────────────────────────
  function guideSlot() {
    const slot = $('ms-guide-slot'); slot.innerHTML = '';
    const canGuide = current === 0 && !guideOpen && !guideUsed && (C.looking_for.length || C.has_extraction);
    if (canGuide) {
      const b = el('button', 'ms-guidebtn', esc(T.guideBtn)); b.type = 'button';
      b.addEventListener('click', () => { guideOpen = true; guideUsed = true; render(); startGuide(); });
      slot.appendChild(b);
    }
  }
  function startGuide() { if (C.looking_for.length) guideLooking(); else guideNeeded(); }
  function guidePanel(title) {
    const slot = $('ms-guide-slot'); slot.innerHTML = '';
    const g = el('div', 'ms-guide'); g.appendChild(el('h3', '', esc(title))); slot.appendChild(g); return g;
  }
  function endGuide() {
    guideOpen = false; story.classList.remove('picking');
    body.querySelectorAll('.ms-num').forEach(n => n.classList.remove('on', 'miss', 'extra'));
    render();
  }
  function guideLooking() {
    const g = guidePanel(T.lookTitle);
    const list = el('div', 'ms-choices');
    C.looking_for.forEach((label, i) => {
      const b = el('button', 'ms-choice', esc(label)); b.type = 'button';
      b.addEventListener('click', async () => {
        if (busy) return; busy = true;
        try {
          const r = await post(C.guide_url, { step: 'looking', answer: i });
          list.querySelectorAll('button').forEach(x => { x.disabled = true; });
          b.classList.add(r.correct ? 'right' : 'wrong');
          g.appendChild(el('div', r.correct ? 'ms-done ok' : 'ms-fb', esc(r.correct ? T.lookOk : T.lookNo(r.right))));
          const nx = el('button', 'ms-go', esc(T.next)); nx.type = 'button'; nx.style.marginTop = '.6rem';
          nx.addEventListener('click', () => C.has_extraction ? guideNeeded() : endGuide());
          g.appendChild(nx);
        } catch (e) { g.appendChild(el('div', 'ms-fb', esc(T.error))); } finally { busy = false; }
      });
      list.appendChild(b);
    });
    g.appendChild(list);
  }
  function guideNeeded() {
    const g = guidePanel(T.pickTitle);
    g.appendChild(el('p', '', esc(T.pickHelp)));
    fold(false); story.classList.add('picking');
    story.scrollIntoView({ behavior: 'smooth', block: 'start' });
    const go = el('button', 'ms-go', esc(T.check)); go.type = 'button'; go.style.marginTop = '.6rem';
    go.addEventListener('click', async () => {
      if (busy) return; busy = true;
      const picked = [...new Set([...body.querySelectorAll('.ms-num.on')].map(n => n.dataset.n))];
      try {
        const r = await post(C.guide_url, { step: 'needed', picked });
        g.querySelectorAll('.ms-done, .ms-fb').forEach(x => x.remove());
        const say = (cls, text) => g.insertBefore(el('div', cls, esc(text)), go);
        body.querySelectorAll('.ms-num').forEach(n => {
          if (r.missing.includes(n.dataset.n)) n.classList.add('miss');
          if (r.extra.includes(n.dataset.n)) n.classList.add('extra');
        });
        if (r.correct) say('ms-done ok', T.pickOk);
        if (r.missing.length) say('ms-fb', T.pickMiss);
        if (r.extra.length) say('ms-fb', T.pickExtra);
        const nx = el('button', 'ms-go', esc(T.next)); nx.type = 'button'; nx.style.marginTop = '.6rem';
        nx.addEventListener('click', endGuide);
        go.replaceWith(nx);
      } catch (e) { g.appendChild(el('div', 'ms-fb', esc(T.error))); } finally { busy = false; }
    });
    g.appendChild(go);
  }

  // ── checkpoints ───────────────────────────────────────────────────────────
  function head(cp, i, badge) {
    const h = el('div', 'ms-head');
    h.appendChild(el('span', 'ms-badge', badge));
    const txt = el('div', '');
    txt.appendChild(el('div', 'ms-ask', md(cp.ask)));
    if (cp.type === 'enough') {
      const f = el('div', 'ms-facts');
      f.appendChild(el('div', '', `<b class="tag">A</b> ${md(cp.a)}`));
      f.appendChild(el('div', '', `<b class="tag">B</b> ${md(cp.b)}`));
      txt.appendChild(f);
    }
    h.appendChild(txt);
    return h;
  }
  function settledCard(cp, i) {
    const s = settled[i];
    const c = el('div', `ms-card done-${s.result}`);
    c.appendChild(head(cp, i, s.result === 'shown' ? '!' : '✓'));
    const ok = s.result !== 'shown';
    const d = el('div', `ms-done ${ok ? 'ok' : 'bad'}`,
      `${esc(ok ? (s.result === 'first' ? T.first : T.second) : T.shown)}${SEP}<b>${esc(s.value)}</b><small>${md(s.explain)}</small>`);
    if (s.feedback) c.appendChild(el('div', 'ms-fb', '💡 ' + md(s.feedback)));
    c.appendChild(d);
    return c;
  }
  function activeCard(cp, i) {
    const c = el('div', 'ms-card active');
    c.appendChild(head(cp, i, String(i + 1)));
    const p = pending[i] || {};
    if (cp.type === 'number') {
      const row = el('form', 'ms-row');
      const money = cp.answer_type === 'money';
      const inp = el('input', 'ms-input'); inp.type = 'text'; inp.autocomplete = 'off';
      inp.inputMode = ['fraction', 'clock_time', 'duration'].includes(cp.answer_type) ? 'text' : 'decimal';
      if (cp.placeholder) inp.placeholder = cp.placeholder;
      inp.setAttribute('aria-label', cp.ask.replace(/\*\*/g, ''));
      if (money && !fr) row.appendChild(el('span', 'ms-unit', '$'));
      row.appendChild(inp);
      if (money && fr) row.appendChild(el('span', 'ms-unit', '$'));
      else if (cp.unit) row.appendChild(el('span', 'ms-unit', esc(cp.unit)));
      const go = el('button', 'ms-go', esc(T.send)); go.type = 'submit';
      row.appendChild(go);
      row.addEventListener('submit', e => { e.preventDefault(); const v = inp.value.trim(); if (!v) { inp.focus(); return; } send(i, v, go); });
      c.appendChild(row);
      setTimeout(() => { if (!guideOpen) inp.focus({ preventScroll: true }); }, 50);
    } else {
      const list = el('div', 'ms-choices');
      cp.choices.forEach((label, k) => {
        const b = el('button', 'ms-choice', md(label)); b.type = 'button';
        if (p.wrong && p.wrong.has(k)) { b.classList.add('wrong'); b.disabled = true; }
        b.addEventListener('click', () => send(i, String(k), b));
        list.appendChild(b);
      });
      c.appendChild(list);
    }
    if (p.feedback) c.appendChild(el('div', 'ms-fb', '💡 ' + md(p.feedback)));
    if (p.triesLeft) c.appendChild(el('div', 'ms-hint', esc(T.tries(p.triesLeft)) + (p.hint ? ' — ' + md(p.hint) : '')));
    else if (cp.hint) {
      const hb = el('button', 'ms-hintbtn', esc(T.hint)); hb.type = 'button';
      hb.addEventListener('click', () => { hb.replaceWith(el('div', 'ms-hint', md(cp.hint))); });
      c.appendChild(hb);
    }
    const live = el('div', ''); live.setAttribute('aria-live', 'polite'); c.appendChild(live);
    return c;
  }
  async function send(i, value, btn) {
    if (busy) return; busy = true; if (btn) btn.disabled = true;
    try {
      const r = await post(C.answer_url, { n: i, answer: value });
      if (r.error === 'stale') { location.reload(); return; }
      if (r.error) throw new Error(r.error);
      if (r.settled) {
        settled[i] = { n: i, result: r.result, value: r.value, explain: r.explain, feedback: r.feedback };
        current = i + 1; delete pending[i];
      } else {
        const p = pending[i] || { wrong: new Set() };
        p.feedback = r.feedback; p.hint = r.hint; p.triesLeft = r.tries_left;
        if (C.checkpoints[i].type !== 'number') p.wrong.add(Number(value));
        pending[i] = p;
      }
      render();
      if (r.summary) summary(r.summary);
      else { const a = document.querySelector('.ms-card.active'); if (a) a.scrollIntoView({ behavior: 'smooth', block: 'center' }); }
    } catch (e) {
      const a = document.querySelector('.ms-card.active');
      if (a) a.appendChild(el('div', 'ms-fb', esc(T.error)));
      if (btn) btn.disabled = false;
    } finally { busy = false; }
  }

  function render() {
    bar();
    if (!guideOpen) guideSlot();
    const box = $('ms-cards'); box.innerHTML = '';
    C.checkpoints.forEach((cp, i) => {
      if (settled[i]) box.appendChild(settledCard(cp, i));
      else if (i === current) box.appendChild(activeCard(cp, i));
      else box.appendChild(el('div', 'ms-card locked', `🔒 ${esc(T.step)} ${i + 1}`));
    });
  }

  function summary(s) {
    $('ms-guide-slot').innerHTML = '';
    story.style.position = 'static'; fold(true);     // the mission is over: the story no longer needs to follow
    $('ms-stars').textContent = s.total_stars;
    const box = el('div', 'ms-summary');
    box.appendChild(el('div', '', `<div style="font-size:2.6rem">${s.solved ? '🏆' : '🧭'}</div>`));
    box.appendChild(el('h2', '', esc(s.solved ? T.winTitle : T.doneTitle)));
    if (s.stars) box.appendChild(el('p', '', `<b style="font-size:1.3rem;color:#B45309">${esc(T.stars(s.stars))}</b>`));
    if (s.perfect) box.appendChild(el('p', '', esc(T.perfect)));
    else if (s.guided) box.appendChild(el('p', '', esc(T.guided)));
    const ol = el('ol', '');
    s.steps.forEach((st, i) => {
      const mark = st.result === 'first' ? '✅' : st.result === 'second' ? '☑️' : '❗';
      ol.appendChild(el('li', '', `${mark} <b>${esc(T.step)} ${i + 1}</b> · ${esc(T.concept)}${SEP}${esc(st.skill)}<br>${esc(T.yours)}${SEP}<b>${esc(st.right)}</b>`));
    });
    box.appendChild(ol);
    const acts = el('div', 'ms-actions');
    acts.appendChild(el('a', 'ms-go', esc(T.again))); acts.lastChild.href = C.again_url;
    acts.lastChild.style.display = 'inline-flex'; acts.lastChild.style.alignItems = 'center';
    acts.appendChild(el('a', 'ms-ghost', esc(T.back))); acts.lastChild.href = C.back_url;
    box.appendChild(acts);
    const out = $('ms-summary'); out.innerHTML = ''; out.appendChild(box);
    box.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  render();
  if (current >= N && N) { /* reloaded after the end: nothing more to answer */ }
})();
