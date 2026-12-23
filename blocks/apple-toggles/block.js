export default ({html, css, ease, prog}) => ({
  css: css`.o{position:absolute;left:0;right:0;display:flex;justify-content:center}.under{top:min(1240px,calc(var(--hy) + var(--hw)*1.5))}.above{top:max(176px,calc(var(--ht) - 330px))}
    .q{border-radius:34px;box-shadow:0 26px 70px #000a;color:#fff;background:#12141cEE;border:2px solid #ffffff26}.k{width:820px;border-radius:44px;background:#fff;color:#111318;box-shadow:0 26px 70px #0009;padding:12px 40px;animation:rise .5s var(--out) backwards}
    .r{display:flex;justify-content:space-between;align-items:center;font:600 50px/1 Inter;letter-spacing:-.02em;padding:32px 0;border-bottom:2px solid #0000000f}.r:last-child{border:0}.t{position:relative;width:128px;height:76px;border-radius:40px;background:#d9dce3}.t i{position:absolute;left:6px;top:6px;width:64px;height:64px;border-radius:50%;background:#fff;box-shadow:0 4px 12px #0004}`,
  html: p => html`<div class="o under bye"><div class="k" data-box>${p.items.map(x => html`<div class="r"><span>${x}</span><div class="t"><i></i></div></div>`)}</div></div>`,
  ready: root => ({t: [...root.querySelectorAll('.t')]}),
  seek(root, t, p, {mem, dur}) { const s = Math.min(.8, (dur - 1) / p.items.length); mem.t.forEach((e, i) => { const k = ease.inout(prog(t, .5 + i * s, .22)); e.style.background = `color-mix(in srgb,#34C759 ${k * 100}%,#d9dce3)`; e.firstElementChild.style.transform = `translateX(${52 * k}px)`; }); },
});
