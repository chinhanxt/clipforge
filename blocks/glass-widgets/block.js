export default ({html, css}) => ({
  css: css`.g{position:absolute;padding:28px;border-radius:38px;background:linear-gradient(140deg,#ffffff47,#ffffff14);border:2px solid #ffffff70;box-shadow:0 24px 60px #0008,inset 0 2px 0 #fff8;font:600 30px/1.2 Inter;text-shadow:0 2px 12px #0009;animation:pin .5s var(--a) var(--back) backwards}@keyframes pin{from{opacity:0;transform:scale(.6)}}
    .g b{display:block;font:800 118px/1 Inter;letter-spacing:-.05em}.bars{display:flex;gap:12px;align-items:flex-end;height:150px}.bars i{width:30px;border-radius:9px;background:var(--accent);transform-origin:0 100%;animation:growy .6s calc(.4s + var(--i)*.07s) var(--out) backwards}
    circle{fill:none;stroke-width:12}.fg{stroke:var(--accent);stroke-linecap:round;stroke-dasharray:1;stroke-dashoffset:.18;animation:rg 1s .4s var(--out) backwards}@keyframes rg{from{stroke-dashoffset:1}}`,
  html: p => html`<div data-box>
    <div class="g" style="--a:0s;left:44px;top:200px;width:330px"><b>${p.value}</b>${p.label}</div>
    <div class="g" style="--a:.12s;right:44px;top:240px;width:330px"><div class="bars">${[40, 62, 55, 84, 100].map((h, i) => html`<i style="--i:${i};height:${h}%"></i>`)}</div><div style="margin-top:14px">${p.items[0]}</div></div>
    <div class="g" style="--a:.24s;right:44px;top:560px;width:240px;text-align:center"><svg viewBox="0 0 100 100" width="150" style="rotate:-90deg"><circle cx="50" cy="50" r="42" stroke="#fff3"/><circle class="fg" pathLength="1" cx="50" cy="50" r="42"/></svg>${p.items[1] && html`<div>${p.items[1]}</div>`}</div></div>`,
  ready: root => ({g: [...root.querySelectorAll('.g')]}),
  seek(root, t, p, {mem, dur}) { mem.g.forEach((e, i) => { e.style.translate = `0 ${Math.sin(t * 1.5 + i * 2) * 9}px`; e.style.opacity = t > dur - .28 ? (dur - t) / .28 : ''; }); },
});
