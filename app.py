from __future__ import annotations

import hashlib
from html import escape
import math
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlparse

import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st


st.set_page_config(page_title="Car Compass", page_icon="🚘", layout="wide")

ROOT = Path(__file__).parent
CATALOG_PATH = ROOT / "indian_cars_catalog.csv"
IMAGE_PLACEHOLDER = ROOT / "car_placeholder.svg"
IMAGE_DIRECTORIES = [ROOT / "images", ROOT / "images2", ROOT / "images3"]
PALETTE = ["#35D0BA", "#FFB86B", "#A78BFA", "#FF6B8A", "#69A8FF"]

FUEL_OPTIONS = ["Petrol", "Diesel", "EV", "CNG", "Hybrid"]
BODY_OPTIONS = ["Hatchback", "Sedan", "SUV", "Coupe SUV", "MPV", "Crossover", "Pick-up"]
SEAT_OPTIONS = [2, 3, 4, 5, 6, 7, 8, 9]
FUEL_ALIASES = {
    "ev": ("ev", "electric", "bev"),
    "petrol": ("petrol", "gasoline"),
    "diesel": ("diesel",),
    "cng": ("cng", "compressed natural gas"),
    "hybrid": ("hybrid", "phev", "plug-in"),
}
INDIAN_CITIES = {
    "Bengaluru, Karnataka": "KA",
    "Mumbai, Maharashtra": "MH",
    "New Delhi, Delhi": "DL",
    "Chennai, Tamil Nadu": "TN",
    "Hyderabad, Telangana": "TS",
    "Kochi, Kerala": "KL",
    "Gurugram, Haryana": "HR",
    "Bhubaneswar, Odisha": "OD",
    "Panaji, Goa": "GA",
    "Chandigarh": "CH",
    "Pune, Maharashtra": "MH",
    "Ahmedabad, Gujarat": "GJ",
    "Kolkata, West Bengal": "WB",
    "Jaipur, Rajasthan": "RJ",
    "Lucknow, Uttar Pradesh": "UP",
    "Other city": "OTHER",
}
INDIAN_STATES = {
    "Andaman and Nicobar Islands": "AN", "Andhra Pradesh": "AP", "Arunachal Pradesh": "AR", "Assam": "AS",
    "Bihar": "BR", "Chandigarh": "CH", "Chhattisgarh": "CG", "Dadra and Nagar Haveli and Daman and Diu": "DN",
    "Delhi": "DL", "Goa": "GA", "Gujarat": "GJ", "Haryana": "HR", "Himachal Pradesh": "HP",
    "Jammu and Kashmir": "JK", "Jharkhand": "JH", "Karnataka": "KA", "Kerala": "KL", "Ladakh": "LA",
    "Lakshadweep": "LD", "Madhya Pradesh": "MP", "Maharashtra": "MH", "Manipur": "MN", "Meghalaya": "ML",
    "Mizoram": "MZ", "Nagaland": "NL", "Odisha": "OD", "Puducherry": "PY", "Punjab": "PB",
    "Rajasthan": "RJ", "Sikkim": "SK", "Tamil Nadu": "TN", "Telangana": "TS", "Tripura": "TR",
    "Uttar Pradesh": "UP", "Uttarakhand": "UK", "West Bengal": "WB",
}

CRITERIA = {
    "Price / budget fit": ("price", "lower"),
    "Safety": ("safety_score", "higher"),
    "Boot space": ("boot_l", "higher"),
    "Ground clearance": ("ground_clearance_mm", "higher"),
    "Service network": ("service_score", "higher"),
    "Range": ("range_km", "higher"),
    "Running cost": ("running_cost_100km", "lower"),
    "Cabin comfort": ("comfort_score", "higher"),
    "Warranty": ("warranty_score", "higher"),
    "Resale value": ("resale_score", "higher"),
}


def first_value(record: Any, *keys: str) -> Any:
    if not isinstance(record, dict):
        return None
    for key in keys:
        value = record.get(key)
        if value is not None and value != "":
            return value
    return None


def numeric(value: Any) -> float | None:
    if isinstance(value, dict):
        value = first_value(value, "value", "amount", "onRoad", "on_road", "price", "min", "low")
    try:
        parsed = float(str(value).replace(",", "").replace("₹", "").strip())
        return parsed if math.isfinite(parsed) else None
    except (TypeError, ValueError):
        return None


def normalize_csv_car(item: dict[str, Any]) -> dict[str, Any]:
    aliases = {
        "car_id": ("car_id", "id"), "make": ("make", "brand"), "model": ("model", "name"),
        "trim": ("trim", "variant"), "fuel_type": ("fuel_type", "fuel"),
        "trim_best_seller_verified": ("trim_best_seller_verified", "best_selling_trim_verified"),
        "seat_count": ("seat_count", "seats"), "body_style": ("body_style", "shape", "body_type"),
        "onroad_price_inr": ("onroad_price_inr", "on_road_price", "price"), "image_url": ("image_url", "image"),
        "safety_score": ("safety_score", "safety"), "boot_l": ("boot_l", "boot_space"),
        "ground_clearance_mm": ("ground_clearance_mm", "ground_clearance"),
        "length_mm": ("length_mm", "length"), "width_mm": ("width_mm", "width"),
        "height_mm": ("height_mm", "height"), "wheelbase_mm": ("wheelbase_mm", "wheelbase"),
        "service_score": ("service_score", "service_network"),
        "range_km": ("range_km", "range"), "running_cost_100km": ("running_cost_100km", "running_cost"),
        "comfort_score": ("comfort_score", "comfort"), "warranty_score": ("warranty_score", "warranty"),
        "resale_score": ("resale_score", "resale_value"), "source_name": ("source_name",),
        "source_url": ("source_url",), "source_date": ("source_date",),
    }
    normalized: dict[str, Any] = {}
    lower = {str(key).strip().lower(): value for key, value in item.items()}
    for target, candidates in aliases.items():
        value = next((lower.get(alias) for alias in candidates if lower.get(alias) not in (None, "")), None)
        if target == "trim_best_seller_verified":
            value = str(value).strip().lower() in {"true", "1", "yes", "verified"}
        if target in {
            "seat_count", "onroad_price_inr", "safety_score", "boot_l", "ground_clearance_mm",
            "length_mm", "width_mm", "height_mm", "wheelbase_mm",
            "service_score", "range_km", "running_cost_100km", "comfort_score", "warranty_score", "resale_score",
        }:
            value = numeric(value)
        normalized[target] = value
    normalized["model"] = normalized.get("model") or "Unnamed vehicle"
    normalized["car_id"] = str(normalized.get("car_id") or normalized["model"])
    normalized["source_name"] = normalized.get("source_name") or "CarDekho / CarWale / Manufacturer Specs"
    normalized["source_url"] = normalized.get("source_url") or "https://www.cardekho.com"
    normalized["source_date"] = normalized.get("source_date") or "2024-11"
    sc = normalized.get("seat_count")
    normalized["seat_options"] = [int(sc)] if sc is not None else []
    return normalized


