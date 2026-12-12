// The one Node entry every render in the workspace goes through.
//
//   node _runtime/remotion/run.mjs <job.json>
//
// _tools/build.py writes the job and reads the result; nothing is passed on a quoted command line, so client
// folders with spaces are safe. A job bundles ONE project's Remotion entry once, opens one browser, and runs
// its tasks in order.
//
// job.json
//   entry       absolute path of the project's remotion/src/index.ts
//   publicDir   absolute path of the project's remotion/public
//   bundleDir   absolute path of this project's fixed bundle folder (_runtime/.cache/bundle/<key>)
//   tmpDir      absolute path for this run's temporary files (removed when the run ends)
//   result      absolute path the result JSON is written to
//   concurrency optional: browser tabs for video tasks (default: half the cores, fewer when memory is short)
//   gl          optional: Chrome's GL backend ("angle", "swangle", ...)
//   tasks       [{ type: "still", composition, props, frame, output, scale?, imageFormat?, jpegQuality? },
//                { type: "media", composition, props, output, frameRange?: [first, last], scale?, crf?, jpegQuality?,
//                  x264Preset? }]
//               Video is always H.264, yuv420p, bt709, with no audio: sound is muxed in by ffmpeg or made in stage 11.
//
// The bundle is reused while nothing it is built from has changed (the project's src/ and public/, the engine's
// src/lib). On Windows a bundle copies public/, so an unchanged project skips that copy.
import crypto from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const fail = (msg) => { console.error(`stop: ${msg}`); process.exit(1); };

const jobPath = process.argv[2];
if (!jobPath || !fs.existsSync(jobPath)) fail("usage: node run.mjs <job.json>");
const job = JSON.parse(fs.readFileSync(jobPath, "utf8"));
for (const k of ["entry", "publicDir", "bundleDir", "tmpDir", "tasks"]) if (!job[k]) fail(`the job has no "${k}".`);
if (!fs.existsSync(job.entry)) fail(`no Remotion entry at ${job.entry}`);

// Remotion and Chrome put their temporary folders wherever TEMP points. Point it at this run's own folder
// (set before the packages load), so nothing is left in the user's temp directory.
fs.mkdirSync(job.tmpDir, { recursive: true });
process.env.TEMP = process.env.TMP = process.env.TMPDIR = job.tmpDir;

const cleanUp = () => { try { fs.rmSync(job.tmpDir, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); } catch { /* still in use: the next run removes it */ } };

const walk = (dir, out = []) => {
  if (!fs.existsSync(dir)) return out;
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) walk(p, out);
    else out.push(p);
  }
  return out;
};

/** A fingerprint of everything the bundle is built from: path, size and modified time of each file. */
const signature = () => {
  const files = [
    ...walk(path.dirname(job.entry)), ...walk(job.publicDir), ...walk(path.join(here, "src", "lib")),
    path.join(here, "package-lock.json"), path.join(here, "webpack-override.mjs"),
  ].sort();
  const h = crypto.createHash("sha1");
  for (const f of files) {
    const s = fs.statSync(f);
    h.update(`${f}|${s.size}|${Math.round(s.mtimeMs)}\n`);
  }
  return h.digest("hex");
};

const secs = (t0) => Number(((Date.now() - t0) / 1000).toFixed(1));

