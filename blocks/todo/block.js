export default ({html, css, icon, ease, prog}) => ({
  css: css`.q{position:absolute;left:54px;top:200px;width:560px;padding:32px 38px 38px;border-radius:26px;background:#FFFDF6;color:#1c1b18;box-shadow:0 26px 60px #0009;rotate:-3deg;animation:drop .5s var(--back) backwards}.h{font:800 32px Inter;text-transform:uppercase;letter-spacing:.1em;color:#E08B00;margin-bottom:12px}
    .r{display:flex;gap:18px;align-items:center;font:600 38px/1.2 Inter;padding:10px 0}.k{width:42px;height:42px;border-radius:11px;border:5px solid #cfc9b8;display:grid;place-items:center;flex:none;color:transparent}.k svg{font-size:30px;stroke-width:4}.r span{background:linear-gradient(currentColor,currentColor) 0 55%/0 5px no-repeat;transition:none}.on .k{background:#22b35a;border-color:#22b35a;color:#fff}.on span{opacity:.5}`,
  html: p => html`<div class="fill bye"><div class="q" data-box><div class="h">${p.title || 'To do'}</div>${p.items.map(x => html`<div class="r"><div class="k">${icon('check')}</div><span>${x}</span></div>`)}</div></div>`,
  ready: root => ({r: [...root.querySelectorAll('.r')], s: [...root.querySelectorAll('.r span')]}),
  seek(root, t, p, {mem, dur}) { const s = (dur - 1) / p.items.length; mem.r.forEach((e, i) => { const a = .5 + i * s; e.classList.toggle('on', t >= a); mem.s[i].style.backgroundSize = `${100 * ease.out(prog(t, a, .25))}% 5px`; }); },
});
