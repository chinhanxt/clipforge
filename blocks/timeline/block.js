export default ({html, css}) => ({
  css: css`
    .card{position:relative;width:100%;padding:calc(38px*var(--fit)) calc(48px*var(--fit))}
    .ln{position:absolute;left:calc(76px*var(--fit));top:calc(74px*var(--fit));bottom:calc(74px*var(--fit));width:calc(8px*var(--fit));border-radius:9px;background:var(--accent);transform-origin:0 0;animation:growy calc(var(--n)*.4s) .15s linear backwards}
    .r{position:relative;display:grid;grid-template-columns:calc(56px*var(--fit)) auto 1fr;gap:calc(24px*var(--fit));align-items:center;padding:calc(16px*var(--fit)) 0;font-size:calc(42px*var(--fit));line-height:1.14}
    .d{width:calc(40px*var(--fit));height:calc(40px*var(--fit));margin-left:calc(12px*var(--fit));border-radius:50%;background:var(--paper);border:calc(9px*var(--fit)) solid var(--accent);animation:punch .35s calc(.15s + var(--i)*.4s) var(--out) backwards}
    .y{font-size:1.5em;animation:left .45s calc(.2s + var(--i)*.4s) var(--out) backwards}.x{opacity:.85;animation:rise .45s calc(.28s + var(--i)*.4s) var(--out) backwards}
  `,
  html: p => html`<div class="ctr"><div class="card" data-fit=".45,1" data-box style="--n:${p.rows.length - 1}"><div class="ln"></div>
    ${p.rows.map((r, i) => html`<div class="r" style="--i:${i}"><div class="d"></div><div class="y dis num">${r.when}</div><div class="x">${r.what}</div></div>`)}</div></div>`,
});
