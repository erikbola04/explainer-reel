---
name: explainer-reel
description: Build a vertical 1080x1920 animated explainer reel (about 40 s) with ElevenLabs narration, white pop-in captions, burned-in subtitles in a second language, a warm dark flat-illustration look and generated background music. Use when the user wants a LinkedIn, Instagram or TikTok reel or short explainer video, wants the same video in another language, or wants to edit or re-render a reel previously made with this skill. Requires an ElevenLabs API key.
argument-hint: "[topic of the reel | path to an existing reel folder]"
license: MIT
compatibility: Needs Python 3.9+, Chrome or Edge, internet access to ElevenLabs, and an ElevenLabs API key (Text to Speech, Voices read, Music for generated music).
metadata:
  version: "0.2.0"
  repository: https://github.com/erikbola04/explainer-reel
---

# explainer-reel

Reproduces the style of the "What's an embedding doing in a bar?" LinkedIn reel: a short story told with flat
illustrations on a dark warm background, narrated by an ElevenLabs voice, with white keyword-highlighted captions
and, at the bottom, black-box subtitles in the *other* language (English voice + Spanish subtitles, or the reverse).
Everything on screen is HTML driven by time, so one source renders in any language and nothing is hand-edited in a
video editor.

`SKILL_DIR` = the folder holding this file (normally `~/.claude/skills/explainer-reel`). The CLI is
`PY SKILL_DIR/scripts/reel.py <command>` where `PY` is the skill's virtual-environment python
(`~/.claude/venvs/explainer-reel/Scripts/python.exe` on Windows, `.../bin/python` elsewhere). README.md has the user-facing install guide.

Workflow at a glance (do not skip steps, do not spend ElevenLabs credits before step 2 is approved):
0 setup check -> 1 brief -> 2 script (user approves) -> 3 voices -> 4 design -> 5 preview -> 6 build -> 7 check.

## 0. Check the setup (always first)

```
PY SKILL_DIR/scripts/reel.py doctor
```
It must end with `READY`. It checks python packages (`requests`, `playwright`, `imageio-ffmpeg`), ffmpeg with the
`ass` filter, a headless Chrome/Edge (no download needed), and the **ElevenLabs key**. If something fails:

- No venv or packages: run `python SKILL_DIR/scripts/setup.py` (creates the venv and installs requirements), then use the python it prints.
- **ElevenLabs key missing or rejected: STOP and ask the user for it. Do not continue until `doctor` reports it.** Tell them:
  create an account at elevenlabs.io, open Settings > API Keys (https://elevenlabs.io/app/settings/api-keys), create a key with
  Text to Speech + Voices (read), and run `PY SKILL_DIR/scripts/reel.py key` in their own terminal (hidden input, tested, saved to
  `~/.secrets/elevenlabs.key`; alternative: env var `ELEVENLABS_API_KEY`). Never ask them to paste the key in chat and never print it.
- Voices: `reel.py voices --library --lang es --gender male --accent peninsular`
  searches the public library (a library voice must be added to "My Voices" in the ElevenLabs web app before it can speak).

## 1. Brief (ask only what you cannot infer)

Goal and audience, languages (voice language + subtitle language), target platform, any numbers or names that must
appear, and the mood for the music. Defaults that worked for a LinkedIn audience of tech people,
recruiters and hospitality businesses: **English voice with Spanish subtitles**, plus a Spanish-voice version when the
audience or a Spanish buyer needs it. Never put confidential client data (prices, margins, revenue, rows) in a reel.

## 2. Write the story

Read `reference/script-guide.md` (hook, one idea per line, slots, captions, length). Result: a draft of the narration
lines with start/end seconds and 3-6 captions. Show it to the user in one compact table and wait for a go before spending
ElevenLabs credits.

## 3. Pick voices

`reel.py voices --lang <xx>` lists the account's voices (add `--library --gender male --accent ...` to search the public library).
Propose 2-3 candidates per language, put the chosen ids in `voices.<lang>.id`, and narrate ONE line with `narrate --only 0` as a sample
before the full run. Voice ids are account-specific: never reuse ids from the example.

## 4. Create the reel folder and author it

```
PY SKILL_DIR/scripts/reel.py init <folder>            # blank, topic-neutral template (hook, concept, before/after, steps, end card)
PY SKILL_DIR/scripts/reel.py init <folder> --template bar-demo    # only if the user wants the original example as a base
```
Set `music.prompt` from the reel's mood (`reference/music.md`). Edit `<folder>/reel.json` (header, voices, scenes, narration, captions, strings, targets; spec in `reference/spec.md`)
and `<folder>/scene.html` (one `<section class="scene">` per scene). Follow `reference/style-guide.md` for palette,
type, layout bands and animation timings, and take figures from `assets/figures/README.md`. The bundled
`examples/bar-demo/` is a complete working reel: copy its patterns instead of inventing new ones.

Run `reel.py check <folder>` after every edit: it validates languages, timings, scene ids, strings, figures, voices and music.

## 5. Preview

Look before you narrate: render stills of the moments that matter, then Read the PNGs and fix what is wrong.
```
PY SKILL_DIR/scripts/reel.py render <folder> --lang en --preview 1.0,3.5,8,14
```
Check: nothing overlaps the caption band (y 1300-1490) or the subtitle band (y 1500-1690); text is readable at phone
size; both languages fit (Spanish is usually ~20% longer, so also preview `--lang es`).

## 6. Build

```
PY SKILL_DIR/scripts/reel.py build <folder>
```
For every entry in `targets` it narrates (ElevenLabs, cached by text+voice+speed, so re-runs are free), renders the
visuals once per language, and assembles voice + music + burned subtitles into `<folder>/out/reel_<lang>_subs-<sub>.mp4`
(also `.srt`). Read the fit report: `TOO LONG` means the line does not fit its slot even sped up 12%; shorten the text or
widen the slot. Use `narrate <folder> --lang xx --only 2,3 --force` to redo single lines.

## 7. Check and hand over

Sample frames across the final mp4 (ffmpeg `select` + `tile`) and Read them; confirm duration, loudness (about -14 LUFS)
and that the spoken language, captions and subtitles are the intended ones. Report the file paths and what was spent
(characters narrated). Do not upload or post anything; the user publishes.

## Rules

- ElevenLabs bills per character. Narrate only after the user approves the script, and prefer `--only` to full re-runs.
- Pronunciation of acronyms (TF-IDF, SVD, brand names) must be verified by transcribing a clip back (see `reference/audio.md`).
- To localize an existing reel into a new language, add that language to `voices`, `strings`, `header`, `scenes[].label`,
  `captions` and `narration`, add a `targets` entry, run `build`. No pixel editing is ever needed.
- Keep the user's existing reels untouched: build into a new `<folder>`.
- Music is generated, never bundled: write `music.prompt` from the reel's mood (read `reference/music.md`), or set `"music": null`, or point
  `music` at the user's own file. Generation needs the API key's **Music** permission; if it fails with 401, tell the user how to enable it or fall back.
  Remind them that commercial use of generated audio depends on their ElevenLabs plan.

## Files

`scripts/reel.py` CLI · `kit/` page toolkit (css, runtime, bundled fonts) · `assets/figures/` illustrations ·
`templates/blank/` starting point · `examples/bar-demo/` finished example · `reference/{style-guide,script-guide,audio,music,spec}.md`
