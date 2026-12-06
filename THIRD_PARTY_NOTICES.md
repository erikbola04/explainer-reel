# Third-party notices

| Component | Used for | Licence | How it is included |
|---|---|---|---|
| Fraunces, DM Sans, JetBrains Mono | on-screen type | SIL Open Font License 1.1 | WOFF2 subsets bundled in `skills/explainer-reel/kit/fonts/` (see `OFL.txt` there) |
| [Playwright for Python](https://github.com/microsoft/playwright-python) | drives headless Chrome/Edge | Apache-2.0 | installed from PyPI, not redistributed |
| [requests](https://github.com/psf/requests) | ElevenLabs HTTP calls | Apache-2.0 | installed from PyPI, not redistributed |
| [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg) | supplies an ffmpeg binary | BSD-2-Clause (the ffmpeg build it downloads is GPL/LGPL, see its notes) | installed from PyPI; the binary is downloaded on the user's machine, not stored in this repo |
| pytest, Pillow (dev only) | tests | MIT-CMake / HPND | installed from PyPI, not redistributed |

## Content

- **Figures** (`skills/explainer-reel/assets/figures/`) were drawn for this project (flat vector shapes) and are covered by this repository's MIT licence.
- **Music**: none is bundled. Background music is generated on the user's own ElevenLabs account (`reel.py music`) or supplied by the user.
  Ownership and permitted uses of generated audio, including narration, are governed by the user's ElevenLabs plan and terms
  (<https://elevenlabs.io/music-terms>, <https://elevenlabs.io/terms>). Check them before publishing commercially.
- ElevenLabs is a trademark of its owner. This project is independent and not affiliated with or endorsed by ElevenLabs, Anthropic or Google.
