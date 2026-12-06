/* explainer-reel runtime: everything on screen is a pure function of time, so the renderer can seek to
   any frame (window.__seek(t)) and the same HTML localizes by switching window.__REEL.lang.

   Page contract (reel.py injects window.__REEL = {lang, duration, header, strings, scenes, captions}):
     <section class="scene" data-scene="intro"> ... </section>      shown while t is inside scenes[id].start..end
     data-at="0.4"  data-until="2.5"  data-fx="rise|pop|fade|none"  data-dur="0.35"
                                  entrance relative to the scene start (until defaults to scene end)
     data-t="key"   text from strings[key][lang];   data-th="key"  same, with *orange* and ~teal~ markup
     Reel.frame((t, scene) => {...})   per-frame hook for custom animation (numbers, vectors, reordering rows...)
*/
(function () {
  const R = window.__REEL || { lang: 'en', duration: 10, header: {}, strings: {}, scenes: [], captions: [] };
  const L = R.lang;
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const ease = {
    out: (p) => 1 - Math.pow(1 - p, 3),
    inOut: (p) => (p < .5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2),
    back: (p) => { const c = 2.2; return 1 + (c + 1) * Math.pow(p - 1, 3) + c * Math.pow(p - 1, 2); },
    linear: (p) => p,
  };
  const pick = (o) => (o == null ? '' : (typeof o === 'string' ? o : (o[L] ?? o.en ?? Object.values(o)[0] ?? '')));
  const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');
  const markup = (s) => esc(s).replace(/\*([^*]+)\*/g, '<span class="o">$1</span>').replace(/~([^~]+)~/g, '<span class="t">$1</span>');
  const hooks = [];
  const api = { lang: L, clamp, ease, pick, markup, scenes: R.scenes, duration: R.duration,
    frame(fn) { hooks.push(fn); },
    /* localized string from reel.json strings */
    t(key) { return pick(R.strings[key] ?? key); },
    /* eased progress 0..1 of t inside [a, b] */
    p(t, a, b, e = 'out') { return ease[e](clamp((t - a) / Math.max(1e-6, b - a))); },
    scene(id) { return R.scenes.find((s) => s.id === id); },
  };
  window.Reel = api;

  const $ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const sceneEls = $('.scene').map((el) => ({ el, def: R.scenes.find((s) => s.id === el.dataset.scene) }));
  sceneEls.forEach((s) => { if (!s.def) console.warn('scene without definition: ' + s.el.dataset.scene); });

  // localized text
  $('[data-t]').forEach((el) => { el.textContent = pick(R.strings[el.dataset.t] ?? el.dataset.t); });
  $('[data-th]').forEach((el) => { el.innerHTML = markup(pick(R.strings[el.dataset.th] ?? el.dataset.th)); });

  // chrome
  const stage = document.getElementById('stage');
  const bar = $('.progress i')[0], eyebrow = $('.eyebrow')[0], sub = $('.sublabel')[0];
  if (eyebrow) eyebrow.textContent = pick(R.header);

  // captions (white pop-in block with orange/teal highlight words)
  const caps = (R.captions || []).map((c) => {
    const el = document.createElement('div'); el.className = 'cap';
    const lines = (c.lines && (c.lines[L] ?? c.lines.en)) || [];
    el.innerHTML = '<div>' + lines.map(markup).join('<br>') + '</div>';
    stage.appendChild(el); return { el, c };
  });

  function seek(t) {
    // scenes
    let active = null;
    for (const s of sceneEls) {
      if (!s.def) continue;
      const a = s.def.start, b = s.def.end, inside = t >= a && t < b;
      const o = inside ? Math.min(clamp((t - a) / .2), clamp((b - t) / .15)) : 0;
      s.el.style.opacity = o; s.el.style.visibility = inside ? 'visible' : 'hidden';
      if (inside) active = s;
      // declarative entrances
      $('[data-at]', s.el).forEach((el) => {
        const t0 = a + parseFloat(el.dataset.at), t1 = a + parseFloat(el.dataset.until ?? (b - a));
        const dur = parseFloat(el.dataset.dur || .35), fx = el.dataset.fx || 'rise';
        const pin = clamp((t - t0) / dur), pout = clamp((t1 - t) / .2);
        el.style.opacity = (t < t0 || t >= t1) ? 0 : Math.min(ease.out(pin), pout);
        el.style.translate = fx === 'rise' ? `0 ${(1 - ease.out(pin)) * 24}px` : '';
        el.style.scale = fx === 'pop' ? String(.55 + .45 * ease.back(pin)) : '';
      });
    }
    if (bar) bar.style.width = (clamp(t / R.duration) * 100) + '%';
    if (sub) sub.textContent = active && active.def.label ? pick(active.def.label) : '';
    // captions: fade in .11s, pop .55 -> 1.06 -> 1 over .28s, fade out .14s
    for (const { el, c } of caps) {
      const inside = t >= c.start && t < c.end;
      if (!inside) { el.style.opacity = 0; continue; }
      const u = t - c.start;
      const s = u < .19 ? .55 + .51 * ease.out(u / .19) : (u < .28 ? 1.06 - .06 * ((u - .19) / .09) : 1);
      el.style.opacity = Math.min(clamp(u / .11), clamp((c.end - t) / .14));
      el.firstChild.style.transform = `scale(${s})`;
    }
    for (const fn of hooks) fn(t, active && active.def);
    return true;
  }
  window.__seek = seek;
  document.fonts.ready.then(() => { seek(0); window.__ready = true; });
})();
