![tests](https://github.com/mauricio-cardozo/document-to-sheet-extractor/actions/workflows/tests.yml/badge.svg)

# Document-to-Sheet Extractor

**Stop manually retyping supplier PDFs and Excel files into your spreadsheets.**

If you run an e-commerce store, you know the drill: your supplier sends a price list as a PDF, or an Excel with columns in a random order, inconsistent names, and duplicate rows. You spend an hour reformatting it before you can even use it.

This tool takes that mess and outputs clean, structured data — ready to import into your store or Google Sheets.

**[Try it in your browser](https://mauricio-cardozo.github.io/document-to-sheet-extractor/)**: no install, and your file is never uploaded.

## Before → After

![Document-to-Sheet Extractor](screenshots/before-after.png)

**Output:** clean CSV with standardized names, prices, and no duplicates.

## Quick start

```bash
# 1. Install
pip install -r requirements.txt

# 2. Run on any PDF, Excel or CSV
python extract.py sample_data/supplier_list.csv
# or: python extract.py your_supplier_list.pdf -o clean.csv

# 3. Get your clean CSV
```

Your output lands in `output/` as a CSV ready to open in Excel, import to Shopify/WooCommerce, or push to Google Sheets.

## Example run

![Terminal output](screenshots/terminal-output.png)

## Features

- **PDF, Excel and CSV/TSV input** — detects format automatically
- **Fuzzy dedup** — catches duplicates even when names differ slightly ("Cama Perro Grande" / "Cama Perro GRANDE"), and dedups by exact SKU when there is one
- **Keeps real variants** — "Collar Talle S" and "Collar Talle M", or "Comedero 5L" and "Comedero 10L", are different products and are never merged. The same goes for another color, model or SKU
- **Price parsing** — understands `$8000`, `8.540`, `12.50`, `1.500,00` and `1,234.56`; unreadable prices are left empty (never turned into 0) and reported
- **Column normalization** — maps "precio", "PRECIO", "$" to a standard format
- **Multi-page PDFs** — header rows repeated on every page are removed
- **Google Sheets export** — optional, one flag away

## Example

```bash
python extract.py sample_data/supplier_list.csv --sheets
# → asks for the Google Sheets name → pushes clean data there
```

## How it works

pdfplumber extracts tables from PDF → pandas normalizes columns and prices → fuzzy matching (difflib) catches duplicates while keeping sizes, colors and models apart → clean CSV/Sheets out. Full tech details in the code.

---

**Tech stack:** Python · pdfplumber · openpyxl · pandas · gspread

## Web demo

`web/` runs the same `extract.py` in the browser with [Pyodide](https://pyodide.org), so there is no server. To run it locally:

```bash
mkdir -p _site && cp -r web/. extract.py _site/
python -m http.server -d _site
```

## Running tests

```bash
pip install -r requirements-dev.txt && pytest
```

## License

MIT — see [LICENSE](LICENSE).
