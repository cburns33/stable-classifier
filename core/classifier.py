"""
Strip Center Classifier
Determines whether a property address is a strip center using the Google Places API.

Usage:
    python classifier.py "1234 Main St, Dallas, TX 75201"
    python classifier.py --json "1234 Main St, Dallas, TX 75201"
"""

import csv
import os
import re
import sys
import json
import time
import argparse
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
from dotenv import load_dotenv

# Import our new modules
from config import config
from utils import setup_logging, retry_on_failure, safe_request, validate_address, validate_city, validate_api_key, validate_csv_format, validate_csv_data, format_error_message, create_progress_callback
from cost_tracker import track_api_call, show_cost_info, set_budget_limit

load_dotenv()

GOOGLE_PLACES_API_KEY = os.getenv("GOOGLE_PLACES_API_KEY")

# Set up logging
logger = setup_logging()

# Google Places types strongly associated with strip centers
STRIP_CENTER_TYPES = {
    "shopping_mall",
    "strip_mall",  # not always returned but included for future-proofing
}

# Types that appear as tenants *within* strip centers
TENANT_TYPES = {
    "convenience_store",
    "drugstore",
    "pharmacy",
    "laundry",
    "hair_care",
    "beauty_salon",
    "nail_salon",
    "dry_cleaning",
    "shoe_store",
    "clothing_store",
    "jewelry_store",
    "florist",
    "liquor_store",
    "gym",
    "fitness_center",
    "insurance_agency",
    "real_estate_agency",
    "tax_preparation",
    "check_cashing",
    "dollar_store",
    "cell_phone_store",
    "mobile_phone_store",
    "electronics_store",
    "pet_store",
    "pet_supply",
    "dentist",
    "doctor",
    "optician",
    "physical_therapy",
    "chiropractor",
    "tax_preparation",
    "fast_food_restaurant",
    "meal_takeaway",
    "pizza_delivery",
    "sandwich_shop",
    "chinese_restaurant",
    "mexican_restaurant",
    "subway",
    "restaurant",
}

# Google Places types indicating a dominant anchor tenant (grocery / big-box).
# Anchors disqualify a property from being an *unanchored* strip center.
ANCHOR_TYPES = {
    "supermarket",
    "grocery_or_supermarket",
    "department_store",   # Target, Walmart, Kohl's, etc.
    "warehouse_store",    # Costco, BJ's, Sam's Club
    "home_goods_store",   # sometimes used for Home Depot / Lowe's
}

# Name substrings that identify anchor tenants when found in the nearby list
ANCHOR_NAME_KEYWORDS = [
    "walmart", "wal-mart",
    "target",
    "home depot",
    "lowe's", "lowes",
    "costco",
    "sam's club", "sams club",
    "bj's", "bjs wholesale",
    "kroger", "safeway", "publix", "whole foods", "wegmans",
    "aldi", "trader joe's", "trader joes",
    "meijer", "h-e-b", "heb",
    "winn-dixie", "winn dixie", "food lion",
    "vons", "albertsons", "sprouts", "winco",
    "stop & shop", "stop and shop", "giant eagle",
    "hy-vee", "hyvee",
    "sears", "kmart", "k-mart", "jcpenney",
    "best buy", "ikea", "dick's sporting",
    # Big-box specialty anchors
    "pga tour superstore",
    "academy sports",
    "bass pro shops", "bass pro shop",
    "cabela's", "cabelas",
    "rei",
    "floor & decor", "floor and decor",
    "at home",          # At Home (home décor big box)
    "tuesday morning",
    "burlington coat factory",
    "books-a-million", "booksamillion",
    "world market", "cost plus world market",
    "christmas tree shops", "christmas tree shop",
    "golf galaxy",
    "total wine",
    "lidl",
]

# Types that rule out strip center classification
EXCLUSION_TYPES = {
    "airport",
    "amusement_park",
    "aquarium",
    "art_gallery",
    "atm",
    "bank",
    "bar",
    "bowling_alley",
    "bus_station",
    "cafe",
    "campground",
    "car_dealer",
    "car_rental",
    "car_repair",
    "car_wash",
    "casino",
    "cemetery",
    "church",
    "city_hall",
    "courthouse",
    "embassy",
    "fire_station",
    "funeral_home",
    "gas_station",
    "hospital",
    "hotel",
    "library",
    "lodging",
    "movie_theater",
    "museum",
    "night_club",
    "park",
    "parking",
    "police",
    "post_office",
    "primary_school",
    "school",
    "secondary_school",
    "stadium",
    "storage",
    "supermarket",
    "grocery_or_supermarket",
    "department_store",
    "warehouse_store",
    "synagogue",
    "mosque",
    "train_station",
    "transit_station",
    "university",
    "veterinary_care",
    "tourist_attraction",
    "zoo",
}

