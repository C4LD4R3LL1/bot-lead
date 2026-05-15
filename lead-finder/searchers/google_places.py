# ============================================================
#  searchers/google_places.py
#  Busca via Google Places API (Text Search + Details)
# ============================================================
import os
import time
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed

class GooglePlacesSearcher:
    BASE_URL = "https://maps.googleapis.com/maps/api/place"

    def __init__(self, api_key: str):
        self.api_key = api_key

    def search(self, business_type: str, city: str, max_results: int = 60) -> list[dict]:
        """Retorna lista de {'name': ..., 'phone': ..., 'has_website': ...}"""
        query = f"{business_type} em {city}"
        print(f"  🔍 Buscando: {query}")

        place_ids = self._text_search(query, max_results)
        print(f"  ✅ {len(place_ids)} lugares encontrados. Buscando detalhes (paralelo)...")

        results = []
        # Paraleliza buscas de detalhes para acelerar (limite moderado de workers)
        max_workers = min(8, max(1, len(place_ids)))
        with ThreadPoolExecutor(max_workers=max_workers) as ex:
            futures = {ex.submit(self._get_details, pid): pid for pid in place_ids}
            for fut in as_completed(futures):
                try:
                    detail = fut.result()
                    if detail:
                        results.append(detail)
                except Exception:
                    # Ignora falhas individuais
                    pass

        return results

    def _text_search(self, query: str, max_results: int) -> list[str]:
        """Retorna lista de place_ids via Text Search (paginado)."""
        ids = []
        next_page_token = None

        while len(ids) < max_results:
            params = {
                "query": query,
                "key": self.api_key,
                "language": "pt-BR",
            }
            if next_page_token:
                params = {"pagetoken": next_page_token, "key": self.api_key}
                time.sleep(2)  # exigido pela API para page tokens

            resp = requests.get(f"{self.BASE_URL}/textsearch/json", params=params, timeout=10)
            data = resp.json()

            if data.get("status") not in ("OK", "ZERO_RESULTS"):
                print(f"  ⚠️  API retornou: {data.get('status')} — {data.get('error_message','')}")
                break

            for place in data.get("results", []):
                ids.append(place["place_id"])
                if len(ids) >= max_results:
                    break

            next_page_token = data.get("next_page_token")
            if not next_page_token:
                break

        return ids

    def _get_details(self, place_id: str) -> dict | None:
        """Busca nome, telefone e website de um place_id."""
        params = {
            "place_id": place_id,
            "fields": "name,formatted_phone_number,international_phone_number,website,formatted_address,url",
            "key": self.api_key,
            "language": "pt-BR",
        }
        resp = requests.get(f"{self.BASE_URL}/details/json", params=params, timeout=10)
        data = resp.json()

        if data.get("status") != "OK":
            return None

        result = data.get("result", {})
        # Prefere international_phone_number quando disponível
        phone = result.get("international_phone_number") or result.get("formatted_phone_number") or ""
        website = result.get("website") or ""
        address = result.get("formatted_address") or ""
        maps_url = result.get("url") or ""

        return {
            "name": result.get("name", ""),
            "phone": phone,
            "has_website": bool(website),
            "website": website,
            "address": address,
            "maps_url": maps_url,
        }
