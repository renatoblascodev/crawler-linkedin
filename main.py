"""
Script principal para execução do LinkedIn Crawler
"""
import argparse
import asyncio
import logging
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import List

from dotenv import load_dotenv

# Carrega variáveis de ambiente
load_dotenv()

# Configuração do path para imports
sys.path.append(str(Path(__file__).parent.parent))

from config.settings import DEFAULT_SEARCH_PARAMS

# Imports do projeto
from src.crawler.linkedin_crawler import LinkedInCrawler

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler("logs/crawler.log"), logging.StreamHandler()],
)
logger = logging.getLogger(__name__)


async def main():
    """Função principal - LinkedIn Crawler com Autenticação"""
    parser = argparse.ArgumentParser(description="LinkedIn Jobs Crawler - Autenticado")

    parser.add_argument(
        "--keywords",
        nargs="+",
        default=["python", "senior", "pleno", "remoto"],
        help='Palavras-chave para busca (ex: python "data engineer")',
    )

    parser.add_argument(
        "--location",
        default="Brasil",
        help='Localização da busca (ex: "São Paulo, Brasil")',
    )

    parser.add_argument(
        "--max-jobs", type=int, default=100, help="Máximo de jobs para coletar"
    )

    parser.add_argument(
        "--headless",
        action="store_true",
        default=False,  # Mudado para False para ver o login
        help="Executar em modo headless",
    )

    parser.add_argument(
        "--no-details",
        action="store_true",
        help="Não extrair detalhes completos dos jobs",
    )

    parser.add_argument(
        "--output-dir", default="data/outputs", help="Diretório para salvar resultados"
    )

    parser.add_argument(
        "--concurrent", type=int, default=1, help="Número de navegadores simultâneos"
    )

    parser.add_argument(
        "--login",
        action="store_true",
        default=True,
        help="Fazer login no LinkedIn automaticamente",
    )

    args = parser.parse_args()

    # Cria diretório de logs se não existir
    Path("logs").mkdir(exist_ok=True)
    Path(args.output_dir).mkdir(parents=True, exist_ok=True)

    logger.info("=== LinkedIn Crawler AUTENTICADO Iniciado ===")
    logger.info(f"Keywords: {args.keywords}")
    logger.info(f"Location: {args.location}")
    logger.info(f"Max jobs: {args.max_jobs}")
    logger.info(f"Headless: {args.headless}")
    logger.info(f"Include details: {not args.no_details}")
    logger.info(f"Login automático: {args.login}")

    try:
        # Inicializa crawler COM autenticação
        async with LinkedInCrawler(
            headless=args.headless,
            max_concurrent=args.concurrent,
            enable_auth=args.login,  # Habilita autenticação
        ) as crawler:
            logger.info("🔐 Iniciando processo de autenticação...")

            # Faz login primeiro se habilitado
            if args.login and crawler.auth:
                login_success = await crawler.auth.login()
                if login_success:
                    logger.info("✅ Login realizado com sucesso!")
                else:
                    logger.warning("⚠️ Login falhou, tentando busca sem auth...")

            logger.info("🔍 Iniciando busca de jobs...")

            # Executa busca
            result = await crawler.search_jobs(
                keywords=args.keywords,
                location=args.location,
                max_jobs=args.max_jobs,
                include_details=not args.no_details,
            )

            # Salva resultados
            saved_files = crawler.save_results(result, output_dir=args.output_dir)

            # Log de resultados
            logger.info("=== ✅ RESULTADOS FINAIS ===")
            logger.info(f"🎯 Jobs encontrados: {result.total_found}")
            logger.info(f"📊 Jobs coletados: {result.total_scraped}")
            logger.info(f"✅ Taxa de sucesso: {result.success_rate:.2f}%")
            logger.info(f"⏱️ Tempo de execução: {result.execution_time:.2f}s")

            if result.errors:
                logger.warning(f"⚠️ Erros: {len(result.errors)}")
                for error in result.errors:
                    logger.error(f"  - {error}")

            # Log de arquivos salvos
            logger.info("📁 Arquivos salvos:")
            for format_type, file_path in saved_files.items():
                logger.info(f"  - {format_type}: {file_path}")

            # Estatísticas das empresas
            if result.jobs:
                companies = {}
                for job in result.jobs:
                    company = job.company.name
                    companies[company] = companies.get(company, 0) + 1

                logger.info("🏢 Top 10 Empresas:")
                companies_sorted = sorted(
                    companies.items(), key=lambda x: x[1], reverse=True
                )
                for company, count in companies_sorted[:10]:
                    logger.info(f"  - {company}: {count} vagas")

            # Log adicional para jobs Python
            python_jobs = [job for job in result.jobs if "python" in job.title.lower()]
            if python_jobs:
                logger.info(f"🐍 Jobs Python encontrados: {len(python_jobs)}")
                for job in python_jobs[:5]:
                    logger.info(f"  - {job.title} - {job.company.name}")
                    if hasattr(job, "salary") and job.salary:
                        logger.info(f"    💰 {job.salary}")

            logger.info("🎉 EXTRAÇÃO CONCLUÍDA COM SUCESSO!")

            return result

    except KeyboardInterrupt:
        logger.info("Execução interrompida pelo usuário")
    except Exception as e:
        logger.error(f"Erro durante execução: {e}")
        raise
    finally:
        logger.info("=== LinkedIn Crawler Finalizado ===")


