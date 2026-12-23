export default ({html, css, clamp, ease, lerp}) => ({
  css: css`
    .p{position:absolute;inset:0;display:flex;align-items:center;justify-content:center}
    .o{position:relative;font-size:calc(var(--size,82px)*var(--fit))}
    .l{display:flex;flex-wrap:wrap;justify-content:center;line-height:1.2}
    .k{position:absolute;left:0;top:0;background:var(--accent);border-radius:calc(var(--radius)*.62);box-shadow:0 10px 34px color-mix(in srgb,var(--accent) 42%,transparent)}
    .t{padding:0 .2em .04em;text-shadow:var(--glow);animation:grow .26s var(--at) var(--out) backwards}
    .top{position:absolute;inset:0;color:var(--accent-ink)}.top .t{text-shadow:none;animation:none}
  `,
  html: p => {
    const line = p.words.map(w => html`<span class="t" style="--at:${Math.max(0, w.at - .06)}s">${w.w}</span>`);
    return html`<div class="p"><div class="o dis" data-fit=".55,1" data-lines="2" data-box><div class="l" data-text>${line}</div><span class="k"></span><div class="l top">${line}</div></div></div>`;
  },
  ready: root => ({
    k: root.querySelector('.k'), top: root.querySelector('.top'),
    r: [...root.querySelectorAll('.l:not(.top) .t')].map(e => ({x: e.offsetLeft, y: e.offsetTop, w: e.offsetWidth, h: e.offsetHeight})),
  }),
  busy: p => p.words.map(w => [w.at - .06, w.at + .2]),
  // The highlight's leading edge runs ahead of its trailing edge, and the dark copy of the text only shows inside it.
  seek(root, t, p, {mem: {k, top, r}}) {
    let i = 0;
    while (i + 1 < p.words.length && t >= p.words[i + 1].at - .05) i++;
    const b = r[i], a = r[Math.max(0, i - 1)], x = clamp((t - p.words[i].at + .05) / .22), same = i > 0 && a.y === b.y;
    const f = ease.out(x), s = ease.inout(x), g = same ? 1 : .4 + .6 * f;
    const L = same ? lerp(a.x, b.x, s) : b.x, R = same ? lerp(a.x + a.w, b.x + b.w, f) : b.x + b.w * g;
    const T = b.y + b.h * (1 - g) / 2, H = b.h * g;
    k.style.cssText = `width:${R - L}px;height:${H}px;transform:translate(${L}px,${T}px)`;
    top.style.clipPath = `path('M${L} ${T}H${R}V${T + H}H${L}Z')`;
  },
});
