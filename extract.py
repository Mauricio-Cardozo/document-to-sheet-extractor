#!/usr/bin/env python3
import argparse, re, sys, unicodedata, warnings
from pathlib import Path
from difflib import SequenceMatcher

import pandas as pd

SIZE_TOKENS = {
    "xs", "s", "m", "l", "xl", "xxl", "xxxl",
    "chico", "chica", "mediano", "mediana", "grande", "small", "medium", "large",
}
UNIT_PATTERNS = [
    (r"(litros|litro|lts|lt|l)", "l"),
    (r"(kilos|kilo|kgs|kg)", "kg"),
    (r"(gramos|grs|gr|g)", "g"),
    (r"(ml)", "ml"),
]
NUMBER_RE = r"\d+(?:[.,]\d+)?"
# A number plus its (already normalized) unit, so "500g" and "500kg" differ
QUANTITY_RE = NUMBER_RE + r"(?:ml|kg|l|g)?"


def _normalize_name(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s).lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    for pattern, unit in UNIT_PATTERNS:
        s = re.sub(rf"({NUMBER_RE})\s*{pattern}\b", rf"\g<1>{unit}", s)
    return re.sub(r"\s+", " ", s).strip()


def _similar(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio()


def _sizes(s: str) -> set[str]:
    return {t for t in re.split(r"[^a-z0-9]+", s) if t in SIZE_TOKENS}


def _is_duplicate(a: str, b: str) -> bool:
    """True only if the names are near-identical AND share the same numbers and sizes."""
    na, nb = _normalize_name(a), _normalize_name(b)
    if _similar(na, nb) <= 0.85:
        return False
    if set(re.findall(QUANTITY_RE, na)) != set(re.findall(QUANTITY_RE, nb)):
        return False
    return _sizes(na) == _sizes(nb)


def parse_price(s) -> float | None:
    if s is None:
        return None
    s = re.sub(r"[^\d.,]", "", str(s))
    if not re.search(r"\d", s):
        return None
    if "." in s and "," in s:
        dec = "." if s.rfind(".") > s.rfind(",") else ","
        thousands = "," if dec == "." else "."
        s = s.replace(thousands, "").replace(dec, ".")
    elif "." in s or "," in s:
        sep = "." if "." in s else ","
        after_last = s.rsplit(sep, 1)[1]
        if len(after_last) == 3:
            s = s.replace(sep, "")
        else:
            head, tail = s.rsplit(sep, 1)
            s = head.replace(sep, "") + "." + tail
    try:
        return round(float(s), 2)
    except ValueError:
        return None


def _drop_repeated_headers(rows: list[list[str]]) -> list[list[str]]:
    """Multi-page PDFs often repeat the header row on every page."""
    if not rows:
        return rows
    key = lambda r: [c.strip().lower() for c in r]
    header = key(rows[0])
    return [rows[0]] + [r for r in rows[1:] if key(r) != header]


def load_file(path: str) -> pd.DataFrame:
    p = Path(path)
    suffix = p.suffix.lower()
    if suffix == ".pdf":
        import pdfplumber

        rows = []
        with pdfplumber.open(p) as pdf:
            for page in pdf.pages:
                tables = page.extract_tables()
                for table in tables:
                    for row in table:
                        rows.append([c.strip() if c else "" for c in row])
        if not rows:
            sys.exit(f"No tables found in {path}")
        rows = _drop_repeated_headers(rows)
        return pd.DataFrame(rows[1:], columns=rows[0])
    elif suffix in (".xls", ".xlsx"):
        return pd.read_excel(p, dtype=str)
    elif suffix in (".csv", ".tsv"):
        sep = "\t" if suffix == ".tsv" else ","
        return pd.read_csv(p, sep=sep, dtype=str)
    else:
        sys.exit(f"Unsupported format: {p.suffix}")


def normalize_column(name: str) -> str:
    name = name.lower().strip().rstrip(".:;$#")
    name = re.sub(r"[ _\-]+", "_", name)
    mapping = {
        r"precio|price|\$|cost": "price",
        r"stock|inventario|qty|cantidad": "stock",
        r"sku|code|codigo|id_producto": "sku",
        r"nombre|name|producto|product|title|descripcion": "name",
        r"marca|brand": "brand",
        r"categoria|category": "category",
    }
    for pattern, replacement in mapping.items():
        if re.fullmatch(pattern, name):
            return replacement
    return name


def dedupe(df: pd.DataFrame) -> pd.DataFrame:
    # Exact SKU first (empty SKUs are never treated as duplicates)
    if "sku" in df.columns:
        sku = df["sku"].fillna("").astype(str).str.strip()
        df = df[~(sku.ne("") & sku.duplicated())]
    # Then fuzzy match on name, keeping size/volume variants
    if "name" in df.columns:
        seen, keep = [], []
        for n in df["name"].fillna("").astype(str):
            if any(_is_duplicate(n, s) for s in seen):
                keep.append(False)
            else:
                seen.append(n)
                keep.append(True)
        df = df[keep]
    return df.reset_index(drop=True)


def clean(df: pd.DataFrame) -> pd.DataFrame:
    # Drop fully empty rows/cols
    df = df.dropna(how="all").dropna(axis=1, how="all").copy()
    # Normalize column names
    df.columns = [normalize_column(c) for c in df.columns]
    # Drop duplicate columns
    df = df.loc[:, ~df.columns.duplicated()].copy()
    # Normalize price column
    if "price" in df.columns:
        df["price"] = df["price"].map(parse_price).astype(float)
        bad = int(df["price"].isna().sum())
        if bad:
            print(f"Warning: {bad} rows had an unreadable price, left empty")
    return dedupe(df)


def to_csv(df: pd.DataFrame, path=None) -> str | None:
    """Write the CSV (or return it as text). Price is the only float column."""
    return df.to_csv(path, index=False, float_format="%.2f")


def main():
    parser = argparse.ArgumentParser(description="Extract & clean data from PDF/Excel/CSV")
    parser.add_argument("input", help="Path to a PDF, Excel, CSV or TSV file")
    parser.add_argument("--output", "-o", default=None, help="Output CSV path (default: output/<input>_clean.csv)")
    parser.add_argument("--sheets", action="store_true", help="Push to Google Sheets")
    args = parser.parse_args()

    warnings.filterwarnings("ignore", module="openpyxl")

    df = load_file(args.input)
    df = clean(df)

    if args.output:
        out_path = Path(args.output)
    else:
        stem = Path(args.input).stem
        out_path = Path("output") / f"{stem}_clean.csv"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    to_csv(df, out_path)
    print(f"✓ Cleaned {len(df)} rows → {out_path}")

    if args.sheets:
        try:
            import gspread
            from google.auth.exceptions import DefaultCredentialsError

            gc = gspread.service_account()
            sh = gc.open(input("Google Sheets name: "))
            sh.sheet1.clear()
            sh.sheet1.update([df.columns.tolist()] + df.fillna("").values.tolist())
            print(f"✓ Pushed to Google Sheets: {sh.title}")
        except ImportError:
            sys.exit("Install gspread: pip install gspread")
        except (DefaultCredentialsError, FileNotFoundError):
            sys.exit("Set up Google service account: https://docs.gspread.org/")


if __name__ == "__main__":
    main()
