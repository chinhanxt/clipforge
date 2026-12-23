export default ({html, css, icon, count, ease, prog, number}) => ({
  css: css`
    .card{position:relative;display:flex;flex-direction:column;align-items:center;padding:calc(30px*var(--fit)) calc(60px*var(--fit)) calc(40px*var(--fit));overflow:hidden}
    .n{font-size:calc(216px*var(--fit));line-height:1;white-space:nowrap}
    .l{font-size:calc(46px*var(--fit));opacity:.8;text-align:center;text-wrap:balance;max-width:15em;animation:rise .5s .16s var(--out) backwards}
    .bar{position:absolute;left:0;bottom:0;height:calc(14px*var(--fit));width:100%;background:var(--accent);transform-origin:0 50%;animation:growx 1s .1s var(--io) backwards}
    .i{position:absolute;right:calc(-34px*var(--fit));top:calc(-34px*var(--fit));font-size:calc(230px*var(--fit));opacity:.09;animation:right .8s var(--out) backwards}
  `,
  html: p => html`<div class="ctr"><div class="card" data-fit=".45,1" data-box>${p.icon && html`<div class="i">${icon(p.icon)}</div>`}
    <div class="n dis num" data-nowrap>${p.value}</div><div class="l">${p.label}</div><div class="bar"></div></div></div>`,
  ready(root) { const n = root.querySelector('.n'); n.style.minWidth = n.offsetWidth + 'px'; n.style.textAlign = 'center'; return {n}; },
  busy: () => [[0, 1.05]],
  seek(root, t, p, {mem}) { if (number(p.value)) mem.n.textContent = count(p.value, ease.expo(prog(t, .08, .95))); },
});
