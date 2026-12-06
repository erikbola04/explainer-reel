# Contributing

Bug reports and focused improvements are welcome.

- **Bug**: open an issue with the command you ran, the output of `reel.py doctor`, and your OS. Redact keys and private text.
- **Idea**: open an issue first for anything that changes the house style, the `reel.json` format or adds a dependency.
- **Pull request**: one change per PR, tests included. Run `python -m pytest -q tests` (needs Chrome or Edge; no network, no ElevenLabs credits).

Ground rules
1. The skill stays **topic-neutral**: no example topic, voice id, name or music may leak into `scripts/`, `kit/` or `templates/` (a test enforces it).
2. Nothing that spends credits runs without an explicit user approval step in `SKILL.md`.
3. No bundled audio or fonts without a licence that allows redistribution, recorded in `THIRD_PARTY_NOTICES.md`.
4. `SKILL.md` stays under 500 lines; put detail in `reference/`.
