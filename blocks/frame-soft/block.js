export default ({css, window}) => ({
  css: css`
    .bg{position:absolute;inset:0;background:radial-gradient(circle at 12% 10%,#ffd3e1 0 210px,#0000 212px),radial-gradient(circle at 96% 20%,#ffe9b8 0 260px,#0000 262px),radial-gradient(circle at 88% 88%,#c9e4ff 0 300px,#0000 302px),radial-gradient(circle at 6% 92%,#d6f5dc 0 230px,#0000 232px),#fbf4ff}
    .edge{position:absolute;box-shadow:0 0 0 16px #fff,0 26px 60px 16px #6b4b9a3d}
  `,
  html: (p, c) => window(p, c, 64),
});
