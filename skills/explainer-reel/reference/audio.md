# Audio: ElevenLabs narration, subtitles, music, loudness

## ElevenLabs request (what `reel.py narrate` sends)

`POST /v1/text-to-speech/{voice_id}?output_format=mp3_44100_128`, model `eleven_multilingual_v2`, voice settings
`stability .5, similarity_boost .8, style .15, use_speaker_boost true, speed <voices.<lang>.speed>`, plus
`previous_text` / `next_text` (neighbouring narration lines) so the intonation flows across lines. Each line is a separate
clip, trimmed of leading/trailing silence with ffmpeg `silenceremove`, cached in `<folder>/voice_<lang>/` under a
sha1 of text + voice + speed + model (so unchanged lines are never paid for twice).

Speed: Spanish read well at 1.08, English at 1.0. Slots are fitted by `atempo` up to 1.12x in `assemble`; beyond that
the report says TOO LONG and the text must be shortened.

## Voices

Chosen for the original reel: Spanish (Castilian) **Emilio** `ZCh4e9eZSUf41K4cmCEL`; English **Eric** `cjVigY5qzO86Huf0OWal`.
Alternatives tried: David Martin `Nh2zY9kknu6z4pZy6FhD`, Victor `6VhI0BBMzbLqzPaeqUCz` (es), Chris `iP95p4xoKVk53GoZ742B` (en).

**Voice IDs belong to an ElevenLabs account.** These came from the original author's account; for anyone else, run
`reel.py voices` (own voices) or `reel.py voices --library --lang en --gender male` and put the chosen ids in `reel.json`.
Library voices must be added to "My Voices" first. Audition a candidate with `narrate --only 1 --force` before committing
the whole script.

## Key

`ELEVENLABS_API_KEY` or `~/.secrets/elevenlabs.key` (`reel.py key` writes it). Never print or commit it. Permissions needed: Text to Speech, Voices (read), Music (only for generated music). Some keys lack the `user_read` permission
(subscription endpoints return 401); TTS still works, so `doctor` treats that as a warning, not a failure.

## Checking pronunciation

Acronyms and brand names are where TTS slips. Transcribe the clip back with the Scribe endpoint
(`POST /v1/speech-to-text`, `model_id=scribe_v1`) and compare with the intended text, or just listen to the line. Fixes: add a comma pause or reword. Avoid
phonetic respelling: subtitles are generated from the same narration text, so a respelled word would show in the subtitles.

## Assembly and loudness (`reel.py assemble`)

Each clip is `atempo`-fitted and delayed to its slot start, mixed (`amix normalize=0`), padded to the full duration, mixed with
the music (looped if shorter, normalised to about -26 LUFS, `music_gain` 1.0, 1.5 s fade-out), then `loudnorm I=-14 TP=-1.5 LRA=9` and resampled to
48 kHz. Result: about -14 LUFS integrated, peaks around -1.5 dBFS (the level social platforms expect). Video is libx264 crf 14
yuv420p with bt709 tags; subtitles are burned with the ffmpeg `ass` filter (Arial 50, white on a 60% black box, MarginV 230,
so they land at y 1500-1690 under the captions).

## Music

Generated per reel with ElevenLabs Music from `reel.json` `music.prompt`; see `music.md`. Nothing is bundled.

## Cost

Billed per character of narration. A 40 s reel is roughly 500-700 characters per language. Cached lines are free on re-run.
