#!/usr/bin/env python3
"""explainer-reel: build vertical (1080x1920) explainer reels with ElevenLabs narration, in several languages.

  reel.py doctor                         check ffmpeg, browser, python packages, ElevenLabs key and voices
  reel.py key                            save your ElevenLabs API key (hidden input, tested) in ~/.secrets/elevenlabs.key
  reel.py voices [--lang es] [--library --gender male --accent peninsular --search ...]
  reel.py init DIR [--template blank|bar-demo]   new reel folder (kit + figures + reel.json + scene.html); blank is topic-neutral
  reel.py check DIR                      validate reel.json and scene.html (languages, slots, scene ids, strings, voices, music)
  reel.py narrate DIR --lang es          ElevenLabs text-to-speech, one clip per narration line (cached)
  reel.py music   DIR                    compose the background music from reel.json music.prompt (ElevenLabs Music, cached)
  reel.py render  DIR --lang es          scene.html -> silent visuals mp4 (headless Chrome/Edge, frame by frame)
  reel.py render  DIR --lang es --preview 1.5,8,20     only write PNGs of those moments
  reel.py assemble DIR --lang es --subs en             visuals + narration + music + burned subtitles
  reel.py build   DIR                    every target in reel.json (narrate + render + assemble)

DIR holds reel.json, scene.html, _kit/ (copied by init) and out/. See SKILL.md and reference/*.md.
"""
import argparse, json, os, re, shutil, subprocess, sys, hashlib
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
EL = "https://api.elevenlabs.io"
MODEL = "eleven_multilingual_v2"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")


# ---------------------------------------------------------------- helpers
def die(msg):
    print("ERROR:", msg, file=sys.stderr); sys.exit(1)


def api_key():
    k = os.environ.get("ELEVENLABS_API_KEY")
    if not k:
        for f in (Path.home() / ".secrets" / "elevenlabs.key", Path.home() / ".elevenlabs" / "api_key"):
            if f.exists(): k = f.read_text(encoding="utf-8").strip(); break
    if not k: die("no ElevenLabs key. Get one at https://elevenlabs.io/app/settings/api-keys, then run `reel.py key` in your own terminal (hidden input), or set ELEVENLABS_API_KEY. Never paste it in chat.")
    return k


def el(method, path, **kw):
    import requests
    r = requests.request(method, EL + path, headers={"xi-api-key": api_key()}, timeout=180, **kw)
    return r


def ffmpeg():
    if os.environ.get("FFMPEG"): return os.environ["FFMPEG"]
    w = shutil.which("ffmpeg")
    if w: return w
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        die("ffmpeg not found. pip install imageio-ffmpeg (or install ffmpeg / set FFMPEG).")


def media_duration(path):
    err = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(path)], capture_output=True, text=True).stderr
    m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", err)
    if not m: die(f"cannot read duration of {path}")
    return int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])


def load(d):
    d = Path(d).resolve(); f = d / "reel.json"
    if not f.exists(): die(f"{f} not found (run: reel.py init {d})")
    spec = json.loads(f.read_text(encoding="utf-8"))
    spec.setdefault("fps", 30)
    spec.setdefault("duration", max([s["end"] for s in spec["scenes"]] + [n["end"] for n in spec["narration"]]))
    return d, spec


def run(cmd, **kw):
    r = subprocess.run([str(c) for c in cmd], **kw)
    if r.returncode: die("command failed: " + " ".join(str(c) for c in cmd[:6]) + " ...")
    return r


