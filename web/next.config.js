const bundle = process.env.EUREKA_BUNDLE === "1";
module.exports = {
  experimental: { cpus: 2 },
  devIndicators: false,
  ...(bundle ? {output: "export", distDir: "bundle"} : {}),
};
