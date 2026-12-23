export default ({html, css, icon}) => ({
  css: css`
    .o{position:absolute;left:0;bottom:0;max-width:100%;display:flex;align-items:center;filter:drop-shadow(0 16px 30px #0009);animation:bye .28s calc(var(--d) - .28s) var(--in) forwards}
    .i{position:relative;z-index:1;display:grid;place-items:center;flex:none;width:calc(160px*var(--fit));height:calc(160px*var(--fit));border-radius:50%;background:var(--accent);color:var(--accent-ink);font-size:calc(86px*var(--fit));animation:roll .55s var(--out) backwards}
    .c{margin-left:calc(-80px*var(--fit));padding:calc(20px*var(--fit)) calc(48px*var(--fit)) calc(24px*var(--fit)) calc(106px*var(--fit));border-radius:calc(0px*var(--fit)) 999px 999px 0;background:var(--paper);color:var(--paper-ink);animation:wipe .5s .38s var(--io) backwards}
    .t{font-size:calc(58px*var(--fit));line-height:1.06;white-space:nowrap}.s{font-size:calc(34px*var(--fit));opacity:.7;white-space:nowrap}
    @keyframes roll{from{opacity:0;transform:translateX(-260px) rotate(-300deg)}}
  `,
  html: p => html`<div class="o" data-fit=".45,1" data-box><div class="i">${icon(p.icon || 'trophy')}</div><div class="c"><div class="t dis" data-nowrap>${p.title}</div>${p.sub && html`<div class="s" data-nowrap>${p.sub}</div>`}</div></div>`,
});
