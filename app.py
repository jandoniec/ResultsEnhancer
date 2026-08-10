from __future__ import annotations

import asyncio
from pathlib import Path
import re
import threading
import uuid
import webbrowser

from flask import Flask, render_template_string, request, send_file

from parser import parse_sor_html
from render import render_html, screenshot_html

ROOT = Path(__file__).resolve().parent
TEMPLATES = ROOT / "templates"
app = Flask(__name__)

CURRENT = {
    "html": None,
    "event_logo": None,
    "sponsors": [],
    "mode": "auto",
    "theme": "minimal",
    "accent": "#0B5EA8",
    "show_warning": True,
    "final_results": False,
    "sponsor_logo_scale": 100,
    "width": 1920,
    "height": 1080,
    "revision": 0,
}

ALLOWED_ASSETS = {".png", ".jpg", ".jpeg", ".webp", ".svg", ".pdf"}

PAGE = r'''
<!doctype html>
<html lang="pl">
<head>
<meta charset="utf-8">
<title>Results Enhancer Studio</title>
<style>
*{box-sizing:border-box}
body{margin:0;font-family:Inter,system-ui,-apple-system,Segoe UI,Arial,sans-serif;background:#f3f5f8;color:#101828}
.app{display:grid;grid-template-columns:390px 1fr;min-height:100vh}
.side{background:#fff;border-right:1px solid #e4e7ec;padding:28px}
.main{padding:28px;overflow:auto}
h1{font-size:22px;margin:0 0 6px}.muted{color:#667085;font-size:14px;margin-bottom:24px}
.group{margin:0 0 20px}.group>label{display:block;font-size:12px;font-weight:800;letter-spacing:.06em;color:#667085;margin:0 0 8px}
input,select,button{font:inherit}.field{width:100%;padding:10px 12px;border:1px solid #d0d5dd;border-radius:8px;background:#fff}
input[type="range"]{width:100%}
.button{width:100%;padding:11px 14px;border-radius:8px;border:0;background:#0b5ea8;color:white;font-weight:800;cursor:pointer}
.button.secondary{background:#eef2f6;color:#101828;margin-top:8px}
.row{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.preview{background:#fff;border:1px solid #e4e7ec;border-radius:14px;padding:16px;box-shadow:0 8px 30px rgba(16,24,40,.04)}
iframe{width:100%;height:calc(100vh - 92px);border:0;background:#eef2f7;border-radius:10px}
.small{font-size:12px;color:#667085}.check{display:flex;gap:8px;align-items:center}.check input{width:auto}
.partner-help{font-size:12px;color:#667085;margin:6px 0 10px}.partner-list{display:flex;flex-direction:column;gap:7px;margin-top:10px}
.partner-row{display:grid;grid-template-columns:1fr auto;gap:8px;align-items:center;border:1px solid #e4e7ec;background:#fafafa;padding:8px 9px}
.partner-name{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:13px}.partner-actions{display:flex;gap:4px}
.mini{border:1px solid #d0d5dd;background:#fff;color:#344054;min-width:30px;height:30px;padding:0 7px;cursor:pointer;font-weight:800}.mini.danger{color:#b42318}
.empty{padding:10px;border:1px dashed #d0d5dd;color:#98a2b3;font-size:12px;text-align:center}
.color-row{display:grid;grid-template-columns:56px 1fr;gap:10px;align-items:center}.color-input{width:56px;height:42px;padding:3px;border:1px solid #d0d5dd;background:#fff;cursor:pointer}
.color-value{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:13px;color:#475467}
.live-note{font-size:11px;color:#98a2b3;margin-top:6px}
.range-row{display:grid;grid-template-columns:1fr auto;gap:12px;align-items:center}
.range-value{min-width:54px;text-align:right;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:13px;color:#475467}
</style>
</head>
<body>
<div class="app">
<aside class="side">
<h1>Results Enhancer Studio</h1>
<form id="studioForm" method="post" enctype="multipart/form-data">
<input type="hidden" id="actionField" name="action" value="preview">

<div class="group"><label>PLIK SOR HTML</label><input class="field" type="file" name="htmlfile" accept=".html,.htm"></div>

<div class="group"><label>SZABLON</label>
<select class="field live-control" name="theme" id="themeSelect">
{% for value, label in themes %}<option value="{{ value }}" {% if theme == value %}selected{% endif %}>{{ label }}</option>{% endfor %}
</select>
<div class="live-note">Zmiana szablonu odświeża podgląd automatycznie.</div>
</div>

<div class="group"><label>TRYB</label>
<select class="field live-control" name="mode" id="modeSelect">
<option value="auto" {% if mode == 'auto' %}selected{% endif %}>Auto</option>
<option value="race" {% if mode == 'race' %}selected{% endif %}>Wyniki wyścigu</option>
<option value="general" {% if mode == 'general' %}selected{% endif %}>Klasyfikacja generalna</option>
</select>
</div>

<div class="group"><label>LOGO REGAT</label>
<input class="field" type="file" name="event_logo" accept=".png,.jpg,.jpeg,.webp,.svg,.pdf,image/*,application/pdf">
<div class="partner-help">PNG, JPG/JPEG, WEBP, SVG lub PDF. Dodanie nowego pliku zastępuje obecne logo regat.</div>
{% if event_logo %}
<div class="partner-list">
  <div class="partner-row">
    <div class="partner-name" title="{{ event_logo.name }}">1. {{ event_logo.name }}</div>
    <div class="partner-actions">
      <button class="mini danger" type="submit" onclick="setAction('event_logo_remove')">×</button>
    </div>
  </div>
</div>
{% else %}
<div class="empty">Nie dodano jeszcze logo regat.</div>
{% endif %}
</div>

<div class="group"><label>PARTNERZY / SPONSORZY</label>
<input class="field" type="file" name="sponsors" accept=".png,.jpg,.jpeg,.webp,.svg,.pdf,image/*,application/pdf" multiple>
<div class="partner-help">Możesz zaznaczyć kilka plików. Nowe logo dopisują się do istniejących.</div>
{% if sponsors %}<div class="partner-list">{% for sponsor in sponsors %}
<div class="partner-row"><div class="partner-name" title="{{ sponsor.name }}">{{ loop.index }}. {{ sponsor.name }}</div>
<div class="partner-actions">
<button class="mini" type="submit" onclick="setAction('sponsor_up:{{ loop.index0 }}')" {% if loop.first %}disabled{% endif %}>↑</button>
<button class="mini" type="submit" onclick="setAction('sponsor_down:{{ loop.index0 }}')" {% if loop.last %}disabled{% endif %}>↓</button>
<button class="mini danger" type="submit" onclick="setAction('sponsor_remove:{{ loop.index0 }}')">×</button>
</div></div>{% endfor %}</div>
<button class="button secondary" type="submit" onclick="setAction('sponsor_clear')">Usuń wszystkich partnerów</button>
{% else %}<div class="empty">Nie dodano jeszcze partnerów.</div>{% endif %}
</div>

<div class="group"><label>WIELKOŚĆ LOGOTYPÓW PARTNERÓW</label>
<div class="range-row">
  <input class="live-control" type="range" id="sponsorScale" name="sponsor_logo_scale" min="85" max="130" step="5" value="{{ sponsor_logo_scale }}">
  <div class="range-value" id="sponsorScaleValue">{{ sponsor_logo_scale }}%</div>
</div>
<div class="live-note">Zakres 85–130%. Przy większej liczbie partnerów logotypy nadal przechodzą do kolejnego wiersza.</div>
</div>

<div class="group"><label>KOLOR PRZEWODNI</label>
<div class="color-row"><input class="color-input" type="color" id="accentPicker" name="accent" value="{{ accent }}"><div class="color-value" id="accentValue">{{ accent }}</div></div>
<div class="live-note">Kolor jest przekazywany do CSS jako zmienna szablonu.</div>
</div>

<div class="group row"><div><label>SZEROKOŚĆ</label><input class="field" type="number" name="width" value="{{ width }}"></div><div><label>WYSOKOŚĆ</label><input class="field" type="number" name="height" value="{{ height }}"></div></div>
<div class="group check"><input type="checkbox" name="warning" {% if warning %}checked{% endif %}><span>Pokaż „wyniki nieoficjalne”</span></div>
<div class="group check"><input class="live-control" type="checkbox" name="final_results" {% if final_results %}checked{% endif %}><span>Wyniki końcowe</span></div>

<button class="button" type="submit" onclick="setAction('preview')">Odśwież podgląd</button>
<button class="button secondary" type="submit" onclick="setAction('png')">Eksportuj PNG</button>
</form>
</aside>

<main class="main"><div class="preview">{% if preview_url %}<iframe src="{{ preview_url }}"></iframe>{% else %}<div class="small">Wczytaj plik HTML, aby zobaczyć podgląd.</div>{% endif %}</div></main>
</div>

<script>
const form = document.getElementById('studioForm');
const actionField = document.getElementById('actionField');
function setAction(value){ actionField.value = value; }
function submitPreview(){ actionField.value='preview'; form.requestSubmit(); }

document.querySelectorAll('.live-control').forEach(el => el.addEventListener('change', submitPreview));

const picker=document.getElementById('accentPicker');
const value=document.getElementById('accentValue');
if(picker && value){
  picker.addEventListener('input',()=>{ value.textContent=picker.value.toUpperCase(); });
  picker.addEventListener('change',submitPreview);
}

const sponsorScale=document.getElementById('sponsorScale');
const sponsorScaleValue=document.getElementById('sponsorScaleValue');
if(sponsorScale && sponsorScaleValue){
  sponsorScale.addEventListener('input',()=>{ sponsorScaleValue.textContent = sponsorScale.value + '%'; });
  sponsorScale.addEventListener('change',submitPreview);
}
</script>
</body></html>
'''

