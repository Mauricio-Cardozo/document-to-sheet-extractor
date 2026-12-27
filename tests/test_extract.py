import pandas as pd
import pytest

import extract


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("$8000", 8000),
        ("8.540", 8540),
        ("12.50", 12.5),
        ("1.500,00", 1500),
        ("1,234.56", 1234.56),
        ("N/A", None),
        ("", None),
    ],
)
def test_parse_price(raw, expected):
    assert extract.parse_price(raw) == expected


@pytest.mark.parametrize("raw, expected", [("PRECIO", "price"), ("Producto", "name"), ("SKU", "sku")])
def test_normalize_column(raw, expected):
    assert extract.normalize_column(raw) == expected


def test_dedup_removes_real_duplicates_and_keeps_variants():
    names = [
        "Cama Perro Grande",
        "Cama Perro GRANDE",
        "Collar Perro Talle S",
        "Collar Perro Talle M",
        "Comedero 5L",
        "Comedero 10L",
    ]
    out = extract.dedupe(pd.DataFrame({"name": names}))
    assert out["name"].tolist() == [
        "Cama Perro Grande",
        "Collar Perro Talle S",
        "Collar Perro Talle M",
        "Comedero 5L",
        "Comedero 10L",
    ]


def test_dedup_unifies_units():
    assert extract._is_duplicate("Comedero 5 Litros", "Comedero 5L")
    assert not extract._is_duplicate("Alimento 500 gr", "Alimento 500 kg")


@pytest.mark.parametrize("a, b", [
    ("Stainless Steel Dog Bowl Red", "Stainless Steel Dog Bowl Blue"),
    ("Wireless Mouse", "Wireless Mouse Pad"),
])
def test_other_colors_and_models_are_not_duplicates(a, b):
    assert not extract._is_duplicate(a, b)


def test_typos_and_plurals_are_duplicates():
    assert extract._is_duplicate("Strawberry Jam", "STRAWBERY jam")
    assert extract._is_duplicate("Dog Bowl Red", "Dog Bowls Red")


def test_dedup_by_sku_ignores_empty():
    df = pd.DataFrame({
        "name": ["Guante Quita Pelos", "Guante Mascotas", "Pelota", "Hueso"],
        "sku": ["G-1", "G-1", "", ""],
    })
    out = extract.dedupe(df)
    assert out["name"].tolist() == ["Guante Quita Pelos", "Pelota", "Hueso"]


def test_same_name_with_another_sku_is_kept():
    df = pd.DataFrame({"name": ["Lamp", "Lamp", "Lamp"], "sku": ["L-1", "L-2", ""]})
    assert extract.dedupe(df)["sku"].tolist() == ["L-1", "L-2"]


def test_clean_price_column_is_float_with_empty_for_unreadable(capsys):
    df = pd.DataFrame({"Producto": ["A", "B"], "PRECIO": ["12.50", "N/A"]})
    out = extract.clean(df)
    assert out["price"].dtype == float
    assert out["price"].iloc[0] == 12.5
    assert pd.isna(out["price"].iloc[1])
    assert "1 rows had an unreadable price" in capsys.readouterr().out


def test_drop_repeated_headers():
    rows = [["Producto", "Precio"], ["A", "1"], ["Producto", "Precio"], ["B", "2"]]
    assert extract._drop_repeated_headers(rows) == [["Producto", "Precio"], ["A", "1"], ["B", "2"]]


@pytest.mark.parametrize("name, sep", [("list.csv", ","), ("list.tsv", "\t")])
def test_load_file_csv_and_tsv(tmp_path, name, sep):
    path = tmp_path / name
    path.write_text(sep.join(["Producto", "PRECIO"]) + "\n" + sep.join(["Cama", "1500"]) + "\n")
    df = extract.load_file(str(path))
    assert list(df.columns) == ["Producto", "PRECIO"]
    assert df.iloc[0].tolist() == ["Cama", "1500"]


def test_csv_prices_have_two_decimals_and_other_columns_are_untouched():
    df = pd.DataFrame({"Producto": ["A", "B", "C"], "PRECIO": ["$8000", "6.5", "N/A"], "Stock": ["3", "1.5", "2"]})
    assert extract.to_csv(extract.clean(df)) == "name,price,stock\nA,8000.00,3\nB,6.50,1.5\nC,,2\n"
