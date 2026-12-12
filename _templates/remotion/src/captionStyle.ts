// How this video's captions look and build. Set in stage 08 from the preset's caption rules and the person's plan;
// the caption design sheet shows the result. Colours are names from edit.json's look.palette, never hex values.
// The fonts are the look's two fonts: regular for every word, special for the words a caption page lists as special.
import type { CaptionStyle } from "@engine";

export const captionStyle: CaptionStyle = {
  size: {{caption_size}},          // px at the format's size; one page is set smaller only if it would leave the safe zones
  lineHeight: 1.14,
  maxLines: 2,
  y: {{caption_y}},           // centre of the caption block, px from the top
  centerOn: "frame",   // "frame": centred on the picture; "safe": centred between the left and right safe zones
  margin: 20,          // extra px kept clear inside the safe zones
  case: "as-said",     // "as-said" | "upper" | "lower" | "title"
  punctuation: "keep", // "keep" | "strip"
  tracking: -0.01,     // letter spacing, em
  color: "text",
  specialColor: "special",
  specialScale: 1.12,  // size of a special word against the others
  band: null,          // or { color: "ground", opacity: 0.85, padX: 30, padY: 12, radius: 24 }
  shadow: { color: "ground", opacity: 0.75, blur: 18, y: 4 },   // or null
  stroke: null,        // or { color: "ground", width: 6 }
  build: "word",       // "word": each word arrives as it is said; "page": the page arrives whole
  wordIn: { frames: 4, rise: 14, scale: 0.92 },
  unspoken: 0,         // opacity of words not said yet (0.35 shows them dim)
  lead: 2,             // frames a page appears before its first word
  hold: 10,            // frames it stays after its last word (never past the next page or the beat)
};