def run_crawler_with_config(
    keywords: List[str] = None,
    location: str = "Brasil",
    max_jobs: int = 50,
    headless: bool = True,
    include_details: bool = True,
    output_dir: str = "data/outputs",
):
    """
    Função helper para executar crawler programaticamente

    Args:
        keywords: Lista de palavras-chave
        location: Localização da busca
        max_jobs: Máximo de jobs
        headless: Modo headless
        include_details: Incluir detalhes
        output_dir: Diretório de saída

    Returns:
        SearchResult
    """
    if keywords is None:
        keywords = DEFAULT_SEARCH_PARAMS["keywords"]

    async def _run():
        async with LinkedInCrawler(headless=headless) as crawler:
            result = await crawler.search_jobs(
                keywords=keywords,
                location=location,
                max_jobs=max_jobs,
                include_details=include_details,
            )

            crawler.save_results(result, output_dir=output_dir)
            return result

    return asyncio.run(_run())


# Exemplos de uso predefinidos
async def example_python_jobs():
    """Exemplo: Busca vagas de Python"""
    async with LinkedInCrawler(headless=True) as crawler:
        result = await crawler.search_jobs(
            keywords=["python", "django", "flask"],
            location="São Paulo, Brasil",
            max_jobs=30,
        )

        crawler.save_results(result, filename_prefix="python_jobs")
        return result


async def example_data_engineer_jobs():
    """Exemplo: Busca vagas de Data Engineer"""
    async with LinkedInCrawler(headless=True) as crawler:
        result = await crawler.search_jobs(
            keywords=["data engineer", "engenheiro de dados", "big data"],
            location="Brasil",
            max_jobs=50,
        )

        crawler.save_results(result, filename_prefix="data_engineer_jobs")
        return result


async def example_remote_jobs():
    """Exemplo: Busca vagas remotas"""
    async with LinkedInCrawler(headless=True) as crawler:
        result = await crawler.search_jobs(
            keywords=["remote", "remoto", "home office"],
            location="Brasil",
            max_jobs=100,
        )

        crawler.save_results(result, filename_prefix="remote_jobs")
        return result


