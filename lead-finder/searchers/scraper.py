# ============================================================
#  searchers/scraper.py
#  Busca gratuita via Google Maps (Playwright headless)
#  Instale: pip install playwright && playwright install chromium
# ============================================================
import re
import time

try:
    from playwright.sync_api import sync_playwright, TimeoutError
except ImportError:
    sync_playwright = None


class ScraperSearcher:
    def search(self, business_type: str, city: str, max_results: int = 40) -> list[dict]:
        if sync_playwright is None:
            raise RuntimeError(
                "Playwright não instalado. Execute:\n"
                "  pip install playwright\n"
                "  playwright install chromium"
            )

        query = f"{business_type} {city}"
        print(f"  🔍 Scraping: {query}")
        results = []

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(locale="pt-BR")

            url = f"https://www.google.com/maps/search/{query.replace(' ', '+')}"

            # Tenta navegar com timeout maior e aguarda seletor do painel.
            for attempt in range(2):
                try:
                    page.goto(url, wait_until="domcontentloaded", timeout=60_000)
                    page.wait_for_selector('div[role="feed"]', timeout=20_000)
                    break
                except TimeoutError:
                    if attempt == 0:
                        time.sleep(2)
                        continue
                    raise

            # Scroll para carregar mais resultados
            panel = page.locator('div[role="feed"]')
            previous_count = 0
            stale_rounds = 0

            while len(results) < max_results and stale_rounds < 5:
                panel.evaluate("el => el.scrollBy(0, 2000)")
                time.sleep(1.5)

                listings = page.locator('div[role="feed"] > div > div[jsaction]').all()
                if len(listings) == previous_count:
                    stale_rounds += 1
                else:
                    stale_rounds = 0
                previous_count = len(listings)

            # Extrai nome e telefone de cada card visível
            listings = page.locator('div[role="feed"] > div > div[jsaction]').all()
            print(f"  ✅ {len(listings)} cards encontrados")

            for card in listings[:max_results]:
                try:
                    card.click()
                    time.sleep(2)

                    name = ""
                    phone = ""
                    has_website = False
                    website = ""
                    address = ""
                    maps_link = ""

                    name_el = page.locator('h1.DUwDvf').first
                    if name_el.count():
                        name = name_el.inner_text().strip()

                    # Telefone aparece em botão com aria-label
                    phone_buttons = page.locator('button[data-item-id^="phone"]').all()
                    if phone_buttons:
                        aria = phone_buttons[0].get_attribute("aria-label") or ""
                        phone = re.sub(r"[^\d\+\(\)\-\s]", "", aria).strip()

                    # Website (link authority)
                    web_links = page.locator('a[data-item-id="authority"]').all()
                    if web_links:
                        website = web_links[0].get_attribute("href") or ""
                        has_website = bool(website)

                    # Endereço (botão de endereço costuma ter data-item-id começando com address)
                    addr_buttons = page.locator('button[data-item-id^="address"]').all()
                    if addr_buttons:
                        addr_label = addr_buttons[0].get_attribute("aria-label") or ""
                        address = addr_label.strip()
                    else:
                        # Tenta pegar texto do elemento de endereço
                        try:
                            addr_el = page.locator('button[jsaction*="address"] span').first
                            if addr_el.count():
                                address = addr_el.inner_text().strip()
                        except Exception:
                            pass

                    # Link do Maps (URL da página)
                    try:
                        maps_link = page.url
                    except Exception:
                        maps_link = ""

                    if name:
                        results.append({
                            "name": name,
                            "phone": phone,
                            "has_website": has_website,
                            "website": website,
                            "address": address,
                            "maps_url": maps_link,
                        })
                except Exception:
                    pass

            browser.close()

        return results