# ---------------------------------------------------------------- doctor / voices / init
def cmd_doctor(a):
    ok = True
    def line(good, what, extra=""):
        nonlocal ok; ok &= good; print(("  ok  " if good else " FAIL ") + what + (f"  {extra}" if extra else ""))
    print(f"python {sys.version.split()[0]}")
    for mod, pipname in (("requests", "requests"), ("playwright", "playwright"), ("imageio_ffmpeg", "imageio-ffmpeg")):
        try: __import__(mod); line(True, f"package {pipname}")
        except ImportError: line(False, f"package {pipname}", f"-> python -m pip install {pipname}")
    try:
        f = ffmpeg(); line(True, "ffmpeg", f)
        filt = subprocess.run([f, "-hide_banner", "-filters"], capture_output=True, text=True).stdout
        line(" ass " in filt, "ffmpeg has the 'ass' subtitle filter (libass)")
    except SystemExit: line(False, "ffmpeg")
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = launch_browser(p); line(True, "headless browser", b.version); b.close()
    except Exception as e:
        line(False, "headless browser (Chrome/Edge or `playwright install chromium`)", str(e)[:120])
    try:
        k = api_key(); line(True, "ElevenLabs key found (not printed)", f"{len(k)} chars")
        r = el("GET", "/v1/voices")
        if r.status_code == 200:
            vs = r.json()["voices"]; line(True, f"ElevenLabs reachable, {len(vs)} voices in the account")
        elif r.status_code == 401:
            line(False, "ElevenLabs rejected the key (401). The key needs at least: text-to-speech, voices (read)")
        else:
            line(False, f"ElevenLabs answered {r.status_code}", r.text[:100])
        s = el("GET", "/v1/user/subscription")
        if s.status_code == 200:
            j = s.json(); print(f"       plan {j.get('tier')}: {j.get('character_count')}/{j.get('character_limit')} characters used")
        else:
            print("       (key cannot read the subscription; fine, text-to-speech may still work)")
        print("       note: generated background music also needs the key's 'Music' permission (checked when music is generated)")
    except SystemExit: ok = False
    except Exception as e: line(False, "ElevenLabs request", str(e)[:120])
    print("\nREADY" if ok else "\nFix the FAIL lines above, then run doctor again.")


KEY_FILE = Path.home() / ".secrets" / "elevenlabs.key"


def cmd_key(a):
    """Store the ElevenLabs API key (typed with hidden input, so it never appears on screen or in a chat) and test it."""
    import getpass, requests
    print("Create a key at https://elevenlabs.io/app/settings/api-keys (permissions: Text to Speech, Voices read, and Music if you want generated background music).")
    k = getpass.getpass("Paste the ElevenLabs API key (input is hidden), then Enter: ").strip()
    if not k: die("empty key, nothing saved")
    r = requests.get(EL + "/v1/voices", headers={"xi-api-key": k}, timeout=60)
    if r.status_code == 401: die("ElevenLabs rejected that key (401). Check that it is copied completely and has the Voices permission.")
    if not r.ok: die(f"ElevenLabs answered {r.status_code}: {r.text[:120]}")
    KEY_FILE.parent.mkdir(parents=True, exist_ok=True); KEY_FILE.write_text(k, encoding="utf-8")
    try: KEY_FILE.chmod(0o600)
    except OSError: pass
    print(f"key works ({len(r.json()['voices'])} voices) and is saved in {KEY_FILE}")


def cmd_voices(a):
    if a.library:
        params = {"page_size": 20, **{k: v for k, v in (("language", a.lang), ("gender", a.gender), ("accent", a.accent), ("search", a.search)) if v}}
        r = el("GET", "/v1/shared-voices", params=params)
        if not r.ok: die(f"{r.status_code} {r.text[:200]}")
        for v in r.json().get("voices", []):
            print(f"{v['voice_id']} | {v['name'][:40]:40s} | {v.get('gender')} {v.get('accent')} {v.get('age')} | {v.get('descriptive') or v.get('use_case')} | owner {v.get('public_owner_id')}")
        print("\nA library voice must be added to 'My Voices' (ElevenLabs web: Add to my voices) before text-to-speech can use it.")
        return
    r = el("GET", "/v1/voices")
    if not r.ok: die(f"{r.status_code} {r.text[:200]}")
    for v in r.json()["voices"]:
        l = v.get("labels", {}); langs = ",".join(sorted({x.get("language", "") for x in v.get("verified_languages", []) or []}))
        if a.lang and langs and a.lang not in langs and v.get("category") == "professional": continue
        print(f"{v['voice_id']} | {v['name'][:44]:44s} | {l.get('gender')} {l.get('accent')} {l.get('age')} | {v.get('category')} | {langs}")