UPLOAD = ROOT / ".runtime"
UPLOAD.mkdir(exist_ok=True)


def available_themes():
    """Detect folders that contain style.css + race/general templates."""
    found = []
    if TEMPLATES.exists():
        for p in sorted(TEMPLATES.iterdir()):
            if not p.is_dir() or p.name.startswith("."):
                continue
            if (p / "style.css").exists() and (p / "race.html").exists() and (p / "general.html").exists():
                label = p.name.replace("_", " ").title()
                found.append((p.name, label))
    if not found:
        found = [("minimal", "Minimal")]
    return found


def _safe_stem(filename: str) -> str:
    stem = Path(filename).stem
    stem = re.sub(r"[^\w.-]+", "_", stem, flags=re.UNICODE).strip("._")
    return stem or "asset"


def _pdf_to_png(source: Path, target: Path) -> Path:
    try:
        import fitz
    except ImportError as exc:
        raise RuntimeError("Obsługa PDF wymaga PyMuPDF. Uruchom: pip install -r requirements.txt") from exc
    doc = fitz.open(source)
    try:
        if doc.page_count < 1:
            raise ValueError("Plik PDF nie zawiera żadnej strony.")
        page = doc.load_page(0)
        pix = page.get_pixmap(matrix=fitz.Matrix(3, 3), alpha=True)
        pix.save(target)
    finally:
        doc.close()
    return target


