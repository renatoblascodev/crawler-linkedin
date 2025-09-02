"""
Script principal para execução do LinkedIn Crawler
"""
import asyncio
import sys
import argparse
import logging
from pathlib import Path
from typing import List
from dotenv import load_dotenv

# Carrega variáveis de ambiente
load_dotenv()

# Configuração do path para imports
sys.path.append(str(Path(__file__).parent.parent))

# Imports do projeto
from src.crawler.linkedin_crawler import LinkedInCrawler
from config.settings import DEFAULT_SEARCH_PARAMS


# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/crawler.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


async def main():
    """Função principal"""
    parser = argparse.ArgumentParser(description='LinkedIn Jobs Crawler')
    
    parser.add_argument(
        '--keywords',
        nargs='+',
        default=DEFAULT_SEARCH_PARAMS["keywords"],
        help='Palavras-chave para busca (ex: python "data engineer")'
    )

    parser.add_argument(
        '--location',
        default=DEFAULT_SEARCH_PARAMS["location"],
        help='Localização da busca (ex: "São Paulo, Brasil")'
    )

    parser.add_argument(
        '--max-jobs',
        type=int,
        default=50,
        help='Máximo de jobs para coletar'
    )

    parser.add_argument(
        '--headless',
        action='store_true',
        default=True,
        help='Executar em modo headless'
    )

    parser.add_argument(
        '--no-details',
        action='store_true',
        help='Não extrair detalhes completos dos jobs'
    )

    parser.add_argument(
        '--output-dir',
        default='data/outputs',
        help='Diretório para salvar resultados'
    )

    parser.add_argument(
        '--concurrent',
        type=int,
        default=1,
        help='Número de navegadores simultâneos'
    )
    
    args = parser.parse_args()
    
    # Cria diretório de logs se não existir
    Path('logs').mkdir(exist_ok=True)
    
    logger.info("=== LinkedIn Crawler Iniciado ===")
    logger.info(f"Keywords: {args.keywords}")
    logger.info(f"Location: {args.location}")
    logger.info(f"Max jobs: {args.max_jobs}")
    logger.info(f"Headless: {args.headless}")
    logger.info(f"Include details: {not args.no_details}")
    
    try:
        # Inicializa crawler
        async with LinkedInCrawler(
            headless=args.headless,
            max_concurrent=args.concurrent
        ) as crawler:
            
            # Executa busca
            result = await crawler.search_jobs(
                keywords=args.keywords,
                location=args.location,
                max_jobs=args.max_jobs,
                include_details=not args.no_details
            )
            
            # Salva resultados
            saved_files = crawler.save_results(
                result,
                output_dir=args.output_dir
            )
            
            # Log de resultados
            logger.info("=== Resultados ===")
            logger.info(f"Jobs encontrados: {result.total_found}")
            logger.info(f"Jobs coletados: {result.total_scraped}")
            logger.info(f"Taxa de sucesso: {result.success_rate:.2f}%")
            logger.info(f"Tempo de execução: {result.execution_time:.2f}s")
            
            if result.errors:
                logger.warning(f"Erros: {len(result.errors)}")
                for error in result.errors:
                    logger.error(f"  - {error}")
            
            # Log de arquivos salvos
            logger.info("Arquivos salvos:")
            for format_type, file_path in saved_files.items():
                logger.info(f"  - {format_type}: {file_path}")
            
            # Estatísticas das empresas
            if result.jobs:
                companies = {}
                for job in result.jobs:
                    company = job.company.name
                    companies[company] = companies.get(company, 0) + 1
                
                logger.info("Top 10 Empresas:")
                companies_sorted = sorted(companies.items(),
                                          key=lambda x: x[1], reverse=True)
                for company, count in companies_sorted[:10]:
                    logger.info(f"  - {company}: {count} vagas")
    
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
    output_dir: str = "data/outputs"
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
                include_details=include_details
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
            max_jobs=30
        )
        
        crawler.save_results(result, filename_prefix="python_jobs")
        return result


async def example_data_engineer_jobs():
    """Exemplo: Busca vagas de Data Engineer"""
    async with LinkedInCrawler(headless=True) as crawler:
        result = await crawler.search_jobs(
            keywords=["data engineer", "engenheiro de dados", "big data"],
            location="Brasil",
            max_jobs=50
        )
        
        crawler.save_results(result, filename_prefix="data_engineer_jobs")
        return result


async def example_remote_jobs():
    """Exemplo: Busca vagas remotas"""
    async with LinkedInCrawler(headless=True) as crawler:
        result = await crawler.search_jobs(
            keywords=["remote", "remoto", "home office"],
            location="Brasil",
            max_jobs=100
        )
        
        crawler.save_results(result, filename_prefix="remote_jobs")
        return result


if __name__ == "__main__":
    asyncio.run(main())
