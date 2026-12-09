// This video's compositions (Edit, Beat, CaptionSheet), made by the shared engine from this folder's own files:
//   edit.json        the timeline (_shared/edit-json.md)
//   words.json       a copy of 05_prep/words.json, refreshed by every vp command
//   captionStyle.ts  how the captions look and build
//   scenes/          one component per beat that has a design
import { makeRoot, type Edit, type WordsFile } from "@engine";
import { captionStyle } from "./captionStyle";
import editJson from "./edit.json";
import { scenes } from "./scenes";
import wordsJson from "./words.json";

export const RemotionRoot = makeRoot({
  edit: editJson as unknown as Edit,
  words: wordsJson as unknown as WordsFile,
  scenes,
  captionStyle,
});
