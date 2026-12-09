// The look's two fonts, loaded from the project's public/fonts/ with @remotion/fonts. The render waits for them.
import { loadFont } from "@remotion/fonts";
import { useEffect, useState } from "react";
import { cancelRender, continueRender, delayRender, getStaticFiles, staticFile } from "remotion";
import type { FontSpec, Look } from "./types";

const loaded = new Map<string, Promise<void>>();

const load = (f: FontSpec): Promise<void> => {
  // No file, or a file that has not arrived yet (a licensed font listed as "needs from you"): text is set in the
  // fallback font until it does. `vp build check` reports it; the render does not fail on it.
  if (!f.file || !getStaticFiles().some((s) => s.name === f.file)) return Promise.resolve();
  const key = `${f.family}|${f.weight ?? 400}|${f.style ?? "normal"}|${f.file}`;
  let p = loaded.get(key);
  if (!p) {
    p = loadFont({ family: f.family, url: staticFile(f.file), weight: String(f.weight ?? 400), style: f.style ?? "normal" });
    loaded.set(key, p);
  }
  return p;
};

/** True once both fonts of the look are ready. Text is measured and drawn only after that. */
export const useLookFonts = (look: Look): boolean => {
  const [ready, setReady] = useState(false);
  const [handle] = useState(() => delayRender("loading the look's fonts"));
  useEffect(() => {
    let alive = true;
    Promise.all([load(look.fonts.regular), load(look.fonts.special)])
      .then(() => { if (alive) setReady(true); continueRender(handle); })
      .catch((err) => cancelRender(new Error(`a font in edit.json look.fonts did not load: ${err instanceof Error ? err.message : err}`)));
    return () => { alive = false; };
  }, [look, handle]);
  return ready;
};