# Função específica para busca Python Senior/Pleno Remoto
async def busca_python_senior_pleno_remoto():
    """
    Executa busca específica: python senior pleno remoto brasil --max-jobs 100 com detalhes
    VERSÃO OTIMIZADA baseada no main_otimizado.py
    """
    logger.info("🎯 BUSCA ESPECÍFICA: Python Senior/Pleno Remoto Brasil")
    logger.info("=" * 60)

    from playwright.async_api import async_playwright

    from src.utils.linkedin_auth import LinkedInAuth

    jobs_extraidos = []

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=False,  # Visível para debug
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--disable-dev-shm-usage",
                    "--no-sandbox",
                ],
            )

            # Contexto com user agent realista
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                viewport={"width": 1366, "height": 768},
            )

            page = await context.new_page()

            try:
                # PASSO 1: AUTENTICAÇÃO
                logger.info("🔐 PASSO 1: Autenticação no LinkedIn...")
                auth = LinkedInAuth()

                login_success = await auth.login(page)
                if not login_success:
                    logger.error("❌ FALHA NA AUTENTICAÇÃO")
                    return []

                logger.info("✅ AUTENTICADO COM SUCESSO!")

                # PASSO 2: NAVEGAÇÃO PARA JOBS
                logger.info("🔍 PASSO 2: Navegando para página de jobs...")

                # URL da busca otimizada
                base_url = "https://www.linkedin.com/jobs/search/"
                params = (
                    "?keywords=python%20senior%20pleno%20remoto"
                    "&location=Brasil&f_WT=2"
                )
                job_url = base_url + params

                try:
                    # Navegação direta com timeout maior
                    await page.goto(
                        job_url, wait_until="domcontentloaded", timeout=60000
                    )
                    await page.wait_for_timeout(3000)
                    logger.info("✅ Navegação direta bem-sucedida")
                except Exception as e:
                    logger.warning(f"⚠️ Navegação direta falhou: {e}")

                    # Fallback: navegação via botão Jobs
                    try:
                        logger.info("🔄 Tentando via botão Jobs...")
                        jobs_button = page.locator('a[href*="/jobs"]').first
                        await jobs_button.click()
                        await page.wait_for_timeout(3000)

                        await page.goto(
                            job_url, wait_until="domcontentloaded", timeout=45000
                        )
                        await page.wait_for_timeout(2000)
                        logger.info("✅ Navegação via botão Jobs bem-sucedida")
                    except Exception as e2:
                        logger.warning(f"⚠️ Navegação via botão falhou: {e2}")

                        # Fallback: URL simplificada
                        simple_url = "https://www.linkedin.com/jobs/"
                        logger.info("🔄 Tentando URL simplificada...")
                        await page.goto(
                            simple_url, wait_until="domcontentloaded", timeout=30000
                        )
                        await page.wait_for_timeout(5000)
                        logger.info("✅ Navegação simplificada bem-sucedida")

                logger.info("✅ PÁGINA DE JOBS CARREGADA")

                # PASSO 3: EXTRAÇÃO COM SELETORES ROBUSTOS
                logger.info("📊 PASSO 3: Extraindo jobs...")

                # Seletores robustos para job cards
                job_selectors = [
                    ".job-search-card",
                    ".jobs-search-results__list-item",
                    '[data-entity-urn*="jobPosting"]',
                    ".base-card",
                    '[data-tracking-control-name*="job"]',
                    "li[data-occludable-job-id]",
                    ".scaffold-layout__list-item",
                ]

                job_cards = []
                for selector in job_selectors:
                    try:
                        cards = await page.query_selector_all(selector)
                        if cards:
                            job_cards = cards
                            logger.info(
                                f"✅ {len(cards)} jobs encontrados com seletor: {selector}"
                            )
                            break
                    except Exception as e:
                        logger.debug(f"Seletor {selector} falhou: {e}")
                        continue

                if not job_cards:
                    logger.warning(
                        "⚠️ Nenhum job card encontrado. Tentando busca manual..."
                    )
                    all_links = await page.query_selector_all('a[href*="/jobs/view/"]')
                    logger.info(f"🔗 {len(all_links)} links de jobs encontrados")
                    job_cards = all_links

                # PASSO 4: PROCESSA CADA JOB COM EXTRAÇÃO OTIMIZADA
                logger.info(f"🔄 PASSO 4: Processando {len(job_cards)} jobs...")

                for i, card in enumerate(job_cards[:100], 1):  # Limite para 100 jobs
                    try:
                        logger.info(
                            f"   Processando job {i}/{min(100, len(job_cards))}..."
                        )

                        # Extrai dados básicos
                        title, job_url_individual = await extrair_titulo_e_url(card)
                        company = await extrair_empresa(card)
                        location = await extrair_localizacao(card)

                        # Monta URL completa
                        if job_url_individual and not job_url_individual.startswith(
                            "http"
                        ):
                            job_url_individual = (
                                f"https://www.linkedin.com{job_url_individual}"
                            )
                        elif not job_url_individual:
                            job_url_individual = page.url

                        # Extrai descrição OTIMIZADA
                        description = await extrair_descricao_otimizada(card, page)

                        # Extrai equipe de contratação OTIMIZADA
                        contatos = await extrair_contatos_otimizado(page)

                        # Filtra jobs Python/Desenvolvedor
                        if any(
                            keyword in title.lower()
                            for keyword in [
                                "python",
                                "desenvolvedor",
                                "developer",
                                "engenheiro",
                                "engineer",
                            ]
                        ):
                            job_data = {
                                "id": i,
                                "titulo": title,
                                "empresa": company,
                                "localizacao": location,
                                "descricao": description,
                                "contatos": contatos,
                                "url": job_url_individual,
                                "extraido_em": datetime.now().isoformat(),
                                "fonte": "LinkedIn Autenticado - Main.py Otimizado",
                            }

                            jobs_extraidos.append(job_data)
                            logger.info(f"      ✅ {title} - {company}")
                        else:
                            logger.debug(f"      ⏭️ Ignorado: {title}")

                    except Exception as e:
                        logger.warning(f"   ⚠️ Erro ao processar job {i}: {e}")
                        continue

                # PASSO 5: SALVA RESULTADOS OTIMIZADOS
                if jobs_extraidos:
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = (
                        f"data/outputs/linkedin_python_main_otimizado_{timestamp}.json"
                    )

                    # Cria diretório se não existir
                    Path("data/outputs").mkdir(parents=True, exist_ok=True)

                    # Dados finais
                    resultado_final = {
                        "metadata": {
                            "timestamp": timestamp,
                            "total_jobs_processados": len(job_cards),
                            "jobs_python_extraidos": len(jobs_extraidos),
                            "fonte": "LinkedIn com Autenticação - Main.py Otimizado",
                            "busca": "python senior pleno remoto brasil",
                            "metodo": "main.py com melhorias do main_otimizado.py",
                        },
                        "jobs": jobs_extraidos,
                    }

                    # Salva arquivo
                    with open(filename, "w", encoding="utf-8") as f:
                        import json

                        json.dump(resultado_final, f, indent=2, ensure_ascii=False)

                    # RELATÓRIO FINAL OTIMIZADO
                    logger.info("🎉 EXTRAÇÃO CONCLUÍDA COM SUCESSO!")
                    logger.info("=" * 60)
                    logger.info(f"📊 ESTATÍSTICAS:")
                    logger.info(f"   🎯 Jobs encontrados: {len(job_cards)}")
                    logger.info(f"   🐍 Jobs Python extraídos: {len(jobs_extraidos)}")
                    logger.info(f"   📁 Arquivo salvo: {filename}")
                    logger.info("")

                    logger.info("🐍 JOBS PYTHON EXTRAÍDOS:")
                    logger.info("-" * 60)
                    for i, job in enumerate(jobs_extraidos[:10], 1):
                        logger.info(f"{i:2d}. {job['titulo']}")
                        logger.info(f"     🏢 {job['empresa']}")
                        logger.info(f"     📍 {job['localizacao']}")

                        # Mostra preview da descrição
                        desc_preview = job.get("descricao", "Sem descrição")[:100]
                        if len(job.get("descricao", "")) > 100:
                            desc_preview += "..."
                        logger.info(f"     📝 {desc_preview}")

                        # Mostra contatos se existirem
                        contatos = job.get("contatos", [])
                        if contatos:
                            logger.info(
                                f"     👥 Equipe de Contratação ({len(contatos)}):"
                            )
                            for contato in contatos[:3]:
                                nome = contato.get("nome", "Nome não informado")
                                cargo = contato.get("cargo", "Cargo não informado")
                                conexoes = contato.get("conexoes", "")
                                logger.info(f"        • {nome}")
                                logger.info(f"          {cargo}")
                                if conexoes:
                                    logger.info(f"          {conexoes}")
                        else:
                            logger.info(f"     👥 Equipe de contratação não encontrada")

                        logger.info(f"     🔗 {job['url'][:60]}...")
                        logger.info("")

                    if len(jobs_extraidos) > 10:
                        logger.info(
                            f"... e mais {len(jobs_extraidos) - 10} jobs no arquivo JSON"
                        )

                    logger.info(
                        "✅ MISSÃO CUMPRIDA - DADOS EXTRAÍDOS DO LINKEDIN LOGADO!"
                    )

                else:
                    logger.warning("⚠️ Nenhum job Python foi extraído")

            finally:
                await browser.close()

    except Exception as e:
        logger.error(f"❌ Erro na extração: {e}")
        import traceback

        logger.error(traceback.format_exc())

    return jobs_extraidos