# Keywords in the place name that strongly suggest a strip center
STRIP_CENTER_NAME_KEYWORDS = [
    "strip",
    "plaza",
    "center",
    "centre",
    "square",
    "crossing",
    "commons",
    "village",
    "marketplace",
    "market place",
    "shoppes",
    "shops",
    "retail",
    "junction",
    "point",
    "station",
    "town center",
    "town centre",
    "town square",
    "shopping",
]

# Name substrings that are hard veto signals (force NO regardless of other signals).
# "mall" is handled separately in scoring logic to allow "strip mall" exception.
VETO_NAME_KEYWORDS = [
    "outlet",           # outlet center / premium outlets
    "farmers market",   # farmers market
    "farmer's market",  # farmer's market (apostrophe variant)
]

# Tenant name keywords nearby that veto strip center classification.
# These indicate entertainment districts, outlet malls, or casino properties.
VETO_TENANT_KEYWORDS = [
    "zipline",
    "zip line",
    "casino",
    " outlet",  # "Nike Outlet", "Levi's Outlet", etc. (leading space avoids partial matches)
]

# Junior anchor tenants — large soft-goods and power-center retailers.
# Presence of any of these nearby sets anchored=YES and reduces confidence.
# Matching uses word boundaries so "Ross" won't match "Crossroads", etc.
JUNIOR_ANCHOR_NAME_KEYWORDS = [
    "marshalls", "marshall's",
    "tj maxx", "t.j. maxx",
    "ross",
    "burlington",
    "old navy",
    "gap",
    "banana republic",
    "h&m",
    "forever 21",
    "ulta beauty", "ulta",
    "dsw",
    "bath & body works",
    "victoria's secret",
    "american eagle",
    "hollister",
    "abercrombie",
    "express",
    "kohl's", "kohls",
    "macy's", "macys",
    "nordstrom",
    "jcpenney", "j.c. penney",
    "j.crew", "j. crew",
    "dick's sporting goods", "dicks sporting goods",
    "five below",
    "staples",
    "office depot",
    "barnes & noble",
    "hobby lobby",
    "michaels",
    "bed bath & beyond",
    "petsmart",
    "petco",
    "homegoods", "home goods",
]

# Compiled word-boundary patterns for junior anchor matching (built once at load time)
_JUNIOR_ANCHOR_PATTERNS = [
    re.compile(r'\b' + re.escape(kw) + r'\b', re.IGNORECASE)
    for kw in JUNIOR_ANCHOR_NAME_KEYWORDS
]


def _matches_junior_anchor(name: str) -> bool:
    """Return True if name contains a junior anchor keyword at a word boundary."""
    return any(pat.search(name) for pat in _JUNIOR_ANCHOR_PATTERNS)


# Google Places types that indicate outparcel businesses — standalone pads
# (fast food drive-throughs, banks, gas stations) that sit in front of or
# adjacent to a center but are NOT inline strip tenants.
OUTPARCEL_TYPES = {
    "bank",
    "atm",
    "gas_station",
    "fast_food_restaurant",
}

# Name substrings for common QSR / fast food chains — outparcel-typical uses
# that should not count as evidence of a multi-tenant inline strip center.
OUTPARCEL_NAME_KEYWORDS = [
    "mcdonald",
    "chick-fil-a", "chick fil a",
    "wendy's", "wendys",
    "burger king",
    "taco bell",
    "kfc", "kentucky fried",
    "popeyes", "popeye's",
    "chipotle",
    "panda express",
    "domino's", "dominos",
    "pizza hut",
    "dunkin",
    "sonic drive",
    "arby's", "arbys",
    "dairy queen",
    "five guys",
    "raising cane",
    "whataburger",
    "in-n-out", "in n out burger",
    "wingstop",
    "jersey mike",
    "firehouse subs",
    "shake shack",
    "culver's", "culvers",
    "del taco",
    "jack in the box",
    "carl's jr", "carls jr",
    "hardee's", "hardees",
    "church's chicken",
    "zaxby's", "zaxbys",
    "bojangles",
    "steak 'n shake", "steak n shake",
    "long john silver",
    "el pollo loco",
    "cook out", "cookout",
]