TEMPLATES = {"blank": SKILL / "templates" / "blank", "bar-demo": SKILL / "examples" / "bar-demo"}


def cmd_init(a):
    d = Path(a.dir); src = TEMPLATES.get(a.template) or die(f"unknown template {a.template}: {', '.join(TEMPLATES)}")
    if d.exists() and any(d.iterdir()): die(f"{d} is not empty")
    d.mkdir(parents=True, exist_ok=True)
    shutil.copytree(SKILL / "kit", d / "_kit"); shutil.copytree(SKILL / "assets" / "figures", d / "_kit" / "figures")
    for f in ("reel.json", "scene.html"): shutil.copy(src / f, d / f)
    (d / "out").mkdir()
    print(f"created {d} from template '{a.template}'. Next: edit reel.json (story, voices, narration, captions) and scene.html (visuals), "
          f"then: reel.py check {d} ; reel.py render {d} --lang <xx> --preview 1,5,10 ; reel.py build {d}")


# ---------------------------------------------------------------- validation
PLACEHOLDER = "REPLACE_WITH_VOICE_ID"


def validate(d, spec, need_voices=True):
    """Return (errors, warnings) for a loaded reel.json. Pure function of the files: no network, no browser."""
    E, W = [], []
    langs = sorted({t["lang"] for t in spec.get("targets", [])} | {t.get("subs") for t in spec.get("targets", []) if t.get("subs")})
    if not spec.get("targets"): E.append("reel.json has no targets (each target = spoken lang + subtitle lang)")
    D = spec["duration"]
    sc = spec.get("scenes", [])
    if not sc: E.append("no scenes")
    ids = [s["id"] for s in sc]
    if len(ids) != len(set(ids)): E.append("duplicate scene ids")
    prev = 0.0
    for s in sorted(sc, key=lambda x: x["start"]):
        if s["end"] <= s["start"]: E.append(f"scene {s['id']}: end <= start")
        if s["start"] < prev - 1e-6: E.append(f"scene {s['id']} overlaps the previous scene")
        prev = s["end"]
    if sc and max(s["end"] for s in sc) > D + 1e-6: E.append(f"a scene ends after duration {D}")
    N = spec.get("narration", [])
    last = 0.0
    for i, n in enumerate(N):
        if n["end"] <= n["start"]: E.append(f"narration {i}: end <= start")
        if n["start"] < last - 1e-6: E.append(f"narration {i} starts before the previous slot ends")
        last = n["end"]
        if n["end"] > D + 1e-6: E.append(f"narration {i} ends after duration {D}")
        for l in langs:
            if not (n.get("text") or {}).get(l, "").strip(): E.append(f"narration {i}: missing text.{l}")
    for k, c in enumerate(spec.get("captions", [])):
        if c["end"] <= c["start"]: E.append(f"caption {k}: end <= start")
        for t in {t["lang"] for t in spec.get("targets", [])}:
            ls = (c.get("lines") or {}).get(t)
            if not ls: E.append(f"caption {k}: missing lines.{t}")
            elif len(ls) > 2: W.append(f"caption {k} ({t}): more than 2 lines will not fit the caption band")
    for t in spec.get("targets", []):
        l = t["lang"]; v = (spec.get("voices") or {}).get(l)
        if need_voices:
            if not v or not v.get("id"): E.append(f"voices.{l}: missing id")
            elif v["id"] == PLACEHOLDER: E.append(f"voices.{l}.id is still the placeholder: pick a voice with `reel.py voices --lang {l}`")
        if l not in (spec.get("header") or {}): W.append(f"header has no '{l}' text")
        if t.get("subs") == l: W.append(f"target {l}: subtitles in the same language as the voice")
    music = spec.get("music")
    if isinstance(music, dict):
        if not (music.get("prompt") or "").strip(): E.append("music.prompt is empty (describe the mood in English, or set music to null)")
    elif isinstance(music, str):
        if not (d / music).exists(): E.append(f"music file not found: {music} (use null for no music, or an object with a prompt to generate it)")
    elif music is not None: E.append("music must be null, a file path, or {\"prompt\": \"...\"}")
    html = d / "scene.html"
    if not html.exists(): E.append("scene.html missing")
    else:
        h = html.read_text(encoding="utf-8")
        html_ids = re.findall(r'data-scene="([^"]+)"', h)
        for i in ids:
            if i not in html_ids: E.append(f"scene '{i}' in reel.json has no <section data-scene=\"{i}\"> in scene.html")
        for i in html_ids:
            if i not in ids: E.append(f"scene.html has data-scene '{i}' that is not in reel.json")
        keys = set(re.findall(r'data-th?="([^"]+)"', h)) | set(re.findall(r"Reel\.t\(['\"]([^'\"]+)['\"]\)", h))
        strings = spec.get("strings", {})
        for k in sorted(keys):
            if k not in strings: E.append(f"scene.html uses string '{k}' that is not in reel.json strings")
            else:
                for t in {t["lang"] for t in spec.get("targets", [])}:
                    if not strings[k].get(t): E.append(f"strings.{k}: missing '{t}'")
        for f in re.findall(r'_kit/figures/([\w.\-]+)', h):
            if not (d / "_kit" / "figures" / f).exists(): E.append(f"figure not found: _kit/figures/{f}")
    return E, W