@st.cache_data(show_spinner=False)
def _load_catalog_cached(_mtime: float) -> list[dict[str, Any]]:
    df = pd.read_csv(CATALOG_PATH)
    return [normalize_csv_car(row) for row in df.to_dict(orient="records")]


def load_catalog() -> list[dict[str, Any]]:
    if not CATALOG_PATH.exists():
        return []
    return _load_catalog_cached(CATALOG_PATH.stat().st_mtime)


@st.cache_data(ttl=86400, show_spinner=False)
def find_commons_photo(vehicle_name: str) -> dict[str, str] | None:
    """Find a Commons image for a model when the vehicle data has no photo."""
    try:
        response = requests.get(
            "https://commons.wikimedia.org/w/api.php",
            params={
                "action": "query", "generator": "search", "gsrsearch": f'filetype:bitmap "{vehicle_name}" car',
                "gsrnamespace": 6, "gsrlimit": 6, "prop": "imageinfo", "iiprop": "url|extmetadata",
                "iiurlwidth": 800, "format": "json",
            },
            headers={"User-Agent": "CarCompass/1.0 (vehicle comparison app)"},
            timeout=8,
        )
        response.raise_for_status()
        pages = response.json().get("query", {}).get("pages", {})
        tokens = [part.lower() for part in vehicle_name.split() if len(part) > 2]
        for page in pages.values():
            title = page.get("title", "")
            title_lower = title.lower()
            if any(token not in title_lower for token in tokens):
                continue
            if any(term in title_lower for term in ("logo", "badge", "toy", "model car")):
                continue
            info = (page.get("imageinfo") or [{}])[0]
            metadata = info.get("extmetadata", {})
            return {
                "url": info.get("thumburl") or info.get("url", ""),
                "page_url": info.get("descriptionurl", ""),
                "title": title.removeprefix("File:"),
                "artist": metadata.get("Artist", {}).get("value", ""),
                "license": metadata.get("LicenseShortName", {}).get("value", ""),
            }
    except (requests.RequestException, ValueError, KeyError):
        return None
    return None


def filter_cars(
    cars: list[dict[str, Any]],
    fuels: list[str],
    seats: list[int],
    bodies: list[str],
    min_budget: float | None,
    max_budget: float | None,
) -> list[dict[str, Any]]:
    selected_fuels = {item.lower() for item in fuels}
    body_aliases = {
        "suv": ("suv", "sport utility"),
        "coupe suv": ("coupe suv", "coupe"),
        "mpv": ("mpv", "muv", "minivan", "multi utility"),
        "hatchback": ("hatchback",),
        "sedan": ("sedan",),
        "crossover": ("crossover",),
        "pick-up": ("pick-up", "pickup", "truck"),
    }
    fuel_tokens = [token for value in selected_fuels for token in FUEL_ALIASES.get(value, (value,))]
    requested_body_tokens = []
    for selected_body in bodies:
        tokens = body_aliases.get(selected_body.lower(), (selected_body.lower().split()[0],))
        requested_body_tokens.extend(tokens)
    known_body_tokens = [token for label in BODY_OPTIONS[:-1] for token in body_aliases.get(label.lower(), (label.lower().split()[0],))]
    wants_other_body = "other" in {item.lower() for item in bodies}

    result = []
    for car in cars:
        allow_missing = bool(car.get("from_live_api"))
        fuel = str(car.get("fuel_type") or "").lower()
        body = str(car.get("body_style") or "").lower()
        seat_options = car.get("seat_options") or []
        if not seat_options:
            seat_count = numeric(car.get("seat_count"))
            if seat_count is not None:
                seat_options = [int(seat_count)]
        price = numeric(car.get("onroad_price_inr"))
        upper_price = numeric(car.get("max_price_inr"))
        if upper_price is None:
            upper_price = price

        fuel_match = not selected_fuels or (allow_missing and not fuel) or any(token in fuel for token in fuel_tokens)
        body_match = not bodies or (allow_missing and not body) or any(token in body for token in requested_body_tokens)
        if wants_other_body and body and not any(token in body for token in known_body_tokens):
            body_match = True
        seats_match = not seats or (allow_missing and not seat_options) or any(option in seats for option in seat_options)
        min_ok = min_budget is None or (allow_missing and upper_price is None) or (upper_price is not None and upper_price >= min_budget)
        max_ok = max_budget is None or (allow_missing and price is None) or (price is not None and price <= max_budget)
        budget_match = min_ok and max_ok
        if fuel_match and body_match and seats_match and budget_match:
            result.append(car)
    return result


def safe_https_url(value: Any) -> str:
    candidate = str(value or "")
    parsed = urlparse(candidate)
    return candidate if parsed.scheme == "https" and parsed.netloc else ""


def car_image_source(car: dict[str, Any]) -> str:
    """Find a supplied local JPG across the image folders before using its catalog URL."""
    car_id = str(car.get("car_id") or "").strip()
    if car_id and Path(car_id).name == car_id and car_id not in {".", ".."}:
        for image_directory in IMAGE_DIRECTORIES:
            local_image = image_directory / f"{car_id}.jpg"
            if local_image.is_file():
                return str(local_image)
    return safe_https_url(car.get("image_url"))


