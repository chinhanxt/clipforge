export default ({html, css, clamp, ease, prog}) => ({
  css: css`
    .card{padding:calc(36px*var(--fit)) calc(60px*var(--fit)) calc(34px*var(--fit));text-align:center}
    svg{display:block;width:calc(520px*var(--fit));height:calc(280px*var(--fit));margin:auto}
    .n{margin-top:-.62em;font-size:calc(130px*var(--fit));line-height:1}.l{font-size:calc(44px*var(--fit));opacity:.78}
  `,
  html: p => html`<div class="ctr"><div class="card" data-fit=".45,1" data-box><svg viewBox="0 0 260 140"><path d="M22 128A108 108 0 0 1 238 128" fill="none" stroke="color-mix(in srgb,var(--paper-ink) 12%,transparent)" stroke-width="26" stroke-linecap="round"/>
    <path class="v" d="M22 128A108 108 0 0 1 238 128" pathLength="100" fill="none" stroke="var(--accent)" stroke-width="26" stroke-linecap="round" stroke-dasharray="0 100"/></svg><div class="n dis num">${p.value}</div><div class="l">${p.label}</div></div></div>`,
  ready: root => ({v: root.querySelector('.v'), n: root.querySelector('.n')}),
  busy: () => [[0, 1.25]],
  seek(root, t, p, {mem}) { const k = ease.back(prog(t, .1, 1.05)), v = clamp(p.value * k, 0, 100); mem.v.setAttribute('stroke-dasharray', `${Math.max(.01, v)} 200`); mem.n.textContent = Math.round(Math.min(p.value, v)); },
});
