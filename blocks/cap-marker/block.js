export default ({html, css, rand}) => ({
  css: css`
    .p{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;filter:drop-shadow(0 12px 16px #0007)}
    .o{max-width:100%;transform:rotate(var(--r));animation:in .28s steps(5) backwards}
    .l{padding:calc(20px*var(--fit)) calc(40px*var(--fit)) calc(24px*var(--fit));background:var(--paper) radial-gradient(circle at 20% 30%,#0000 60%,#00000010);color:var(--paper-ink);font-size:calc(var(--size,74px)*var(--fit));line-height:1.2;text-wrap:balance;text-align:center;clip-path:var(--cut)}
    .t{padding:0 .08em;margin:0 -.02em;background:linear-gradient(var(--hi,#ffd23f),var(--hi,#ffd23f)) 0 72%/100% 58% no-repeat;animation:mark var(--len) var(--at) var(--io) backwards}
    .t.k{color:var(--accent)}
    @keyframes in{from{opacity:0;transform:rotate(calc(var(--r)*4)) translateY(40px)}}
  `,
  html: (p, {spec}) => {
    const r = rand(spec.id), edge = y => Array.from({length: 15}, (_, i) => `${(y ? i : 14 - i) / 14 * 100}% ${y ? r() * 4 : 100 - r() * 4}%`);
    return html`<div class="p"><div class="o" style="--r:${(r() * 2.2 - 1.1).toFixed(2)}deg;--cut:polygon(${[...edge(1), ...edge(0)].join()})" data-fit=".5,1" data-lines="2" data-box>
      <div class="l dis" data-text>${p.words.map(w => html`<span class="t${w.k ? ' k' : ''}" style="--at:${w.at}s;--len:${Math.max(.12, Math.min(w.len, .35))}s">${w.w}</span> `)}</div></div></div>`;
  },
});
