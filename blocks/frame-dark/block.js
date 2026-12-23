export default ({css, window}) => ({
  css: css`.bg{position:absolute;inset:0;background:radial-gradient(100% 30% at 50% 0,#20232e 0,#0000 100%),#08090d}`,
  html: (p, c) => window(p, c, 0),
});
