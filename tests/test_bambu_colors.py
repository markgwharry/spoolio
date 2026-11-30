import re

import pytest

from bambu_colors import BAMBU_COLOR_NAMES, bambu_color_name, normalize_bambu_variant_id
from hardware_tags import tag_suggestions


@pytest.mark.parametrize(
    "variant_id, name",
    [
        ("A00-W1", "Jade White"),
        ("A00-W01", "Jade White"),  # the same colour, as older tags write it
        (" a00-w1 ", "Jade White"),
        ("A00-G6", "Bambu Green"),
        ("A00-K0", "Black"),
        ("A00-Y2", "Sunflower Yellow"),
    ],
)
def test_variant_code_gives_the_product_colour_name(variant_id, name):
    assert bambu_color_name(variant_id) == name


@pytest.mark.parametrize("variant_id", [None, 123, "", "A00", "Z99-Q9", "not a code"])
def test_unknown_or_malformed_codes_have_no_name(variant_id):
    assert bambu_color_name(variant_id) is None


def test_codes_seen_on_two_colours_are_not_guessed():
    # The source library has A00-A0 scans for both Orange and Pink.
    assert bambu_color_name("A00-A0") is None


def test_table_keys_are_normalised_and_names_fit_the_colour_column():
    assert len(BAMBU_COLOR_NAMES) > 200
    for code, name in BAMBU_COLOR_NAMES.items():
        assert normalize_bambu_variant_id(code) == code
        assert re.fullmatch(r"[A-Z]\d{2}-[A-Z]+\d+", code)
        assert name == name.strip() and 0 < len(name) <= 50


def test_suggestions_prefer_the_product_name_over_the_nearest_basic_colour():
    tag = {"format": "bambu", "variant_id": "A00-W01", "color_hex": "#FFFFFF"}
    suggestions = tag_suggestions(tag)
    assert suggestions["color"] == "Jade White"
    assert suggestions["color_source"] == "bambu_variant"


def test_suggestions_fall_back_to_the_basic_colour():
    unknown = tag_suggestions({"format": "bambu", "variant_id": "Z99-Q9", "color_hex": "#FFFFFF"})
    assert unknown["color"] == "white"
    assert unknown["color_source"] == "nearest_basic"

    # Another vendor's tag must not be read against Bambu Lab's codes.
    other = tag_suggestions({"format": "other", "variant_id": "A00-W1", "color_hex": "#000000"})
    assert other["color"] == "black"
    assert other["color_source"] == "nearest_basic"

    assert "color" not in tag_suggestions({"format": "bambu", "variant_id": "Z99-Q9"})
