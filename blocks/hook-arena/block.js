export default ({html, css, lines, span}) => ({
  css: css`
    .b{position:absolute;inset:0;display:flex;align-items:center;justify-content:center}
    .o{position:relative;padding:calc(30px*var(--fit)) calc(84px*var(--fit)) calc(36px*var(--fit)) calc(64px*var(--fit));animation:bye .28s calc(var(--d) - .28s) var(--in) forwards}
    .pl{position:absolute;inset:0;transform:skewX(-12deg);background:linear-gradient(100deg,var(--panel,#071a3d),#12306b);box-shadow:0 24px 60px #000a;animation:wipe .4s var(--io) backwards}
    .st{position:absolute;top:0;bottom:0;right:calc(-14px - var(--n)*30px);width:18px;transform:skewX(-12deg);background:var(--accent);animation:shoot .45s calc(.14s + var(--n)*.06s) var(--out) backwards}
    .tag{position:relative;display:inline-block;margin-bottom:calc(8px*var(--fit));padding:.1em .5em .14em;background:var(--accent);color:var(--accent-ink);font-size:calc(38px*var(--fit));font-weight:800;font-style:italic;transform:skewX(-12deg);animation:left .4s .1s var(--out) backwards}
    .x{position:relative;font-size:calc(126px*var(--fit));line-height:.96}
    .m{white-space:nowrap;animation:dash .4s calc(.16s + var(--n)*.08s) var(--out) backwards}.em{color:var(--accent)}
    @keyframes dash{from{opacity:0;transform:translateX(-220px) skewX(24deg)}}@keyframes shoot{from{opacity:0;transform:translateX(-900px) skewX(-12deg)}}
  `,
  html: p => { let i = 0; return html`<div class="b"><div class="o" data-fit=".42,1.05" data-box><div class="pl"></div>${[0, 1, 2].map(n => html`<div class="st" style="--n:${n};opacity:${1 - n * .3}"></div>`)}
    ${p.tag && html`<div class="tag dis">${p.tag}</div>`}<div class="x dis">${lines(p.text, 3, 14).map((l, n) => { const s = html`<div class="m" style="--n:${n}">${span(l, i)}</div>`; i += l.length; return s; })}</div></div></div>`; },
});
