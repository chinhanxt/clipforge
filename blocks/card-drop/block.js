export default ({html, css, pic}) => ({
  css: css`.k{position:absolute;left:60px;right:60px;top:176px;height:640px;border-radius:38px;background:#fbfaf7;color:#14161c;box-shadow:0 30px 80px #000a;overflow:hidden;display:flex;flex-direction:column;animation:dr .6s var(--back) backwards}@keyframes dr{from{opacity:0;transform:translateY(-500px) rotate(-3deg)}}
    .b{display:flex;gap:12px;padding:22px 28px;border-bottom:2px solid #0001}.b i{width:20px;height:20px;border-radius:50%;background:#ff5f57}.b i:nth-child(2){background:#febc2e}.b i:nth-child(3){background:#28c840}
    .h{font:800 58px/1.1 Inter;letter-spacing:-.03em;padding:28px 44px 18px}.r{margin:9px 44px;padding:22px 28px;border-radius:18px;background:#fff;border:2px solid #0000000d;font:600 38px/1.2 Inter;display:flex;gap:20px;align-items:center;animation:left .45s calc(.4s + var(--i)*.16s) var(--out) backwards}.r::before{content:"";flex:none;width:24px;height:24px;border-radius:50%;background:var(--accent)}
    .p{flex:1;background-size:cover;background-position:center;margin:8px 44px 40px;border-radius:18px}`,
  html: (p, c) => html`<div class="fill bye"><div class="k" data-box><div class="b"><i></i><i></i><i></i></div><div class="h">${p.title}</div>${p.items?.length ? p.items.map((x, i) => html`<div class="r" style="--i:${i}">${x}</div>`) : html`<div class="p" style="${pic(c, 0)}"></div>`}</div></div>`,
});
