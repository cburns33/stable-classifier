"""
Strip Center Sourcer
Queries OpenStreetMap via the Overpass API to find retail shopping centers and
strip centers within a given city or metro area.

Usage:
    python sourcer.py "Dallas, TX"
    python sourcer.py "Chicago, IL" --output my_results.csv
    python sourcer.py "Houston" --verbose
"""

import csv
import os
import sys
import time
import argparse
import requests
from dotenv import load_dotenv

# Import our new modules
from config import config
from utils import setup_logging, retry_on_failure, safe_request, validate_city, validate_api_key, format_error_message, create_progress_callback
from cost_tracker import track_api_call, show_cost_info

load_dotenv()

# Set up logging
logger = setup_logging()


@retry_on_failure(delay=1.0)  # Nominatim needs longer delays
def geocode_city(city: str) -> dict | None:
    """
    Use Nominatim to resolve a city/metro name to a bounding box and display name.
    Returns dict with keys: display_name, bbox (south, north, west, east).
    """
    is_valid, issues = validate_city(city)
    if not is_valid:
        logger.warning(f"Invalid city format: {city} - {'; '.join(issues)}")
        return None
    
    # Track API cost (Nominatim is free)
    track_api_call("nominatim", "Nominatim Geocoding API (FREE)")
    
    params = {
        "q": city,
        "format": "json",
        "limit": 1,
        "addressdetails": 0,
    }
    headers = {"User-Agent": config.user_agent}
    resp = safe_request("GET", config.api.nominatim_url, params=params, headers=headers)
    results = resp.json()

    if not results:
        logger.warning(f"City not found: {city}")
        return None

    r = results[0]
    # Nominatim bbox is [south, north, west, east]
    bbox = r.get("boundingbox", [])
    if len(bbox) != 4:
        logger.error(f"Invalid bounding box for {city}: {bbox}")
        return None

    result = {
        "display_name": r.get("display_name", city),
        "south": float(bbox[0]),
        "north": float(bbox[1]),
        "west": float(bbox[2]),
        "east": float(bbox[3]),
    }
    logger.info(f"Geocoded '{city}' to {result['display_name']}")
    return result


def build_overpass_query(south: float, north: float, west: float, east: float) -> str:
    """Build an Overpass QL query for retail/strip-center elements in a bounding box."""
    bbox = f"{south},{west},{north},{east}"

    # Build a union of all relevant tag combinations across nodes, ways, relations.
    # `out center` returns a representative lat/lng for ways and relations.
    lines = ['[out:json][timeout:90];', '(']
    for key, value in config.data_source.retail_tag_filters:
        tag = f'["{key}"="{value}"]'
        lines.append(f'  node{tag}({bbox});')
        lines.append(f'  way{tag}({bbox});')
        lines.append(f'  relation{tag}({bbox});')
    lines.append(');')
    lines.append('out center tags;')

    return "\n".join(lines)


@retry_on_failure()
def query_overpass(query: str) -> list[dict]:
    """POST the Overpass query and return the elements list."""
    # Track API cost (Overpass is free)
    track_api_call("overpass", "Overpass API (FREE)")
    
    resp = safe_request("POST", config.api.overpass_url, data={"data": query}, timeout=config.api.overpass_timeout)
    data = resp.json()
    elements = data.get("elements", [])
    logger.debug(f"Overpass query returned {len(elements)} elements")
    return elements


def build_address(tags: dict) -> str:
    """Construct a human-readable address string from OSM addr:* tags."""
    parts = []
    housenumber = tags.get("addr:housenumber", "").strip()
    street = tags.get("addr:street", "").strip()
    city = tags.get("addr:city", "").strip()
    state = tags.get("addr:state", "").strip()
    postcode = tags.get("addr:postcode", "").strip()

    if housenumber and street:
        parts.append(f"{housenumber} {street}")
    elif street:
        parts.append(street)

    if city:
        parts.append(city)
    if state:
        parts.append(state)
    if postcode:
        parts.append(postcode)

    return ", ".join(parts)


def element_to_row(element: dict) -> dict | None:
    """
    Convert a raw Overpass element to a CSV row dict.
    Returns None if the element lacks useful location data.
    """
    osm_type = element.get("type", "")  # node, way, relation
    tags = element.get("tags", {})

    # Coordinates: nodes have lat/lon directly; ways/relations expose a
    # representative centroid via the `center` key (requires `out center`).
    if osm_type == "node":
        lat = element.get("lat")
        lng = element.get("lon")
    else:
        center = element.get("center", {})
        lat = center.get("lat")
        lng = center.get("lon")

    if lat is None or lng is None:
        return None

    name = tags.get("name") or tags.get("operator") or tags.get("brand") or ""
    address = build_address(tags)

    return {
        "name": name,
        "address": address,
        "lat": lat,
        "lng": lng,
        "osm_type": osm_type,
    }


@retry_on_failure()
def reverse_geocode(lat: float, lng: float, api_key: str) -> str:
    """
    Use the Google Geocoding API to resolve lat/lng to a street address.
    Returns the formatted_address string, or "" if unavailable.
    """
    # Track API cost
    if not track_api_call("geocoding", "Reverse Geocoding API"):
        logger.info("Reverse geocoding call cancelled by user")
        return ""
    
    params = {"latlng": f"{lat},{lng}", "key": api_key}
    resp = safe_request("GET", config.api.geocode_url, params=params)
    data = resp.json()
    if data.get("status") == "OK" and data.get("results"):
        return data["results"][0].get("formatted_address", "")
    return ""


