export default ({html, css, ease, prog}) => ({
  css: css`
    .o{position:absolute;left:50%;top:max(170px,calc(var(--ht) - 290px));width:270px;height:330px;margin-left:-135px;perspective:900px;animation:grow .35s var(--back) backwards}
    .n{position:absolute;inset:0;border-radius:38px;background:linear-gradient(#24262f 49.5%,#050508 49.5% 50.5%,#191b22 50.5%);display:grid;place-items:center;font:900 270px/1 Inter;letter-spacing:-.05em;color:#fff;box-shadow:0 24px 60px #000b;backface-visibility:hidden}
  `,
  html: (p, {spec}) => { const f = Math.round(p.from || 3); return html`<div class="fill bye"><div class="o" data-box style="left:${spec.head[1] - spec.head[2] * .92 < 430 ? spec.head[0] > 540 ? 190 : 890 : 540}px">${[...Array(f)].map((_, i) => html`<div class="n num" style="z-index:${f - i}">${f - i}</div>`)}</div></div>`; },
  ready: root => ({n: [...root.querySelectorAll('.n')]}),
  seek(root, t, p, {mem: {n}, dur}) { const s = dur / n.length; n.forEach((e, i) => { const k = i < n.length - 1 ? ease.inout(prog(t, (i + 1) * s - .28, .28)) : 0; e.style.transform = `rotateX(${-95 * k}deg)`; e.style.transformOrigin = '50% 0'; e.style.opacity = k < 1 ? 1 : 0; }); },
});