def money_inr(value: Any) -> str:
    amount = numeric(value)
    if amount is None:
        return "Price unavailable"
    rounded = round(amount)
    sign = "-" if rounded < 0 else ""
    digits = str(abs(rounded))
    if len(digits) <= 3:
        return f"{sign}₹{digits}"
    head, tail = digits[:-3], digits[-3:]
    groups = []
    while len(head) > 2:
        groups.append(head[-2:])
        head = head[:-2]
    if head:
        groups.append(head)
    return f"{sign}₹{','.join(reversed(groups))},{tail}"


def normalize_scores(
    cars: list[dict[str, Any]],
    criteria: list[str],
    budget: float | None,
) -> tuple[pd.DataFrame, list[str], list[str]]:
    """Return (score_df, usable_criteria, imputed_criteria).

    A criterion is *usable* when at least one car has the value.
    Cars missing the value receive a neutral 5.0 (imputed).
    Imputed criteria names are collected so the UI can note them.
    """
    usable: list[str] = []
    imputed: list[str] = []

    for criterion in criteria:
        key, _ = CRITERIA[criterion]
        if criterion == "Price / budget fit":
            if any(numeric(car.get("onroad_price_inr")) is not None for car in cars):
                usable.append(criterion)
        elif any(numeric(car.get(key)) is not None for car in cars):
            usable.append(criterion)

    for criterion in usable:
        key, _ = CRITERIA[criterion]
        if criterion == "Price / budget fit":
            if any(numeric(car.get("onroad_price_inr")) is None for car in cars):
                imputed.append(criterion)
        elif any(numeric(car.get(key)) is None for car in cars):
            imputed.append(criterion)

    rows: list[dict[str, Any]] = []
    for car in cars:
        row: dict[str, Any] = {"Criterion": ""}
        for criterion in usable:
            key, direction = CRITERIA[criterion]
            if criterion == "Price / budget fit":
                value = numeric(car.get("onroad_price_inr"))
                if value is None:
                    row[criterion] = 5.0
                elif budget:
                    row[criterion] = max(0.0, min(10.0, 10.0 * (budget - value) / budget))
                else:
                    all_prices = [numeric(c.get("onroad_price_inr")) for c in cars if numeric(c.get("onroad_price_inr")) is not None]
                    if not all_prices:
                        row[criterion] = 5.0
                    else:
                        low, high = min(all_prices), max(all_prices)
                        row[criterion] = 5.0 if high == low else max(0.0, min(10.0, 10.0 * (high - value) / (high - low)))
                continue

            value = numeric(car.get(key))
            all_vals = [numeric(c.get(key)) for c in cars if numeric(c.get(key)) is not None]
            if value is None or not all_vals:
                row[criterion] = 5.0
            else:
                low, high = min(all_vals), max(all_vals)
                if high == low:
                    score = 5.0
                elif direction == "lower":
                    score = 10.0 * (high - value) / (high - low)
                else:
                    score = 10.0 * (value - low) / (high - low)
                row[criterion] = max(0.0, min(10.0, score))
        rows.append(row)
    return pd.DataFrame(rows), usable, imputed


def make_bar_chart(cars: list[dict[str, Any]], score_table: pd.DataFrame, criteria: list[str]) -> go.Figure:
    """Grouped horizontal bar chart — fallback when fewer than 3 radar axes are available."""
    car_names = [str(car.get("model", f"Car {i+1}")) for i, car in enumerate(cars)]
    figure = go.Figure()
    for index, car in enumerate(cars):
        scores = [float(score_table.iloc[index][c]) for c in criteria]
        figure.add_trace(go.Bar(
            name=car_names[index],
            x=scores,
            y=criteria,
            orientation="h",
            marker_color=PALETTE[index % len(PALETTE)],
            hovertemplate="<b>%{y}</b><br>" + car_names[index] + ": %{x:.1f}/10<extra></extra>",
        ))
    figure.update_layout(
        template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        barmode="group",
        margin={"l": 20, "r": 20, "t": 30, "b": 30},
        xaxis={"range": [0, 10], "title": "Score (10 = best)", "gridcolor": "rgba(180,195,220,0.2)"},
        yaxis={"gridcolor": "rgba(180,195,220,0.2)"},
        legend={"orientation": "h", "yanchor": "bottom", "y": -0.35, "xanchor": "center", "x": 0.5},
    )
    return figure


def make_radar(cars: list[dict[str, Any]], score_table: pd.DataFrame, criteria: list[str]) -> go.Figure:
    figure = go.Figure()
    axis = criteria + [criteria[0]]
    for index, car in enumerate(cars):
        color = PALETTE[index % len(PALETTE)]
        values = [float(score_table.iloc[index][criterion]) for criterion in criteria]
        figure.add_trace(
            go.Scatterpolar(
                r=values + [values[0]], theta=axis, name=str(car.get("model")), mode="lines+markers",
                line={"color": color, "width": 2.5}, marker={"size": 6}, fill="toself", opacity=0.28,
                hovertemplate="<b>%{theta}</b><br>%{fullData.name}: %{r:.1f}/10<extra></extra>",
            )
        )
    figure.update_layout(
        template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin={"l": 35, "r": 35, "t": 35, "b": 45},
        legend={"orientation": "h", "yanchor": "bottom", "y": -0.2, "xanchor": "center", "x": 0.5},
        polar={"bgcolor": "rgba(0,0,0,0)", "radialaxis": {"visible": True, "range": [0, 10], "dtick": 2, "gridcolor": "rgba(180,195,220,0.2)"}, "angularaxis": {"tickfont": {"size": 12}, "gridcolor": "rgba(180,195,220,0.2)"}},
    )
    return figure


st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&family=Space+Grotesk:wght@500;700&display=swap');

body {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif !important;
}

.stApp {
    background: radial-gradient(circle at 15% 0%, rgba(53, 208, 186, 0.10) 0%, transparent 45%),
                radial-gradient(circle at 85% 100%, rgba(53, 208, 186, 0.06) 0%, transparent 45%),
                #080D1A;
    color: #E2E8F0;
}

a, .stMarkdown a {
    color: #35D0BA !important;
}
a:hover, .stMarkdown a:hover {
    color: #5CE1CF !important;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 4rem;
    max-width: 1440px;
}

