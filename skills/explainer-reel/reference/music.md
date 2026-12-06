# Background music (generated, never bundled)

The reel's bed is composed for each video by **ElevenLabs Music** from a text prompt in `reel.json`; nothing is shipped with the skill, so there
is no third-party track to license. Terms: <https://elevenlabs.io/music-terms> (commercial use depends on the user's plan; the user checks it).

```json
"music": { "prompt": "Warm lo-fi instrumental, soft felt piano and brushed percussion, relaxed evening mood, slow tempo" },
"music_gain": 1.0
```
Other options: `"music": null` (voice only) or `"music": "my_track.mp3"` (the user's own file, looped and faded to fit).

## How the prompt is used
`reel.py music` (also run by `build`) sends `prompt` plus a fixed guard (*instrumental background bed for a voice-over, no vocals, no lead melody,
steady, low dynamics*) with `force_instrumental: true`, length = reel duration + 2 s, model `music_v1` (override with `music.model`).
The result is cached in `out/music.mp3` and regenerated only when the prompt, model or duration change (`reel.py music DIR --force` to roll again).
In the mix the bed is normalised to about -26 LUFS (about 10 dB under the voice) and faded out over the last 1.5 s; `music_gain` scales that.

## Writing the prompt from the reel's context (Claude does this in the Design step)
Derive it from the brief, in English, 1-2 sentences: **mood** (from the topic and audience) + **instruments** + **tempo** + **texture**. Never name artists, songs or brands.

| reel about | prompt idea |
|---|---|
| developer tools, infrastructure, AI | minimal ambient electronic, soft pads, muted pulse, slow, calm and modern |
| food, hospitality, local business | warm lo-fi, felt piano, brushed drums, upright bass, relaxed evening |
| finance, B2B, enterprise | understated corporate, light piano and strings, confident, medium-slow, no drums |
| health, wellbeing, education | gentle acoustic guitar and soft keys, bright and friendly, light percussion |
| science, explainers | curious and light, pizzicato strings, glockenspiel accents, playful but quiet |
| launch, product announcement | upbeat but restrained, clean synth arpeggio, tight kick, optimistic |

Keep it **quiet and plain**: a bed that has a hook competes with the narration.

## Failure modes
- `401 ... music_generation`: the API key lacks the **Music** permission (ElevenLabs > Settings > API keys), or the plan has no Music. Enable it, or use `null` / an own file.
- Too busy or too loud under the voice: add "sparse, minimal, very quiet" to the prompt, or lower `music_gain` (0.6).
- Different result on re-roll: expected (no seed with prompts). Keep the good one: the cached `out/music.mp3` is reused until the prompt changes; copy it somewhere and
  set `"music": "path/to/it.mp3"` to freeze it permanently.
