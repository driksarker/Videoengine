// Read by Remotion Studio only (`python _tools/vp.py studio ...`, run from this folder). Renders use run.mjs.
import { Config } from "@remotion/cli/config";
import { webpackOverride } from "./webpack-override.mjs";

Config.overrideWebpackConfig(webpackOverride);
