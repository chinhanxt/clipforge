export default ({html, css, icon}) => ({
  css: css`.o{position:absolute;left:0;right:0;display:flex;justify-content:center}.under{top:min(1240px,calc(var(--hy) + var(--hw)*1.5))}.above{top:max(176px,calc(var(--ht) - 330px))}
    .q{border-radius:34px;box-shadow:0 26px 70px #000a;color:#fff;background:#12141cEE;border:2px solid #ffffff26}.q{width:860px;padding:34px 42px 38px;animation:rise .5s var(--out) backwards}.h{font:700 40px Inter;margin-bottom:16px;display:flex;gap:16px;align-items:center}.h::before{content:"";width:18px;height:18px;border-radius:50%;background:var(--accent)}
    .r{display:flex;gap:22px;align-items:center;font:600 42px/1.2 Inter;padding:13px 0;opacity:.42}.r.on{opacity:1}.k{width:50px;height:50px;border-radius:50%;border:6px solid #ffffff3b;border-top-color:var(--accent);display:grid;place-items:center;flex:none}.on .k{background:#22c55e;border-color:#22c55e;rotate:0deg!important}.k svg{opacity:0;stroke-width:4;font-size:30px}.on .k svg{opacity:1}`,
  html: p => html`<div class="o under bye"><div class="q" data-box><div class="h">${p.title}</div>${p.items.map(x => html`<div class="r"><div class="k">${icon('check')}</div>${x}</div>`)}</div></div>`,
  ready: root => ({r: [...root.querySelectorAll('.r')], k: [...root.querySelectorAll('.k')]}),
  seek(root, t, p, {mem, dur}) { const s = (dur - .9) / p.items.length; mem.r.forEach((e, i) => { e.classList.toggle('on', t >= .35 + (i + 1) * s * .92); mem.k[i].style.rotate = t * 400 + 'deg'; }); },
});
