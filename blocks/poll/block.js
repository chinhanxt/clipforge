export default ({html, css}) => ({
  css: css`
    .card{width:100%;padding:calc(40px*var(--fit)) calc(44px*var(--fit)) calc(46px*var(--fit));text-align:center}
    .q{font-size:calc(68px*var(--fit));line-height:1.08;text-wrap:balance;margin-bottom:.5em}
    .r{display:flex;gap:calc(20px*var(--fit))}
    .r div{flex:1 1 0;padding:.4em .2em .5em;border-radius:calc(var(--radius)*.8);font-size:calc(56px*var(--fit));white-space:nowrap;background:color-mix(in srgb,var(--paper-ink) 10%,transparent);animation:pop .45s calc(.25s + var(--i)*.14s) var(--back) backwards}
    .r div:first-child{background:var(--accent);color:var(--accent-ink)}
    @keyframes pop{from{opacity:0;transform:scale(.5)}}
  `,
  html: p => html`<div class="ctr"><div class="card" data-fit=".45,1" data-box><div class="q dis">${p.ask}</div><div class="r"><div class="dis" data-nowrap style="--i:0">${p.a}</div><div class="dis" data-nowrap style="--i:1">${p.b}</div></div></div></div>`,
});
