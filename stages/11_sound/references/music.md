# Music - finding, licensing, filing and offering tracks

Music here is a real recording with a licence that covers client work. It is never generated. The agent finds
and files tracks and offers up to ten with previews; only the person picks. This follows Earshot's real-sound
procedure (its `skills/real-sound/SKILL.md`, steps 2 to 4, and `references/licences.md`).

## 1. Look on the shelf first

`python _tools/vp.py sound music list` shows every filed track: title, author, licence, tempo, mood. A track
filed once is reused for any client, so most videos need no new licence check. Source new tracks only when
fewer than ten on the shelf fit this video.

## 2. Where tracks come from

| Source | Licence | What the agent can do alone | What needs the person |
|---|---|---|---|
| A composer's own library that releases CC BY music, such as scottbuckley.com.au | CC BY 4.0, stated on each track's page | read the page, download the file it links (done once, 2026-12-09) | nothing; the credit must go in the video's description |
| Mixkit stock music | Mixkit Stock Music Free License | read the licence text at mixkit.co/license; downloading was not tried here | nothing known; never register the video with Content ID |
| Pixabay music | Pixabay Content License | nothing: the site blocks scripted downloads | they download the file by hand and give its page link |
| Free Music Archive, Internet Archive, SoundCloud | per track, often NonCommercial or NoDerivatives | read each track's page; expect to refuse many | nothing |
| Freesound | per sound, CC0 or CC BY | read a page, take the public preview | an account for original files; an API key for search (none is set up) |
| YouTube Audio Library | tied to YouTube | nothing: it sits behind a login | ask them first; they download it |
| Paid libraries (Artlist, Epidemic Sound, Musicbed and the like) | the agency's subscription | nothing | they download with the agency's account and say which licence covers this client |

Never use: an aggregator's word for a licence, a rip from a video site, anything behind a login or paywall you
would have to get around, or anything described as AI-generated.

## 3. Which licences pass

`vp sound music add` enforces this.

- **Accepted:** CC0 and public domain; CC BY 2.0 to 4.0 (credit required); the Mixkit free licences; the
  Pixabay Content License.
- **Refused:** NonCommercial, NoDerivatives, ShareAlike, Sampling, personal use, editorial use, "all rights
  reserved", and any case where two sources disagree.
- **Needs the person:** any other licence, including a paid one. File it with
  `--confirmed-by "<who>, <what they hold: invoice or licence id>"`. "Royalty free" with no licence text is not a licence.

## 4. File one track

1. Open the track's **own page**. Read the licence line there. Copy the credit line the author asks for, word
   for word. Note anything it says about YouTube Content ID.
2. Download the file that page offers, one file at a time, into a new empty folder outside the workspace.
3. Run `ffprobe` on it: it has audio, the length is a track's length, the tags match the title and author.
4. File it:

```
python _tools/vp.py sound music add "<file>" --title "<title>" --author "<author>" --licence "CC BY 4.0"
    --url "<the track's own page>" --attribution "<the credit line, as asked>"
    --seen "<the licence sentence you read, and the date>" --mood "<a few words>" [--bpm 96] [--start 12.5]
    [--notes "<Content ID, anything else the page says>"]
```

It stops without `--licence` and `--url`, and on a refused licence. It copies the file, unchanged, to
`_shared/music/<id>/` and writes the record ([the shelf](../../../_shared/music/CONTEXT.md)). Give `--bpm`
only when the page states it. `--start` is where the usable music begins when the track has a long quiet intro.

## 5. Offer up to ten

A track fits when its mood matches the plan, it has no vocals to fight the voice, its tempo is steady, and it
is not a famous overused track. Name each with one plain reason the person can agree or disagree with:

```
python _tools/vp.py sound music previews "<client>" "<project>"
    --track scott-buckley-in-this-moment "slow solo piano; leaves room for a reflective story"
    --track <id> "<why>" ...
```

Each preview is the video's busiest 10 seconds with the voice and that track at the level the mix will use.
Send the files in `music/options/` and the table `music/options.md`. Fewer than ten good tracks: offer what
there is and say so. Never pad the list. Earshot's three short loops are not offered unless the person asks for
one by name (`--loops`); they are stand-ins, not tracks.

The person picks, or wants none: `python _tools/vp.py sound music pick "<client>" "<project>" <n|none>`.
They want it to start somewhere else in the track: add `--start <seconds>`.

## 6. After the master

`CREDITS.md` holds each track's credit line, licence and source. Tell the person when a credit is required: it
goes in the video's description. For CC BY music also pass on what the composer says about Content ID claims.

## What this stage does not do

It does not cut music at bar lines to land a drop on a reveal (Earshot's `arrange.py` does that for launch
films). It plays one continuous stretch of the track under the voice, fades the end, and loops only a track
filed as a loop.
