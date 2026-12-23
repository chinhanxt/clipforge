export default ({html, css, icon}) => ({
  css: css`
    .card{padding:calc(30px*var(--fit)) calc(54px*var(--fit)) calc(34px*var(--fit)) calc(38px*var(--fit))}
    .r{display:flex;align-items:center;gap:calc(26px*var(--fit));padding:calc(14px*var(--fit)) 0;font-size:calc(54px*var(--fit));line-height:1.12;animation:left .45s calc(.12s + var(--i)*.34s) var(--out) backwards}
    .k{display:grid;place-items:center;flex:none;width:1.5em;height:1.5em;border-radius:50%;background:#18b968;color:#fff;animation:punch .35s calc(.26s + var(--i)*.34s) var(--out) backwards}.no .k{background:#e8392b}
    .k svg{stroke-width:3.4;width:.92em;height:.92em}.no span{opacity:.6}
  `,
  html: p => html`<div class="ctr"><div class="card" data-fit=".45,1" data-box>${p.rows.map((r, i) => html`<div class="r ${r.ok}" style="--i:${i}"><div class="k">${icon(r.ok === 'no' ? 'x' : 'check')}</div><span>${r.text}</span></div>`)}</div></div>`,
});
