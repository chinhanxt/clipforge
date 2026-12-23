export default ({css, window}) => ({
  css: css`
    .bg{position:absolute;inset:0;background:radial-gradient(70% 34% at 18% 8%,#3a2bd8 0,#0000 100%),radial-gradient(80% 36% at 92% 30%,#8103fc88 0,#0000 100%),radial-gradient(90% 34% at 20% 96%,#1746c9 0,#0000 100%),radial-gradient(60% 26% at 96% 84%,#6574ff66 0,#0000 100%),#070a22}
    .edge{position:absolute;box-shadow:0 0 0 3px #ffffff2e,0 0 100px 10px #6574ff70;animation:fade .6s backwards}
  `,
  html: (p, c) => window(p, c, 44),
});
