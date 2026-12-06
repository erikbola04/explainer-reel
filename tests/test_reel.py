"""Offline tests for explainer-reel. ElevenLabs is replaced by a fake that synthesises a sine tone with ffmpeg, so the
whole pipeline (check -> narrate -> render -> assemble -> build) runs without network or credits.
Run:  <venv python> -m pytest -q tests
"""
import copy, json, re, shutil, subprocess, sys
from pathlib import Path
import pytest

REPO = Path(__file__).resolve().parent.parent
SKILL = REPO / "skills" / "explainer-reel"
sys.path.insert(0, str(SKILL / "scripts"))
import reel  # noqa: E402


# ------------------------------------------------------------------ fixtures
class FakeResponse:
    def __init__(self, content): self.content, self.ok, self.status_code, self.text = content, True, 200, ""


@pytest.fixture
def fake_tts(monkeypatch, tmp_path_factory):
    """Replace reel.el(): POST text-to-speech returns an mp3 whose length follows the text length (~14 chars/s)."""
    class Calls(list): pass
    calls = Calls(); music_calls = calls.music = []
    cache = tmp_path_factory.mktemp("tone")

    def fake_el(method, path, **kw):
        assert method == "POST" and ("/v1/text-to-speech/" in path or path == "/v1/music"), path
        if path == "/v1/music":
            assert kw["json"]["force_instrumental"] is True and "no vocals" in kw["json"]["prompt"]
            music_calls.append(kw["json"])
            secs = kw["json"]["music_length_ms"] / 1000
            f = cache / f"music{len(music_calls)}.mp3"
            subprocess.run([reel.ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                            f"sine=frequency=110:duration={secs:.2f}", "-ar", "44100", str(f)], check=True)
            return FakeResponse(f.read_bytes())
        text = kw["json"]["text"]; calls.append(text)
        secs = max(0.6, len(text) / 14)
        f = cache / f"{abs(hash(text))}.mp3"
        subprocess.run([reel.ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                        f"sine=frequency=220:duration={secs:.2f}", "-ar", "44100", str(f)], check=True)
        return FakeResponse(f.read_bytes())

    monkeypatch.setattr(reel, "el", fake_el)
    return calls


def make_reel(tmp_path, template="blank", mutate=None, name="r"):
    d = tmp_path / name
    reel.cmd_init(type("A", (), {"dir": str(d), "template": template})())
    spec = json.loads((d / "reel.json").read_text(encoding="utf-8"))
    for v in spec["voices"].values(): v["id"] = "TESTVOICE"
    if mutate: mutate(spec)
    (d / "reel.json").write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")
    return d


def ns(**kw): return type("A", (), kw)()


def have_browser():
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = reel.launch_browser(p); b.close()
        return True
    except Exception:
        return False


needs_browser = pytest.mark.skipif(not have_browser(), reason="no headless Chrome/Edge available")


def probe(path):
    err = subprocess.run([reel.ffmpeg(), "-hide_banner", "-i", str(path)], capture_output=True, text=True).stderr
    return err


# ------------------------------------------------------------------ the skill is topic-neutral
def test_no_topic_or_account_specific_strings_outside_examples():
    """Core code, kit, templates and docs entry points must not be tied to the original reel's topic or account."""
    banned = re.compile(r"[Hh]osteler|[Rr]estaurant|Capi|[Ee]mbedding|ZCh4e9eZ|cjVigY5q|Nh2zY9kk|erikb|La Caleta|Agora")
    files = [*SKILL.glob("scripts/*.py"), *SKILL.glob("kit/*.*"), *SKILL.glob("templates/**/*.*"), SKILL / "requirements.txt"]
    offenders = [(f.name, m.group(0)) for f in files if f.is_file() for m in [banned.search(f.read_text(encoding="utf-8", errors="ignore"))] if m]
    assert not offenders, offenders


def frontmatter():
    t = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n(.*)", t, re.S)
    assert m, "SKILL.md must start with YAML frontmatter"
    fm = dict(re.findall(r"^([\w-]+): (.+)$", m.group(1), re.M))
    return fm, m.group(2)


def test_skill_md_follows_the_agent_skills_spec():
    """https://agentskills.io/specification: name = directory, lowercase-hyphen, <=64; description <=1024; body kept short."""
    fm, body = frontmatter()
    assert fm["name"] == SKILL.name and re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", fm["name"]) and len(fm["name"]) <= 64
    assert 80 < len(fm["description"]) <= 1024 and "Use when" in fm["description"]
    assert len(fm.get("compatibility", "")) <= 500 and fm["license"] == "MIT"
    assert len((SKILL / "SKILL.md").read_text(encoding="utf-8").splitlines()) < 500


