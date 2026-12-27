"""Runs extract.py for the web demo and explains what changed, row by row."""
import contextlib
import io
import json
import re

import extract

ROW = "_row"


def _cell(value) -> str:
    if value is None or value != value:
        return ""
    return f"{value:.2f}" if isinstance(value, float) else str(value)


def _reason(i: int, kept: list[int], skus: list[str], names: list[str]) -> str:
    for k in kept:
        if k < i and skus[i] and skus[i] == skus[k]:
            return f"same SKU as row {k + 1}"
    for k in kept:
        if k < i and not (skus[i] and skus[k]) and extract._is_duplicate(names[i], names[k]):
            return f"same product as row {k + 1}"
    return "duplicate"


def process(path: str, limit: int = 300) -> dict:
    """Clean a file. Raises ValueError with a readable message if it can't be read."""
    try:
        raw = extract.load_file(path)
    except SystemExit as error:
        raise ValueError(re.sub(r"\S*/", "", str(error))) from None

    raw = raw.dropna(how="all").reset_index(drop=True)
    if raw.empty:
        raise ValueError("The file has no rows")
    total = len(raw)
    raw = raw.head(limit)

    names = [extract.normalize_column(str(c)) for c in raw.columns]

    def column(name: str) -> list[str]:
        if name not in names:
            return [""] * len(raw)
        return [_cell(v).strip() for v in raw.iloc[:, names.index(name)]]

    with contextlib.redirect_stdout(io.StringIO()):
        clean = extract.clean(raw.assign(**{ROW: range(len(raw))}))
    kept = [int(i) for i in clean.pop(extract.normalize_column(ROW))]

    skus, products = column("sku"), column("name")
    removed = {
        i: _reason(i, kept, skus, products) for i in range(len(raw)) if i not in set(kept)
    }
    prices = clean["price"] if "price" in clean.columns else []
    return {
        "raw": {
            "columns": [str(c) for c in raw.columns],
            "rows": [[_cell(v) for v in row] for row in raw.itertuples(index=False)],
        },
        "clean": {
            "columns": list(clean.columns),
            "rows": [[_cell(v) for v in row] for row in clean.itertuples(index=False)],
        },
        "removed": removed,
        "unreadable_prices": sum(1 for p in prices if p != p),
        "total": total,
        "csv": extract.to_csv(clean),
    }


def process_json(path: str) -> str:
    return json.dumps(process(path), ensure_ascii=False)
