export default ({html, css, icon}) => ({
  css: css`
    .o{display:flex;flex-direction:column;align-items:center;animation:bye .28s calc(var(--d) - .28s) var(--in) forwards}
    .i{display:grid;place-items:center;width:calc(230px*var(--fit));height:calc(230px*var(--fit));border-radius:calc(var(--radius)*1.6);background:var(--accent);color:var(--accent-ink);font-size:calc(140px*var(--fit));box-shadow:var(--shadow);border:var(--stroke) solid var(--line);transform:skewX(var(--skew));animation:spin .55s var(--back) backwards}
    .i svg{stroke-width:1.9}.i svg *{stroke-dasharray:60;--len:60;animation:draw .8s .16s var(--io) backwards}
    .t{margin-top:calc(-34px*var(--fit));padding:.12em .5em .18em;background:var(--paper);color:var(--paper-ink);border-radius:calc(var(--radius)*.7);font-size:calc(74px*var(--fit));white-space:nowrap;box-shadow:var(--shadow);transform:skewX(var(--skew));animation:rise .45s .18s var(--out) backwards}
    @keyframes spin{from{opacity:0;transform:scale(.3) rotate(-40deg)}}
  `,
  html: p => html`<div class="ctr"><div class="o" data-fit=".45,1" data-box><div class="i">${icon(p.icon)}</div><div class="t dis" data-nowrap>${p.text}</div></div></div>`,
});
