"""
Crawler principal para jobs do LinkedIn
"""
import asyncio
import json
import csv
from datetime import datetime
from pathlib import Path
from typing import List, Dict
from urllib.parse import urlencode

try:
    from playwright.async_api import async_playwright
except ImportError:
    async_playwright = None

from src.models.job_model import LinkedInJob, SearchResult
from src.utils.delay_manager import DelayManager, RateLimiter, RetryManager
from src.utils.user_agent_manager import (
    UserAgentManager, ProxyManager,
    get_realistic_viewport, generate_browser_args
)
from src.crawler.job_parser import LinkedInJobParser
from src.utils.linkedin_auth import LinkedInAuth
from config.settings import LINKEDIN_CONFIG, LINKEDIN_SELECTORS


class LinkedInCrawler:
    """Crawler principal para vagas do LinkedIn"""
    
    def __init__(self,
                 headless: bool = True,
                 max_concurrent: int = 2,
                 enable_proxy: bool = False,
                 enable_auth: bool = True):
        """
        Args:
            headless: Modo headless
            max_concurrent: Máximo de navegadores simultâneos
            enable_proxy: Habilitar rotação de proxy
            enable_auth: Habilitar autenticação automática
        """
        self.headless = headless
        self.max_concurrent = max_concurrent
        self.enable_proxy = enable_proxy
        self.enable_auth = enable_auth
        
        # Managers
        self.delay_manager = DelayManager()
        self.rate_limiter = RateLimiter(max_requests=10, time_window=60)
        self.retry_manager = RetryManager()
        self.ua_manager = UserAgentManager()
        self.proxy_manager = ProxyManager() if enable_proxy else None
        self.parser = LinkedInJobParser()
        self.auth = LinkedInAuth() if enable_auth else None
        
        # Estado
        self.browser = None
        self.semaphore = asyncio.Semaphore(max_concurrent)
        
        # Estatísticas
        self.stats = {
            "jobs_found": 0,
            "jobs_scraped": 0,
            "errors": 0,
            "start_time": None,
            "end_time": None
        }
    
    async def __aenter__(self):
        """Context manager entry"""
        await self.start()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        await self.close()
    
    async def start(self):
        """Inicia o crawler"""
        try:
            if not async_playwright:
                raise ImportError("Playwright não está instalado")
            
            playwright = await async_playwright().start()
            
            # Configura argumentos do navegador
            browser_args = generate_browser_args(self.headless)
            
            self.browser = await playwright.chromium.launch(
                headless=self.headless,
                args=browser_args
            )
            
            print("Crawler inicializado com sucesso")
            
        except Exception as e:
            print(f"Erro ao inicializar crawler: {e}")
            raise
    
    async def close(self):
        """Fecha o crawler"""
        if self.browser:
            await self.browser.close()
            print("Crawler finalizado")
    
    async def search_jobs(
            self,
            keywords: List[str],
            location: str = "Brasil",
            max_jobs: int = 100,
            include_details: bool = True
    ) -> SearchResult:
        """
        Busca jobs no LinkedIn
        
        Args:
            keywords: Lista de palavras-chave
            location: Localização da busca
            max_jobs: Máximo de jobs para coletar
            include_details: Se deve extrair detalhes completos
        
        Returns:
            SearchResult com jobs encontrados
        """
        self.stats["start_time"] = datetime.now()
        
        # Cria resultado da busca
        search_query = " OR ".join(keywords)
        result = SearchResult(
            search_query=search_query,
            search_location=location
        )
        
        try:
            print(f"Iniciando busca: '{search_query}' em '{location}'")
            
            # Executa busca
            jobs = await self._execute_search(
                keywords=keywords,
                location=location,
                max_jobs=max_jobs,
                include_details=include_details
            )
            
            # Processa resultados
            for job in jobs:
                result.add_job(job)
            
            result.total_found = len(jobs)
            result.calculate_success_rate()
            
            self.stats["jobs_found"] = result.total_found
            self.stats["jobs_scraped"] = result.total_scraped
            
            print(f"Busca concluída: {result.total_scraped}/{result.total_found} jobs")
            
        except Exception as e:
            error_msg = f"Erro na busca: {str(e)}"
            result.errors.append(error_msg)
            print(error_msg)
            self.stats["errors"] += 1
        
        finally:
            self.stats["end_time"] = datetime.now()
            if self.stats["start_time"]:
                execution_time = (self.stats["end_time"] - self.stats["start_time"]).total_seconds()
                result.execution_time = execution_time
        
        return result
    
    async def _execute_search(
            self,
            keywords: List[str],
            location: str,
            max_jobs: int,
            include_details: bool
    ) -> List[LinkedInJob]:
        """Executa a busca principal"""
        
        async with self.semaphore:
            # Cria nova página
            page = await self._create_page()
            
            try:
                # Monta URL de busca
                search_url = self._build_search_url(keywords, location)
                print(f"URL de busca: {search_url}")
                
                # Navega para página de busca
                await self.rate_limiter.acquire()
                await page.goto(search_url, wait_until="networkidle")
                await self.delay_manager.wait()
                
                # Extrai jobs da página de busca
                jobs = await self._extract_jobs_from_search(
                    page, keywords, max_jobs
                )
                
                # Extrai detalhes se solicitado
                if include_details and jobs:
                    jobs = await self._extract_job_details(jobs, page)
                
                return jobs
                
            except Exception as e:
                print(f"Erro na execução da busca: {e}")
                self.delay_manager.on_error("search_error")
                return []
            
            finally:
                await page.close()
    
    async def _create_page(self):
        """Cria uma nova página configurada"""
        if not self.browser:
            raise RuntimeError("Browser não inicializado")

        # Tenta carregar sessão salva se autenticação estiver habilitada
        context = None
        if self.auth:
            context = await self.auth.load_session(self.browser)
        
        # Se não conseguiu carregar sessão, cria novo contexto
        if not context:
            # Cria contexto do navegador
            context_options = {
                "viewport": get_realistic_viewport(),
                "user_agent": self.ua_manager.get_random_agent(),
                "extra_http_headers": self.ua_manager.generate_headers()
            }
            
            # Adiciona proxy se habilitado
            if self.proxy_manager:
                proxy = self.proxy_manager.get_proxy()
                if proxy:
                    context_options["proxy"] = proxy
            
            context = await self.browser.new_context(**context_options)
        
        # Cria página
        page = await context.new_page()
        
        # Remove detecção de automação
        await page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined,
            });
            
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5],
            });
            
            Object.defineProperty(navigator, 'languages', {
                get: () => ['pt-BR', 'pt', 'en'],
            });
            
            window.chrome = {
                runtime: {},
            };
        """)
        
        # Realiza autenticação se necessário
        if self.auth and not self.auth.is_authenticated:
            print("🔐 Realizando autenticação no LinkedIn...")
            if await self.auth.login(page):
                # Salva sessão para uso futuro
                await self.auth.save_session(context)
                print("✅ Autenticação realizada com sucesso!")
            else:
                print("❌ Falha na autenticação - continuando sem login")
        
        return page
    
    def _build_search_url(self, keywords: List[str], location: str) -> str:
        """Constrói URL de busca do LinkedIn"""
        
        # Parâmetros base
        params = {
            "keywords": " OR ".join(keywords),
            "location": location,
            "locationId": "",  # LinkedIn auto-detecta
            "geoId": "",
            "sortBy": "DD",  # Mais recente primeiro
            "f_TPR": "r604800",  # Última semana
            "f_E": "2,3",  # Entry e Associate level
            "f_JT": "F",  # Full-time
            "start": "0"
        }
        
        base_url = LINKEDIN_CONFIG["jobs_search_url"]
        return f"{base_url}?{urlencode(params)}"
    
    async def _extract_jobs_from_search(
            self,
            page,
            keywords: List[str],
            max_jobs: int
    ) -> List[LinkedInJob]:
        """Extrai jobs da página de busca"""
        jobs = []
        processed_jobs = set()
        
        try:
            page_number = 1
            
            while len(jobs) < max_jobs:
                print(f"Processando página {page_number}...")
                
                # Aguarda carregamento dos jobs
                await page.wait_for_selector(
                    LINKEDIN_SELECTORS["search_results"],
                    timeout=30000
                )
                
                # Extrai cards de jobs
                job_cards = await page.query_selector_all(
                    LINKEDIN_SELECTORS["job_cards"]
                )
                
                if not job_cards:
                    print("Nenhum job encontrado na página")
                    break
                
                # Processa cada card
                for card in job_cards:
                    if len(jobs) >= max_jobs:
                        break
                    
                    try:
                        job = await self.parser.parse_job_card(
                            card, page, keywords
                        )
                        
                        if job and job.job_id not in processed_jobs:
                            jobs.append(job)
                            processed_jobs.add(job.job_id)
                            print(f"Job extraído: {job.title} @ "
                                  f"{job.company.name}")
                            
                            # Delay entre extrações
                            await self.delay_manager.wait()
                            self.delay_manager.on_success()
                            
                    except Exception as e:
                        print(f"Erro ao processar job card: {e}")
                        self.delay_manager.on_error("job_parse_error")
                        continue
                
                # Verifica se há próxima página
                if not await self._go_to_next_page(page):
                    print("Não há mais páginas")
                    break
                
                page_number += 1
                await self.delay_manager.wait(5)  # Delay maior entre páginas
        
        except Exception as e:
            print(f"Erro na extração de jobs: {e}")
            self.delay_manager.on_error("extraction_error")
        
        return jobs
    
    async def _go_to_next_page(self, page) -> bool:
        """Vai para próxima página de resultados"""
        try:
            # Procura botão "Next" ou "Próximo"
            next_selectors = [
                "button[aria-label='Next']",
                "button[aria-label='Próximo']",
                "a[aria-label='Next']",
                "a[aria-label='Próximo']"
            ]
            
            for selector in next_selectors:
                next_button = await page.query_selector(selector)
                if next_button:
                    # Verifica se botão está habilitado
                    disabled = await next_button.get_attribute("disabled")
                    if disabled:
                        return False
                    
                    # Clica no botão
                    await next_button.click()
                    await page.wait_for_load_state("networkidle")
                    return True
            
            return False
            
        except Exception as e:
            print(f"Erro ao ir para próxima página: {e}")
            return False
    
    async def _extract_job_details(
            self,
            jobs: List[LinkedInJob],
            page
    ) -> List[LinkedInJob]:
        """Extrai detalhes completos dos jobs"""
        detailed_jobs = []
        
        print(f"Extraindo detalhes de {len(jobs)} jobs...")
        
        for i, job in enumerate(jobs, 1):
            try:
                print(f"Detalhes {i}/{len(jobs)}: {job.title}")
                
                # Rate limiting
                await self.rate_limiter.acquire()
                
                # Extrai detalhes
                detailed_job = await self.retry_manager.retry_with_backoff(
                    self.parser.parse_job_details, job, page
                )
                
                detailed_jobs.append(detailed_job)
                
                # Delay entre detalhes
                await self.delay_manager.wait()
                self.delay_manager.on_success()
                
            except Exception as e:
                print(f"Erro ao extrair detalhes do job {job.job_id}: {e}")
                detailed_jobs.append(job)  # Adiciona job sem detalhes
                self.delay_manager.on_error("details_error")
                continue
        
        return detailed_jobs
    
    def save_results(
            self,
            result: SearchResult,
            output_dir: str = "data/outputs",
            filename_prefix: str = "linkedin_jobs"
    ) -> Dict[str, str]:
        """
        Salva resultados em diferentes formatos
        
        Args:
            result: Resultado da busca
            output_dir: Diretório de saída
            filename_prefix: Prefixo do arquivo
        
        Returns:
            Dict com paths dos arquivos salvos
        """
        # Cria diretório se não existir
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        # Timestamp para nome do arquivo
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        saved_files = {}
        
        try:
            # Salva JSON
            json_file = output_path / f"{filename_prefix}_{timestamp}.json"
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(result.dict(), f, ensure_ascii=False,
                          indent=2, default=str)
            saved_files['json'] = str(json_file)
            
            # Salva CSV
            if result.jobs:
                csv_file = output_path / f"{filename_prefix}_{timestamp}.csv"
                with open(csv_file, 'w', newline='', encoding='utf-8') as f:
                    if result.jobs:
                        fieldnames = result.jobs[0].to_csv_row().keys()
                        writer = csv.DictWriter(f, fieldnames=fieldnames)
                        writer.writeheader()
                        
                        for job in result.jobs:
                            writer.writerow(job.to_csv_row())
                
                saved_files['csv'] = str(csv_file)
            
            # Salva resumo
            summary_filename = f"{filename_prefix}_summary_{timestamp}.json"
            summary_file = output_path / summary_filename
            with open(summary_file, 'w', encoding='utf-8') as f:
                json.dump(result.get_summary(), f, ensure_ascii=False,
                          indent=2, default=str)
            saved_files['summary'] = str(summary_file)
            
            print(f"Resultados salvos em: {output_path}")
            
        except Exception as e:
            print(f"Erro ao salvar resultados: {e}")
        
        return saved_files
