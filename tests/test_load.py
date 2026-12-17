import pytest

from forkcast.ingest.load import restaurant_row

ATTRIBUTE_COLUMNS = [
    "price_level",
    "noise_level",
    "alcohol",
    "outdoor_seating",
    "takes_reservations",
    "good_for_groups",
    "good_for_kids",
    "dogs_allowed",
    "ambience",
]


@pytest.fixture
def business():
    return {
        "business_id": "abc",
        "name": "Test Kitchen",
        "address": "1 Main St",
        "postal_code": "19107",
        "latitude": 39.95,
        "longitude": -75.16,
        "stars": 4.5,
        "is_open": 1,
        "categories": "Restaurants, Vegan, Bars",
        "attributes": {
            "RestaurantsPriceRange2": "4",
            "NoiseLevel": "u'very_loud'",
            "Alcohol": "u'none'",
            "OutdoorSeating": "False",
            "DogsAllowed": "None",
            "Ambience": "{'romantic': True, 'casual': None}",
        },
    }


def test_attributes_are_cleaned(business):
    row = restaurant_row(business)
    assert row["price_level"] == 4
    assert row["noise_level"] == "loud"
    assert row["alcohol"] == "none"
    assert row["outdoor_seating"] is False
    assert row["dogs_allowed"] is None
    assert row["good_for_kids"] is None
    assert row["ambience"].obj == {"romantic": True, "casual": None}


def test_categories_become_a_list(business):
    assert restaurant_row(business)["categories"] == ["Restaurants", "Vegan", "Bars"]


@pytest.mark.parametrize(("raw", "expected"), [(1, True), (0, False)])
def test_is_open_becomes_a_boolean(business, raw, expected):
    business["is_open"] = raw
    assert restaurant_row(business)["is_open"] is expected


def test_missing_attributes_are_all_unknown(business):
    business["attributes"] = None
    row = restaurant_row(business)
    assert all(row[column] is None for column in ATTRIBUTE_COLUMNS)


def test_blank_address_becomes_none(business):
    business["address"] = ""
    assert restaurant_row(business)["address"] is None
