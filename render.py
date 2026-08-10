from __future__ import annotations

from pathlib import Path
from typing import Iterable
import base64
import mimetypes
import re

from jinja2 import Environment, FileSystemLoader, select_autoescape

from parser import ResultsData

ROOT = Path(__file__).resolve().parent
TEMPLATES = ROOT / "templates"

env = Environment(
    loader=FileSystemLoader(str(TEMPLATES)),
    autoescape=select_autoescape(["html", "xml"]),
)


def image_to_data_uri(path: str | None) -> str | None:
    if not path:
        return None
    p = Path(path)
    if not p.exists() or not p.is_file():
        return None
    mime = mimetypes.guess_type(p.name)[0] or "image/png"
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def prepare_columns(data: ResultsData, *, hide_club: bool = False):
    cols = []
    for idx, name in enumerate(data.columns):
        key = name.lower().strip()

        # In race results we intentionally omit club affiliation to give
        # the timing columns more horizontal space.
        if hide_club and key in {"klub", "club"}:
            continue

        numeric = (
            key.startswith("w ")
            or (key.startswith("w") and key[1:].strip().isdigit())
            or "punk" in key
            or "delta" in key
            or "czas" in key
            or "yardstick" in key
        )
        cols.append({"index": idx, "name": name, "numeric": numeric})
    return cols


def render_html(
    data: ResultsData,
    output_html: str | Path,
    *,
    theme: str = "minimal",
    mode: str = "auto",
    accent: str = "#0B5EA8",
    event_logo: str | None = None,
    sponsor_logos: Iterable[str] = (),
    show_warning: bool = True,
    final_results: bool = False,
    sponsor_logo_scale: int = 100,
    canvas_width: int = 1920,
    canvas_height: int = 1080,
) -> Path:
    resolved_mode = data.result_kind if mode == "auto" else mode

    if not re.fullmatch(r"[A-Za-z0-9_-]+", theme):
        raise ValueError("Nieprawidłowa nazwa szablonu.")

    theme_dir = TEMPLATES / theme
    template_path = theme_dir / f"{resolved_mode}.html"
    css_path = theme_dir / "style.css"
    if not template_path.exists() or not css_path.exists():
        raise FileNotFoundError(f"Szablon '{theme}' jest niekompletny. Wymagane: style.css, race.html i general.html.")

    template = env.get_template(f"{theme}/{resolved_mode}.html")

    logo_uri = image_to_data_uri(event_logo)
    sponsor_uris = [x for x in (image_to_data_uri(p) for p in sponsor_logos) if x]

    # Responsive layout metrics.
    row_count = len(data.rows)
    title_length = len((data.event_name or "").strip())

    # Render CSS through Jinja as well. This makes {{ accent }} and other variables work.
    css_source = css_path.read_text(encoding="utf-8")
    css = env.from_string(css_source).render(
        accent=accent,
        canvas_width=canvas_width,
        canvas_height=canvas_height,
        sponsor_count=len(sponsor_uris),
        row_count=row_count,
        title_length=title_length,
        result_mode=resolved_mode,
        sponsor_logo_scale=max(85, min(130, int(sponsor_logo_scale))),
    )

    # Clean technical SOR metadata before it reaches the templates.
    # Keeps useful items (group/class/start/distance) but removes timestamps such as "Zmiana:".
    raw_info = getattr(data, "info", None)
    if raw_info is None:
        raw_info = getattr(data, "race_info", [])
    display_info = []
    for item in (raw_info or []):
        text = str(item).strip()
        if not text:
            continue
        low = text.lower()
        if "zmiana:" in low or "ostatnia zmiana" in low:
            # If "Zmiana:" is appended to a useful item, keep only the useful prefix.
            text = re.split(r",?\s*(?:ostatnia\s+)?zmiana\s*:", text, flags=re.I)[0].strip(" ,;/")
            if not text:
                continue
        display_info.append(text)

    # General-results heading.
    # SOR names race columns W 1, W 2, W 3... so the count can be derived
    # directly from the table instead of being entered by hand.
    race_count = sum(
        1
        for col in data.columns
        if re.fullmatch(r"W\s*\d+", str(col).strip(), flags=re.I)
    )

    if final_results and resolved_mode == "general":
        general_heading = "Wyniki końcowe"
    elif resolved_mode == "general" and race_count > 0:
        if race_count == 1:
            general_heading = "Wyniki generalne po 1 wyścigu"
        else:
            general_heading = f"Wyniki generalne po {race_count} wyścigach"
    else:
        general_heading = getattr(data, "section_title", "") or "Wyniki generalne"

    html = template.render(
        data=data,
        columns=prepare_columns(data, hide_club=(resolved_mode == "race")),
        accent=accent,
        event_logo=logo_uri,
        sponsor_logos=sponsor_uris,
        sponsor_count=len(sponsor_uris),
        show_warning=show_warning,
        canvas_width=canvas_width,
        canvas_height=canvas_height,
        css=css,
        display_info=display_info,
        race_count=race_count,
        final_results=final_results,
        general_heading=general_heading,
        row_count=row_count,
        title_length=title_length,
        result_mode=resolved_mode,
        sponsor_logo_scale=max(85, min(130, int(sponsor_logo_scale))),
    )

    out = Path(output_html)
    out.write_text(html, encoding="utf-8")
    return out


async def screenshot_html(html_path: str | Path, output_png: str | Path, width: int, height: int) -> Path:
    from playwright.async_api import async_playwright

    html_path = Path(html_path).resolve()
    out = Path(output_png).resolve()

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
        await page.goto(html_path.as_uri(), wait_until="networkidle")
        card = page.locator("#canvas")
        await card.screenshot(path=str(out))
        await browser.close()
    return out
