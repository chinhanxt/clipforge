export default ({html, css, lines, span}) => ({
  css: css`
    .b{position:absolute;inset:0;display:flex;align-items:center;justify-content:center}
    .o{position:relative;max-width:100%;padding:calc(34px*var(--fit)) calc(44px*var(--fit)) calc(40px*var(--fit));background:var(--accent);color:#fff;box-shadow:0 26px 60px #0008;animation:wipeup .5s var(--io) backwards,shut .3s calc(var(--d) - .3s) var(--io) forwards}
    .top{display:flex;align-items:center;gap:.6em;font-size:calc(36px*var(--fit));font-weight:800;margin-bottom:calc(14px*var(--fit));color:#0c0c0c}
    .top::before{content:"";width:1em;height:1em;background:#0c0c0c;animation:growy .4s .3s var(--out) backwards}
    .top::after{content:"";flex:1;height:calc(5px*var(--fit));background:#0c0c0c;transform-origin:0 0;animation:growx .7s .35s var(--io) backwards}
    .x{font-size:calc(122px*var(--fit));line-height:.94;letter-spacing:-.045em}
    .m{overflow:hidden;white-space:nowrap;padding:.02em .06em .1em 0;margin-bottom:-.06em}.w>i{animation:mask .55s calc(.24s + var(--i)*.04s) var(--out) backwards}.em{color:#0c0c0c}
    @keyframes shut{to{clip-path:inset(-5% -5% 105% -5%)}}
  `,
  html: p => { let i = 0; return html`<div class="b"><div class="o" data-fit=".42,1.05" data-box><div class="top num">${p.tag || ''}</div><div class="x dis">
    ${lines(p.text, 4, 13).map(l => { const s = html`<div class="m" data-nowrap>${span(l, i)}</div>`; i += l.length; return s; })}</div></div></div>`; },
});