def save_asset(fs, prefix: str) -> str | None:
    if not fs or not getattr(fs, "filename", ""):
        return None
    suffix = Path(fs.filename).suffix.lower()
    if suffix not in ALLOWED_ASSETS:
        raise ValueError(f"Nieobsługiwany format: {suffix or 'brak rozszerzenia'}")
    token = uuid.uuid4().hex[:10]
    stem = _safe_stem(fs.filename)
    raw = UPLOAD / f"{prefix}_{token}_{stem}{suffix}"
    fs.save(raw)
    if suffix == ".pdf":
        png = UPLOAD / f"{prefix}_{token}_{stem}.png"
        _pdf_to_png(raw, png)
        raw.unlink(missing_ok=True)
        return str(png)
    return str(raw)


def save_html_upload(fs, name: str) -> str | None:
    if not fs or not getattr(fs, "filename", ""):
        return None
    target = UPLOAD / f"{name}_{uuid.uuid4().hex[:10]}_{Path(fs.filename).name}"
    fs.save(target)
    return str(target)


def _apply_sponsor_action(action: str) -> bool:
    if action == "sponsor_clear":
        CURRENT["sponsors"] = []
        return True
    for prefix in ("sponsor_up:", "sponsor_down:", "sponsor_remove:"):
        if action.startswith(prefix):
            try:
                idx = int(action.split(":", 1)[1])
            except (ValueError, IndexError):
                return True
            sponsors = CURRENT["sponsors"]
            if not (0 <= idx < len(sponsors)):
                return True
            if prefix == "sponsor_remove:":
                sponsors.pop(idx)
            elif prefix == "sponsor_up:" and idx > 0:
                sponsors[idx - 1], sponsors[idx] = sponsors[idx], sponsors[idx - 1]
            elif prefix == "sponsor_down:" and idx < len(sponsors) - 1:
                sponsors[idx + 1], sponsors[idx] = sponsors[idx], sponsors[idx + 1]
            return True
    return False


def _display_asset_name(path: str) -> str:
    """Return a clean filename for assets stored with internal prefixes."""
    if not path:
        return ""
    stem = Path(path).stem
    parts = stem.split("_", 2)
    if len(parts) == 3 and parts[0] in {"event", "sponsor"}:
        return parts[2]
    return stem


def event_logo_view():
    path = CURRENT.get("event_logo")
    if not path:
        return None
    return {"path": path, "name": _display_asset_name(path)}


def sponsor_view():
    return [{"path": p, "name": _display_asset_name(p)} for p in CURRENT["sponsors"]]


def bump_revision():
    CURRENT["revision"] += 1