def cmd_check(a, d=None, spec=None, need_voices=True):
    d, spec = (d, spec) if spec else load(a.dir)
    E, W = validate(d, spec, need_voices)
    for w in W: print(" warn ", w)
    for e in E: print(" FAIL ", e)
    if E: die(f"{len(E)} problem(s) in reel.json / scene.html")
    print(f"check ok: {len(spec['scenes'])} scenes, {len(spec['narration'])} narration lines, {len(spec.get('captions', []))} captions, {spec['duration']}s")


# ---------------------------------------------------------------- music (generated, no bundled track)
MUSIC_MODEL = "music_v1"
MUSIC_GUARD = "instrumental background bed for a voice-over, no vocals, no lead melody, steady, low dynamics, no sudden changes"


def music_path(d, spec):
    """Path of the music bed for this reel, or None. A string is the user's own file; an object is generated into out/music.mp3."""
    m = spec.get("music")
    if isinstance(m, dict): return d / "out" / "music.mp3"
    return (d / m).resolve() if m else None


def cmd_music(a, d=None, spec=None, force=None):
    d, spec = (d, spec) if spec else load(a.dir)
    m = spec.get("music")
    if not isinstance(m, dict):
        print("music: nothing to generate" + (f" (using the file {m})" if m else " (no music)")); return
    force = getattr(a, "force", False) if force is None else force
    model = m.get("model", MUSIC_MODEL)
    ms = int(min(600000, max(3000, (spec["duration"] + 2) * 1000)))
    prompt = f"{m['prompt'].strip()} {MUSIC_GUARD}."
    sig = hashlib.sha1(f"{prompt}|{model}|{ms}".encode()).hexdigest()
    out = d / "out"; out.mkdir(exist_ok=True); mp3 = out / "music.mp3"; stamp = out / "music.stamp"
    if mp3.exists() and stamp.exists() and stamp.read_text() == sig and not force:
        print(f"music cached: {mp3}"); return
    r = el("POST", "/v1/music", params={"output_format": "mp3_44100_128"},
           json={"prompt": prompt, "music_length_ms": ms, "force_instrumental": True, "model_id": model})
    if r.status_code == 401 and "permission" in r.text:
        die("this ElevenLabs key has no Music permission. Enable 'Music' on the key (elevenlabs.io > Settings > API keys), or set "
            '"music": null in reel.json, or give your own file: "music": "my_track.mp3". Music generation also needs a plan that includes it.')
    if not r.ok: die(f"music generation {r.status_code}: {r.text[:300]}")
    mp3.write_bytes(r.content); stamp.write_text(sig)
    print(f"music generated: {mp3} ({ms / 1000:.0f}s, {model}); cached, re-used until the prompt or duration changes")