# Funções auxiliares otimizadas
async def extrair_titulo_e_url(card):
    """Extrai título e URL do job card"""
    title_selectors = [
        "h3 a",
        ".job-search-card__title a",
        ".base-search-card__title a",
        'a[data-tracking-control-name*="job_title"]',
        ".job-title a",
    ]

    title = "Título não encontrado"
    job_url = ""

    for selector in title_selectors:
        try:
            title_elem = await card.query_selector(selector)
            if title_elem:
                title = await title_elem.text_content()
                job_url = await title_elem.get_attribute("href") or ""
                break
        except:
            continue

    # Se não achou título, pega o texto todo
    if title == "Título não encontrado":
        try:
            title = await card.text_content()
            title = title.strip()[:100] + "..." if len(title) > 100 else title.strip()
        except:
            title = "Job sem título"

    return title.strip() if title else "Título não informado", job_url


async def extrair_empresa(card):
    """Extrai nome da empresa"""
    company_selectors = [
        ".job-search-card__subtitle-link",
        ".base-search-card__subtitle a",
        "h4 a",
        '[data-tracking-control-name*="company"]',
    ]

    company = "Empresa não informada"
    for selector in company_selectors:
        try:
            company_elem = await card.query_selector(selector)
            if company_elem:
                company = await company_elem.text_content()
                break
        except:
            continue

    return company.strip() if company else "Empresa não informada"


