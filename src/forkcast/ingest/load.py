import os
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import polars as pl
import psycopg
from dotenv import load_dotenv
from psycopg import sql
from psycopg.types.json import Jsonb

from forkcast.features.cleaning import (
    parse_bool,
    parse_category,
    parse_dict,
    parse_noise,
    parse_price,
)

RAW_DIR = Path("data/raw")
BUSINESS_FILE = RAW_DIR / "yelp_academic_dataset_business.json"
REVIEW_FILE = RAW_DIR / "yelp_academic_dataset_review.json"
SCHEMA_FILE = Path(__file__).with_name("schema.sql")
CITY = "Philadelphia"

Row = dict[str, Any]


def restaurant_row(business: Row) -> Row:
    attributes = business["attributes"] or {}
    ambience = parse_dict(attributes.get("Ambience"))
    return {
        "business_id": business["business_id"],
        "name": business["name"],
        "address": business["address"] or None,
        "postal_code": business["postal_code"] or None,
        "latitude": business["latitude"],
        "longitude": business["longitude"],
        "stars": business["stars"],
        "is_open": business["is_open"] == 1,
        "categories": business["categories"].split(", "),
        "price_level": parse_price(attributes.get("RestaurantsPriceRange2")),
        "noise_level": parse_noise(attributes.get("NoiseLevel")),
        "alcohol": parse_category(attributes.get("Alcohol")),
        "outdoor_seating": parse_bool(attributes.get("OutdoorSeating")),
        "takes_reservations": parse_bool(attributes.get("RestaurantsReservations")),
        "good_for_groups": parse_bool(attributes.get("RestaurantsGoodForGroups")),
        "good_for_kids": parse_bool(attributes.get("GoodForKids")),
        "dogs_allowed": parse_bool(attributes.get("DogsAllowed")),
        "ambience": None if ambience is None else Jsonb(ambience),
    }


def read_restaurants() -> pl.DataFrame:
    return pl.read_ndjson(BUSINESS_FILE, infer_schema_length=None).filter(
        pl.col("categories").str.contains("Restaurants") & (pl.col("city") == CITY)
    )


def read_reviews(restaurants: pl.DataFrame) -> pl.DataFrame:
    return (
        pl.scan_ndjson(REVIEW_FILE)
        .join(restaurants.lazy().select("business_id"), on="business_id", how="semi")
        .select(
            "review_id",
            "business_id",
            pl.col("stars").cast(pl.Int16),
            pl.col("date").str.to_datetime().alias("reviewed_at"),
            pl.col("text").alias("body"),
        )
        .collect(engine="streaming")
    )


def upsert(conn: psycopg.Connection, table: str, key: str, rows: Iterable[Row]) -> int:
    rows = iter(rows)
    first = next(rows, None)
    if first is None:
        return 0

    columns = list(first)
    names = {
        "target": sql.Identifier(table),
        "staging": sql.Identifier(f"staging_{table}"),
        "key": sql.Identifier(key),
        "columns": sql.SQL(", ").join(map(sql.Identifier, columns)),
        "updates": sql.SQL(", ").join(
            sql.SQL("{0} = EXCLUDED.{0}").format(sql.Identifier(column))
            for column in columns
            if column != key
        ),
    }

    with conn.transaction(), conn.cursor() as cur:
        cur.execute(
            sql.SQL(
                "CREATE TEMP TABLE {staging} (LIKE {target}) ON COMMIT DROP"
            ).format(**names)
        )
        with cur.copy(
            sql.SQL("COPY {staging} ({columns}) FROM STDIN").format(**names)
        ) as copy:
            copy.write_row(list(first.values()))
            for row in rows:
                copy.write_row(list(row.values()))
        cur.execute(
            sql.SQL(
                "INSERT INTO {target} ({columns}) SELECT {columns} FROM {staging} "
                "ON CONFLICT ({key}) DO UPDATE SET {updates}"
            ).format(**names)
        )
        return cur.rowcount


def main() -> None:
    load_dotenv()
    restaurants = read_restaurants()
    reviews = read_reviews(restaurants)

    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        conn.execute(SCHEMA_FILE.read_text())
        n_restaurants = upsert(
            conn,
            "restaurants",
            "business_id",
            map(restaurant_row, restaurants.iter_rows(named=True)),
        )
        n_reviews = upsert(conn, "reviews", "review_id", reviews.iter_rows(named=True))

    print(f"Loaded {n_restaurants:,} restaurants and {n_reviews:,} reviews")


if __name__ == "__main__":
    main()