# ---------------------------------------------------------------- narration
def clip_paths(d, lang, i): return d / "out" / f"voice_{lang}" / f"{i:02d}.wav"


def cmd_narrate(a, d=None, spec=None, lang=None):
    d, spec = (d, spec) if spec else load(a.dir); lang = lang or a.lang
    v = spec["voices"].get(lang) or die(f"reel.json has no voices.{lang}")
    if v["id"] == PLACEHOLDER: die(f"voices.{lang}.id is still the placeholder: run `reel.py voices --lang {lang}` and put a real voice id in reel.json")
    speed = getattr(a, "speed", None) or v.get("speed", 1.0)
    only = {int(x) for x in a.only.split(",")} if getattr(a, "only", None) else None
    out = d / "out" / f"voice_{lang}"; out.mkdir(parents=True, exist_ok=True)
    N = spec["narration"]; late = []
    for i, n in enumerate(N):
        text = n["text"][lang]; wav = clip_paths(d, lang, i); stamp = out / f"{i:02d}.stamp"
        sig = hashlib.sha1(f"{text}|{v['id']}|{speed}|{MODEL}".encode()).hexdigest()
        if not (only is not None and i not in only) and (getattr(a, "force", False) or not wav.exists() or not stamp.exists() or stamp.read_text() != sig):
            payload = {"text": text, "model_id": MODEL, "language_code": lang,
                       "previous_text": N[i - 1]["text"][lang] if i else None, "next_text": N[i + 1]["text"][lang] if i + 1 < len(N) else None,
                       "voice_settings": {"stability": 0.5, "similarity_boost": 0.8, "style": 0.15, "use_speaker_boost": True, "speed": speed}}
            r = el("POST", f"/v1/text-to-speech/{v['id']}", params={"output_format": "mp3_44100_128"}, json=payload)
            if not r.ok: die(f"text-to-speech {r.status_code}: {r.text[:300]}")
            mp3 = out / f"{i:02d}.mp3"; mp3.write_bytes(r.content)
            run([ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-i", mp3, "-af",
                 "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse",
                 "-ar", "44100", "-ac", "2", wav])
            stamp.write_text(sig)
        if wav.exists():
            dur, slot = media_duration(wav), n["end"] - n["start"]
            flag = "ok" if dur <= slot else ("tempo-fixed" if dur <= slot * 1.12 else "TOO LONG")
            print(f"{lang} {i:02d} voice {dur:5.2f}s / slot {slot:5.2f}s  {flag}")
            if flag == "TOO LONG": late.append(i)
    if late: print(f"\nlines {late} do not fit their slot even at 1.12x tempo: shorten the text or widen the slot in reel.json")


# ---------------------------------------------------------------- render
def launch_browser(p):
    for ch in ("chrome", "msedge"):
        try: return p.chromium.launch(channel=ch)
        except Exception: pass
    return p.chromium.launch()


