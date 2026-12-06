# explainer-reel

[![tests](https://github.com/erikbola04/explainer-reel/actions/workflows/tests.yml/badge.svg)](https://github.com/erikbola04/explainer-reel/actions/workflows/tests.yml)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**Turn a topic into a finished vertical explainer video, from one slash command.** A Claude skill that writes the script, draws the scenes,
narrates them with a natural [ElevenLabs](https://elevenlabs.io) voice, composes a matching music bed, and renders a 1080×1920 mp4
(LinkedIn, Instagram, TikTok, Shorts) with captions and subtitles in a second language.

```
/explainer-reel why a CDN makes websites faster
```

![The explainer-reel pipeline: setup, plan (brief, script, voices), make (design, preview, build, check), and what happens inside the build](docs/pipeline.png)

![Sample frames from a reel built with the skill: English voice with Spanish subtitles, and a Spanish-voice frame](docs/img/samples.png)

## Why use it
- **One source, any language pair.** The scene is a web page driven by time; a second language is one more entry in `targets`, not a second edit session.
- **Repeatable look.** Fixed design system (dark warm background, Fraunces / DM Sans type, orange and teal accents, 40 flat illustrations) so a series of reels looks like a series.
- **You stay in control.** Nothing is billed until you approve the script; every step is previewed before the next; edits redo only what changed.
- **Offline rendering, local files.** Chrome and ffmpeg run on your machine, fonts are bundled, and nothing is uploaded or posted for you.

## Install

You need Claude Code, Python 3.9+, and Chrome or Edge.

**As a plugin (recommended)**
```
/plugin marketplace add erikbola04/explainer-reel
/plugin install explainer-reel@explainer-reel
```

**Manually**
```bash
git clone https://github.com/erikbola04/explainer-reel
cp -r explainer-reel/skills/explainer-reel ~/.claude/skills/      # Windows: copy it into %USERPROFILE%\.claude\skills\
```

**Then, once (both ways): create the Python environment** (installs `requests`, `playwright`, `imageio-ffmpeg`; ffmpeg comes bundled)
```bash
python ~/.claude/skills/explainer-reel/scripts/setup.py          # plugin install: run it from the plugin's skills/explainer-reel folder
```
It prints the path of the Python to use; call it `PY` below.

## Get your ElevenLabs API key (once)

The voice and the music come from ElevenLabs, so you need an account and a key. The free plan is enough to try narration;
music generation and commercial use depend on your plan ([music terms](https://elevenlabs.io/music-terms)).

1. Sign up at <https://elevenlabs.io>.
2. **Settings → API Keys → Create API Key** (<https://elevenlabs.io/app/settings/api-keys>). Enable **Text to Speech**, **Voices (read)** and **Music**. Copy the key; it is shown once.
3. Store it from your own terminal (never in the Claude chat):
   ```bash
   PY ~/.claude/skills/explainer-reel/scripts/reel.py key        # hidden input, tested, saved to ~/.secrets/elevenlabs.key
   ```
   or set the environment variable `ELEVENLABS_API_KEY`.
4. Check everything: `PY .../reel.py doctor` must end with `READY`.

Claude runs `doctor` at the start of every reel and stops to ask for the key if it is missing. It never needs to see it.

## Use it

Run `/explainer-reel <topic>` in Claude Code. Claude walks the pipeline above and only pauses where you decide:

| step | what happens | you |
|---|---|---|
| 00 setup | `doctor`; asks for the key if missing | paste the key once |
| 01 brief | goal, audience, spoken and subtitle language | answer 3-4 questions |
| 02 script | 8-12 narration lines with timings, 3-6 captions | **approve** |
| 03 voices | candidates per language, one sample line | **pick** |
| 04 design | blank template → `reel.json` + `scene.html`, music prompt from the topic's mood | - |
| 05 preview | stills of key frames in each language, overlaps fixed | optional feedback |
| 06 build | narrate, compose music, render, mix, burn subtitles (2-5 min) | wait |
| 07 check | frame strip, loudness, fit report | review |

Result: `<folder>/out/reel_<voice>_subs-<subs>.mp4` and `.srt`. "Add a French version" or "make line 3 shorter" re-runs only what changed.

<details><summary>Using the CLI without Claude</summary>

```bash
PY reel.py init my-reel                    # blank, topic-neutral template (--template bar-demo for a finished example)
PY reel.py voices --lang en                # pick voice ids, put them in my-reel/reel.json
PY reel.py check my-reel                   # validates languages, timings, scenes, strings, figures, voices, music
PY reel.py render my-reel --lang en --preview 1,5,10
PY reel.py build my-reel                   # narrate + music + render + assemble every target
```
Format reference: [`skills/explainer-reel/reference/spec.md`](skills/explainer-reel/reference/spec.md).
</details>

## Music, without a licensed track to worry about
No audio ships with the skill. `reel.json` holds a short text prompt written from the topic's mood (`"warm lo-fi, felt piano, slow"`), ElevenLabs Music composes an
instrumental bed of the right length, and it is cached so rebuilds are free. Prefer your own track? `"music": "mine.mp3"`. Voice only? `"music": null`.
Details: [`reference/music.md`](skills/explainer-reel/reference/music.md).

## Costs and limits
- Narration and music are billed by ElevenLabs on your plan (a 40 s reel is roughly 600-900 characters of narration per language). Cached clips are never regenerated.
- Voice ids are account-specific: choose yours with `reel.py voices`.
- Illustrations are flat vector shapes; Claude can draw new ones inline in the same style. Photos and live footage are out of scope.
- Do not put confidential material in a reel; the text is sent to ElevenLabs.

## Repository layout
```
.claude-plugin/              plugin and marketplace manifests
skills/explainer-reel/       the skill: SKILL.md, scripts/, kit/ (css, runtime, fonts), templates/, examples/, assets/figures/, reference/
tests/                       offline tests (ElevenLabs faked), run in CI
docs/                        pipeline diagram (source html + png) and sample frames
```
Run the tests: `PY -m pip install -r requirements-dev.txt && PY -m pytest -q tests` (no network, no credits).

## Security, licensing, contributing
[SECURITY.md](SECURITY.md) · [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) · [CONTRIBUTING.md](CONTRIBUTING.md) · [CHANGELOG.md](CHANGELOG.md) · MIT licensed ([LICENSE](LICENSE)).
This project is independent of, and not endorsed by, ElevenLabs or Anthropic.
