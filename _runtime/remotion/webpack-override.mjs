// A project's Remotion entry lives outside this folder (clients/<Client>/<project>/remotion/). This lets webpack
// find react, remotion and every @remotion/* package for those files in THIS folder's node_modules, so there is
// one copy of each, and maps "@engine" to the shared library in src/lib.
// Used by run.mjs (every render) and remotion.config.ts (Studio).
import path from "node:path";

export const makeOverride = (engineDir) => (config) => ({
  ...config,
  resolve: {
    ...config.resolve,
    modules: [path.join(engineDir, "node_modules"), ...((config.resolve && config.resolve.modules) || ["node_modules"])],
    alias: { ...((config.resolve && config.resolve.alias) || {}), "@engine": path.join(engineDir, "src", "lib") },
  },
});

// Studio runs with this folder as its working directory (_tools/build.py), and remotion.config.ts is compiled to
// CommonJS, where import.meta is empty, so the folder comes from the working directory there.
export const webpackOverride = (config) => makeOverride(process.cwd())(config);