def test_files_referenced_by_skill_md_exist():
    _, body = frontmatter()
    for rel in set(re.findall(r"`((?:reference|scripts|kit|templates|examples|assets)/[\w./{},\-]+)`", body)):
        if "{" in rel or "<" in rel: continue
        assert (SKILL / rel.rstrip("/")).exists(), rel


def test_plugin_manifests_are_consistent():
    plugin = json.loads((REPO / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    market = json.loads((REPO / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    fm, _ = frontmatter()
    assert plugin["name"] == fm["name"] and plugin["version"] == market["metadata"]["version"]
    assert 'version: "%s"' % plugin["version"] in (SKILL / "SKILL.md").read_text(encoding="utf-8")
    for pth in plugin["skills"] + market["plugins"][0]["skills"]: assert (REPO / pth / "SKILL.md").exists()


def test_repo_ships_no_audio_and_no_secrets():
    """Licensing and safety: no bundled audio, and nothing that looks like an API key anywhere in the tree."""
    audio = [p for p in REPO.rglob("*") if p.suffix.lower() in {".mp3", ".wav", ".m4a", ".ogg", ".flac"} and ".git" not in p.parts]
    assert not audio, audio
    key_like = re.compile(r"sk_[0-9a-f]{32,}")
    for p in REPO.rglob("*"):
        if p.is_file() and ".git" not in p.parts and p.suffix in {".py", ".json", ".md", ".html", ".js", ".css", ".yml", ".txt"}:
            assert not key_like.search(p.read_text(encoding="utf-8", errors="ignore")), p


def test_licence_files_present():
    for f in ("LICENSE", "THIRD_PARTY_NOTICES.md", "SECURITY.md", "skills/explainer-reel/kit/fonts/OFL.txt"): assert (REPO / f).exists(), f


def test_render_is_offline():
    assert "route.abort()" in (SKILL / "scripts" / "reel.py").read_text(encoding="utf-8")
    for f in [*SKILL.glob("templates/**/*.html"), *SKILL.glob("examples/**/*.html")]:
        assert not re.search(r"(src|href)=[\"']https?://", f.read_text(encoding="utf-8")), f


def test_every_documented_figure_exists_and_catalog_is_complete():
    cat = (SKILL / "assets" / "figures" / "README.md").read_text(encoding="utf-8")
    listed = set(re.findall(r"^\| `([^`]+)` \|", cat, re.M))
    on_disk = {p.name for p in (SKILL / "assets" / "figures").iterdir() if p.name != "README.md"}
    assert listed == on_disk


# ------------------------------------------------------------------ init + check
@pytest.mark.parametrize("template", ["blank", "bar-demo"])
def test_init_creates_a_complete_folder(tmp_path, template):
    d = make_reel(tmp_path, template)
    for rel in ("reel.json", "scene.html", "_kit/style.css", "_kit/runtime.js", "_kit/figures/waiter.svg", "out"):
        assert (d / rel).exists(), rel
    d2 = tmp_path / "again"; d2.mkdir(); (d2 / "x").write_text("x")
    with pytest.raises(SystemExit): reel.cmd_init(ns(dir=str(d2), template=template))


def test_blank_template_requires_a_real_voice(tmp_path):
    d = tmp_path / "b"; reel.cmd_init(ns(dir=str(d), template="blank"))
    _, spec = reel.load(d)
    E, _ = reel.validate(d, spec)
    assert any("placeholder" in e for e in E)
    assert not reel.validate(d, spec, need_voices=False)[0]          # visuals can be previewed before choosing a voice
    with pytest.raises(SystemExit): reel.cmd_narrate(ns(dir=str(d), lang="en", only=None, speed=None, force=False))


@pytest.mark.parametrize("template", ["blank", "bar-demo"])
def test_templates_validate(tmp_path, template):
    d = make_reel(tmp_path, template); _, spec = reel.load(d)
    assert reel.validate(d, spec) == ([], [])


def validate_after(tmp_path, mutate, html=None):
    d = make_reel(tmp_path, mutate=mutate)
    if html: (d / "scene.html").write_text(html((d / "scene.html").read_text(encoding="utf-8")), encoding="utf-8")
    return reel.validate(d, reel.load(d)[1])[0]


def test_check_catches_common_mistakes(tmp_path):
    def drop_text(s): del s["narration"][1]["text"]["es"]
    assert any("narration 1: missing text.es" in e for e in validate_after(tmp_path / "a", drop_text))
    def overlap(s): s["narration"][1]["start"] = 1.0
    assert any("starts before" in e for e in validate_after(tmp_path / "b", overlap))
    def late(s): s["narration"][-1]["end"] = 99
    assert any("after duration" in e for e in validate_after(tmp_path / "c", late))
    def rename(s): s["scenes"][0]["id"] = "nope"
    errs = validate_after(tmp_path / "d", rename)
    assert any("no <section" in e for e in errs) and any("not in reel.json" in e for e in errs)
    def nostr(s): del s["strings"]["c_title"]
    assert any("c_title" in e for e in validate_after(tmp_path / "e", nostr))
    def nomusic(s): s["music"] = "missing.mp3"
    assert any("music file" in e for e in validate_after(tmp_path / "f", nomusic))
    def emptyprompt(s): s["music"] = {"prompt": " "}
    assert any("music.prompt" in e for e in validate_after(tmp_path / "f2", emptyprompt))
    assert any("figure not found" in e for e in validate_after(tmp_path / "g", lambda s: None, html=lambda h: h.replace("iso_search.svg", "ghost.svg")))
    def nocap(s): del s["captions"][0]["lines"]["es"]
    assert validate_after(tmp_path / "h", lambda s: s["targets"].append({"lang": "es", "subs": "en"}) or nocap(s))


# ------------------------------------------------------------------ narration (fake TTS)
def test_narrate_caches_and_reports_fit(tmp_path, fake_tts, capsys):
    d = make_reel(tmp_path); _, spec = reel.load(d)
    a = ns(dir=str(d), lang="en", only=None, speed=None, force=False)
    reel.cmd_narrate(a, d, spec, "en")
    n_first = len(fake_tts); assert n_first == len(spec["narration"])
    for i in range(n_first): assert reel.clip_paths(d, "en", i).exists()
    reel.cmd_narrate(a, d, spec, "en"); assert len(fake_tts) == n_first             # cached: no new TTS calls
    spec["narration"][2]["text"]["en"] += " (edited)"
    reel.cmd_narrate(a, d, spec, "en"); assert len(fake_tts) == n_first + 1         # only the edited line is regenerated
    reel.cmd_narrate(ns(dir=str(d), lang="en", only="0", speed=None, force=True), d, spec, "en"); assert len(fake_tts) == n_first + 2
    assert "slot" in capsys.readouterr().out


def test_narrate_flags_lines_that_cannot_fit(tmp_path, fake_tts, capsys):
    def long(s): s["narration"][0]["text"]["en"] = "word " * 80
    d = make_reel(tmp_path, mutate=long); _, spec = reel.load(d)
    reel.cmd_narrate(ns(dir=str(d), lang="en", only=None, speed=None, force=False), d, spec, "en")
    assert "TOO LONG" in capsys.readouterr().out


# ------------------------------------------------------------------ render + assemble + build
@needs_browser
def test_preview_png_is_1080x1920_and_not_blank(tmp_path):
    from PIL import Image  # pillow is only needed by the tests
    d = make_reel(tmp_path)
    reel.cmd_render(ns(dir=str(d), lang="en", preview="1.5,5"), d, reel.load(d)[1], "en")
    im = Image.open(d / "out" / "preview_en_5.png"); assert im.size == (1080, 1920)
    assert len(set(im.convert("L").resize((60, 107)).getdata())) > 20


@needs_browser
@pytest.mark.parametrize("music", ["generated", "own-file", None])
def test_build_end_to_end_with_each_music_mode(tmp_path, fake_tts, music):
    def m(s):
        if music is None: s["music"] = None
        if music == "own-file": s["music"] = "my_track.mp3"
        s["duration"] = 8; s["scenes"] = [{"id": "hook", "start": 0, "end": 4}, {"id": "end", "start": 4, "end": 8}]
        s["narration"] = [{"start": .3, "end": 3.8, "text": {"en": "Short hook line.", "es": "Una línea corta."}},
                          {"start": 4.3, "end": 7.8, "text": {"en": "Closing line with the link.", "es": "Cierre con el enlace."}}]
        s["captions"] = [{"start": .3, "end": 3.8, "lines": {"en": ["A *hook*"], "es": ["Un *gancho*"]}}]
        s["targets"] = [{"lang": "en", "subs": "es"}, {"lang": "es", "subs": "en"}, {"lang": "en", "subs": ""}]
    d = make_reel(tmp_path, mutate=m)
    if music == "own-file":
        subprocess.run([reel.ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=150:duration=3",
                        str(d / "my_track.mp3")], check=True)             # shorter than the reel: must loop
    h = (d / "scene.html").read_text(encoding="utf-8")
    h = re.sub(r'<section class="scene" data-scene="(concept|compare|steps)">.*?</section>', "", h, flags=re.S)   # dropped scenes
    (d / "scene.html").write_text(h, encoding="utf-8")
    reel.cmd_build(ns(dir=str(d), rerender=False, force=False))
    for name in ("reel_en_subs-es", "reel_es_subs-en", "reel_en"):
        mp4 = d / "out" / f"{name}.mp4"; assert mp4.exists(), name
        info = probe(mp4)
        assert "1080x1920" in info and "Audio: aac" in info and re.search(r"Duration: 00:00:0[78]", info)
    assert (d / "out" / "reel_en_subs-es.srt").read_text(encoding="utf-8").count("-->") == 2
    assert "Una línea corta." in (d / "out" / "reel_en_subs-es.ass").read_text(encoding="utf-8")
    assert len(fake_tts.music) == (1 if music == "generated" else 0)          # generated once per reel, never per target
    assert (d / "out" / "music.mp3").exists() == (music == "generated")
    assert len([p for p in (d / "out").glob("visual_*.mp4")]) == 2          # visuals rendered once per language, not per target


@needs_browser
def test_a_completely_different_topic_and_language_pair_builds(tmp_path, fake_tts):
    """Reproducibility: nothing about hospitality/embeddings/es-en is baked in. Photosynthesis, French voice, German subtitles."""
    def m(s):
        s["header"] = {"fr": "La photosynthèse", "de": "Photosynthese"}
        s["voices"] = {"fr": {"id": "TESTVOICE", "name": "x", "speed": 1.0}, "de": {"id": "TESTVOICE", "name": "x", "speed": 1.0}}
        s["targets"] = [{"lang": "fr", "subs": "de"}]
        s["music"] = None; s["duration"] = 6
        s["scenes"] = [{"id": "hook", "start": 0, "end": 3, "label": {"fr": "x", "de": "x"}}, {"id": "end", "start": 3, "end": 6}]
        s["narration"] = [{"start": .3, "end": 2.8, "text": {"fr": "Comment une feuille fabrique-t-elle de l'énergie ?", "de": "Wie macht ein Blatt Energie?"}},
                          {"start": 3.3, "end": 5.8, "text": {"fr": "Avec la lumière du soleil.", "de": "Mit Sonnenlicht."}}]
        s["captions"] = [{"start": .3, "end": 2.8, "lines": {"fr": ["La *lumière*"], "de": ["Das *Licht*"]}}]
        s["strings"] = {k: {"fr": f"fr-{k}", "de": f"de-{k}"} for k in s["strings"]}
    d = make_reel(tmp_path, mutate=m)
    h = (d / "scene.html").read_text(encoding="utf-8")
    h = re.sub(r'<section class="scene" data-scene="(concept|compare|steps)">.*?</section>', "", h, flags=re.S)
    (d / "scene.html").write_text(h, encoding="utf-8")
    reel.cmd_build(ns(dir=str(d), rerender=False, force=False))
    assert (d / "out" / "reel_fr_subs-de.mp4").exists()
    assert "Mit Sonnenlicht." in (d / "out" / "reel_fr_subs-de.srt").read_text(encoding="utf-8")


def test_music_is_cached_and_regenerated_only_when_the_prompt_or_length_changes(tmp_path, fake_tts):
    d = make_reel(tmp_path); _, spec = reel.load(d)
    reel.cmd_music(ns(dir=str(d), force=False), d, spec); reel.cmd_music(ns(dir=str(d), force=False), d, spec)
    assert len(fake_tts.music) == 1
    spec["music"]["prompt"] += " with a slightly faster tempo"
    reel.cmd_music(ns(dir=str(d), force=False), d, spec); assert len(fake_tts.music) == 2
    assert fake_tts.music[-1]["music_length_ms"] == int((spec["duration"] + 2) * 1000)
    reel.cmd_music(ns(dir=str(d), force=True), d, spec); assert len(fake_tts.music) == 3


def test_music_without_permission_gives_an_actionable_error(tmp_path, monkeypatch, capsys):
    class R: status_code, ok, text = 401, False, '{"detail":{"status":"missing_permissions","message":"missing the permission music_generation"}}'
    monkeypatch.setattr(reel, "el", lambda *a, **k: R())
    d = make_reel(tmp_path)
    with pytest.raises(SystemExit): reel.cmd_music(ns(dir=str(d), force=False))
    err = capsys.readouterr().err
    assert "Music permission" in err and '"music": null' in err