def cmd_render(a, d=None, spec=None, lang=None):
    from playwright.sync_api import sync_playwright
    d, spec = (d, spec) if spec else load(a.dir); lang = lang or a.lang
    E, _ = validate(d, spec, need_voices=False)
    if E: die("fix reel.json / scene.html first (run `reel.py check`):\n  " + "\n  ".join(E))
    page_uri = (d / "scene.html").resolve().as_uri()
    payload = {"lang": lang, "duration": spec["duration"], "header": spec.get("header", {}), "strings": spec.get("strings", {}),
               "scenes": spec["scenes"], "captions": spec.get("captions", [])}
    fps = spec["fps"]; n = round(spec["duration"] * fps); out = d / "out"; out.mkdir(exist_ok=True)
    with sync_playwright() as p:
        b = launch_browser(p); pg = b.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        pg.on("pageerror", lambda e: print("page error:", e, file=sys.stderr))
        pg.on("console", lambda m: m.type in ("error", "warning") and print("console:", m.text, file=sys.stderr))
        pg.route("**/*", lambda route: route.continue_() if route.request.url.startswith(("file:", "data:", "blob:")) else route.abort())   # offline + private: nothing is fetched while rendering
        pg.add_init_script("window.__REEL = " + json.dumps(payload, ensure_ascii=False))
        pg.goto(page_uri); pg.wait_for_function("window.__ready === true", timeout=30000)
        if a.preview:
            for t in [float(x) for x in a.preview.split(",")]:
                pg.evaluate("t => window.__seek(t)", t); f = out / f"preview_{lang}_{t:g}.png"; pg.screenshot(path=str(f)); print("wrote", f)
            b.close(); return
        target = out / f"visual_{lang}.mp4"
        enc = subprocess.Popen([ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "png", "-i", "-",
                                "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", "14",
                                "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-movflags", "+faststart", str(target)],
                               stdin=subprocess.PIPE)
        for i in range(n):
            pg.evaluate("t => window.__seek(t)", i / fps)
            enc.stdin.write(pg.screenshot(type="png"))
            if i % 150 == 0: print(f"  frame {i}/{n}", flush=True)
        enc.stdin.close(); enc.wait(); b.close()
    if enc.returncode: die("ffmpeg failed while encoding frames")
    print("wrote", target)


# ---------------------------------------------------------------- assemble
def ts(t, srt):
    h, r = divmod(t, 3600); m, s = divmod(r, 60)
    return (f"{int(h):02d}:{int(m):02d}:{s:06.3f}".replace(".", ",")) if srt else f"{int(h)}:{int(m):02d}:{s:05.2f}"


