export default ({html, css, clamp, ease}) => ({
  css: css`
    .s{position:absolute;left:50%;top:max(150px,calc(var(--ht) - 330px));width:560px;margin-left:-280px;height:22px;border-radius:11px;background:#17181d;box-shadow:0 6px 20px #000a}
    .v{position:absolute;left:0;right:0;top:calc(max(150px,calc(var(--ht) - 330px)) + 11px);height:900px;overflow:hidden}
    .r{width:480px;margin:0 auto;background:#fbfaf4;color:#1a1a1a;padding:34px 34px 46px;font:700 34px/1.5 'JetBrains Mono';clip-path:polygon(0 0,100% 0,100% calc(100% - 14px),95% 100%,90% calc(100% - 14px),85% 100%,80% calc(100% - 14px),75% 100%,70% calc(100% - 14px),65% 100%,60% calc(100% - 14px),55% 100%,50% calc(100% - 14px),45% 100%,40% calc(100% - 14px),35% 100%,30% calc(100% - 14px),25% 100%,20% calc(100% - 14px),15% 100%,10% calc(100% - 14px),5% 100%,0 calc(100% - 14px))}
    .l{display:flex;justify-content:space-between;gap:16px}.t{border-top:4px dashed #1a1a1a;margin-top:14px;padding-top:12px;font-size:42px}
  `,
  html: (p, {spec}) => html`<div class="fill bye" style="left:${spec.head[1] - spec.head[2] * .92 < 430 ? spec.head[0] > 540 ? -290 : 290 : 0}px"><div class="v"><div class="r" data-box>${p.items.map((x, i) => html`<div class="l"><span>${x}</span><span>${i + 1}</span></div>`)}${p.total && html`<div class="l t"><span>TOTAL</span><span>${p.total}</span></div>`}</div></div><div class="s"></div></div>`,
  ready: root => { const r = root.querySelector('.r'); return {r, h: r.offsetHeight}; },
  busy: (p, c) => [[0, Math.min(c.dur * .55, .4 * (p.items.length + 1))]],
  seek(root, t, p, {mem: {r, h}, dur}) { const n = p.items.length + 1, k = clamp(t / Math.min(dur * .55, .4 * n)) * n, s = Math.min(n, Math.floor(k) + ease.out(k % 1)); r.style.transform = `translateY(${-h * (1 - s / n)}px)`; },
});
