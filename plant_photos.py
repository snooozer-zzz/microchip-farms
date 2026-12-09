"""Find an example photo of a plant species.

Tries iNaturalist first (photos of real plants, with credits), then Wikipedia.
Both are free and need no API key.
"""
from urllib.parse import quote

import requests

HEADERS = {"User-Agent": "FarmAssistant/1.0 (farming helper app)"}


def _inaturalist(name: str) -> dict | None:
    r = requests.get("https://api.inaturalist.org/v1/taxa",
                     params={"q": name, "is_active": "true", "per_page": 10},
                     headers=HEADERS, timeout=10)
    r.raise_for_status()
    for taxon in r.json().get("results", []):
        photo = taxon.get("default_photo") or {}
        if taxon.get("iconic_taxon_name") == "Plantae" and photo.get("medium_url"):
            return {
                "url": photo["medium_url"],
                "credit": photo.get("attribution", ""),
                "link": f"https://www.inaturalist.org/taxa/{taxon['id']}",
                "source": "iNaturalist",
            }
    return None


def _wikipedia(name: str) -> dict | None:
    title = quote(name.strip().replace(" ", "_"))
    r = requests.get(f"https://en.wikipedia.org/api/rest_v1/page/summary/{title}",
                     headers=HEADERS, timeout=10)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    data = r.json()
    image = (data.get("originalimage") or data.get("thumbnail") or {}).get("source")
    if not image or data.get("type") == "disambiguation":
        return None
    return {
        "url": image,
        "credit": "Wikipedia / Wikimedia Commons",
        "link": data.get("content_urls", {}).get("desktop", {}).get("page", ""),
        "source": "Wikipedia",
    }


def reference_photo(scientific_name: str, common_name: str = "") -> dict | None:
    """Return {url, credit, link, source} or None if nothing was found."""
    for name in (scientific_name, common_name):
        if not name or not name.strip():
            continue
        for finder in (_inaturalist, _wikipedia):
            try:
                found = finder(name)
            except Exception:
                found = None  # network problem or unexpected reply: try the next source
            if found:
                return found
    return None