def fill_missing_addresses(rows: list[dict], api_key: str, log=None) -> list[dict]:
    """
    For any row that has lat/lng but no address, call the Google Geocoding API
    to reverse geocode the coordinates into a street address.
    """
    missing = [r for r in rows if not r["address"]]
    if not missing:
        return rows
    
    if log:
        log(f"  Reverse geocoding {len(missing)} properties with missing addresses...")
    else:
        logger.info(f"Reverse geocoding {len(missing)} properties with missing addresses")
    
    progress_callback = create_progress_callback(len(missing), "Reverse geocoding")
    
    for i, row in enumerate(missing):
        try:
            row["address"] = reverse_geocode(row["lat"], row["lng"], api_key)
            time.sleep(config.api.google_delay)  # stay well within Google's rate limits
            progress_callback(i + 1, row.get("name", "Unknown"))
        except Exception as e:
            logger.warning(f"Failed to reverse geocode {row.get('name', 'Unknown')}: {e}")
    return rows


def deduplicate(rows: list[dict]) -> list[dict]:
    """
    Remove near-duplicate entries.  Two rows are considered duplicates if they
    share the same name (case-insensitive, non-empty) AND have coordinates
    within ~10 m of each other (≈0.0001 degree).
    """
    seen: set[tuple] = set()
    unique = []
    for row in rows:
        name_key = row["name"].lower().strip()
        # Round to configured precision for fuzzy dedup
        coord_key = (
            round(row["lat"], config.coord_precision), 
            round(row["lng"], config.coord_precision)
        )
        key = (name_key, coord_key) if name_key else (None, coord_key)
        if key not in seen:
            seen.add(key)
            unique.append(row)
    
    removed = len(rows) - len(unique)
    if removed > 0:
        logger.info(f"Removed {removed} duplicate entries")
    
    return unique


def write_csv(rows: list[dict], output_path: str) -> None:
    fieldnames = ["name", "address", "lat", "lng", "osm_type"]
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(
        description="Source strip centers and retail shopping centers from OpenStreetMap."
    )
    parser.add_argument("city", help='City or metro to search, e.g. "Dallas, TX"')
    parser.add_argument(
        "--output", default=None, metavar="FILE",
        help=f"Output CSV file (default: {config.default_sourced_output})"
    )
    parser.add_argument(
        "--verbose", action="store_true",
        help="Print progress details to stderr"
    )
    args = parser.parse_args()
    
    # Set up logging with verbose flag
    global logger
    logger = setup_logging(args.verbose)

    if not validate_city(args.city)[0]:
        is_valid, issues = validate_city(args.city)
        logger.error(f"Invalid city format: {args.city}")
        for issue in issues:
            logger.error(f"  - {issue}")
        sys.exit(1)

    # Set output path
    output_path = args.output or config.default_sourced_output

    try:
        # Step 1: Resolve the city name to a bounding box via Nominatim
        logger.info(f"Geocoding '{args.city}' via Nominatim...")
        geo = geocode_city(args.city)
        if not geo:
            logger.error(f"Could not find '{args.city}' on OpenStreetMap.")
            sys.exit(1)

        logger.info(f"  Found: {geo['display_name']}")
        logger.info(f"  Bounding box: S={geo['south']}, N={geo['north']}, W={geo['west']}, E={geo['east']}")

        # Nominatim rate-limit courtesy pause
        time.sleep(config.api.nominatim_delay)

        # Step 2: Query Overpass
        query = build_overpass_query(geo["south"], geo["north"], geo["west"], geo["east"])
        logger.info("Querying Overpass API (this may take 10–30 s for large areas)...")
        try:
            elements = query_overpass(query)
        except requests.exceptions.Timeout:
            logger.error("Overpass API timed out. Try a smaller or more specific area.")
            sys.exit(1)
        except requests.exceptions.RequestException as e:
            logger.error(f"Overpass API request failed: {e}")
            sys.exit(1)

        logger.info(f"  Received {len(elements)} raw elements.")

        # Step 3: Convert and filter
        rows = []
        for el in elements:
            row = element_to_row(el)
            if row is not None:
                rows.append(row)

        rows = deduplicate(rows)
        logger.info(f"  {len(rows)} unique properties after deduplication.")

        # Step 4: Reverse geocode any rows that are missing an address
        api_key = os.getenv("GOOGLE_PLACES_API_KEY", "")
        if api_key:
            is_valid_key, key_issues = validate_api_key(api_key)
            if is_valid_key:
                rows = fill_missing_addresses(rows, api_key)
            else:
                logger.warning(f"Invalid API key for reverse geocoding: {'; '.join(key_issues)}")
        else:
            logger.warning("  GOOGLE_PLACES_API_KEY not set; skipping reverse geocoding.")

        # Drop rows with neither a name nor an address
        before = len(rows)
        rows = [r for r in rows if r["name"] or r["address"]]
        dropped = before - len(rows)
        if dropped:
            logger.info(f"  Dropped {dropped} rows with no name and no address.")

        # Step 5: Write CSV
        write_csv(rows, output_path)
        logger.info(f"Saved {len(rows)} properties to {output_path}")
        
    except KeyboardInterrupt:
        logger.info("Operation cancelled by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