def cmd_assemble(a, d=None, spec=None, lang=None, subs=None):
    d, spec = (d, spec) if spec else load(a.dir); lang = lang or a.lang; subs = subs if subs is not None else a.subs
    out = d / "out"; visual = out / f"visual_{lang}.mp4"
    if not visual.exists(): die(f"{visual} missing: run render first")
    N = spec["narration"]; D = spec["duration"]; FF = ffmpeg()
    music = music_path(d, spec)
    if music and not music.exists(): die(f"{music} missing: run `reel.py music` (or build) first")
    name = f"reel_{lang}" + (f"_subs-{subs}" if subs else ""); mp4 = out / f"{name}.mp4"
    inputs = ["-i", str(visual)]; chains = []; cues = []
    if music: inputs += ["-stream_loop", "-1", "-i", str(music)]
    base = 2 if music else 1          # input index of the first narration clip
    for i, n in enumerate(N):
        clip = clip_paths(d, lang, i)
        if not clip.exists(): die(f"{clip} missing: run narrate first")
        dur, slot = media_duration(clip), n["end"] - n["start"]; tempo = min(max(dur / slot, 1.0), 1.12)
        inputs += ["-i", str(clip)]; delay = int(n["start"] * 1000)
        chains.append(f"[{base + i}:a]atempo={tempo:.4f},adelay={delay}|{delay}[v{i}]")
        if subs: cues.append((n["start"], n["end"] + 0.06, n["text"][subs].replace("\n", " ")))
    mix = "".join(f"[v{i}]" for i in range(len(N))) + f"amix=inputs={len(N)}:normalize=0:duration=longest,apad=whole_dur={D:.3f}[voice]"
    gain = spec.get("music_gain", 1.0)          # 1.0 = bed at about -26 LUFS, roughly 10 dB under the voice
    fc = ";".join(chains) + ";" + mix + ";"
    fc += (f"[1:a]atrim=0:{D:.3f},asetpts=PTS-STARTPTS,loudnorm=I=-26:TP=-3:LRA=7,volume={gain},afade=t=out:st={max(0, D - 1.5):.2f}:d=1.5[music];[voice][music]amix=inputs=2:normalize=0:duration=first," if music else "[voice]anull,") + "loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000[aout]"
    vcodec = ["-c:v", "copy"]; vf = []
    if subs:
        (out / f"{name}.srt").write_text("".join(f"{k}\n{ts(s, 1)} --> {ts(e, 1)}\n{t}\n\n" for k, (s, e, t) in enumerate(cues, 1)), encoding="utf-8")
        ass = out / f"{name}.ass"
        ass.write_text("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 0\n\n[V4+ Styles]\n"
                       "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
                       "Style: Sub,Arial,50,&H00FFFFFF,&H00FFFFFF,&H00000000,&H99000000,-1,0,0,0,100,100,0,0,3,14,0,2,110,110,230,1\n\n[Events]\n"
                       "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
                       + "".join(f"Dialogue: 0,{ts(s, 0)},{ts(e, 0)},Sub,,0,0,0,,{t.replace('{', '(').replace('}', ')')}\n" for s, e, t in cues), encoding="utf-8")
        vf = ["-vf", f"ass={ass.name}"]; vcodec = ["-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
                                                   "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
    cmd = [FF, "-hide_banner", "-loglevel", "error", "-y", *inputs, "-filter_complex", fc, "-map", "0:v", "-map", "[aout]", *vf, *vcodec,
           "-c:a", "aac", "-b:a", "192k", "-t", f"{D:.3f}", "-movflags", "+faststart", mp4.name]
    run(cmd, cwd=str(out))             # run inside out/ so the output and the ass file are plain relative names (no drive-letter escaping)
    print(f"wrote {mp4} ({mp4.stat().st_size / 1e6:.1f} MB, {media_duration(mp4):.2f}s)")


def cmd_build(a):
    d, spec = load(a.dir); rendered = set(); cmd_check(a, d, spec); cmd_music(a, d, spec)
    for t in spec["targets"]:
        lang, subs = t["lang"], t.get("subs") or ""
        print(f"\n=== {lang} voice, {subs or 'no'} subtitles ===")
        cmd_narrate(a, d, spec, lang)
        if lang not in rendered or a.rerender:
            cmd_render(argparse.Namespace(preview=None), d, spec, lang); rendered.add(lang)
        cmd_assemble(a, d, spec, lang, subs or "")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("doctor"); sp.add_parser("key")
    mu = sp.add_parser("music"); mu.add_argument("dir"); mu.add_argument("--force", action="store_true")
    v = sp.add_parser("voices"); v.add_argument("--lang"); v.add_argument("--library", action="store_true"); v.add_argument("--gender"); v.add_argument("--accent"); v.add_argument("--search")
    i = sp.add_parser("init"); i.add_argument("dir"); i.add_argument("--template", default="blank", choices=sorted(TEMPLATES))
    c = sp.add_parser("check"); c.add_argument("dir")
    n = sp.add_parser("narrate"); n.add_argument("dir"); n.add_argument("--lang", required=True); n.add_argument("--only"); n.add_argument("--speed", type=float); n.add_argument("--force", action="store_true")
    r = sp.add_parser("render"); r.add_argument("dir"); r.add_argument("--lang", required=True); r.add_argument("--preview")
    s = sp.add_parser("assemble"); s.add_argument("dir"); s.add_argument("--lang", required=True); s.add_argument("--subs")
    b = sp.add_parser("build"); b.add_argument("dir"); b.add_argument("--rerender", action="store_true"); b.add_argument("--force", action="store_true")
    a = ap.parse_args()
    {"doctor": cmd_doctor, "key": cmd_key, "music": cmd_music, "voices": cmd_voices, "init": cmd_init, "check": cmd_check, "narrate": cmd_narrate, "render": cmd_render, "assemble": cmd_assemble, "build": cmd_build}[a.cmd](a)


if __name__ == "__main__":
    main()
