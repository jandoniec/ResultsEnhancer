from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import List
import re

from bs4 import BeautifulSoup


@dataclass
class ResultsData:
    event_name: str = "Wyniki regat"
    organizer: str = ""
    date_text: str = ""
    section_title: str = "Wyniki"
    warning: str = ""
    info: List[str] = field(default_factory=list)
    columns: List[str] = field(default_factory=list)
    rows: List[List[str]] = field(default_factory=list)
    # Parallel matrix: True means the source SOR cell was visually crossed out.
    discarded_cells: List[List[bool]] = field(default_factory=list)
    result_kind: str = "race"  # race | general


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def is_discarded_cell(cell) -> bool:
    """Return True when SOR marks a result as a discard/throw-out.

    Supports semantic strike tags as well as common CSS/class variants.
    """
    if cell is None:
        return False

    markers = (
        "strike",
        "strikethrough",
        "line-through",
        "discard",
        "discarded",
        "odrzut",
        "skresl",
    )

    for node in [cell] + list(cell.find_all(True)):
        if getattr(node, "name", None) in {"s", "del", "strike"}:
            return True

        style = str(node.get("style", "")).lower().replace(" ", "")
        if (
            "text-decoration:line-through" in style
            or "text-decoration-line:line-through" in style
        ):
            return True

        classes = " ".join(node.get("class", [])).lower()
        if any(marker in classes for marker in markers):
            return True

    return False


def infer_kind(section_title: str, columns: List[str]) -> str:
    low = section_title.lower()
    if "general" in low or "klasyfikac" in low:
        return "general"
    if any(re.fullmatch(r"w\s*\d+", c.lower().strip()) for c in columns):
        return "general"
    return "race"


def parse_sor_html(path: str | Path) -> ResultsData:
    path = Path(path)
    soup = BeautifulSoup(path.read_text(encoding="utf-8", errors="replace"), "html.parser")

    data = ResultsData()
    h5 = [clean(x.get_text(" ", strip=True)) for x in soup.find_all("h5")]
    if h5:
        data.event_name = h5[0]
    if len(h5) > 1:
        data.organizer = h5[1]
    if len(h5) > 2:
        data.date_text = h5[2]
    if len(h5) > 3:
        data.section_title = h5[3]

    tables = soup.find_all("table")
    if not tables:
        raise ValueError("Nie znaleziono tabeli wyników w HTML.")

    # First table usually contains warning + group/race metadata.
    first_rows = tables[0].find_all("tr")
    for tr in first_rows:
        cells = [clean(c.get_text(" ", strip=True)) for c in tr.find_all(["th", "td"])]
        cells = [c for c in cells if c]
        if not cells:
            continue
        if any("nieoficjal" in c.lower() for c in cells):
            data.warning = " ".join(cells)
        else:
            data.info.extend(cells)

    results_table = tables[1] if len(tables) > 1 else tables[-1]
    header = results_table.find("thead")
    if header:
        header_cells = header.find_all(["th", "td"])
    else:
        first = results_table.find("tr")
        header_cells = first.find_all(["th", "td"]) if first else []
    data.columns = [clean(c.get_text(" ", strip=True)) for c in header_cells]

    body = results_table.find("tbody")
    trs = body.find_all("tr") if body else results_table.find_all("tr")[1:]
    for tr in trs:
        raw_cells = tr.find_all(["th", "td"])
        cells = [clean(c.get_text(" / ", strip=True)) for c in raw_cells]
        discarded = [is_discarded_cell(c) for c in raw_cells]

        if not cells:
            continue

        if len(cells) < len(data.columns):
            missing = len(data.columns) - len(cells)
            cells += [""] * missing
            discarded += [False] * missing

        data.rows.append(cells[: len(data.columns)])
        data.discarded_cells.append(discarded[: len(data.columns)])

    data.result_kind = infer_kind(data.section_title, data.columns)
    return data
