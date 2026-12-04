# Car Compass

Car Compass is a Streamlit car-finder prototype for India. It filters a local CSV catalog, shows matching cars, compares selected cars, and ranks them with a weighted radar chart. The catalog works offline; its facts and prices do not refresh automatically.

## What it does

- Filters the included car catalog by fuel type, seats, body style, budget, and selected registration city
- Shows up to 20 matches and lets you compare cars
- Displays available car photos from the local `images/` folder
- Compares specifications and generates a weighted ranking

## Run on a Mac

From this project folder, open Terminal and run:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
```

Open the local address printed by Streamlit, usually `http://localhost:8501`.

## Car photos

The app first looks for `images/<car_id>.jpg`, then uses the image URL in the CSV, then tries Wikimedia Commons, and finally shows the placeholder. This project includes 248 local JPGs for the supplied catalog, all normalized to 630 × 420 pixels. The `images/image_credits.csv` file records available image source and license information; check each source's terms before publishing or redistributing photos.

## Catalog and prices

`indian_cars_catalog.csv` is the app's data source. It contains 254 car rows. The local images cover 248 of those IDs; cars without a local image use the app's fallback. On-road amounts come from the CSV and are not recalculated for the city selected in the survey. Verify the current variant, specifications, and final local dealer quote before buying.

You can update the catalog with the columns in `vehicle_catalog_template.csv`. Keep source and date details with every value, and leave unknown fields blank.

## Scoring notes

Each selected metric is rescaled across the chosen cars. A score of 10 means better within that selected group; for price and running cost, lower values score higher. Relative scores are not crash-test ratings or guaranteed real-world performance. The weighted ranking is calculated by the app.

## Project files

- `app.py` — survey, catalog filtering, local photo display, comparison, and ranking
- `indian_cars_catalog.csv` — local India car catalog
- `images, images2, images3` — car-ID-named JPGs, source credits, and photo notes
- `vehicle_catalog_template.csv` — import-format guide
- `car_placeholder.svg` — fallback when no photo is available
- `requirements.txt` — Python dependencies
- `.streamlit/config.toml` — Streamlit theme
