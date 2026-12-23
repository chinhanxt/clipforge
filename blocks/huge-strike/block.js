export default ({html, css}) => ({
  css: css`
    .z{color:var(--c,#fff)}
    .x{position:relative;font:700 min(calc(300px*var(--fit)),calc(var(--sky)*.9))/1.1 Playfair;letter-spacing:-.03em;color:#F6F1E4;text-shadow:0 16px 60px #000a;padding:0 12px;animation:wipe .5s var(--out) backwards}
    .s{position:absolute;left:0;right:0;top:52%;height:calc(26px*var(--fit));background:#E8261C;border-radius:9px;transform-origin:0 50%;rotate:-3deg;animation:growx .28s var(--a) var(--out) backwards}
  `,
  html: p => html`<div class="z sky bye" style="--a:${p.at || .8}s"><div class="x" data-fit=".25,1" data-nowrap data-box>${p.text}<span class="s"></span></div></div>`,
});
