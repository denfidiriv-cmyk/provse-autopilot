// node stills.mjs <Comp> <props.json> <outdir> <browser> <f1,f2,...>
import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition, openBrowser } from "@remotion/renderer";
import fs from "fs";
const [comp, pf, out, browserExecutable, frames] = process.argv.slice(2);
const inputProps = JSON.parse(fs.readFileSync(pf, "utf8"));
const serveUrl = await bundle({ entryPoint: fs.existsSync("src/index.ts") ? "src/index.ts" : "src/index.tsx" });
const b = await openBrowser("chrome", { browserExecutable });
const composition = await selectComposition({ serveUrl, id: comp, inputProps, browserExecutable, puppeteerInstance: b });
for (const f of frames.split(",").map(Number))
  await renderStill({ serveUrl, composition, frame: Math.min(f, composition.durationInFrames - 1), output: `${out}/${f}.jpg`, imageFormat: "jpeg", inputProps, puppeteerInstance: b, browserExecutable });
await b.close({ silent: true });
