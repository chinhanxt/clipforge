export default ({html, css, lines, span}) => ({
  css: css`
    .b{position:absolute;inset:0;display:flex;align-items:center;justify-content:center}
    .o{display:flex;flex-direction:column;align-items:center;animation:bye .28s calc(var(--d) - .28s) var(--in) forwards}
    .m{margin-top:calc(-8px*var(--fit));padding:.14em .52em .22em;border-radius:1em;background:var(--paper);color:var(--paper-ink);font-size:calc(100px*var(--fit));line-height:1.06;white-space:nowrap;box-shadow:0 14px 34px #0005;rotate:var(--r);animation:pop .6s calc(var(--n)*.1s) var(--back) backwards}
    .m.e{background:var(--accent);color:var(--accent-ink);z-index:1}
    @keyframes pop{from{opacity:0;transform:translateY(110px) scale(.5)}}
  `,
  html: p => html`<div class="b"><div class="o" data-fit=".42,1.1" data-box>${lines(p.text, 3, 14).map((l, n) => html`<div class="m dis${l.some(w => w.em) ? ' e' : ''}" style="--n:${n};--r:${n % 2 ? 1.6 : -1.4}deg">${span(l)}</div>`)}</div></div>`,
});