async def extrair_localizacao(card):
    """Extrai localização do job"""
    location_selectors = [
        ".job-search-card__location",
        '[data-test-id="job-search-card-location"]',
        ".base-search-card__metadata",
    ]

    location = "Brasil"
    for selector in location_selectors:
        try:
            location_elem = await card.query_selector(selector)
            if location_elem:
                location = await location_elem.text_content()
                break
        except:
            continue

    return location.strip() if location else "Brasil"


async def extrair_descricao_otimizada(card, page):
    """Extrai descrição da vaga com higienização completa"""
    description = "Descrição não disponível"
    try:
        # Clica no job card para abrir detalhes
        await card.click()
        await page.wait_for_timeout(3000)

        # Seletores otimizados para descrição
        desc_selectors = [
            ".show-more-less-html__markup",
            ".jobs-description__content .show-more-less-html__markup",
            ".jobs-box__html-content",
            ".job-view-layout .jobs-description .show-more-less-html__markup",
            "[data-job-id] .jobs-description-content__text",
            ".jobs-description-content__text",
        ]

        for desc_selector in desc_selectors:
            try:
                desc_elem = await page.wait_for_selector(desc_selector, timeout=5000)
                if desc_elem:
                    description = await desc_elem.text_content()

                    # Higienização OTIMIZADA
                    if description and len(description.strip()) > 20:
                        # Remove espaços e quebras desnecessárias
                        description = description.strip()
                        description = re.sub(r"\s+", " ", description)

                        # Remove cabeçalhos comuns
                        patterns_to_remove = [
                            r"^Sobre a vaga\s*",
                            r"^About the job\s*",
                            r"^Description\s*",
                            r"^Job Description\s*",
                            r"^\s*Sobre a vaga\s*",
                        ]

                        for pattern in patterns_to_remove:
                            description = re.sub(
                                pattern, "", description, flags=re.IGNORECASE
                            )

                        # Remove EMOJIS para banco de dados
                        description = re.sub(
                            r"[\U0001F600-\U0001F64F]", "", description
                        )  # emoticons
                        description = re.sub(
                            r"[\U0001F300-\U0001F5FF]", "", description
                        )  # símbolos & pictogramas
                        description = re.sub(
                            r"[\U0001F680-\U0001F6FF]", "", description
                        )  # transporte & mapas
                        description = re.sub(
                            r"[\U0001F1E0-\U0001F1FF]", "", description
                        )  # flags
                        description = re.sub(
                            r"[\U00002600-\U000027BF]", "", description
                        )  # símbolos diversos
                        description = re.sub(
                            r"[\U0001F900-\U0001F9FF]", "", description
                        )  # símbolos suplementares

                        description = description.strip()

                        # Se ainda tem conteúdo válido, use
                        if len(description) > 20:
                            break
            except Exception:
                continue

    except Exception as e:
        logger.debug(f"⚠️ Erro ao extrair descrição: {e}")

    return description


