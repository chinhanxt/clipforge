export default ({html, css, lines, esc, raw, rand}) => ({
  css: css`
    .b{position:absolute;inset:0;display:flex;align-items:center;justify-content:center}
    .s{position:absolute;left:50%;top:50%;width:100%;height:112%;translate:-50% -50%;overflow:visible;animation:burst .5s var(--back) backwards,bye .25s calc(var(--d) - .25s) var(--in) forwards}
    .o{position:relative;display:flex;flex-direction:column;align-items:center;font-size:calc(150px*var(--fit));line-height:.98;letter-spacing:.02em;paint-order:stroke fill;-webkit-text-stroke:calc(24px*var(--fit)) #14101f;text-shadow:calc(8px*var(--fit)) calc(11px*var(--fit)) 0 #14101f;
      animation:bye .25s calc(var(--d) - .25s) var(--in) forwards}
    .m{white-space:nowrap;rotate:var(--r)}.m.e{color:var(--accent)}
    .c{animation:boing .5s calc(.12s + var(--i)*.022s) linear backwards}
    @keyframes boing{0%{opacity:0;transform:translateY(-120px) scale(.4)}30%{opacity:1;transform:translateY(14px) scale(1.2,.8)}55%{transform:translateY(-10px) scale(.9,1.12)}78%{transform:scale(1.05,.96)}100%{transform:none}}
    @keyframes burst{from{opacity:0;transform:scale(.3) rotate(-24deg)}}
  `,
  html: (p, {spec, w, h}) => {
    const r = rand(spec.id), pts = Array.from({length: 40}, (_, i) => { const a = i / 40 * 2 * Math.PI, k = i % 2 ? .76 + r() * .06 : 1.0 + r() * .12; return `${(500 + Math.cos(a) * 490 * k).toFixed(0)},${(300 + Math.sin(a) * 292 * k).toFixed(0)}`; }).join(' ');
    let i = 0;
    return html`<div class="b"><svg class="s" viewBox="0 0 1000 600" preserveAspectRatio="none"><polygon points="${pts}" fill="#14101f" transform="translate(14 16)"/><polygon points="${pts}" fill="var(--accent2)" stroke="#14101f" stroke-width="10" stroke-linejoin="round"/></svg>
      <div class="o dis" data-fit=".4,1" data-box>${lines(p.text, 3, 11).map((l, n) => html`<div class="m${l.some(w => w.em) ? ' e' : ''}" style="--r:${n % 2 ? 2.4 : -2.8}deg">${raw([...l.map(w => w.w).join(' ')].map(c => `<span class="c" style="--i:${i++}">${c === ' ' ? '&nbsp;' : esc(c)}</span>`).join(''))}</div>`)}</div></div>`;
  },
});
