import httpx
from decimal import Decimal, InvalidOperation
from app.config import get_settings


class RatingLookupError(Exception):
    """OMDb could not give us a trustworthy answer."""


async def fetch_rating(title, year=None):
    s = get_settings()
    if not s.omdb_api_key:
        raise RatingLookupError("OMDB_API_KEY is not configured")

    params = {"apikey": s.omdb_api_key, "t": title, "type": "movie"}
    if year is not None:
        params["y"] = str(year)

    try:
        async with httpx.AsyncClient(timeout=s.omdb_timeout_seconds) as client:
            response = await client.get(s.omdb_base_url, params=params)
    except httpx.HTTPError as exc:
        raise RatingLookupError(f"OMDb request failed: {type(exc).__name__}") from None

    if response.status_code >= 500:
        raise RatingLookupError(f"OMDb server error: HTTP {response.status_code}")

    try:
        data = response.json()
    except ValueError:
        raise RatingLookupError("OMDb returned a non-JSON response") from None
    if not isinstance(data, dict):
        raise RatingLookupError("OMDb returned an unexpected response")

    if str(data.get("Response", "")).lower() != "true":
        error = str(data.get("Error", "unknown error"))
        if "not found" in error.lower():
            return None
        raise RatingLookupError(f"OMDb error: {error}")

    raw = data.get("imdbRating")
    if raw in (None, "", "N/A"):
        return None
    try:
        rating = Decimal(str(raw))
    except InvalidOperation:
        raise RatingLookupError("OMDb returned an invalid rating") from None
    if not rating.is_finite() or rating < 0 or rating > 10:
        raise RatingLookupError("OMDb returned a rating out of range")
    return rating