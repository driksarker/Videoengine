# Assets - what to collect, from where, and how it is logged

Hard rule 7: every image, clip, icon and font in a video is listed with its source and licence. Nothing with an
unknown licence goes in. What only the client can supply is asked for, and shows as a labelled placeholder
until it arrives.

## 1. List before collecting

Read the plan beat by beat and write every asset it calls for into
`clients/<Client>/<project>/07_captions/assets.md`, one row each:

```markdown
| Kind | What | File | Source | Licence |
|---|---|---|---|---|
| font | Urbanist, variable (regular font) | `fonts/Urbanist-Variable.ttf` | https://github.com/google/fonts/tree/main/ofl/urbanist | SIL Open Font License 1.1 |
| image | city street at night, for B04 | `assets/b04-street.jpg` | https://unsplash.com/photos/... | Unsplash License |
| image | the client's logo, for B09 | `assets/logo.png` | needs from you | - |
```

- **Kind**: `image`, `illustration`, `b-roll`, `icon` or `font`.
- **File**: where it sits under `remotion/public/`. Lowercase, hyphens, no spaces. Start an asset's name with
  its beat (`b04-street.jpg`).
- **Source**: the page the file came from (not a search page), or `needs from you`.
- **Licence**: the licence named on that page on the day of the download. A licence that asks for a credit
  gets the credit line written here too.

`vp build check` reads this table. It stops when a file in `public/assets/` or `public/fonts/` has no row, when
a row has no licence, and when a scene uses a file that is neither there nor listed as `needs from you`.

## 2. What is always "needs from you"

Never search for these. Ask the person, and list them:

- the client's logo, product shots, screenshots of their product, photos of their people and places;
- anything the plan describes as the client's own ("my old office", "our first invoice");
- a font the client's brand uses that is sold under licence and is not already in the agency's hands;
- anything that shows a real, named person.

A picture the person attached to the plan (`06_plan/images/`) is theirs. Ask whether it is the asset itself or
only shows what they mean; if it is the asset, copy it to `public/assets/` and log it with the person as source.

In a scene, such a file is an `<Asset src="assets/logo.png" label="Client logo" />`: it draws the placeholder
until the file is in `public/`, then the file, with no change to the scene.

## 3. Where the rest comes from

Read the licence on the item's own page every time; this table only says where to start. Checked 2026-12-09.

| Kind | Source | Licence found there |
|---|---|---|
| fonts | Google Fonts, from its repository `github.com/google/fonts` (`ofl/`, `apache/`, `ufl/` folders) | the family folder's own licence file: SIL Open Font License 1.1 in `ofl/` |
| images | unsplash.com | Unsplash License: free, commercial use allowed, no credit required |
| images, b-roll | pexels.com | Pexels licence: free, commercial use allowed, no credit required |
| images, illustrations, b-roll | pixabay.com | Pixabay Content License: free, no credit required; not for content showing recognisable brands |
| illustrations | undraw.co | unDraw licence: free, commercial use allowed, no credit required |
| icons | lucide.dev (ISC), tabler.io/icons (MIT), phosphoricons.com (MIT), Google Material Symbols (Apache 2.0) | as named; SVG files |
| images, any | commons.wikimedia.org | set per file (CC0, CC BY, CC BY-SA ...): copy the file's own licence and credit line |

Not checked, so read before using: Fontshare, Mixkit, Coverr, any other "free" site. A site that does not name
a licence for the item is not a source.

Even under these licences:

- a recognisable person, brand, artwork or private building in a stock picture is not cleared by the stock
  licence. Prefer pictures without them; when the plan needs one, ask the person;
- never take a picture from a search engine's results, a social post, a news site or another creator's video;
- never a font from a "free fonts" mirror site.

## 4. Collecting

- With a browser tool: open the item's page, read the licence, download the file. Without one: download the
  file directly, with the item's page as the source. If neither works, list the asset as `needs from you`.
- Save into `remotion/public/assets/` or `remotion/public/fonts/`, and add the row at once.
- Keep `public/` small; it is copied on every render. Scale a picture to at most twice the size it is shown
  at. Trim a clip to the seconds the beat uses, without its audio:
  `ffmpeg -ss <start> -t <seconds> -i <download> -an -c:v libx264 -crf 16 -pix_fmt yuv420p remotion/public/assets/<name>.mp4`
  (ffmpeg only cuts existing footage here; it never makes picture or sound).
- Fonts: one file per weight used, or one variable file. Name the file in `edit.json` under
  `look.fonts.regular.file` / `look.fonts.special.file`, with the family name exactly as the font names itself
  and the weight the plan chose. A special font that is an italic also gets `"style": "italic"`.
- The fonts and colours are the ones the person chose in the plan. Never swap one for a similar free font:
  ask.

## 5. Tell the person

End the collecting with one short list: what was found (with its source), and what is "needs from you". Work
goes on with placeholders; the picture for the master is refused while one is still on screen.
