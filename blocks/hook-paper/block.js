export default ({html, css, lines, esc, raw, rand}) => ({
  css: css`
    .b{position:absolute;inset:0;display:flex;align-items:center;justify-content:center}
    .o{filter:drop-shadow(0 16px 18px #0008)}
    .r{margin-top:calc(-14px*var(--fit));rotate:var(--r);translate:var(--x) 0;animation:in .3s calc(var(--n)*.12s) steps(6) backwards,go .22s calc(var(--d) - .26s + var(--n)*.03s) steps(5) forwards}
    .s{padding:calc(20px*var(--fit)) calc(46px*var(--fit)) calc(26px*var(--fit));background:var(--paper);color:var(--paper-ink);font-size:calc(108px*var(--fit));line-height:1.06;white-space:nowrap;clip-path:var(--cut)}
    .e{background:linear-gradient(var(--hi,#ffd23f),var(--hi,#ffd23f)) 0 78%/100% 56% no-repeat;padding:0 .1em;margin:0 -.1em;animation:mark .45s calc(.45s + var(--n)*.12s) var(--io) backwards}
    @keyframes in{from{opacity:0;transform:translateY(-140px) rotate(9deg)}}@keyframes go{to{opacity:0;transform:translateY(90px) rotate(-5deg)}}
  `,
  html: (p, {spec}) => {
    const r = rand(spec.id + 'p'), edge = y => Array.from({length: 17}, (_, i) => `${(y ? i : 16 - i) / 16 * 100}% ${y ? r() * 4.5 : 100 - r() * 4.5}%`);
    const run = l => { const out = []; for (const w of l) { const last = out.at(-1); last && last.em === w.em ? last.t += ' ' + w.w : out.push({em: w.em, t: w.w}); } return out; };
    return html`<div class="b"><div class="o col mid" data-fit=".42,1.1" data-box>${lines(p.text, 3, 16).map((l, n) => html`<div class="r" style="--n:${n};--r:${(r() * 3 - 1.5).toFixed(2)}deg;--x:${(r() * 60 - 30).toFixed(0)}px;--cut:polygon(${[...edge(1), ...edge(0)].join()})">
      <div class="s dis">${raw(run(l).map(x => x.em ? `<span class="e">${esc(x.t)}</span>` : esc(x.t)).join(' '))}</div></div>`)}</div></div>`;
  },
});
