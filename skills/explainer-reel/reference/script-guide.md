# Writing the narration, captions and timing

## Narration (the part ElevenLabs speaks)

- 8-12 lines for a 40 s reel, one idea per line, spoken pace about 2.4-2.8 words per second.
- Line 1 is a hook that makes a question out of the topic ("What's an embedding doing in a bar?").
- Use one concrete everyday example all the way through (a table in a bar) and introduce the technical word only after.
- Last line: what it does + the call to action ("Real-time recommendations. Try it: link in the post.").
- Write for the ear: numbers as words when spoken ("sixty", "three"), no symbols ("margin and price", not "margin x price"),
  no parentheses, short clauses, contractions in English.
- Every line has a **slot** `[start, end]` in seconds in `reel.json`. The clip is sped up at most 1.12x to fit; if it still
  does not fit the report says TOO LONG, so cut words instead of widening past the next scene. Leave .1-.4 s between slots.
- Spanish takes ~15-20% more words than English: write each language's line to fit the same slot, do not translate literally.
- Keep the same facts in every language; localize idioms and units ("patatas bravas" stays "patatas bravas").

## Captions (white text on screen)

- Short fragments of the narration, 2-7 words per line, at most 2 lines, shown while that phrase is spoken.
- Highlight the key word with `*orange*` and technical terms with `~teal~`. One of each at most.
- Examples: `A table orders *beer* and` / `*bravas*` · `Every bill → *a vector*` · `with ~TF-IDF~ and ~SVD~` · `We measure the angle: ~cosine similarity~`.
- Captions do not need to repeat the whole sentence; they anchor the eye. Time them to the spoken words (+-.2 s).

## Subtitles (black box at the bottom)

Generated automatically from the narration text of the *other* language, one cue per narration line over its whole slot.
That means the subtitle language must have narration text for every line (`narration[].text.<lang>`).

## Length and pacing

- Target 35-45 s. LinkedIn and Instagram reels allow far more, but retention drops after ~45 s.
- Scenes change every 3-6 s; something new appears every 1-2 s.
- Total duration = last scene end (or set `duration`); leave ~.5 s of end card after the last word.

## Post copy

Not part of the video, but offer it: first line = the hook question, second = what it does, third = link/CTA. Keep the
author's own voice; do not produce generic "AI post" phrasing.