def _is_outparcel(p: dict) -> bool:
    """Return True if the place is a typical outparcel use (fast food, bank, gas station)."""
    ptypes = set(p.get("types", []))
    if ptypes & OUTPARCEL_TYPES:
        return True
    pname = p.get("name", "").lower()
    return any(kw in pname for kw in OUTPARCEL_NAME_KEYWORDS)


# Keywords in the geocoded place name that rule out strip centers.
# Anchor-brand keywords are intentionally omitted here — anchor detection
# is handled separately via ANCHOR_NAME_KEYWORDS applied to the nearby list.
EXCLUSION_NAME_KEYWORDS = [
    "galleria",
    "industrial",
    "warehouse",
    "distribution",
    "office park",
    "business park",
    "medical center",
    "hospital",
    "school",
    "university",
    "college",
    "church",
    "apartments",
    "condos",
    "multifamily",
    "hotel",
    "motel",
    "inn",
    "suites",
]


@retry_on_failure()
def geocode_address(address: str) -> dict | None:
    """Convert an address to lat/lng and place details via Geocoding API."""
    is_valid, issues = validate_address(address)
    if not is_valid:
        logger.warning(f"Invalid address format: {address} - {'; '.join(issues)}")
        return None
    
    # Track API cost
    if not track_api_call("geocoding", "Geocoding API"):
        logger.info("Geocoding call cancelled by user")
        return None
    
    url = config.api.geocode_url
    params = {"address": address, "key": GOOGLE_PLACES_API_KEY}
    resp = safe_request("GET", url, params=params)
    data = resp.json()

    if data.get("status") != "OK" or not data.get("results"):
        logger.warning(f"Geocoding failed for '{address}': {data.get('status', 'Unknown error')}")
        return None

    result = data["results"][0]
    logger.debug(f"Geocoded '{address}' to {result['geometry']['location']}")
    return {
        "formatted_address": result.get("formatted_address"),
        "lat": result["geometry"]["location"]["lat"],
        "lng": result["geometry"]["location"]["lng"],
        "place_id": result.get("place_id"),
    }


@retry_on_failure()
def get_place_details(place_id: str) -> dict | None:
    """Fetch detailed place info by place_id."""
    # Track API cost
    if not track_api_call("places_details", "Places Details API"):
        logger.info("Place details call cancelled by user")
        return None
    
    url = config.api.places_url
    params = {
        "place_id": place_id,
        "fields": "name,types,business_status,formatted_address,rating,user_ratings_total",
        "key": GOOGLE_PLACES_API_KEY,
    }
    resp = safe_request("GET", url, params=params)
    data = resp.json()

    if data.get("status") != "OK":
        logger.warning(f"Place details failed for place_id '{place_id}': {data.get('status', 'Unknown error')}")
        return None
    return data.get("result")


@retry_on_failure()
def nearby_search(lat: float, lng: float, radius: int = None) -> list[dict]:
    """Search for places near the geocoded location, fetching up to 2 pages (~40 results)."""
    if radius is None:
        radius = config.classification.nearby_radius
    
    # Track API cost (first page)
    if not track_api_call("places_nearby", "Places Nearby Search API (page 1)"):
        logger.info("Nearby search call cancelled by user")
        return []
    
    url = config.api.nearby_url
    params = {
        "location": f"{lat},{lng}",
        "radius": radius,
        "key": GOOGLE_PLACES_API_KEY,
    }
    resp = safe_request("GET", url, params=params)
    data = resp.json()
    results = data.get("results", [])

    # Fetch second page if available (Google requires a short delay before using the token)
    next_page_token = data.get("next_page_token")
    if next_page_token:
        logger.debug("Fetching second page of nearby results")
        time.sleep(2)
        
        # Track API cost (second page)
        if track_api_call("places_nearby", "Places Nearby Search API (page 2)"):
            try:
                resp2 = safe_request(
                    "GET", url,
                    params={"pagetoken": next_page_token, "key": GOOGLE_PLACES_API_KEY}
                )
                results.extend(resp2.json().get("results", []))
            except requests.RequestException as e:
                logger.warning(f"Failed to fetch second page: {e}")
        else:
            logger.info("Second page fetch cancelled by user")

    logger.debug(f"Found {len(results)} nearby places")
    return results


