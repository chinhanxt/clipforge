export default ({html, css, rand, ease, prog}) => ({
  css: css`
    .o{position:absolute;left:50%;top:max(170px,calc(var(--ht) - 230px));width:820px;margin-left:-410px;height:250px;border-radius:34px;background:#0d0f16F2;border:2px solid #ffffff1f;box-shadow:0 24px 60px #000a;display:flex;align-items:center;justify-content:center;gap:9px;animation:grow .4s var(--back) backwards}
    .o b{width:11px;border-radius:6px;background:var(--accent)}.o b.q{background:#FF4B3E;height:10px!important}
    .l{position:absolute;left:0;right:0;bottom:16px;text-align:center;font:600 27px Inter;opacity:.6}
  `,
  html: p => { const r = rand('wave'); return html`<div class="fill bye"><div class="o" data-box>${[...Array(40)].map((_, i) => html`<b class="${i < 9 || i > 30 ? 'q' : ''}" style="height:${40 + r() * 120 | 0}px"></b>`)}${p.text && html`<div class="l">${p.text}</div>`}</div></div>`; },
  ready: root => ({q: [...root.querySelectorAll('.q')]}), busy: () => [[0, 1.5]],
  seek(root, t, p, {mem: {q}}) { q.forEach((e, i) => { const j = i < 9 ? i : 18 - i, k = ease.inout(prog(t, .6 + j * .05, .3)); e.style.width = 11 * (1 - k) + 'px'; e.style.marginRight = -9 * k + 'px'; e.style.opacity = 1 - k; }); },
});
