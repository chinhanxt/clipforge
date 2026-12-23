export default ({html, css}) => ({
  css: css`
    .card{display:flex;align-items:center;gap:calc(34px*var(--fit));padding:calc(26px*var(--fit)) calc(56px*var(--fit)) calc(28px*var(--fit)) calc(30px*var(--fit));border-radius:999px}
    svg{width:calc(190px*var(--fit));height:calc(190px*var(--fit));flex:none}
    line{stroke:var(--accent-ink);stroke-width:7;stroke-linecap:round;transform-origin:50px 50px}
    .m{animation:turn 1.3s .1s var(--io) backwards;--a:-1080deg}.h{animation:turn 1.3s .1s var(--io) backwards;--a:-90deg}
    @keyframes turn{from{transform:rotate(var(--a))}}
    .t{font-size:calc(92px*var(--fit));line-height:1.04;text-wrap:balance}
  `,
  html: p => html`<div class="ctr"><div class="card" data-fit=".45,1" data-lines="2" data-box><svg viewBox="0 0 100 100"><circle cx="50" cy="50" r="46" fill="var(--accent)"/>${[...Array(12)].map((_, i) => html`<rect x="48.6" y="9" width="2.8" height="7" rx="1.4" fill="var(--accent-ink)" transform="rotate(${i * 30} 50 50)"/>`)}
    <line class="m" x1="50" y1="50" x2="50" y2="21"/><line class="h" x1="50" y1="50" x2="68" y2="60"/></svg><div class="t dis" data-text>${p.text}</div></div></div>`,
});
