CREATE TABLE IF NOT EXISTS restaurants (
    business_id text PRIMARY KEY,
    name text NOT NULL,
    address text,
    postal_code text,
    latitude double precision NOT NULL,
    longitude double precision NOT NULL,
    stars numeric(2, 1) NOT NULL CHECK (stars BETWEEN 1 AND 5),
    is_open boolean NOT NULL,
    categories text[] NOT NULL,
    price_level smallint CHECK (price_level BETWEEN 1 AND 4),
    noise_level text CHECK (noise_level IN ('quiet', 'average', 'loud')),
    alcohol text CHECK (alcohol IN ('none', 'beer_and_wine', 'full_bar')),
    outdoor_seating boolean,
    takes_reservations boolean,
    good_for_groups boolean,
    good_for_kids boolean,
    dogs_allowed boolean,
    ambience jsonb
);

CREATE TABLE IF NOT EXISTS reviews (
    review_id text PRIMARY KEY,
    business_id text NOT NULL REFERENCES restaurants (business_id),
    stars smallint NOT NULL CHECK (stars BETWEEN 1 AND 5),
    reviewed_at timestamp NOT NULL,
    body text NOT NULL
);

CREATE INDEX IF NOT EXISTS reviews_business_id_idx ON reviews (business_id);
