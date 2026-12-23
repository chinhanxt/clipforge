export default ({html, css}) => ({
  css: css`
    .o{position:relative;display:flex;gap:calc(14px*var(--fit));width:100%}
    .h{flex:1 1 0;min-width:0;padding:calc(38px*var(--fit)) calc(26px*var(--fit)) calc(40px*var(--fit));text-align:center;overflow:hidden;animation:left .5s var(--out) backwards,bye .28s calc(var(--d) - .28s) var(--in) forwards}
    .h:first-child{padding-right:calc(66px*var(--fit))}.h+.h{padding-left:calc(66px*var(--fit));animation-name:right,bye}
    .v{font-size:calc(122px*var(--fit));line-height:1.02;white-space:nowrap}.k{margin-top:.2em;font-size:calc(38px*var(--fit));opacity:.78;text-wrap:balance}
    .win::before{content:"";position:absolute;inset:0;background:var(--accent);z-index:-1;transform-origin:50% 100%;animation:growy .5s .55s var(--io) backwards}
    .win{isolation:isolate;position:relative}.win .v,.win .k{animation:ink .3s .7s both}
    @keyframes ink{to{color:var(--accent-ink);opacity:1}}
    .x{position:absolute;left:50%;top:50%;translate:-50% -50%;width:calc(108px*var(--fit));height:calc(108px*var(--fit));display:grid;place-items:center;border-radius:50%;background:var(--line);color:#fff;font-size:calc(46px*var(--fit));animation:punch .4s .28s var(--out) backwards,bye .28s calc(var(--d) - .28s) var(--in) forwards;z-index:2}
  `,
  html: p => html`<div class="ctr"><div class="o" data-fit=".4,1" data-box><div class="card h${p.win === 'a' ? ' win' : ''}"><div class="v dis num" data-nowrap>${p.a}</div><div class="k">${p.a_label}</div></div>
    <div class="card h${p.win === 'b' ? ' win' : ''}"><div class="v dis num" data-nowrap>${p.b}</div><div class="k">${p.b_label}</div></div><div class="x dis">VS</div></div></div>`,
});
