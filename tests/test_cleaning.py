import pytest

from forkcast.features.cleaning import (
    parse_bool,
    parse_category,
    parse_dict,
    parse_noise,
    parse_price,
)

ALL_PARSERS = [parse_bool, parse_category, parse_price, parse_noise, parse_dict]


@pytest.mark.parametrize("parser", ALL_PARSERS)
@pytest.mark.parametrize("raw", [None, "None"])
def test_missing_values_become_none(parser, raw):
    assert parser(raw) is None


@pytest.mark.parametrize(("raw", "expected"), [("True", True), ("False", False)])
def test_parse_bool(raw, expected):
    assert parse_bool(raw) is expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("u'full_bar'", "full_bar"),
        ("'full_bar'", "full_bar"),
        ("u'none'", "none"),
        ("'none'", "none"),
    ],
)
def test_parse_category(raw, expected):
    assert parse_category(raw) == expected


@pytest.mark.parametrize(("raw", "expected"), [("1", 1), ("2", 2), ("3", 3), ("4", 3)])
def test_parse_price_merges_top_two_levels(raw, expected):
    assert parse_price(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("u'quiet'", "quiet"),
        ("'average'", "average"),
        ("u'loud'", "loud"),
        ("'very_loud'", "loud"),
    ],
)
def test_parse_noise_merges_loud_levels(raw, expected):
    assert parse_noise(raw) == expected


def test_parse_dict_keeps_true_false_and_unknown():
    raw = "{'romantic': False, 'casual': True, 'trendy': None}"
    assert parse_dict(raw) == {"romantic": False, "casual": True, "trendy": None}


@pytest.mark.parametrize(
    ("parser", "raw"),
    [
        (parse_bool, "yes"),
        (parse_bool, "true"),
        (parse_category, "full_bar"),
        (parse_price, "5"),
        (parse_noise, "'deafening'"),
        (parse_dict, "open('secrets.txt')"),
    ],
)
def test_unexpected_values_raise(parser, raw):
    with pytest.raises(ValueError):
        parser(raw)


def test_parse_dict_rejects_other_literals():
    with pytest.raises(TypeError):
        parse_dict("['romantic']")
