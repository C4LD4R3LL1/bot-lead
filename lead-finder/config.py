# ============================================================
#  config.py — ALTERE AQUI para mudar ramo e cidade
# ============================================================

# Ramo de negócio pesquisado
# Exemplos: "barbearia", "pizzaria", "salão de beleza",
#           "mecânica", "farmácia", "pet shop", "dentista"
BUSINESS_TYPE = "advogado"

# Cidades para buscar (pode colocar várias)
CITIES = [
    "Londrina, Paraná, Brasil",
    "Maringá, Paraná, Brasil",
    "Apucarana, Paraná, Brasil"
]

# ---- Filtros de resultado --------------------------------
# Buscar apenas empresas SEM website? True = só sem site
ONLY_WITHOUT_WEBSITE = True

# Número máximo de resultados por cidade (max: 60 com paginação)
MAX_RESULTS_PER_CITY = 60

# ---- Método de busca ------------------------------------
# "google_places" → usa API do Google (mais confiável, requer chave)
# "scraper"       → scraping gratuito via Playwright (sem chave)
SEARCH_METHOD = "scraper"

# ---- API Key (Google Places) ----------------------------
# Deixe vazio "" se usar SEARCH_METHOD = "scraper"
# Ou crie um arquivo .env com: GOOGLE_API_KEY=sua_chave_aqui
GOOGLE_API_KEY = ""   # fallback se não usar .env

# ---- Saída ----------------------------------------------
OUTPUT_DIR = "output"
OUTPUT_FORMAT = "csv"   # "csv" ou "json"
