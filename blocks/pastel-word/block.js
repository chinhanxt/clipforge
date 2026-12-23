export default ({html, css, pic}) => ({
  css: css`.t{font:900 min(calc(330px*var(--fit)),calc(var(--sky)*.9))/1.05 Inter;letter-spacing:-.06em;color:#fff;animation:rise .5s var(--out) backwards}
    .k{position:absolute;left:90px;right:90px;bottom:460px;background:#fff;color:#15161b;border-radius:44px;padding:30px 36px;display:flex;align-items:center;gap:26px;box-shadow:0 26px 60px #0004;animation:rise .5s .2s var(--back) backwards}.k i{width:110px;height:110px;border-radius:50%;background-size:cover;background-position:center}.k b{display:block;font:800 48px/1.1 Inter}.k span{font:500 36px Inter;color:#747b8c}.k u{margin-left:auto;text-decoration:none;font:700 40px Inter;padding:18px 32px;border-radius:26px;background:#7C5CFF;color:#fff}`,
  html: (p, c) => c.spec.part === 'back' ? html`<div class="fill bye"><div class="t sky"><div data-fit=".25,1" data-nowrap data-box>${p.text}</div></div></div>` : html`<div class="fill bye"><div class="k" data-box><i style="${pic(c, 0)}"></i><div><b>${p.name}</b><span>${p.handle || ''}</span></div><u>Follow</u></div></div>`,
  ready: root => ({u: root.querySelector('u')}), busy: () => [[1.3, 1.5]],
  seek(root, t, p, {mem: {u}}) { if (u) { u.textContent = t > 1.4 ? 'Following' : 'Follow'; u.style.background = t > 1.4 ? '#e8eaf0' : ''; u.style.color = t > 1.4 ? '#15161b' : ''; } },
});
