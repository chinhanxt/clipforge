export default ({html, css, ease, prog, lerp}) => ({
  css: css`
    .b{position:absolute;left:50%;top:max(335px,calc(var(--ht) + var(--hw)*.12));transform-origin:50% 100%}
    .x{position:relative;transform:translate(-50%,-100%);padding:0 34px;border:5px solid #2F80FF;white-space:nowrap;font-size:min(calc(330px*var(--fit)),calc(var(--sky)*.78));line-height:1.1;text-shadow:0 14px 50px #000a}
    .x b{position:absolute;width:26px;height:26px;background:#fff;border:5px solid #2F80FF;margin:-15px}
    .m{position:absolute;right:-62px;top:-40px;width:70px;filter:drop-shadow(0 5px 8px #0008)}
  `,
  html: p => html`<div class="fill bye"><div class="b"><div class="x dis" data-fit=".3,1" data-box><span>${p.text}</span><b style="left:0;top:0"></b><b style="right:0;top:0"></b><b style="left:0;bottom:0"></b><b style="right:0;bottom:0"></b><svg class="m" viewBox="0 0 24 24"><path d="M4 2l15 11-7 1 4 7-3 1.5-4-7-5 5z" fill="#111" stroke="#fff" stroke-width="1.6"/></svg></div></div></div>`,
  ready: root => ({b: root.querySelector('.b')}), busy: () => [[0, 1.6]],
  seek(root, t, p, {mem: {b}}) { const k = ease.inout(prog(t, .35, 1.1)); b.style.transform = `scale(${lerp(.34, 1, k)})`; b.style.opacity = prog(t, 0, .15); },
});