def preview_url():
    if not CURRENT["html"]:
        return None
    # Cache buster: iframe ALWAYS loads a fresh rendering after a setting change.
    return f"/preview?v={CURRENT['revision']}"


def page_context():
    return dict(
        preview_url=preview_url(),
        accent=CURRENT["accent"],
        width=CURRENT["width"],
        height=CURRENT["height"],
        warning=CURRENT["show_warning"],
        final_results=CURRENT["final_results"],
        sponsor_logo_scale=CURRENT["sponsor_logo_scale"],
        mode=CURRENT["mode"],
        theme=CURRENT["theme"],
        event_logo=event_logo_view(),
        sponsors=sponsor_view(),
        themes=available_themes(),
    )


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        try:
            html_file = save_html_upload(request.files.get("htmlfile"), "source")
            if html_file:
                CURRENT["html"] = html_file

            logo = save_asset(request.files.get("event_logo"), "event")
            if logo:
                CURRENT["event_logo"] = logo

            for f in request.files.getlist("sponsors"):
                p = save_asset(f, "sponsor")
                if p:
                    CURRENT["sponsors"].append(p)

            CURRENT["mode"] = request.form.get("mode", CURRENT["mode"] or "auto")

            valid_themes = {value for value, _ in available_themes()}
            requested_theme = request.form.get("theme", CURRENT.get("theme", "minimal"))
            if requested_theme in valid_themes:
                CURRENT["theme"] = requested_theme

            accent = request.form.get("accent", CURRENT["accent"] or "#0B5EA8")
            if re.fullmatch(r"#[0-9A-Fa-f]{6}", accent):
                CURRENT["accent"] = accent.upper()

            CURRENT["show_warning"] = "warning" in request.form
            CURRENT["final_results"] = "final_results" in request.form
            try:
                CURRENT["sponsor_logo_scale"] = max(85, min(130, int(request.form.get("sponsor_logo_scale") or CURRENT["sponsor_logo_scale"] or 100)))
            except ValueError:
                pass
            CURRENT["width"] = max(320, int(request.form.get("width") or CURRENT["width"] or 1920))
            CURRENT["height"] = max(320, int(request.form.get("height") or CURRENT["height"] or 1080))

            action = request.form.get("action", "preview")

            if action == "event_logo_remove":
                CURRENT["event_logo"] = None
                bump_revision()
                return render_template_string(PAGE, **page_context())

            if _apply_sponsor_action(action):
                bump_revision()
                return render_template_string(PAGE, **page_context())

            bump_revision()

            if action == "png":
                if not CURRENT["html"]:
                    return render_template_string(PAGE, **page_context())
                data = parse_sor_html(CURRENT["html"])
                tmp_html = UPLOAD / "export.html"
                out_png = UPLOAD / "wyniki.png"
                render_html(
                    data, tmp_html,
                    theme=CURRENT["theme"], mode=CURRENT["mode"], accent=CURRENT["accent"],
                    event_logo=CURRENT["event_logo"], sponsor_logos=CURRENT["sponsors"],
                    show_warning=CURRENT["show_warning"], final_results=CURRENT["final_results"], sponsor_logo_scale=CURRENT["sponsor_logo_scale"], canvas_width=CURRENT["width"], canvas_height=CURRENT["height"]
                )
                asyncio.run(screenshot_html(tmp_html, out_png, CURRENT["width"], CURRENT["height"]))
                return send_file(out_png, as_attachment=True, download_name="wyniki.png")

        except Exception as exc:
            body = render_template_string(PAGE, **page_context())
            return body + f"<script>alert({str(str(exc))!r})</script>", 400

    return render_template_string(PAGE, **page_context())


@app.route("/preview")
def preview():
    if not CURRENT["html"]:
        return "Brak danych", 404
    data = parse_sor_html(CURRENT["html"])
    out = UPLOAD / "preview.html"
    render_html(
        data, out,
        theme=CURRENT["theme"], mode=CURRENT["mode"], accent=CURRENT["accent"],
        event_logo=CURRENT["event_logo"], sponsor_logos=CURRENT["sponsors"],
        show_warning=CURRENT["show_warning"], final_results=CURRENT["final_results"], sponsor_logo_scale=CURRENT["sponsor_logo_scale"], canvas_width=CURRENT["width"], canvas_height=CURRENT["height"]
    )
    response = app.response_class(out.read_text(encoding="utf-8"), mimetype="text/html")
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    return response


def open_browser():
    webbrowser.open("http://127.0.0.1:5000")


if __name__ == "__main__":
    threading.Timer(1.0, open_browser).start()
    app.run(host="127.0.0.1", port=5000, debug=False)