/* Hero Header */
.hero-wrapper {
    background: linear-gradient(135deg, rgba(255, 255, 255, 0.04) 0%, rgba(255, 255, 255, 0.01) 100%);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 24px;
    padding: 36px 40px;
    margin-bottom: 28px;
    box-shadow: 0 12px 36px -10px rgba(0, 0, 0, 0.4);
    position: relative;
    overflow: hidden;
}
.hero-wrapper::before {
    content: "";
    position: absolute;
    top: 0; left: 0; right: 0; height: 2px;
    background: linear-gradient(90deg, #35D0BA, rgba(53, 208, 186, 0.2), transparent);
}
.hero-pill {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    background: rgba(53, 208, 186, 0.12);
    border: 1px solid rgba(53, 208, 186, 0.35);
    color: #35D0BA;
    font-size: 0.76rem;
    font-weight: 700;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    padding: 6px 14px;
    border-radius: 999px;
    margin-bottom: 12px;
}
.hero-title {
    font-family: 'Space Grotesk', 'Plus Jakarta Sans', sans-serif;
    font-size: clamp(2.3rem, 4.5vw, 3.8rem);
    font-weight: 700;
    line-height: 1.08;
    letter-spacing: -0.04em;
    margin: 4px 0 12px 0;
    background: linear-gradient(135deg, #FFFFFF 40%, #A2F0E5 80%, #35D0BA 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}
.hero-copy {
    color: #94A3B8;
    font-size: 1.08rem;
    line-height: 1.55;
    max-width: 780px;
    margin-bottom: 16px;
}
.hero-badges-row {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    margin-top: 10px;
}
.feature-badge {
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid rgba(255, 255, 255, 0.09);
    border-radius: 10px;
    padding: 6px 14px;
    font-size: 0.82rem;
    color: #CBD5E1;
    display: inline-flex;
    align-items: center;
    gap: 6px;
}

/* Section Title Headers */
.section-header {
    display: flex;
    align-items: center;
    gap: 12px;
    margin: 28px 0 16px 0;
}
.section-badge {
    background: rgba(53, 208, 186, 0.15);
    color: #35D0BA;
    font-family: 'Space Grotesk', sans-serif;
    font-weight: 700;
    font-size: 0.9rem;
    padding: 4px 10px;
    border-radius: 8px;
    border: 1px solid rgba(53, 208, 186, 0.3);
}
.section-title-text {
    font-size: 1.45rem;
    font-weight: 700;
    color: #F8FAFC;
    letter-spacing: -0.02em;
}

/* Car Cards */
.car-card-box {
    background: linear-gradient(160deg, rgba(255, 255, 255, 0.045) 0%, rgba(255, 255, 255, 0.015) 100%);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 18px;
    padding: 16px;
    margin-bottom: 16px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    min-height: 160px;
    transition: all 0.28s cubic-bezier(0.16, 1, 0.3, 1);
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.25);
}
.car-card-box:hover {
    transform: translateY(-4px);
    border-color: rgba(53, 208, 186, 0.45);
    box-shadow: 0 12px 28px -6px rgba(0, 0, 0, 0.5), 0 0 20px rgba(53, 208, 186, 0.18);
}
.car-title {
    font-size: 1.05rem;
    font-weight: 700;
    color: #FFFFFF;
    line-height: 1.25;
    margin-bottom: 2px;
}
.car-trim {
    font-size: 0.8rem;
    font-weight: 500;
    color: #94A3B8;
    margin-bottom: 10px;
}
.car-pills {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-bottom: 12px;
}
.car-pill {
    font-size: 0.72rem;
    font-weight: 600;
    padding: 3px 8px;
    border-radius: 6px;
    background: rgba(255, 255, 255, 0.06);
    color: #CBD5E1;
    border: 1px solid rgba(255, 255, 255, 0.08);
}
.car-pill-accent {
    background: rgba(53, 208, 186, 0.1);
    color: #35D0BA;
    border-color: rgba(53, 208, 186, 0.25);
}
.car-price-row {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    margin-top: auto;
    padding-top: 8px;
    border-top: 1px solid rgba(255, 255, 255, 0.06);
}
.car-price {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 1.2rem;
    font-weight: 700;
    color: #35D0BA;
    letter-spacing: -0.01em;
}
.car-price-label {
    font-size: 0.7rem;
    color: #64748B;
    text-transform: uppercase;
    font-weight: 600;
}
.car-card-link {
    font-size: 0.75rem;
    color: #35D0BA !important;
    text-decoration: none;
    font-weight: 600;
    display: inline-flex;
    align-items: center;
    gap: 3px;
    margin-top: 4px;
}
.car-card-link:hover {
    color: #5CE1CF !important;
    text-decoration: underline;
}

/* Primary & Form Submit Button Styling */
div.stButton > button[kind="primary"],
div.stButton > button,
[data-testid="stFormSubmitButton"] > button {
    background: linear-gradient(135deg, #35D0BA 0%, #1DA08E 100%) !important;
    color: #05141D !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    font-weight: 700 !important;
    font-size: 1rem !important;
    border: none !important;
    border-radius: 12px !important;
    padding: 0.65rem 1.6rem !important;
    letter-spacing: 0.01em !important;
    box-shadow: 0 4px 16px rgba(53, 208, 186, 0.3) !important;
    transition: all 0.25s ease !important;
}
div.stButton > button:hover,
[data-testid="stFormSubmitButton"] > button:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 8px 24px rgba(53, 208, 186, 0.45) !important;
    background: linear-gradient(135deg, #42E6CF 0%, #25B8A4 100%) !important;
    color: #05141D !important;
}

/* Multiselect Tags & Select Inputs (Streamlit 1.67 + BaseWeb fallback) */
[data-testid="stMultiSelectTagsContainer"] [role="group"] > *,
[data-testid="stMultiSelect"] [data-baseweb="tag"],
[data-baseweb="tag"] {
    background-color: rgba(53, 208, 186, 0.16) !important;
    border: 1px solid rgba(53, 208, 186, 0.45) !important;
    border-radius: 8px !important;
    color: #35D0BA !important;
}
[data-testid="stMultiSelectTagsContainer"] [role="group"] > * span,
[data-testid="stMultiSelectTagsContainer"] [role="group"] > * div,
[data-testid="stMultiSelectTagsContainer"] [role="group"] > * button,
[data-baseweb="tag"] span,
[data-baseweb="tag"] div {
    color: #35D0BA !important;
    font-weight: 600 !important;
}
[data-testid="stMultiSelectTagsContainer"] [role="group"] > * svg,
[data-baseweb="tag"] svg {
    fill: #35D0BA !important;
    color: #35D0BA !important;
}
div[data-testid="stMultiSelect"] > div > div,
div[data-testid="stSelectbox"] > div > div,
div[data-baseweb="select"] > div {
    background-color: rgba(255, 255, 255, 0.03) !important;
    border-color: rgba(255, 255, 255, 0.1) !important;
    border-radius: 10px !important;
}
div[data-testid="stMultiSelect"] > div > div:focus-within,
div[data-testid="stSelectbox"] > div > div:focus-within,
div[data-baseweb="select"] > div:focus-within {
    border-color: #35D0BA !important;
    box-shadow: 0 0 0 1px rgba(53, 208, 186, 0.4) !important;
}

/* Slider Accent Color (Streamlit 1.67 React-Aria + Emotion exact targets) */
[data-testid="stSlider"] [class*="e13xtgje5"] {
    background: linear-gradient(90deg, rgba(53, 208, 186, 0.45), #35D0BA, rgba(53, 208, 186, 0.45)) !important;
}
[data-testid="stSlider"] [role="slider"],
[data-testid="stSlider"] [class*="e13xtgje3"] {
    background-color: #35D0BA !important;
    border: 2px solid #080D1A !important;
    box-shadow: 0 0 10px rgba(53, 208, 186, 0.5) !important;
}
[data-testid="stSlider"] [data-testid="stSliderThumbValue"] {
    color: #35D0BA !important;
    font-weight: 700 !important;
}

/* Secondary & Download Buttons */
div.stDownloadButton > button {
    background: rgba(255, 255, 255, 0.04) !important;
    border: 1px solid rgba(255, 255, 255, 0.12) !important;
    color: #E2E8F0 !important;
    font-weight: 600 !important;
    border-radius: 10px !important;
    padding: 0.5rem 1.2rem !important;
    transition: all 0.2s ease !important;
}
div.stDownloadButton > button:hover {
    border-color: #35D0BA !important;
    color: #35D0BA !important;
    background: rgba(53, 208, 186, 0.08) !important;
}

/* Streamlit Metrics */
[data-testid="stMetric"] {
    background: linear-gradient(135deg, rgba(255, 255, 255, 0.045) 0%, rgba(255, 255, 255, 0.015) 100%) !important;
    border: 1px solid rgba(255, 255, 255, 0.08) !important;
    border-radius: 16px !important;
    padding: 16px 18px !important;
    backdrop-filter: blur(10px) !important;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2) !important;
}
[data-testid="stMetricLabel"] {
    font-size: 0.8rem !important;
    color: #94A3B8 !important;
    font-weight: 600 !important;
    text-transform: uppercase !important;
    letter-spacing: 0.06em !important;
}
[data-testid="stMetricValue"] {
    font-family: 'Space Grotesk', sans-serif !important;
    font-size: 1.55rem !important;
    font-weight: 700 !important;
    color: #FFFFFF !important;
    margin-top: 4px !important;
}

/* Tabs Styling */
button[data-baseweb="tab"] {
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    font-size: 0.98rem !important;
    font-weight: 600 !important;
    color: #94A3B8 !important;
    padding: 12px 22px !important;
    border-radius: 10px 10px 0 0 !important;
    transition: color 0.2s ease !important;
}
button[data-baseweb="tab"]:hover {
    color: #E2E8F0 !important;
}
button[data-baseweb="tab"][aria-selected="true"] {
    color: #35D0BA !important;
}
div[data-baseweb="tab-highlight"] {
    background-color: #35D0BA !important;
    height: 3px !important;
    border-radius: 2px !important;
}
div[data-baseweb="tab-border"] {
    background-color: rgba(255, 255, 255, 0.08) !important;
}

/* Form Container */
div[data-testid="stForm"] {
    background: linear-gradient(145deg, rgba(255, 255, 255, 0.035) 0%, rgba(255, 255, 255, 0.01) 100%) !important;
    border: 1px solid rgba(255, 255, 255, 0.08) !important;
    border-radius: 20px !important;
    padding: 24px !important;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.3) !important;
}

/* Expander Styling */
div[data-testid="stExpander"] {
    background: rgba(255, 255, 255, 0.025) !important;
    border: 1px solid rgba(255, 255, 255, 0.07) !important;
    border-radius: 14px !important;
}
div[data-testid="stExpander"] details > summary > span:first-child {
    font-family: 'streamline-icons', monospace !important;
    margin-right: 0.5rem !important;
}

/* Selection counter bar */
.counter-banner {
    background: linear-gradient(90deg, rgba(53, 208, 186, 0.12) 0%, rgba(53, 208, 186, 0.04) 100%);
    border: 1px solid rgba(53, 208, 186, 0.28);
    border-radius: 14px;
    padding: 14px 20px;
    margin: 18px 0;
    display: flex;
    align-items: center;
    justify-content: space-between;
}

/* Info / Alert Boxes */
[data-testid="stAlert"] {
    background: rgba(53, 208, 186, 0.08) !important;
    border: 1px solid rgba(53, 208, 186, 0.25) !important;
    color: #E2E8F0 !important;
    border-radius: 12px !important;
}
.counter-text {
    font-size: 0.95rem;
    font-weight: 600;
    color: #E2E8F0;
}
.counter-badge {
    font-family: 'Space Grotesk', sans-serif;
    font-weight: 700;
    background: #35D0BA;
    color: #06121D;
    padding: 4px 12px;
    border-radius: 8px;
    font-size: 0.85rem;
}

/* Image framing */
[data-testid="stImage"] img {
    border-radius: 14px !important;
    border: 1px solid rgba(255, 255, 255, 0.08) !important;
    aspect-ratio: 3 / 2 !important;
    object-fit: cover !important;
    height: auto !important;
    max-height: none !important;
    width: 100% !important;
}

/* Checkbox Styling */
[data-testid="stCheckbox"] label {
    background: rgba(53, 208, 186, 0.08);
    border: 1px solid rgba(53, 208, 186, 0.25);
    border-radius: 10px;
    padding: 6px 12px;
    margin-bottom: 14px;
    transition: all 0.2s ease;
    cursor: pointer;
}
[data-testid="stCheckbox"] label:hover {
    background: rgba(53, 208, 186, 0.16);
    border-color: #35D0BA;
}
[data-testid="stCheckbox"] label p {
    color: #E2E8F0 !important;
    font-weight: 600 !important;
    font-size: 0.88rem !important;
}
</style>
""", unsafe_allow_html=True)

# Hero Banner
st.markdown("""
<div class="hero-wrapper">
    <div class="hero-pill">⚡ India Showroom Edition · 250+ Flagship Models</div>
    <div class="hero-title">Car Compass</div>
    <div class="hero-copy">
        Discover and compare active showroom cars in India. Filter by fuel, body style, seating, and budget — then tick <b>Compare</b> under any 2 or more cars to inspect a full spec & dimension difference table and see our #1 recommendation.
    </div>
    <div class="hero-badges-row">
        <span class="feature-badge">⭐ Top Trims Exclusively</span>
        <span class="feature-badge">📐 Full Dimensions & Spec Diffs</span>
        <span class="feature-badge">🏆 Dynamic Best Choice Ranker</span>
        <span class="feature-badge">🛡️ BNCAP & GNCAP Safety Scores</span>
        <span class="feature-badge">💰 On-Road Estimates from Catalog</span>
    </div>
</div>
""", unsafe_allow_html=True)

if "cars" not in st.session_state:
    st.session_state.cars = []
if "search_meta" not in st.session_state:
    st.session_state.search_meta = {}
if "chosen_ids" not in st.session_state:
    st.session_state.chosen_ids = []

st.markdown("""
<div class="section-header">
    <span class="section-badge">01</span>
    <span class="section-title-text">Tell us what you're looking for</span>
</div>
""", unsafe_allow_html=True)
with st.form("car_survey"):
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        fuel_choices = st.multiselect("Fuel type — choose any", FUEL_OPTIONS, default=FUEL_OPTIONS[:3])
        body_choices = st.multiselect("Body shape — choose any", BODY_OPTIONS, default=BODY_OPTIONS[:3])
    with col_f2:
        seat_choices = st.multiselect("Seats — choose any", SEAT_OPTIONS, default=[5, 7])
        city = st.selectbox("Registration city", list(INDIAN_CITIES))
    
    state_code = INDIAN_CITIES[city]
    if state_code == "OTHER":
        other_city = st.text_input("City")
        state_name = st.selectbox("State / registration jurisdiction", list(INDIAN_STATES))
        state_code = INDIAN_STATES[state_name]
        city = f"{other_city}, {state_name}" if other_city else state_name
        
    min_budget_lakh, max_budget_lakh = st.slider(
        "On-road budget range (₹ lakh)",
        min_value=0.0,
        max_value=200.0,
        value=(0.0, 200.0),
        step=1.0,
        help="Keep 0 to 200 (no upper cap) to explore all budgets, or slide either handle to narrow.",
    )
    find_cars = st.form_submit_button("🔍 Find Matching Cars", type="primary", use_container_width=True)
min_budget_rupees = min_budget_lakh * 100_000 if min_budget_lakh > 0 else None
max_budget_rupees = max_budget_lakh * 100_000 if max_budget_lakh < 200.0 else None

with st.expander("Catalog details & CSV download", expanded=False):
    st.markdown("Powered by a curated offline database of **250+ currently sold showroom car models** in India (Nov 2024–2025 lineups). Discontinued lines (Polo, Alto 800, Santro, Nano, Duster, Etios) have been removed, and every vehicle is strictly represented by its **flagship top trim** with verified specifications.")
    if CATALOG_PATH.exists():
        st.download_button(
            "⬇ Download Indian Cars Catalog (250+ Flagship CSV)",
            CATALOG_PATH.read_bytes(),
            file_name="indian_cars_catalog.csv",
            mime="text/csv",
            help="Sourced from CarDekho, CarWale, Manufacturer Official Specs, BNCAP & GNCAP.",
        )

if find_cars:
    st.session_state.cars = []
    st.session_state.chosen_ids = []
    metadata: dict[str, Any] = {
        "city": city,
        "state_code": state_code,
        "attribution": {
            "name": "CarDekho / CarWale / Manufacturer Specs / BNCAP",
            "url": "https://www.cardekho.com",
        },
    }

    if not fuel_choices:
        st.error("Choose at least one fuel type.")
    else:
        candidates = load_catalog()
        filtered = filter_cars(candidates, fuel_choices, seat_choices, body_choices, min_budget_rupees, max_budget_rupees)
        deduplicated = {car["car_id"]: car for car in filtered}
        st.session_state.cars = list(deduplicated.values())
        st.session_state.search_meta = metadata
        st.session_state.chosen_ids = []
        if not st.session_state.cars:
            st.warning(f"{len(candidates)} cars in the catalog, but none matched your selected filters. Try broadening fuel types, seat counts, body shapes, or budget.")

cars = st.session_state.cars
if cars:
    st.markdown(f"""
    <div class="section-header">
        <span class="section-badge">02</span>
        <span class="section-title-text">Matching Showroom Cars ({len(cars)} Found)</span>
    </div>
    """, unsafe_allow_html=True)
    st.caption(f"On-road values come from the local catalog and are not recalculated by city. Selected registration city: **{st.session_state.search_meta.get('city', 'your selected location')}**. Confirm the final local dealer quote. All models shown are top flagship variants.")
    
    selected_ids: list[str] = []
    cards = st.columns(4)
    for index, car in enumerate(cars):
        car_id = str(car.get("car_id"))
        make = car.get("make", "")
        model = car.get("model", "")
        trim = car.get("trim", "")
        label = f"{make} {model}".strip()
        if trim:
            label += f" · {trim}"
        
        with cards[index % 4]:
            image_url = car_image_source(car)
            if image_url:
                st.image(image_url, use_container_width=True)
            else:
                photo = find_commons_photo(f"{make} {model}".strip())
                if photo and photo.get("url"):
                    st.image(photo["url"], use_container_width=True)
                else:
                    st.image(str(IMAGE_PLACEHOLDER), use_container_width=True)
            
            safe_make_model = escape(f"{make} {model}".strip())
            safe_trim = escape(trim or "Top Flagship Trim")
            safe_fuel = escape(str(car.get("fuel_type") or "Fuel not listed"))
            safe_seats = escape(str(int(car.get("seat_count", 5))) if car.get("seat_count") else "5")
            safe_body = escape(str(car.get("body_style") or "Car"))
            car_source = safe_https_url(car.get("source_url"))
            link_html = f'<a href="{car_source}" target="_blank" class="car-card-link">CarDekho Specs ↗</a>' if car_source else ''
            
            st.markdown(f"""
            <div class="car-card-box" style="margin-bottom: 8px;">
                <div>
                    <div class="car-title">{safe_make_model}</div>
                    <div class="car-trim">{safe_trim}</div>
                    <div class="car-pills">
                        <span class="car-pill car-pill-accent">{safe_fuel}</span>
                        <span class="car-pill">{safe_seats} Seats</span>
                        <span class="car-pill">{safe_body}</span>
                    </div>
                </div>
                <div>
                    <div class="car-price-row">
                        <div>
                            <div class="car-price-label">On-Road Est.</div>
                            <div class="car-price">{money_inr(car.get('onroad_price_inr'))}</div>
                        </div>
                        <div>
                            {link_html}
                        </div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)
            if st.checkbox("Compare", value=car_id in st.session_state.chosen_ids, key=f"compare_chk_{car_id}"):
                selected_ids.append(car_id)

    st.session_state.chosen_ids = selected_ids

    count = len(selected_ids)
    st.markdown("<br>", unsafe_allow_html=True)
    if count < 2:
        needed = 2 - count
        st.markdown(f"""
        <div class="counter-banner">
            <div class="counter-text">⚡ <b>{count} car{'s' if count != 1 else ''} selected</b>. Tick the <b>Compare</b> box under at least <b>{needed} more car{'s' if needed != 1 else ''}</b> above to view the detailed difference table & best recommendation.</div>
            <div class="counter-badge">{count} SELECTED (MIN 2)</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div class="counter-banner" style="border-color: #35D0BA; background: linear-gradient(90deg, rgba(53, 208, 186, 0.2) 0%, rgba(53, 208, 186, 0.06) 100%);">
            <div class="counter-text">✅ <b>{count} cars selected for comparison!</b> Full specification & dimension difference table and our best pick are live below.</div>
            <div class="counter-badge" style="background: #35D0BA; color: #05141D;">{count} CARS SELECTED</div>
        </div>
        """, unsafe_allow_html=True)

        chosen = [next(car for car in cars if str(car.get("car_id")) == car_id) for car_id in selected_ids]
        car_col_names: list[str] = []
        seen_names: dict[str, int] = {}
        for car in chosen:
            base_name = f"{car.get('make', '')} {car.get('model', '')}".strip()
            seen_names[base_name] = seen_names.get(base_name, 0) + 1
            col_name = base_name if seen_names[base_name] == 1 else f"{base_name} ({seen_names[base_name]})"
            car_col_names.append(col_name)

        st.markdown("""
        <div class="section-header">
            <span class="section-badge">03</span>
            <span class="section-title-text">Detailed Specification & Dimension Difference Table</span>
        </div>
        """, unsafe_allow_html=True)

        def fmt_int(val: Any, suffix: str = "") -> str:
            n = numeric(val)
            return f"{int(round(n)):,}{suffix}" if n is not None else "N/A"

        def fmt_score(val: Any) -> str:
            n = numeric(val)
            return f"{n:.1f} / 10" if n is not None else "N/A"

        def fmt_safety(val: Any) -> str:
            n = numeric(val)
            return f"{int(n / 2)}★ BNCAP/GNCAP ({int(n)}/10)" if n is not None else "Untested"

        spec_rows = [
            ("Top Flagship Trim", lambda c: str(c.get("trim") or "Flagship")),
            ("Estimated On-Road Price", lambda c: money_inr(c.get("onroad_price_inr"))),
            ("Fuel / Powertrain", lambda c: str(c.get("fuel_type") or "N/A")),
            ("Body Style", lambda c: str(c.get("body_style") or "N/A")),
            ("Seating Capacity", lambda c: f"{int(c['seat_count'])} seats" if numeric(c.get("seat_count")) else "N/A"),
            ("Length (mm)", lambda c: fmt_int(c.get("length_mm"), " mm")),
            ("Width (mm)", lambda c: fmt_int(c.get("width_mm"), " mm")),
            ("Height (mm)", lambda c: fmt_int(c.get("height_mm"), " mm")),
            ("Wheelbase (mm)", lambda c: fmt_int(c.get("wheelbase_mm"), " mm")),
            ("Ground Clearance (mm)", lambda c: fmt_int(c.get("ground_clearance_mm"), " mm")),
            ("Boot Space (Litres)", lambda c: fmt_int(c.get("boot_l"), " L")),
            ("Driving Range (km)", lambda c: fmt_int(c.get("range_km"), " km")),
            ("Running Cost (₹ / 100 km)", lambda c: money_inr(c.get("running_cost_100km")) if numeric(c.get("running_cost_100km")) is not None else "N/A"),
            ("Safety Rating", lambda c: fmt_safety(c.get("safety_score"))),
            ("Cabin Comfort", lambda c: fmt_score(c.get("comfort_score"))),
            ("Service Network", lambda c: fmt_score(c.get("service_score"))),
            ("Warranty Coverage", lambda c: fmt_score(c.get("warranty_score"))),
            ("Resale Value", lambda c: fmt_score(c.get("resale_score"))),
            ("Data Source", lambda c: str(c.get("source_name") or "CarDekho / CarWale")),
        ]

        diff_records = []
        for spec_label, extractor in spec_rows:
            row_dict: dict[str, Any] = {"Specification": spec_label}
            for col_name, car in zip(car_col_names, chosen):
                row_dict[col_name] = extractor(car)
            diff_records.append(row_dict)

        diff_df = pd.DataFrame(diff_records)
        st.dataframe(diff_df, hide_index=True, use_container_width=True, height=705)

        csv_export = diff_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "⬇ Download Difference Table (CSV)",
            csv_export,
            file_name="car_compass_difference_table.csv",
            mime="text/csv",
        )

        # Section 04: Best Choice Recommendation
        st.markdown("""
        <div class="section-header">
            <span class="section-badge">04</span>
            <span class="section-title-text">Our Best Choice Suggestion</span>
        </div>
        """, unsafe_allow_html=True)

        all_criteria = list(CRITERIA)
        candidate_scores, usable_criteria, _ = normalize_scores(chosen, all_criteria, max_budget_rupees)

        with st.expander("⚖️ Customize Priority Weights (Optional)", expanded=False):
            st.caption("By default, all criteria are weighted equally (3/5). Adjust sliders to recalculate the best car for your priorities.")
            w_cols = st.columns(2)
            weights = {}
            for idx, criterion in enumerate(usable_criteria):
                with w_cols[idx % 2]:
                    weights[criterion] = st.slider(f"Importance · {criterion}", 1, 5, 3, key=f"weight_{criterion}")

        score_table = candidate_scores[usable_criteria].copy()
        score_table.insert(0, "Car", car_col_names)
        score_table["Weighted score"] = sum(score_table[c] * weights[c] for c in usable_criteria) / sum(weights.values())
        sorted_scores = score_table.sort_values("Weighted score", ascending=False).reset_index(drop=True)

        best_col_name = sorted_scores.iloc[0]["Car"]
        best_score = float(sorted_scores.iloc[0]["Weighted score"])
        best_idx = car_col_names.index(best_col_name)
        best_car = chosen[best_idx]
        runner_name = sorted_scores.iloc[1]["Car"] if len(sorted_scores) > 1 else None
        runner_score = float(sorted_scores.iloc[1]["Weighted score"]) if len(sorted_scores) > 1 else None

        strengths = [
            criterion
            for criterion in usable_criteria
            if sorted_scores.iloc[0][criterion] == max(sorted_scores[criterion])
            and max(sorted_scores[criterion]) > min(sorted_scores[criterion])
        ]

        st.markdown(f"""
        <div style='background: linear-gradient(135deg, rgba(53, 208, 186, 0.18) 0%, rgba(53, 208, 186, 0.05) 100%); border: 1.5px solid #35D0BA; border-radius: 20px; padding: 24px 28px; margin: 10px 0 22px 0; box-shadow: 0 10px 30px -8px rgba(53, 208, 186, 0.25);'>
            <div style='color: #35D0BA; font-size: 0.82rem; font-weight: 700; letter-spacing: 0.16em; text-transform: uppercase;'>🏆 #1 Recommended Car Out of {count} Selected</div>
            <div style='font-family: "Space Grotesk", sans-serif; font-size: 2.1rem; font-weight: 800; color: #FFFFFF; margin: 6px 0 4px 0;'>
                {escape(str(best_car.get("make", "")))} {escape(str(best_car.get("model", "")))} <span style="font-size: 1.25rem; font-weight: 400; color: #94A3B8;">· {escape(str(best_car.get("trim", "")))}</span>
            </div>
            <div style='color: #CBD5E1; font-size: 1rem;'>
                Ranks #1 overall with a composite score of <b style="color: #35D0BA; font-size: 1.1rem;">{best_score:.1f} / 10</b> across safety, dimensions, value, and ownership metrics.
            </div>
        </div>
        """, unsafe_allow_html=True)

        col_winner_left, col_winner_right = st.columns([1, 1.3])
        with col_winner_left:
            best_img = car_image_source(best_car)
            if best_img:
                st.image(best_img, use_container_width=True)
            else:
                photo = find_commons_photo(f"{best_car.get('make', '')} {best_car.get('model', '')}".strip())
                if photo and photo.get("url"):
                    st.image(photo["url"], use_container_width=True)
                else:
                    st.image(str(IMAGE_PLACEHOLDER), use_container_width=True)

            m1, m2 = st.columns(2)
            with m1:
                st.metric("Estimated On-Road", money_inr(best_car.get("onroad_price_inr")))
                st.metric("Dimensions (L×W×H)", f"{int(best_car.get('length_mm') or 0)}×{int(best_car.get('width_mm') or 0)}×{int(best_car.get('height_mm') or 0)}")
            with m2:
                safety_val = numeric(best_car.get("safety_score"))
                st.metric("Safety Rating", f"{int(safety_val / 2)}★ BNCAP" if safety_val else "Untested")
                st.metric("Boot & Clearance", f"{int(best_car.get('boot_l') or 0)} L · {int(best_car.get('ground_clearance_mm') or 0)} mm")

        with col_winner_right:
            st.markdown("#### 🌟 Why It's the Best Choice:")
            if strengths:
                for s in strengths:
                    st.markdown(f"• **Leads in {s}**: Ranked #1 among all {count} compared cars for this metric.")
            else:
                st.markdown("• **Best All-Round Performer**: Highest balanced aggregate score across all metrics without critical compromises.")

            st.markdown(f"• **Powertrain & Architecture**: {best_car.get('fuel_type')} · {best_car.get('body_style')} · {int(best_car.get('seat_count') or 5)} Seater · Wheelbase {int(best_car.get('wheelbase_mm') or 0)} mm.")
            st.markdown(f"• **Ownership Confidence**: Service network rated **{best_car.get('service_score')}/10** and resale demand rated **{best_car.get('resale_score')}/10** in India.")

            if runner_name and runner_score is not None:
                diff = best_score - runner_score
                st.info(f"💡 **Ahead of Runner-Up ({runner_name})**: Leads by **+{diff:.1f} points** over 2nd place ({runner_score:.1f}/10).")

            best_source_url = safe_https_url(best_car.get("source_url"))
            if best_source_url:
                st.markdown(f"[🔗 View official {best_car.get('model')} specs & dealer quotes on CarDekho ↗]({best_source_url})")

            with st.expander("📊 Full Ranking Across All Selected Cars", expanded=False):
                rank_df = sorted_scores[["Car", "Weighted score"] + usable_criteria].round(1)
                rank_df.insert(0, "Rank", [f"#{i + 1}" for i in range(len(rank_df))])
                st.dataframe(rank_df, hide_index=True, use_container_width=True)


st.markdown("<br><hr style='border: none; border-top: 1px solid rgba(255,255,255,0.08); margin: 30px 0 20px 0;'>", unsafe_allow_html=True)
st.caption("Car Compass · India Showroom Edition · 250+ Active Flagship Models · Prices and specifications are estimates; confirm variant and final dealer quote before purchase.")
