export default ({html, css}) => ({
  css: css`
    .o{position:absolute;animation:bye .25s calc(var(--d) - .25s) var(--in) forwards}
    svg{display:block;width:100%;height:100%;overflow:visible;filter:drop-shadow(0 4px 8px #0009)}
    path{fill:none;stroke:var(--accent);stroke-width:13;stroke-linecap:round;stroke-dasharray:1;--len:1;animation:draw .55s var(--io) backwards}path+path{animation-delay:.42s;animation-duration:.4s}
    .t{position:absolute;left:50%;top:100%;translate:-50% 14px;padding:.1em .5em .16em;background:var(--accent);color:var(--accent-ink);border-radius:calc(var(--radius)*.6);font-size:54px;white-space:nowrap;box-shadow:var(--shadow);animation:punch .4s .5s var(--out) backwards}
  `,
  html: (p, {w, h}) => { const s = (p.size || 40) / 100 * w; return html`<div class="o" data-box style="left:${p.x / 100 * w - s / 2}px;top:${p.y / 100 * h - s * .36}px;width:${s}px;height:${s * .72}px">
    <svg viewBox="0 0 300 216" preserveAspectRatio="none"><path pathLength="1" d="M206 18C120 -6 22 26 10 98 0 172 88 212 168 206 246 200 300 158 290 96 282 40 214 10 132 16"/><path pathLength="1" d="M176 8C96 2 30 38 22 100"/></svg>${p.label && html`<div class="t dis">${p.label}</div>`}</div>`; },
});
