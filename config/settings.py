"""
Configurações do LinkedIn Crawler
"""
from pathlib import Path

# Diretórios base
BASE_DIR = Path(__file__).parent.parent
SRC_DIR = BASE_DIR / "src"
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"

# Configurações do Crawler
CRAWLER_CONFIG = {
    "headless": True,
    "timeout": 30000,  # 30 segundos
    "delay_range": (2, 5),  # Delay entre 2-5 segundos
    "max_retries": 3,
    "concurrent_limit": 2,  # Máximo de navegadores simultâneos
}

# Configurações do LinkedIn
LINKEDIN_CONFIG = {
    "base_url": "https://www.linkedin.com",
    "jobs_search_url": "https://www.linkedin.com/jobs/search/",
    "login_url": "https://www.linkedin.com/login",
}

# Configurações de busca padrão
DEFAULT_SEARCH_PARAMS = {
    "keywords": ["python", "data engineer", "backend developer"],
    "location": "Brasil",
    "date_posted": "past-week",  # past-24h, past-week, past-month
    # entry, associate, mid, senior, director, executive
    "experience_level": ["entry", "associate", "mid"],
    # full-time, part-time, contract, temporary, internship
    "job_type": ["full-time", "contract"],
    "remote": True,  # True para incluir remote
}

# User Agents para rotação
USER_AGENTS = [
    (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) "
        "Gecko/20100101 Firefox/120.0"
    ),
    (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:120.0) "
        "Gecko/20100101 Firefox/120.0"
    ),
]

# Configurações de output
OUTPUT_CONFIG = {
    "format": "json",  # json, csv, xlsx
    "include_description": True,
    "include_company_info": True,
    "max_jobs_per_search": 100,
}

# Configurações de proxy (opcional)
PROXY_CONFIG = {
    "enabled": False,
    "rotation": True,
    "proxies": [
        # Adicione seus proxies aqui se necessário
        # {"http": "http://proxy1:port", "https": "https://proxy1:port"},
    ],
}

# Configurações de logging
LOGGING_CONFIG = {
    "level": "INFO",
    "format": (
        "{time:YYYY-MM-DD HH:mm:ss} | {level} | " "{name}:{function}:{line} | {message}"
    ),
    "rotation": "10 MB",
    "retention": "7 days",
}

# Seletores CSS para o LinkedIn
LINKEDIN_SELECTORS = {
    "job_cards": "div[data-view-name='job-card']",
    "job_title": "h3.base-search-card__title a",
    "company_name": "h4.base-search-card__subtitle a",
    "location": "span.job-search-card__location",
    "job_link": "h3.base-search-card__title a",
    "posted_date": "time",
    "job_description": "div.show-more-less-html__markup",
    "job_criteria": "ul.description__job-criteria-list",
    "apply_button": "button[data-control-name='jobdetails_topcard_inapply']",
    "load_more": "button[aria-label='Veja mais vagas']",
    "search_results": "ul.jobs-search__results-list",
}

# Headers HTTP padrão
DEFAULT_HEADERS = {
    "Accept": (
        "text/html,application/xhtml+xml,application/xml;q=0.9," "image/webp,*/*;q=0.8"
    ),
    "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
    "DNT": "1",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Cache-Control": "max-age=0",
}
