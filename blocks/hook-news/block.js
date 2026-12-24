export default ({html, css, lines, span, plain}) => ({
  css: css`
    .b{position:absolute;inset:0;display:flex;align-items:center;justify-content:center}
    .o{display:flex;flex-direction:column;align-items:flex-start;max-width:100%;filter:drop-shadow(0 20px 40px #0009);animation:bye .28s calc(var(--d) - .28s) var(--in) forwards}
    .tag{display:flex;align-items:center;gap:.45em;padding:.2em .6em .24em;background:var(--accent);color:#fff;font-size:calc(46px*var(--fit));font-weight:800;text-transform:uppercase;letter-spacing:.04em;animation:wipe .35s var(--io) backwards}
    .tag::before{content:"";width:.42em;height:.42em;border-radius:50%;background:#fff;animation:blink 1s steps(1) infinite}
    .h{padding:calc(18px*var(--fit)) calc(36px*var(--fit)) calc(24px*var(--fit));background:var(--panel,#0b1b3a);border-left:calc(12px*var(--fit)) solid var(--accent);font-size:calc(116px*var(--fit));line-height:1;animation:wipe .45s .12s var(--io) backwards}
    .m{overflow:hidden;white-space:nowrap;padding:.03em 0 .07em}.w>i{animation:mask .5s calc(.3s + var(--i)*.035s) var(--out) backwards}.em{color:var(--hi,#ffd84d)}
    .sub{padding:.34em .8em .42em;background:#fff;color:#0b1b3a;font-size:calc(34px*var(--fit));font-weight:700;animation:wipe .4s .42s var(--io) backwards}
  `,
  html: p => { let i = 0; return html`<div class="b"><div class="o" data-fit=".42,1.05" data-box><div class="tag dis">${p.tag || 'Latest'}</div>
    <div class="h dis">${lines(p.text, 3, 17).map(l => { const s = html`<div class="m" data-nowrap>${span(l, i)}</div>`; i += l.length; return s; })}</div>${p.sub && html`<div class="sub">${plain(p.sub)}</div>`}</div></div>`; },
});
