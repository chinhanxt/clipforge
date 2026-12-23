export default ({html, css, number, count, ease, prog}) => ({
  css: css`
    .card{width:100%;padding:calc(40px*var(--fit)) calc(48px*var(--fit)) calc(46px*var(--fit))}
    .t{font-size:calc(50px*var(--fit));margin-bottom:.5em;text-wrap:balance}
    .r{display:grid;grid-template-columns:minmax(0,5fr) 9fr auto;gap:calc(20px*var(--fit));align-items:center;margin-top:calc(16px*var(--fit));font-size:calc(40px*var(--fit))}
    .r span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
    .g{height:calc(54px*var(--fit));border-radius:calc(var(--radius)*.4);background:color-mix(in srgb,var(--paper-ink) 9%,transparent);overflow:hidden}
    .f{height:100%;width:var(--w);border-radius:inherit;background:color-mix(in srgb,var(--paper-ink) 42%,transparent);transform-origin:0 0;animation:growx .9s calc(.18s + var(--i)*.12s) var(--io) backwards}
    .best .f{background:var(--accent)}.best span{font-weight:900}
    b{font-size:1.18em;min-width:2.4em;text-align:right;font-weight:var(--dw)}
  `,
  html: p => {
    const v = p.rows.map(r => Math.abs(number(r.value)?.n || 0)), top = Math.max(...v, 1e-9);
    return html`<div class="ctr"><div class="card" data-fit=".45,1" data-box>${p.title && html`<div class="t dis">${p.title}</div>`}
      ${p.rows.map((r, i) => html`<div class="r${+p.best === i + 1 ? ' best' : ''}" style="--i:${i};--w:${Math.max(4, v[i] / top * 100).toFixed(1)}%"><span>${r.label}</span><div class="g"><div class="f"></div></div><b class="num dis">${r.value}</b></div>`)}</div></div>`;
  },
  ready: root => ({b: [...root.querySelectorAll('b')]}),
  busy: p => [[0, .3 + p.rows.length * .12 + .9]],
  seek(root, t, p, {mem}) { mem.b.forEach((b, i) => { if (number(p.rows[i].value)) b.textContent = count(p.rows[i].value, ease.out(prog(t, .18 + i * .12, .9))); }); },
});