let browser = null;
try {
  const { bundle } = await import("@remotion/bundler");
  const { ensureBrowser, openBrowser, renderMedia, renderStill, selectComposition } = await import("@remotion/renderer");
  const { makeOverride } = await import("./webpack-override.mjs");

  const result = { bundle: { reused: false, seconds: 0 }, tasks: [] };

  // ---- bundle (or reuse) ----
  const t0 = Date.now();
  const sigFile = path.join(job.bundleDir, ".vp-signature");
  const sig = signature();
  const fresh = fs.existsSync(path.join(job.bundleDir, "index.html")) && fs.existsSync(sigFile) && fs.readFileSync(sigFile, "utf8") === sig;
  if (fresh) {
    result.bundle.reused = true;
    console.log("bundle: unchanged, reused");
  } else {
    fs.rmSync(job.bundleDir, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
    await bundle({
      entryPoint: job.entry, publicDir: job.publicDir, outDir: job.bundleDir, rootDir: here,
      webpackOverride: makeOverride(here), enableCaching: true,
    });
    fs.writeFileSync(sigFile, sig);
    result.bundle.seconds = secs(t0);
    console.log(`bundle: built in ${result.bundle.seconds} s`);
  }
  const serveUrl = job.bundleDir;

  // ---- browser ----
  await ensureBrowser({ logLevel: "error" });
  const chromiumOptions = job.gl ? { gl: job.gl } : {};
  browser = await openBrowser("chrome", { chromiumOptions, logLevel: "error" });
  // A company with a Remotion licence sets REMOTION_LICENSE_KEY; without it no usage event is sent.
  const licenseKey = process.env.REMOTION_LICENSE_KEY || null;
  const onBrowserLog = (l) => { if (l.type === "error") console.error(`[browser] ${String(l.text).slice(0, 400)}`); };

  // ---- tasks ----
  const comps = new Map();
  const composition = async (id, props) => {
    const key = `${id}|${JSON.stringify(props)}`;
    if (!comps.has(key)) comps.set(key, await selectComposition({ serveUrl, id, inputProps: props, puppeteerInstance: browser, chromiumOptions, logLevel: "error", onBrowserLog }));
    return comps.get(key);
  };

  for (const [i, task] of job.tasks.entries()) {
    const t1 = Date.now();
    const props = task.props ?? {};
    const comp = await composition(task.composition, props);
    fs.mkdirSync(path.dirname(task.output), { recursive: true });
    const head = `[${i + 1}/${job.tasks.length}] ${task.type} ${task.composition}`;
    if (task.type === "still") {
      const frame = Math.max(0, Math.min(comp.durationInFrames - 1, task.frame ?? 0));
      await renderStill({
        composition: comp, serveUrl, inputProps: props, frame, output: task.output, scale: task.scale ?? 1,
        imageFormat: task.imageFormat ?? "png", jpegQuality: task.imageFormat === "jpeg" ? (task.jpegQuality ?? 90) : undefined,
        offthreadVideoCacheSizeInBytes: Math.round(Math.max(1.2e9, os.freemem() * 0.5)),
        puppeteerInstance: browser, chromiumOptions, logLevel: "error", onBrowserLog, overwrite: true, licenseKey,
      });
      result.tasks.push({ output: task.output, frame, seconds: secs(t1), width: Math.round(comp.width * (task.scale ?? 1)), height: Math.round(comp.height * (task.scale ?? 1)) });
      console.log(`${head} frame ${frame} -> ${path.basename(task.output)} (${secs(t1)} s)`);
    } else if (task.type === "media") {
      const last = comp.durationInFrames - 1;
      const range = task.frameRange ? [Math.max(0, task.frameRange[0]), Math.min(last, task.frameRange[1])] : null;
      // The clip's frames are decoded into a cache whose default size is half the memory free at this moment. On a
      // busy PC that is too little for several tabs at once and a frame goes missing ("No frame found at
      // position"). So: fewer tabs when memory is short, a floor under the cache, and one retry with fewer tabs.
      const freeGb = os.freemem() / 2 ** 30;
      let tabs = job.concurrency ?? Math.max(1, Math.min(Math.floor(os.cpus().length / 2), 8, Math.floor(freeGb / 0.5)));
      for (let attempt = 1; ; attempt++) {
        let shown = -1;
        try {
          await renderMedia({
            composition: comp, serveUrl, inputProps: props, outputLocation: task.output, codec: "h264",
            crf: task.crf ?? 18, pixelFormat: "yuv420p", colorSpace: "bt709", imageFormat: "jpeg", jpegQuality: task.jpegQuality ?? 90,
            x264Preset: task.x264Preset ?? "medium", muted: true, enforceAudioTrack: false, scale: task.scale ?? 1, frameRange: range,
            concurrency: tabs, offthreadVideoCacheSizeInBytes: Math.round(Math.max(1.2e9, os.freemem() * 0.5)),
            puppeteerInstance: browser, chromiumOptions, logLevel: "error", onBrowserLog, overwrite: true, licenseKey,
            onProgress: ({ progress }) => {
              const step = Math.floor(progress * 10);
              if (step > shown) { shown = step; console.log(`${head} ${step * 10}%`); }
            },
          });
          break;
        } catch (err) {
          if (attempt >= 3 || tabs === 1 || !/No frame found at position|Compositor (error|exited|quit)/i.test(String(err && err.message))) throw err;
          tabs = Math.max(1, Math.floor(tabs / 3));
          console.log(`${head}: the PC is short of memory (${freeGb.toFixed(1)} GB free); trying again with ${tabs} browser tab(s)`);
        }
      }
      const frames = range ? range[1] - range[0] + 1 : comp.durationInFrames;
      result.tasks.push({ output: task.output, frames, seconds: secs(t1), tabs, width: Math.round(comp.width * (task.scale ?? 1)), height: Math.round(comp.height * (task.scale ?? 1)), fps: comp.fps });
      console.log(`${head} ${frames} frames -> ${path.basename(task.output)} (${secs(t1)} s, ${tabs} browser tab${tabs === 1 ? "" : "s"})`);
    } else {
      throw new Error(`unknown task type "${task.type}"`);
    }
  }

  await browser.close({ silent: true });
  browser = null;
  if (job.result) fs.writeFileSync(job.result, JSON.stringify(result, null, 1));
  cleanUp();
  process.exit(0);
} catch (err) {
  try { if (browser) await browser.close({ silent: true }); } catch { /* already gone */ }
  cleanUp();
  const text = err && err.stack ? String(err.stack) : String(err);
  console.error(`stop: the render failed.\n${text.split("\n").slice(0, 14).join("\n")}`);
  process.exit(1);
}
