export default ({html, css}) => ({
  css: css`
    .o{position:absolute;left:0;bottom:0;max-width:100%;display:flex;align-items:stretch;animation:bye .28s calc(var(--d) - .28s) var(--in) forwards}
    .b{width:calc(14px*var(--fit));background:var(--accent);transform-origin:0 100%;animation:growy .4s var(--io) backwards}
    .c{padding:calc(16px*var(--fit)) calc(34px*var(--fit)) calc(20px*var(--fit)) calc(26px*var(--fit));background:var(--paper);color:var(--paper-ink);box-shadow:var(--shadow);animation:wipe .45s .14s var(--io) backwards}
    .n{font-size:calc(62px*var(--fit));line-height:1.08;white-space:nowrap}.r{font-size:calc(34px*var(--fit));opacity:.72;white-space:nowrap}
  `,
  html: p => html`<div class="o" data-fit=".5,1" data-box><div class="b"></div><div class="c"><div class="n dis" data-nowrap>${p.name}</div>${p.role && html`<div class="r" data-nowrap>${p.role}</div>`}</div></div>`,
});
