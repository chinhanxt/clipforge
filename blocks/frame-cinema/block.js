export default ({html, css, window}) => ({
  css: css`
    .bg{position:absolute;inset:0;background:radial-gradient(90% 26% at 50% 100%,#2a1c0c 0,#0000 100%),radial-gradient(90% 26% at 50% 0,#10151d 0,#0000 100%),#050506}
    .edge{position:absolute;box-shadow:inset 0 0 160px 30px #000a}
  `,
  html: (p, c) => window(p, c, 0),
});
