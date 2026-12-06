# Changelog

## 0.2.0
- Background music is now generated per reel with ElevenLabs Music from a prompt in `reel.json` (`music.prompt`), cached, instrumental-only.
  The bundled track (unverified licence) is removed. `"music": null` or `"music": "own.mp3"` still work.
- Fonts are bundled (OFL) and rendering blocks all network access: renders are offline and deterministic.
- Added `reel.py check`, `reel.py key`, `reel.py music`, `scripts/setup.py`, the blank topic-neutral template, offline tests, CI.
- Added `LICENSE` (MIT), `THIRD_PARTY_NOTICES.md`, `SECURITY.md`, plugin and marketplace manifests.

## 0.1.0
- First version, extracted from a hand-built reel.
