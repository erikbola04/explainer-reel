# Security policy

## Reporting a vulnerability
Use GitHub's private vulnerability reporting (Security tab → Report a vulnerability). Do not open a public issue for security problems.
Include the affected file, steps to reproduce from a clean checkout, and the impact. Expect an acknowledgement within a week.

## What the skill touches
- **ElevenLabs API key**: read from `ELEVENLABS_API_KEY` or `~/.secrets/elevenlabs.key` (written by `reel.py key` with hidden input; mode 600 on POSIX,
  on Windows protected only by your user profile). It is sent only to `api.elevenlabs.io`, never printed, never written to the reel folder.
  Create a key with the minimum permissions (Text to Speech, Voices read, Music) and revoke it in the ElevenLabs dashboard if it leaks.
- **Rendering** runs your `scene.html` in headless Chrome/Edge. All network requests are blocked during rendering (fonts are bundled), but the page is
  still code: render only reel folders you wrote or trust.
- **Outputs** stay in the reel folder (`out/`). The skill uploads and posts nothing.
- The reel folder (`reel.json`, narration text) is sent to ElevenLabs as text-to-speech input. Do not put confidential material in a reel.

## Supported versions
Only the latest release on `main`.
