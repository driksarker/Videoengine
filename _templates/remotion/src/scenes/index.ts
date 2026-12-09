// Every .tsx file in this folder is a scene. edit.json names one per beat by its file name ("scene": "B01_hook").
// Nothing to edit here: a new file is picked up by itself.
import type { SceneModule } from "@engine";

declare const require: { context: (dir: string, deep: boolean, match: RegExp) => { keys: () => string[]; (key: string): SceneModule } };

const files = require.context("./", false, /\.tsx$/);

export const scenes: Record<string, SceneModule> = Object.fromEntries(
  files.keys().map((key) => [key.replace(/^\.\//, "").replace(/\.tsx$/, ""), files(key)]),
);
