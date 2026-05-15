#!/usr/bin/env python3
# ============================================================
#  main.py — Lead Finder Bot
#  Execute: python main.py
# ============================================================
import csv
import json
import os
from datetime import date
from pathlib import Path

# Carrega variáveis de .env se existir
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

import config
from searchers import GooglePlacesSearcher, ScraperSearcher


# ---- Resolve API key ------------------------------------
def get_api_key() -> str:
    return os.getenv("GOOGLE_API_KEY") or config.GOOGLE_API_KEY


# ---- Inicializa searcher --------------------------------
def build_searcher():
    method = config.SEARCH_METHOD

    if method == "google_places":
        key = get_api_key()
        if not key:
            raise ValueError(
                "API key não encontrada.\n"
                "Opção 1: crie um arquivo .env com  GOOGLE_API_KEY=sua_chave\n"
                "Opção 2: preencha GOOGLE_API_KEY em config.py\n"
                "Opção 3: mude SEARCH_METHOD para 'scraper' para não precisar de chave."
            )
        return GooglePlacesSearcher(api_key=key)

    if method == "scraper":
        return ScraperSearcher()

    raise ValueError(f"SEARCH_METHOD inválido: '{method}'. Use 'google_places' ou 'scraper'.")


# ---- Salva resultado ------------------------------------
def save_results(leads: list[dict], business_type: str):
    Path(config.OUTPUT_DIR).mkdir(exist_ok=True)
    today = date.today().isoformat()
    slug = business_type.lower().replace(" ", "_")
    base = Path(config.OUTPUT_DIR) / f"leads_{slug}_{today}"

    if config.OUTPUT_FORMAT == "json":
        path = base.with_suffix(".json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(leads, f, ensure_ascii=False, indent=2)
    else:
        path = base.with_suffix(".csv")
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=["name", "phone", "city", "has_website", "website", "address", "maps_url"],
            )
            writer.writeheader()
            writer.writerows(leads)

    print(f"\n💾 Arquivo salvo: {path}")
    return path


# ---- Main -----------------------------------------------
def main():
    print("=" * 50)
    print(f"  Lead Finder — {config.BUSINESS_TYPE.upper()}")
    print(f"  Método: {config.SEARCH_METHOD}")
    print(f"  Apenas sem website: {config.ONLY_WITHOUT_WEBSITE}")
    print("=" * 50)

    searcher = build_searcher()
    all_leads: list[dict] = []

    for city in config.CITIES:
        print(f"\n📍 Cidade: {city}")
        raw = searcher.search(
            business_type=config.BUSINESS_TYPE,
            city=city,
            max_results=config.MAX_RESULTS_PER_CITY,
        )

        # Filtra sem website se configurado
        filtered = [r for r in raw if not r["has_website"]] if config.ONLY_WITHOUT_WEBSITE else raw

        # Filtra sem telefone (não serve como lead de contato)
        filtered = [r for r in filtered if r.get("phone")]

        # Adiciona campo cidade
        for lead in filtered:
            lead["city"] = city

        print(f"  📋 Leads válidos: {len(filtered)} / {len(raw)}")
        all_leads.extend(filtered)

    # Remove duplicatas pelo nome
    seen = set()
    unique_leads = []
    for lead in all_leads:
        key = lead["name"].lower().strip()
        if key not in seen:
            seen.add(key)
            unique_leads.append(lead)

    print(f"\n🎯 Total de leads únicos: {len(unique_leads)}")

    if unique_leads:
        save_results(unique_leads, config.BUSINESS_TYPE)
        print("\n--- Prévia dos primeiros 5 leads ---")
        for lead in unique_leads[:5]:
            site_tag = "❌ sem site" if not lead.get("has_website") else "✅ tem site"
            print(f"  • {lead['name']} | {lead.get('phone','')} | {site_tag}")
            if lead.get("website"):
                print(f"    ↳ site: {lead.get('website')}")
            if lead.get("maps_url"):
                print(f"    ↳ maps: {lead.get('maps_url')}")
    else:
        print("\n⚠️  Nenhum lead encontrado com os filtros atuais.")

    print("\n✅ Concluído!")


if __name__ == "__main__":
    main()