@retry_on_failure()
def text_search(query: str, lat: float, lng: float, radius: int = None) -> list[dict]:
    """Search for named places using the address as a free-text query.

    Geocoding returns street-level geometry (types like 'premise', 'street_address').
    Text search finds actual named establishments indexed at that address, e.g.
    'Collins Street Village' or 'Arlington Plaza'.
    """
    if radius is None:
        radius = config.classification.textsearch_radius
    
    # Track API cost
    if not track_api_call("places_textsearch", "Places Text Search API"):
        logger.info("Text search call cancelled by user")
        return []
    
    url = config.api.textsearch_url
    params = {
        "query": query,
        "location": f"{lat},{lng}",
        "radius": radius,
        "key": GOOGLE_PLACES_API_KEY,
    }
    resp = safe_request("GET", url, params=params)
    data = resp.json()
    results = data.get("results", [])
    logger.debug(f"Text search for '{query}' found {len(results)} results")
    return results


def score_place(
    place: dict, nearby: list[dict], text_results: list[dict]
) -> tuple[int, list[str], str | None, bool]:
    """
    Score a place on a -100 to +100 scale toward strip-center likelihood.
    Returns (score, reasons, best_text_search_name, anchored).

    anchored=True means a grocery store or big-box anchor was detected in the
    nearby tenant list; such properties are anchored centers, not unanchored
    strip retail.

    text_results comes from the Places Text Search API using the raw address
    as a query string; it finds named establishments (e.g. 'Arlington Plaza')
    that geocoding misses because geocoding resolves street geometry, not
    business names.
    """
    score = 0
    reasons = []
    place_types = set(place.get("types", []))
    name = place.get("name", "").lower()

    # --- Hard veto signals (force NO regardless of other signals) ---
    # Place types: shopping mall, amusement park, tourist attraction
    veto_type_match = place_types & {"shopping_mall", "amusement_park", "tourist_attraction"}
    if veto_type_match:
        score -= 100
        reasons.append(f"Veto: place type indicates non-strip venue: {veto_type_match}")

    # Place name: "mall" (except "strip mall"), outlet center, farmers market
    name_vetoed = []
    if "mall" in name and "strip mall" not in name:
        name_vetoed.append("mall")
    for kw in VETO_NAME_KEYWORDS:
        if kw in name:
            name_vetoed.append(kw)
    if name_vetoed:
        score -= 100
        reasons.append(f"Veto: name indicates non-strip venue: {name_vetoed}")

    # Nearby tenants: casino, zipline, outlet store brands
    veto_tenants = [
        p.get("name", "?")
        for p in nearby
        if any(kw in p.get("name", "").lower() for kw in VETO_TENANT_KEYWORDS)
    ]
    if veto_tenants:
        score -= 80
        reasons.append(
            f"Veto: nearby tenants indicate non-strip venue (casino/outlet/zipline): {veto_tenants}"
        )

    # --- Direct type signals ---
    if place_types & STRIP_CENTER_TYPES:
        score += 60
        matched = place_types & STRIP_CENTER_TYPES
        reasons.append(f"Place type includes strip-center category: {matched}")

    for excl in EXCLUSION_TYPES:
        if excl in place_types:
            score -= 50
            reasons.append(f"Exclusion type present: '{excl}'")
            break  # one exclusion is enough

    # --- Name keyword signals (geocoded place) ---
    matched_name_kw = [kw for kw in STRIP_CENTER_NAME_KEYWORDS if kw in name]
    if matched_name_kw:
        score += min(30, len(matched_name_kw) * 10)
        reasons.append(f"Name contains strip-center keywords: {matched_name_kw}")

    matched_excl_name = [kw for kw in EXCLUSION_NAME_KEYWORDS if kw in name]
    if matched_excl_name:
        score -= 40
        reasons.append(f"Name contains exclusion keywords: {matched_excl_name}")

    # --- Text search results (named place at address) ---
    # Geocoding returns types like 'premise'/'street_address' for the raw
    # geometry.  Text search finds the named establishment at the address,
    # which may be a strip center with a proper name.
    best_text_name: str | None = None
    for tr in text_results[:5]:  # inspect top 5 candidates
        tr_name = tr.get("name", "")
        tr_name_lower = tr_name.lower()
        tr_types = set(tr.get("types", []))

        # If the text-search result itself is typed as a strip/shopping center
        if tr_types & STRIP_CENTER_TYPES:
            score += 50
            best_text_name = best_text_name or tr_name
            reasons.append(
                f"Text search found named strip/shopping center: '{tr_name}' "
                f"(types: {tr_types & STRIP_CENTER_TYPES})"
            )
            break

        # Check name keywords on the text-search result
        ts_name_kw = [kw for kw in STRIP_CENTER_NAME_KEYWORDS if kw in tr_name_lower]
        ts_excl_kw = [kw for kw in EXCLUSION_NAME_KEYWORDS if kw in tr_name_lower]
        ts_veto_kw = [kw for kw in VETO_NAME_KEYWORDS if kw in tr_name_lower]
        if "mall" in tr_name_lower and "strip mall" not in tr_name_lower:
            ts_veto_kw.append("mall")
        if ts_name_kw and not ts_excl_kw and not ts_veto_kw:
            boost = min(40, len(ts_name_kw) * 15)
            score += boost
            best_text_name = best_text_name or tr_name
            reasons.append(
                f"Text search found named place with strip-center keywords: "
                f"'{tr_name}' {ts_name_kw} (+{boost})"
            )
            break  # strongest hit is enough

    # --- Nearby places analysis ---
    nearby_types: list[set] = [set(p.get("types", [])) for p in nearby]

    # Build a summary of types for each nearby tenant for transparency
    def _tenant_type_label(p: dict) -> str:
        ptypes = set(p.get("types", []))
        matched = ptypes & TENANT_TYPES
        label = p.get("name", "?")
        if matched:
            label += f" [{', '.join(sorted(matched))}]"
        return label

    # --- Anchor tenant detection ---
    # Grocery stores and big-box retailers indicate an *anchored* center,
    # which disqualifies the property as an unanchored strip retail center.
    anchored = False
    anchor_names: list[str] = []
    for p in nearby:
        p_name = p.get("name", "").lower()
        p_types = set(p.get("types", []))
        if (p_types & ANCHOR_TYPES) or any(kw in p_name for kw in ANCHOR_NAME_KEYWORDS):
            anchored = True
            anchor_names.append(p.get("name", "?"))

    if anchored:
        score -= 60
        reasons.append(
            f"Anchor tenant(s) detected nearby — anchored center, not unanchored strip retail: "
            f"{anchor_names}"
        )

    # --- Junior anchor tenant detection ---
    # Soft-goods retailers (Marshalls, TJ Maxx, Ross, etc.) signal a power center
    # or lifestyle center rather than an unanchored neighborhood strip center.
    # Uses word-boundary matching to avoid false positives (e.g. "Ross" ≠ "Crossroads").
    already_flagged = {n.lower() for n in anchor_names}
    junior_anchor_names: list[str] = []
    for p in nearby:
        p_name = p.get("name", "?")
        if p_name.lower() in already_flagged:
            continue  # already counted as a full anchor
        if _matches_junior_anchor(p_name):
            junior_anchor_names.append(p_name)
            already_flagged.add(p_name.lower())

    if junior_anchor_names:
        anchored = True
        score -= 40
        reasons.append(
            f"Junior anchor tenant(s) detected nearby — anchored center, not unanchored strip retail: "
            f"{junior_anchor_names}"
        )

    # Count how many nearby results look like small retail tenants.
    # Multiple co-located retail tenants are a very strong strip-center signal.
    tenant_places = [p for p in nearby if set(p.get("types", [])) & TENANT_TYPES]

    # Outparcel businesses (fast food drive-throughs, banks, gas stations) sit on
    # standalone pads adjacent to centers — they are NOT inline strip tenants.
    # Exclude them from the inline-tenant count so they don't inflate the score.
    outparcel_places = [p for p in nearby if _is_outparcel(p)]
    strip_tenant_places = [p for p in tenant_places if not _is_outparcel(p)]
    tenant_count = len(strip_tenant_places)

    # If outparcels dominate the nearby list without meaningful inline tenants,
    # the surrounding context is scattered pads, not a strip center.
    outparcel_count = len(outparcel_places)
    if outparcel_count >= 3 and outparcel_count >= len(strip_tenant_places):
        penalty = min(30, outparcel_count * 5)
        score -= penalty
        outparcel_names = [p.get("name", "?") for p in outparcel_places]
        reasons.append(
            f"Nearby businesses dominated by outparcel-typical uses "
            f"(fast food/banks/gas stations), not inline strip tenants: "
            f"{outparcel_names} (-{penalty})"
        )

    if tenant_count >= 6:
        score += 70
        tenant_labels = "; ".join(_tenant_type_label(p) for p in strip_tenant_places)
        reasons.append(
            f"{tenant_count} nearby inline tenant-type businesses found (radius 100 m) — "
            f"strong multi-tenant retail cluster: {tenant_labels}"
        )
    elif tenant_count >= 4:
        score += 45
        tenant_labels = "; ".join(_tenant_type_label(p) for p in strip_tenant_places)
        reasons.append(
            f"{tenant_count} nearby inline tenant-type businesses found (radius 100 m): {tenant_labels}"
        )
    elif tenant_count >= 2:
        score += 20
        tenant_labels = "; ".join(_tenant_type_label(p) for p in strip_tenant_places)
        reasons.append(
            f"{tenant_count} nearby inline tenant-type businesses found (radius 100 m): {tenant_labels}"
        )
    elif tenant_count == 1:
        score -= 20
        reasons.append(
            f"Only 1 nearby inline tenant-type business — likely single-tenant property, not a strip center: "
            f"{_tenant_type_label(strip_tenant_places[0])}"
        )
    else:
        score -= 10
        reasons.append("No nearby tenant-type businesses found — likely not a multi-tenant strip center")

    # If a nearby result IS a shopping_mall/strip center itself, boost
    nearby_strip = sum(1 for t in nearby_types if t & STRIP_CENTER_TYPES)
    if nearby_strip:
        score += 20
        reasons.append(f"{nearby_strip} nearby result(s) classified as shopping/strip center")

    # Broader exclusion-type density (non-anchor) still signals non-strip context
    nearby_excl = sum(
        1 for p in nearby
        if set(p.get("types", [])) & (EXCLUSION_TYPES - ANCHOR_TYPES)
    )
    if nearby_excl >= 3 and tenant_count < 4:
        score -= 15
        reasons.append(f"{nearby_excl} nearby exclusion-type places suggest non-strip context")

    return score, reasons, best_text_name, anchored


