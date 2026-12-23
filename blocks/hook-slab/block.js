export default ({html, css, lines, span}) => ({
  css: css`
    .b{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center}
    .s{position:relative;margin-top:calc(-10px*var(--fit));padding:calc(12px*var(--fit)) calc(38px*var(--fit)) calc(16px*var(--fit));--bg:var(--paper);color:var(--paper-ink);font-size:calc(124px*var(--fit));
      transform:skewX(-8deg) rotate(-1.6deg);white-space:nowrap}
    .s::before,.s::after{content:"";position:absolute;inset:0;background:var(--bg);z-index:-1}
    .s::before{transform:translate(11px,11px);filter:brightness(.5);box-shadow:0 14px 44px #000a}
    .s.e{--bg:var(--accent);color:var(--accent-ink);z-index:1}
    .s>span{display:inline-block;transform:skewX(8deg)}
    .r{display:flex;animation:in .42s calc(var(--n)*.09s) var(--out) backwards,out .24s calc(var(--d) - .3s + var(--n)*.04s) var(--in) forwards}
    .r:nth-child(odd){--x:-1150px;margin-right:46px}.r:nth-child(even){--x:1150px;margin-left:46px}
    @keyframes in{from{transform:translateX(var(--x))}}
    @keyframes out{to{transform:translateX(calc(var(--x)*-1))}}
  `,
  html: p => html`<div class="b"><div data-fit=".42,1.12" data-box class="col">${lines(p.text, 3, 15).map((l, n) =>
    html`<div class="r" style="--n:${n}"><div class="s dis${l.some(w => w.em) ? ' e' : ''}"><span>${span(l)}</span></div></div>`)}</div></div>`,
});
