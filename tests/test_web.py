import json
import sys
from pathlib import Path

import pytest

WEB = Path(__file__).parent.parent / "web"
sys.path.insert(0, str(WEB))

import bridge  # noqa: E402


def test_sample_result_matches_the_tool():
    """The page shows this file before Python loads, so it must stay in sync."""
    saved = json.loads((WEB / "samples" / "supplier_list.json").read_text(encoding="utf-8"))
    assert json.loads(bridge.process_json(str(WEB / "samples" / "supplier_list.csv"))) == saved


def test_explains_removed_rows(tmp_path):
    f = tmp_path / "list.csv"
    f.write_text("Producto,SKU,Precio\nBowl 5L,A1,10\nOther,A1,10\nBowl 5l,,10\nBowl 10L,,abc\n")
    result = bridge.process(str(f))
    assert result["removed"] == {1: "same SKU as row 1", 2: "same product as row 1"}
    assert result["unreadable_prices"] == 1
    assert "_row" not in result["csv"]
    assert [row[2] for row in result["clean"]["rows"]] == ["10.00", ""]
    assert "Bowl 5L,A1,10.00\n" in result["csv"]


def test_pdf_sample_drops_the_repeated_header():
    result = bridge.process(str(WEB / "samples" / "supplier_list.pdf"))
    assert result["raw"]["columns"] == ["Product", "Code", "Price", "Stock"]
    assert all(row[0] != "Product" for row in result["raw"]["rows"])
    assert result["removed"]


def test_limits_rows(tmp_path):
    f = tmp_path / "list.csv"
    f.write_text("sku\n" + "\n".join(f"A{i}" for i in range(12)))
    result = bridge.process(str(f), limit=5)
    assert (result["total"], len(result["raw"]["rows"])) == (12, 5)


def test_unsupported_file_is_a_readable_error(tmp_path):
    f = tmp_path / "list.docx"
    f.write_text("x")
    with pytest.raises(ValueError, match="Unsupported format"):
        bridge.process(str(f))