def classify(address: str) -> dict:
    """
    Main classification pipeline.
    Returns a result dict with: address, is_strip_center, confidence, reasoning, raw.
    """
    # Validate API key format first
    api_key = os.getenv("GOOGLE_PLACES_API_KEY", "")
    is_valid_key, key_issues = validate_api_key(api_key)
    if not is_valid_key:
        error_msg = f"Invalid Google Places API key: {'; '.join(key_issues)}"
        logger.error(error_msg)
        raise ValueError(error_msg)

    # Validate address format
    is_valid_addr, addr_issues = validate_address(address)
    if not is_valid_addr:
        logger.warning(f"Address validation issues: {'; '.join(addr_issues)}")
        # Continue processing but log the issues

    # Step 1: Geocode
    geo = geocode_address(address)
    if not geo:
        return {
            "address": address,
            "is_strip_center": None,
            "anchored": "NO",
            "confidence": 0,
            "reasoning": ["Could not geocode the provided address."] + addr_issues,
            "raw": {},
        }

    # Step 2: Place details for the geocoded place_id
    place = get_place_details(geo["place_id"]) or {}

    # Step 3: Nearby search to enrich context
    nearby = nearby_search(geo["lat"], geo["lng"], radius=100)

    # Step 4: Text search — find the named establishment at this address.
    # Geocoding resolves street geometry and returns generic types like
    # 'premise' or 'street_address'; text search finds the actual named
    # place (e.g. "Parkway Central Shopping Center") indexed at the same
    # location.  If the geocoded place already has a non-generic name, include
    # it in the query so the text search can match it directly.
    place_name = place.get("name", "")
    geocoded_generic = {"premise", "street_address", "route", "establishment", "point_of_interest"}
    geocoded_types_set = set(place.get("types", []))
    if place_name and not (geocoded_types_set <= geocoded_generic):
        text_query = f"{place_name} {address}"
    else:
        text_query = address
    text_results = text_search(text_query, geo["lat"], geo["lng"], radius=200)

    # Step 4b: Address-level veto — specific known entertainment districts
    address_lower = (geo.get("formatted_address") or address).lower()
    address_veto_reasons = []
    if "fremont street" in address_lower:
        address_veto_reasons.append("Address is on Fremont Street (Las Vegas entertainment district)")

    # Step 5: Score
    score, reasons, best_text_name, anchored = score_place(place, nearby, text_results)
    if address_veto_reasons:
        score -= 100
        reasons = address_veto_reasons + reasons

    # Step 6: Map score to verdict + confidence
    # Score range: -100 (definitely not) to +100 (definitely yes)
    # Threshold: positive score → yes, zero or negative → no
    is_strip_center = score > 0
    # Confidence: 0–100%, derived from absolute score magnitude
    confidence = min(100, abs(score))

    result = "YES" if is_strip_center else "NO"

    # Prefer the text-search-discovered name over the geocoded place name
    # when the geocoded result is a generic address type.
    generic_geo_types = {"premise", "street_address", "route", "establishment"}
    display_name = place.get("name")
    if best_text_name and (not display_name or geocoded_types_set <= generic_geo_types | {"point_of_interest"}):
        display_name = best_text_name

    nearby_summary = [
        {"name": p.get("name", "?"), "types": p.get("types", [])}
        for p in nearby
    ]

    return {
        "address": geo["formatted_address"],
        "is_strip_center": result,
        "anchored": "YES" if anchored else "NO",
        "confidence": confidence,
        "reasoning": reasons if reasons else ["No strong signals found either way."],
        "raw": {
            "place_name": display_name,
            "place_types": place.get("types", []),
            "score": score,
            "nearby_count": len(nearby),
            "nearby_places": nearby_summary,
            "text_search_count": len(text_results),
        },
    }


