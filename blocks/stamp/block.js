export default ({html, css}) => ({
  css: css`
    .s{--c:var(--accent);padding:.1em .34em .14em;border:calc(14px*var(--fit)) solid var(--c);outline:calc(5px*var(--fit)) solid var(--c);outline-offset:calc(9px*var(--fit));color:var(--c);background:#0a0d18c8;font-size:calc(168px*var(--fit));line-height:1.02;white-space:nowrap;text-transform:uppercase;border-radius:calc(18px*var(--fit));rotate:-7deg;box-shadow:var(--shadow);
      animation:slam .32s cubic-bezier(.5,0,.8,.3) backwards,shake .3s .32s linear,bye .24s calc(var(--d) - .24s) var(--in) forwards}
    .good{--c:#39e58c}.bad{--c:#ff4d3d}
    @keyframes slam{from{opacity:0;transform:scale(3.2) rotate(14deg)}}
    @keyframes shake{20%{transform:translate(9px,-7px) rotate(1deg)}45%{transform:translate(-7px,6px) rotate(-.8deg)}70%{transform:translate(4px,-3px)}}
  `,
  html: p => html`<div class="ctr"><div class="s dis ${p.tone || 'plain'}" data-fit=".35,1" data-nowrap data-box>${p.text}</div></div>`,
});
