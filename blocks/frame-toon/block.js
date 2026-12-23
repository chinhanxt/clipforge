export default ({html, css, window}) => ({
  css: css`
    .bg{position:absolute;inset:0;background:radial-gradient(#14101f2e 32%,#0000 34%) 0 0/30px 30px,repeating-conic-gradient(from 0deg at 50% 50%,#ffd93b 0 9deg,#ffc400 9deg 18deg)}
    .edge{position:absolute;box-shadow:0 0 0 14px #14101f,14px 22px 0 14px #14101f}
  `,
  html: (p, c) => window(p, c, 26),
});
