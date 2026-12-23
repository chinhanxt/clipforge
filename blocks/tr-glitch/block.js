export default ({html, css, rand}) => ({
  css: css`.s{position:absolute;left:0;right:0;opacity:0}`,
  html: () => html`${[...Array(26)].map(() => html`<div class="s"></div>`)}`,
  ready: root => ({s: [...root.querySelectorAll('.s')]}),
  seek(root, t, p, {dur, h, mem}) {
    const f = Math.floor(t * 24), r = rand('g' + f), k = 1 - Math.abs(t / dur * 2 - 1), C = ['var(--accent)', '#04100c', '#fff', 'var(--accent2)', '#04100c'];
    mem.s.forEach(s => { const on = r() < k * 1.15; s.style.cssText = `opacity:${on ? .55 + r() * .45 : 0};top:${r() * h}px;height:${10 + r() * r() * 300}px;background:${C[Math.floor(r() * 5)]};transform:translateX(${(r() - .5) * 160}px)`; });
  },
});
