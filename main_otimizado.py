#!/usr/bin/env python3
"""
Main.py OTIMIZADO - LinkedIn com autenticação funcionando
Foco: Extrair dados logado no LinkedIn conforme propósito original
"""
import asyncio
import json
import logging
import re
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

# Carrega variáveis de ambiente
load_dotenv()

# Configuração do path
sys.path.append(str(Path(__file__).parent))

from playwright.async_api import async_playwright

# Imports
from src.utils.linkedin_auth import LinkedInAuth

# Logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


async def busca_python_linkedin_otimizada():
    """
    VERSÃO OTIMIZADA - Busca Python no LinkedIn logado
    Foco no propósito original: extrair dados autenticado
    """
    logger.info("🎯 LINKEDIN CRAWLER - BUSCA PYTHON AUTENTICADA")
    logger.info("=" * 60)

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

                # Estratégia robusta de navegação com múltiplas tentativas
                # URL da busca (dividida para legibilidade)
                base_url = "https://www.linkedin.com/jobs/search/"
                params = (
                    "?keywords=python%20senior%20pleno%20remoto"
                    "&location=Brasil&f_WT=2"
                )
                job_url = base_url + params

                try:
                    # Tentativa 1: Navegação direta com timeout maior
                    await page.goto(
                        job_url, wait_until="domcontentloaded", timeout=60000
                    )
                    await page.wait_for_timeout(3000)
                    logger.info("✅ Navegação direta bem-sucedida")
                except Exception as e:
                    logger.warning(f"⚠️ Navegação direta falhou: {e}")

                    # Tentativa 2: Navegação via botão Jobs
                    try:
                        logger.info("🔄 Tentando via botão Jobs...")
                        jobs_button = page.locator('a[href*="/jobs"]').first
                        await jobs_button.click()
                        await page.wait_for_timeout(3000)

                        # Agora tenta a busca
                        await page.goto(
                            job_url, wait_until="domcontentloaded", timeout=45000
                        )
                        await page.wait_for_timeout(2000)
                        logger.info("✅ Navegação via botão Jobs bem-sucedida")
                    except Exception as e2:
                        logger.warning(f"⚠️ Navegação via botão falhou: {e2}")

                        # Tentativa 3: URL simplificada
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

                # Tenta múltiplos seletores para job cards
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

                    # Fallback: busca por qualquer link de job
                    all_links = await page.query_selector_all('a[href*="/jobs/view/"]')
                    logger.info(f"🔗 {len(all_links)} links de jobs encontrados")

                    # Usa os links como job cards
                    job_cards = all_links

                # PASSO 4: PROCESSA CADA JOB
                logger.info(f"🔄 PASSO 4: Processando {len(job_cards)} jobs...")

                for i, card in enumerate(
                    job_cards[:50], 1
                ):  # Limita a 50 para não sobrecarregar
                    try:
                        logger.info(
                            f"   Processando job {i}/{min(50, len(job_cards))}..."
                        )

                        # Extrai título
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
                                    job_url = (
                                        await title_elem.get_attribute("href") or ""
                                    )
                                    break
                            except:
                                continue

                        # Se não achou título, pega o texto todo
                        if title == "Título não encontrado":
                            try:
                                title = await card.text_content()
                                title = (
                                    title.strip()[:100] + "..."
                                    if len(title) > 100
                                    else title.strip()
                                )
                            except:
                                title = f"Job {i}"

                        # Extrai empresa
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

                        # Extrai localização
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

                        # Monta URL completa
                        if job_url and not job_url.startswith("http"):
                            job_url = f"https://www.linkedin.com{job_url}"
                        elif not job_url:
                            job_url = page.url

                        # Limpa dados
                        title = title.strip() if title else f"Job {i}"
                        company = (
                            company.strip() if company else "Empresa não informada"
                        )
                        location = location.strip() if location else "Brasil"

                        # Extrai descrição da vaga
                        description = "Descrição não disponível"
                        try:
                            # Clica no job card para abrir detalhes
                            await card.click()
                            await page.wait_for_timeout(
                                3000
                            )  # Mais tempo para carregar

                            # Seletores para descrição (mais específicos)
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
                                    desc_elem = await page.wait_for_selector(
                                        desc_selector, timeout=5000
                                    )
                                    if desc_elem:
                                        description = await desc_elem.text_content()

                                        # Higienização MELHORADA da descrição
                                        if (
                                            description
                                            and len(description.strip()) > 20
                                        ):
                                            # Remove espaços e quebras desnecessárias
                                            description = description.strip()
                                            description = re.sub(
                                                r"\s+", " ", description
                                            )

                                            # Remove cabeçalhos comuns de forma mais agressiva
                                            patterns_to_remove = [
                                                r"^Sobre a vaga\s*",
                                                r"^About the job\s*",
                                                r"^Description\s*",
                                                r"^Job Description\s*",
                                                r"^\s*Sobre a vaga\s*",
                                            ]

                                            for pattern in patterns_to_remove:
                                                description = re.sub(
                                                    pattern,
                                                    "",
                                                    description,
                                                    flags=re.IGNORECASE,
                                                )

                                            # Remove EMOJIS para banco de dados
                                            description = re.sub(
                                                r"[\U0001F600-\U0001F64F]",
                                                "",
                                                description,
                                            )  # emoticons
                                            description = re.sub(
                                                r"[\U0001F300-\U0001F5FF]",
                                                "",
                                                description,
                                            )  # símbolos & pictogramas
                                            description = re.sub(
                                                r"[\U0001F680-\U0001F6FF]",
                                                "",
                                                description,
                                            )  # transporte & mapas
                                            description = re.sub(
                                                r"[\U0001F1E0-\U0001F1FF]",
                                                "",
                                                description,
                                            )  # flags
                                            description = re.sub(
                                                r"[\U00002600-\U000027BF]",
                                                "",
                                                description,
                                            )  # símbolos diversos
                                            description = re.sub(
                                                r"[\U0001F900-\U0001F9FF]",
                                                "",
                                                description,
                                            )  # símbolos suplementares

                                            description = description.strip()

                                            # Se ainda tem conteúdo válido, use
                                            if len(description) > 20:
                                                break
                                except Exception:
                                    continue

                        except Exception as e:
                            logger.warning(
                                f"⚠️ Erro ao extrair descrição do job {i}: {e}"
                            )

                        # Extrai pessoas que você pode contatar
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
                                    contact_section = await page.query_selector(
                                        contact_selector
                                    )
                                    if contact_section:
                                        # Busca por informações do recrutador usando a estrutura específica
                                        hirer_cards = (
                                            await contact_section.query_selector_all(
                                                ".hirer-card__hirer-information"
                                            )
                                        )

                                        for card in hirer_cards:
                                            try:
                                                # Nome da pessoa (estrutura específica do LinkedIn)
                                                name_elem = await card.query_selector(
                                                    ".jobs-poster__name strong"
                                                )
                                                name = (
                                                    await name_elem.text_content()
                                                    if name_elem
                                                    else "Nome não informado"
                                                )

                                                # Cargo da pessoa
                                                title_elem = await card.query_selector(
                                                    ".text-body-small"
                                                )
                                                cargo = (
                                                    await title_elem.text_content()
                                                    if title_elem
                                                    else "Cargo não informado"
                                                )

                                                # Link do perfil
                                                profile_elem = (
                                                    await card.query_selector(
                                                        'a[href*="/in/"]'
                                                    )
                                                )
                                                profile_link = (
                                                    await profile_elem.get_attribute(
                                                        "href"
                                                    )
                                                    if profile_elem
                                                    else ""
                                                )
                                                if (
                                                    profile_link
                                                    and not profile_link.startswith(
                                                        "http"
                                                    )
                                                ):
                                                    profile_link = f"https://www.linkedin.com{profile_link}"

                                                # Informações extras (conexões, grau)
                                                connection_elem = (
                                                    await card.query_selector(
                                                        ".hirer-card__job-poster"
                                                    )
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

                                        if (
                                            contatos
                                        ):  # Se encontrou contatos, para de procurar
                                            break

                                except Exception:
                                    continue

                        except Exception as e:
                            logger.warning(
                                f"⚠️ Erro ao extrair contatos do job {i}: {e}"
                            )

                        # Filtra jobs Python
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
                                "url": job_url,
                                "extraido_em": datetime.now().isoformat(),
                                "fonte": "LinkedIn Autenticado",
                            }

                            jobs_extraidos.append(job_data)
                            logger.info(f"      ✅ {title} - {company}")
                        else:
                            logger.debug(f"      ⏭️ Ignorado: {title}")

                    except Exception as e:
                        logger.warning(f"   ⚠️ Erro ao processar job {i}: {e}")
                        continue

                # PASSO 5: SALVA RESULTADOS
                if jobs_extraidos:
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = (
                        f"data/outputs/linkedin_python_autenticado_{timestamp}.json"
                    )

                    # Cria diretório se não existir
                    Path("data/outputs").mkdir(parents=True, exist_ok=True)

                    # Dados finais
                    resultado_final = {
                        "metadata": {
                            "timestamp": timestamp,
                            "total_jobs_processados": len(job_cards),
                            "jobs_python_extraidos": len(jobs_extraidos),
                            "fonte": "LinkedIn com Autenticação",
                            "busca": "python senior pleno remoto brasil",
                            "metodo": "main.py otimizado",
                        },
                        "jobs": jobs_extraidos,
                    }

                    # Salva arquivo
                    with open(filename, "w", encoding="utf-8") as f:
                        json.dump(resultado_final, f, indent=2, ensure_ascii=False)

                    # RELATÓRIO FINAL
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
                        # Mostra primeiros 100 caracteres da descrição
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
                            for contato in contatos[:3]:  # Mostra até 3 contatos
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


async def main():
    """Executa busca otimizada"""
    logger.info("🚀 INICIANDO MAIN.PY OTIMIZADO")
    logger.info("Propósito: Extrair dados do LinkedIn logado")
    logger.info("=" * 60)

    jobs = await busca_python_linkedin_otimizada()

    if jobs:
        logger.info(f"🎉 SUCESSO: {len(jobs)} jobs Python extraídos!")
    else:
        logger.warning("⚠️ Nenhum job foi extraído")


if __name__ == "__main__":
    asyncio.run(main())