def print_result(result: dict) -> None:
    verdict = result["is_strip_center"]
    if verdict is None:
        verdict_str = "UNKNOWN"
        symbol = "?"
    elif verdict == "YES":
        verdict_str = "YES — this appears to be a strip center"
        symbol = "+"
    else:
        verdict_str = "NO — this does not appear to be a strip center"
        symbol = "-"

    print()
    print(f"  Address   : {result['address']}")
    print(f"  Result    : [{symbol}] {verdict_str}")
    print(f"  Anchored  : {result.get('anchored', 'NO')}")
    print(f"  Confidence: {result['confidence']}%")
    print(f"  Reasoning :")
    for r in result["reasoning"]:
        print(f"    - {r}")
    if result["raw"].get("place_name"):
        print(f"  Place name: {result['raw']['place_name']}")
        print(f"  Place types: {result['raw']['place_types']}")
    print(f"  Nearby places (100 m, up to 40): {result['raw'].get('nearby_count', 0)}")
    print(f"  Text search results : {result['raw'].get('text_search_count', 0)}")
    print()


def run_batch(input_path: str = None, output_path: str = None) -> None:
    """Read addresses.csv, classify each row, and write results.csv."""
    if input_path is None:
        input_path = config.default_input_file
    if output_path is None:
        output_path = config.default_output_file
    
    logger.info(f"Starting batch processing: {input_path} -> {output_path}")
    
    # Validate CSV format first
    required_columns = ["address"]
    is_valid, issues = validate_csv_format(input_path, required_columns)
    if not is_valid:
        logger.error(f"CSV format validation failed:")
        for issue in issues:
            logger.error(f"  - {issue}")
        raise ValueError(f"Invalid CSV format: {'; '.join(issues)}")
    
    # Validate CSV data
    is_valid, data_issues = validate_csv_data(input_path, "address")
    if not is_valid:
        logger.warning(f"CSV data validation found issues:")
        for issue in data_issues:
            logger.warning(f"  - {issue}")
        logger.info("Proceeding with batch processing despite data issues...")
    
    try:
        with open(input_path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    except FileNotFoundError:
        logger.error(f"Input file not found: {input_path}")
        raise
    except Exception as e:
        logger.error(f"Error reading input file: {e}")
        raise

    total = len(rows)
    if total == 0:
        logger.warning("No rows found in input CSV.")
        return

    logger.info(f"Processing {total} addresses")
    
    fieldnames = ["name", "metro", "address", "result", "anchored", "confidence", "place_name", "nearby_count", "tenants"]

    try:
        with open(output_path, "w", newline="", encoding="utf-8") as out_f:
            writer = csv.DictWriter(out_f, fieldnames=fieldnames)
            writer.writeheader()

            # Detect column names from actual headers
            headers = rows[0].keys() if rows else []
            name_col = next((h for h in headers if h.lower() == "name"), None)
            address_col = next((h for h in headers if h.lower() == "address"), None)
            metro_col = next((h for h in headers if h.lower() in ("metro name", "metro")), None)

            if not address_col:
                raise ValueError("No address column found in CSV. Expected column named 'address'")

            # Set up progress tracking
            progress_callback = create_progress_callback(total, "Classifying addresses")
            completed = 0
            
            def process_row(args):
                i, row = args
                name = row.get(name_col, "").strip() if name_col else ""
                metro = row.get(metro_col, "").strip() if metro_col else ""
                address = row.get(address_col, "").strip() if address_col else ""
                
                if not address:
                    logger.warning(f"Row {i}: Empty address, skipping")
                    return i, {
                        "name": name,
                        "metro": metro,
                        "address": address,
                        "result": "ERROR",
                        "anchored": "NO",
                        "confidence": 0,
                        "place_name": "",
                        "nearby_count": 0,
                        "tenants": "",
                    }
                
                try:
                    result = classify(address)
                    raw = result["raw"]
                    tenants = ", ".join(p["name"] for p in raw.get("nearby_places", []))
                    return i, {
                        "name": name,
                        "metro": metro,
                        "address": result["address"],
                        "result": result["is_strip_center"] or "UNKNOWN",
                        "anchored": result.get("anchored", "NO"),
                        "confidence": result["confidence"],
                        "place_name": raw.get("place_name") or "",
                        "nearby_count": raw.get("nearby_count", 0),
                        "tenants": tenants,
                    }
                except Exception as e:
                    error_msg = format_error_message(e, f"Row {i} ({address})")
                    logger.error(error_msg)
                    return i, {
                        "name": name,
                        "metro": metro,
                        "address": address,
                        "result": "ERROR",
                        "anchored": "NO",
                        "confidence": 0,
                        "place_name": "",
                        "nearby_count": 0,
                        "tenants": "",
                    }

            output_rows = [None] * (total + 1)
            
            with ThreadPoolExecutor(max_workers=config.classification.max_workers) as executor:
                futures = {}
                for i, row in enumerate(rows, start=1):
                    futures[executor.submit(process_row, (i, row))] = i
                    if i < total:
                        time.sleep(config.classification.batch_delay)
                        
                for future in as_completed(futures):
                    i, row_data = future.result()
                    output_rows[i] = row_data
                    completed += 1
                    progress_callback(completed, f"Row {i}")

            for i in range(1, total + 1):
                if output_rows[i]:
                    writer.writerow(output_rows[i])

    except Exception as e:
        logger.error(f"Batch processing failed: {e}")
        raise
    
    logger.info(f"Batch processing completed. Results saved to {output_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Classify whether a property address is a strip center."
    )
    parser.add_argument(
        "--batch", action="store_true",
        help="Run in batch mode, reading from addresses.csv"
    )
    parser.add_argument(
        "--input", default=None, metavar="FILE",
        help=f"Input CSV file for batch mode (default: {config.default_input_file})"
    )
    parser.add_argument(
        "--output", default=None, metavar="FILE",
        help=f"Output CSV file for batch mode (default: {config.default_output_file})"
    )
    parser.add_argument("address", nargs="?", help="Property address to classify")
    parser.add_argument(
        "--json", action="store_true", dest="as_json",
        help="Output result as JSON"
    )
    parser.add_argument(
        "--verbose", action="store_true",
        help="Enable verbose logging"
    )
    parser.add_argument(
        "--budget", type=float, metavar="AMOUNT",
        help="Set daily budget limit (e.g., --budget 10.00 for $10/day)"
    )
    parser.add_argument(
        "--show-costs", action="store_true",
        help="Show current API cost summary"
    )
    args = parser.parse_args()
    
    # Set up logging with verbose flag
    global logger
    logger = setup_logging(args.verbose)
    
    # Set budget limit if specified
    if args.budget:
        set_budget_limit(args.budget)
    
    # Show cost summary if requested
    if args.show_costs:
        show_cost_info()
        return

    if args.batch:
        try:
            run_batch(args.input, args.output)
        except FileNotFoundError as e:
            logger.error(f"File not found: {e}")
            sys.exit(1)
        except ValueError as e:
            logger.error(f"Configuration error: {e}")
            sys.exit(1)
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            sys.exit(1)
        return

    if not args.address:
        parser.error("address is required when not using --batch")
    
    if not validate_address(args.address)[0]:
        is_valid, issues = validate_address(args.address)
        logger.error(f"Invalid address format: {args.address}")
        for issue in issues:
            logger.error(f"  - {issue}")
        sys.exit(1)

    try:
        result = classify(args.address)
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        sys.exit(1)
    except requests.RequestException as e:
        logger.error(f"API request failed: {e}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)

    if args.as_json:
        print(json.dumps(result, indent=2))
    else:
        print_result(result)


if __name__ == "__main__":
    main()
