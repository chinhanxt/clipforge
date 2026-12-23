export default ({html, css}) => ({
  css: css`
    .card{width:100%;padding:calc(38px*var(--fit)) calc(48px*var(--fit)) calc(44px*var(--fit))}
    .t{font-size:calc(52px*var(--fit));margin-bottom:.36em}
    .r{display:flex;align-items:center;gap:calc(26px*var(--fit));padding:calc(15px*var(--fit)) 0;font-size:calc(48px*var(--fit));line-height:1.12;border-top:3px solid color-mix(in srgb,var(--paper-ink) 14%,transparent);animation:rise .5s calc(.2s + var(--i)*.32s) var(--out) backwards}
    .r b{display:grid;place-items:center;flex:none;width:1.5em;height:1.5em;border-radius:calc(var(--radius)*.5);background:var(--accent);color:var(--accent-ink);animation:punch .4s calc(.26s + var(--i)*.32s) var(--out) backwards}
  `,
  html: p => html`<div class="ctr"><div class="card" data-fit=".45,1" data-box>${p.title && html`<div class="t dis">${p.title}</div>`}
    ${p.items.map((x, i) => html`<div class="r" style="--i:${i}"><b class="dis">${i + 1}</b><span>${x}</span></div>`)}</div></div>`,
});
