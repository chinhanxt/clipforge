export default ({html, css, lines, span}) => ({
  css: css`
    .b{position:absolute;inset:0;display:flex;align-items:center;justify-content:center}
    .o{position:relative;max-width:100%;padding:calc(40px*var(--fit)) calc(52px*var(--fit)) calc(46px*var(--fit));border-radius:calc(var(--radius)*1.4);background:linear-gradient(150deg,#161a3ded,#0a0c22f2);
      box-shadow:0 30px 80px #0009,0 0 0 2px #ffffff14 inset;animation:grow .55s var(--out) backwards,bye .28s calc(var(--d) - .28s) var(--in) forwards}
    .o::before{content:"";position:absolute;inset:-3px;border-radius:inherit;padding:3px;background:conic-gradient(from 210deg,var(--accent2),#8103fc,var(--accent),var(--accent2));-webkit-mask:linear-gradient(#000 0 0) content-box exclude,linear-gradient(#000 0 0);animation:fade .8s .15s backwards}
    .o::after{content:"";position:absolute;left:12%;right:12%;bottom:-34px;height:60px;border-radius:50%;background:var(--accent2);filter:blur(38px);opacity:.75;z-index:-1}
    .tag{display:inline-flex;align-items:center;gap:.5em;margin-bottom:calc(16px*var(--fit));padding:.36em .9em .42em;border-radius:9em;background:#ffffff14;color:#dfe3ff;font-size:calc(32px*var(--fit));font-weight:650;animation:rise .5s .12s var(--out) backwards}
    .tag::before{content:"";width:.5em;height:.5em;border-radius:50%;background:var(--accent)}
    .x{font-size:calc(98px*var(--fit));line-height:1.08;letter-spacing:-.035em}
    .m{overflow:hidden;padding:.04em .06em .12em;margin:-.04em -.06em -.08em;white-space:nowrap}
    .w>i{animation:mask .62s calc(.1s + var(--i)*.045s) var(--out) backwards}
    .em>i{background:linear-gradient(95deg,var(--accent),#7df3ff);-webkit-background-clip:text;background-clip:text;color:transparent}
  `,
  html: p => { let i = 0; return html`<div class="b"><div class="o" data-fit=".42,1.05" data-box>${p.tag && html`<div class="tag">${p.tag}</div>`}<div class="x dis">
    ${lines(p.text, 4, 17).map(l => { const s = html`<div class="m" data-nowrap>${span(l, i)}</div>`; i += l.length; return s; })}</div></div></div>`; },
});
