export default ({html, css, rand}) => ({
  css: css`.s{position:absolute;top:-6%;bottom:-6%;left:-20%;width:150%;filter:drop-shadow(0 0 24px #0008);animation:go var(--d) steps(9) both}.i{width:100%;height:100%;background:linear-gradient(100deg,#d9ccb0,#f6f0e2 20% 80%,#d9ccb0);clip-path:var(--cut)}
    @keyframes go{from{transform:translateX(-120%) rotate(-3deg)}to{transform:translateX(120%) rotate(2deg)}}`,
  html: () => { const r = rand('tear'), e = n => Array.from({length: 26}, (_, i) => `${n ? 100 - r() * 5 : r() * 5}% ${(n ? i : 25 - i) * 4}%`); return html`<div class="s"><div class="i" style="--cut:polygon(${[...e(1), ...e(0)].join()})"></div></div>`; },
});