async def extrair_contatos_otimizado(page):
    """Extrai equipe de contratação com seletores otimizados"""
    contatos = []
    try:
        # Seletores para seção de equipe de contratação
        contact_selectors = [
            ".job-details-people-who-can-help__section--two-pane",
            ".hiring-team",
            ".job-details-hiring-team",
            '[data-test-id="hiring-team"]',
        ]

        for contact_selector in contact_selectors:
            try:
                contact_section = await page.query_selector(contact_selector)
                if contact_section:
                    # Busca por informações do recrutador
                    hirer_cards = await contact_section.query_selector_all(
                        ".hirer-card__hirer-information"
                    )

                    for card in hirer_cards:
                        try:
                            # Nome da pessoa
                            name_elem = await card.query_selector(
                                ".jobs-poster__name strong"
                            )
                            name = (
                                await name_elem.text_content()
                                if name_elem
                                else "Nome não informado"
                            )

                            # Cargo da pessoa
                            title_elem = await card.query_selector(".text-body-small")
                            cargo = (
                                await title_elem.text_content()
                                if title_elem
                                else "Cargo não informado"
                            )

                            # Link do perfil
                            profile_elem = await card.query_selector('a[href*="/in/"]')
                            profile_link = (
                                await profile_elem.get_attribute("href")
                                if profile_elem
                                else ""
                            )
                            if profile_link and not profile_link.startswith("http"):
                                profile_link = f"https://www.linkedin.com{profile_link}"

                            # Informações de conexão
                            connection_elem = await card.query_selector(
                                ".hirer-card__job-poster"
                            )
                            connection_info = (
                                await connection_elem.text_content()
                                if connection_elem
                                else ""
                            )

                            contatos.append(
                                {
                                    "nome": name.strip(),
                                    "cargo": cargo.strip(),
                                    "perfil": profile_link,
                                    "conexoes": connection_info.strip(),
                                }
                            )

                        except Exception:
                            continue

                    if contatos:  # Se encontrou contatos, para de procurar
                        break

            except Exception:
                continue

    except Exception as e:
        logger.debug(f"⚠️ Erro ao extrair contatos: {e}")

    return contatos


if __name__ == "__main__":
    # Verifica se deve executar busca específica Python otimizada
    if len(sys.argv) > 1 and sys.argv[1] == "--python-remoto":
        # Executa busca específica otimizada conforme solicitado
        asyncio.run(busca_python_senior_pleno_remoto())
    else:
        # Executa main normal
        asyncio.run(main())
