"""
Parser para extrair dados de jobs do LinkedIn
"""
import re
from datetime import datetime
from typing import Optional, List, Dict
from urllib.parse import urljoin

try:
    from playwright.async_api import Page
except ImportError:
    Page = None

from src.models.job_model import (
    LinkedInJob, Company, JobCriteria,
    JobType, ExperienceLevel, RemoteType
)


class LinkedInJobParser:
    """Parser especializado para jobs do LinkedIn"""
    
    def __init__(self):
        self.base_url = "https://www.linkedin.com"
    
    async def parse_job_card(
            self,
            card_element,
            page,
            keywords: List[str] = None
    ) -> Optional[LinkedInJob]:
        """
        Parse de um card de job na página de busca
        
        Args:
            card_element: Elemento do card do job
            page: Página do Playwright
            keywords: Palavras-chave para matching
        
        Returns:
            LinkedInJob ou None se falhar
        """
        try:
            # Extrai título
            selector = "h3.base-search-card__title a"
            title_element = await card_element.query_selector(selector)
            if not title_element:
                return None
            
            title = await title_element.text_content()
            title = title.strip() if title else ""
            
            # Extrai URL do job
            job_link = await title_element.get_attribute("href")
            if not job_link:
                return None
            
            job_url = urljoin(self.base_url, job_link)
            
            # Extrai empresa
            selector = "h4.base-search-card__subtitle a"
            company_element = await card_element.query_selector(selector)
            company_name = ""
            company_url = None
            
            if company_element:
                company_name = await company_element.text_content()
                company_name = company_name.strip() if company_name else ""
                
                company_link = await company_element.get_attribute("href")
                if company_link:
                    company_url = urljoin(self.base_url, company_link)
            
            # Extrai localização
            selector = "span.job-search-card__location"
            location_element = await card_element.query_selector(selector)
            location = ""
            if location_element:
                location = await location_element.text_content()
                location = location.strip() if location else ""
            
            # Extrai data de postagem
            posted_date = None
            time_element = await card_element.query_selector("time")
            if time_element:
                datetime_attr = await time_element.get_attribute("datetime")
                if datetime_attr:
                    try:
                        iso_date = datetime_attr.replace('Z', '+00:00')
                        posted_date = datetime.fromisoformat(iso_date)
                    except ValueError:
                        pass
            
            # Detecta tipo remoto
            remote_type = self._detect_remote_type(title, location)
            
            # Verifica Easy Apply
            easy_apply = False
            selector = ".job-flavors__flavors"
            easy_apply_element = await card_element.query_selector(selector)
            if easy_apply_element:
                flavors_text = await easy_apply_element.text_content()
                if flavors_text:
                    easy_apply = "easy apply" in flavors_text.lower()
                else:
                    easy_apply = False
            
            # Cria objeto Company
            company = Company(
                name=company_name,
                url=company_url,
                linkedin_url=company_url
            )
            
            # Extrai ID do job da URL
            job_id = self._extract_job_id(job_url)
            
            # Verifica keywords matching
            matching_keywords = []
            if keywords:
                text_to_check = f"{title} {company_name} {location}".lower()
                matching_keywords = [
                    keyword for keyword in keywords
                    if keyword.lower() in text_to_check
                ]
            
            # Cria objeto LinkedInJob
            job = LinkedInJob(
                job_id=job_id,
                title=title,
                company=company,
                location=location,
                remote_type=remote_type,
                job_url=job_url,
                posted_date=posted_date,
                easy_apply=easy_apply,
                matching_keywords=matching_keywords
            )
            
            return job
            
        except Exception as e:
            print(f"Erro ao parsear job card: {e}")
            return None
    
    async def parse_job_details(self,
                                job: LinkedInJob,
                                page) -> LinkedInJob:
        """
        Parse de detalhes completos de um job
        
        Args:
            job: Job básico já parseado
            page: Página do Playwright
        
        Returns:
            Job com detalhes completos
        """
        try:
            # Navega para página do job
            await page.goto(job.job_url, wait_until="networkidle")
            
            # Extrai descrição
            description = await self._extract_description(page)
            if description:
                job.description = description
            
            # Extrai critérios do job
            criteria = await self._extract_job_criteria(page)
            if criteria:
                job.criteria = criteria
            
            # Extrai informações da empresa
            company_info = await self._extract_company_info(page)
            if company_info:
                job.company.industry = company_info.get("industry")
                job.company.size = company_info.get("size")
            
            # Extrai número de candidatos
            applicants = await self._extract_applicants_count(page)
            if applicants:
                job.applicants_count = applicants
            
            # Extrai faixa salarial
            salary = await self._extract_salary_range(page)
            if salary:
                job.salary_range = salary
            
            # Verifica URL de aplicação
            apply_url = await self._extract_apply_url(page)
            if apply_url:
                job.apply_url = apply_url
            
            return job
            
        except Exception as e:
            print(f"Erro ao extrair detalhes do job {job.job_id}: {e}")
            return job
    
    def _extract_job_id(self, job_url: str) -> Optional[str]:
        """Extrai ID do job da URL"""
        try:
            # LinkedIn job URLs: https://www.linkedin.com/jobs/view/123456789/
            match = re.search(r'/jobs/view/(\d+)', job_url)
            return match.group(1) if match else None
        except Exception:
            return None
    
    def _detect_remote_type(self, title: str, location: str) -> Optional[RemoteType]:
        """Detecta se o job é remoto baseado no título e localização"""
        text = f"{title} {location}".lower()
        
        remote_keywords = ["remote", "remoto", "home office", "trabalho remoto"]
        hybrid_keywords = ["hybrid", "híbrido", "presencial/remoto"]
        
        for keyword in remote_keywords:
            if keyword in text:
                return RemoteType.REMOTE
        
        for keyword in hybrid_keywords:
            if keyword in text:
                return RemoteType.HYBRID
        
        return RemoteType.ON_SITE
    
    async def _extract_description(self, page) -> Optional[str]:
        """Extrai descrição do job"""
        try:
            # Tenta vários seletores para descrição
            selectors = [
                "div.show-more-less-html__markup",
                "div.description__text",
                "section.description",
                "div[data-automation-id='job-description']"
            ]
            
            for selector in selectors:
                element = await page.query_selector(selector)
                if element:
                    text = await element.text_content()
                    return text.strip() if text else None
            
            return None
            
        except Exception:
            return None
    
    async def _extract_job_criteria(self, page) -> Optional[JobCriteria]:
        """Extrai critérios do job (senioridade, tipo, etc.)"""
        try:
            criteria_data = {}
            
            # Busca lista de critérios
            criteria_list = await page.query_selector("ul.description__job-criteria-list")
            if not criteria_list:
                return None
            
            criteria_items = await criteria_list.query_selector_all("li")
            
            for item in criteria_items:
                header = await item.query_selector("h3")
                content = await item.query_selector("span")
                
                if header and content:
                    header_text = await header.text_content()
                    content_text = await content.text_content()
                    
                    if header_text and content_text:
                        header_text = header_text.strip().lower()
                        content_text = content_text.strip()
                        
                        if "seniority level" in header_text or "nível" in header_text:
                            criteria_data["seniority_level"] = self._parse_seniority_level(content_text)
                        elif "employment type" in header_text or "tipo" in header_text:
                            criteria_data["employment_type"] = self._parse_employment_type(content_text)
                        elif "job function" in header_text or "função" in header_text:
                            criteria_data["job_function"] = [content_text]
                        elif "industries" in header_text or "indústria" in header_text:
                            criteria_data["industries"] = [content_text]
            
            return JobCriteria(**criteria_data) if criteria_data else None
            
        except Exception:
            return None
    
    def _parse_seniority_level(self, text: str) -> Optional[ExperienceLevel]:
        """Parse de nível de senioridade"""
        text = text.lower()
        
        if "entry" in text or "júnior" in text or "junior" in text:
            return ExperienceLevel.ENTRY
        elif "associate" in text or "pleno" in text:
            return ExperienceLevel.ASSOCIATE
        elif "mid" in text or "intermediário" in text:
            return ExperienceLevel.MID
        elif "senior" in text or "sênior" in text:
            return ExperienceLevel.SENIOR
        elif "director" in text or "diretor" in text:
            return ExperienceLevel.DIRECTOR
        elif "executive" in text or "executivo" in text:
            return ExperienceLevel.EXECUTIVE
        
        return None
    
    def _parse_employment_type(self, text: str) -> Optional[JobType]:
        """Parse de tipo de emprego"""
        text = text.lower()
        
        if "full-time" in text or "integral" in text or "tempo integral" in text:
            return JobType.FULL_TIME
        elif "part-time" in text or "meio período" in text or "parcial" in text:
            return JobType.PART_TIME
        elif "contract" in text or "contrato" in text:
            return JobType.CONTRACT
        elif "temporary" in text or "temporário" in text:
            return JobType.TEMPORARY
        elif "internship" in text or "estágio" in text:
            return JobType.INTERNSHIP
        
        return None
    
    async def _extract_company_info(self, page) -> Optional[Dict[str, str]]:
        """Extrai informações da empresa"""
        try:
            company_info = {}
            
            # Busca informações na sidebar da empresa
            company_section = await page.query_selector("div.job-details-jobs-unified-top-card__company-name")
            
            # Aqui você pode expandir para extrair mais informações
            # como setor, tamanho da empresa, etc.
            
            return company_info if company_info else None
            
        except Exception:
            return None
    
    async def _extract_applicants_count(self, page) -> Optional[int]:
        """Extrai número de candidatos"""
        try:
            # Busca texto sobre número de candidatos
            selectors = [
                "span.num-applicants__caption",
                "figcaption.num-applicants__caption"
            ]
            
            for selector in selectors:
                element = await page.query_selector(selector)
                if element:
                    text = await element.text_content()
                    if text:
                        # Extrai números do texto
                        numbers = re.findall(r'\d+', text)
                        if numbers:
                            return int(numbers[0])
            
            return None
            
        except Exception:
            return None
    
    async def _extract_salary_range(self, page) -> Optional[str]:
        """Extrai faixa salarial"""
        try:
            # LinkedIn nem sempre mostra salário
            salary_selectors = [
                "span.salary",
                "div.salary-range",
                "span[data-automation-id='salary']"
            ]
            
            for selector in salary_selectors:
                element = await page.query_selector(selector)
                if element:
                    text = await element.text_content()
                    if text and ("R$" in text or "$" in text or "salary" in text.lower()):
                        return text.strip()
            
            return None
            
        except Exception:
            return None
    
    async def _extract_apply_url(self, page) -> Optional[str]:
        """Extrai URL de aplicação"""
        try:
            # Busca botão de aplicação
            apply_button = await page.query_selector("a[data-control-name='jobdetails_topcard_inapply']")
            if apply_button:
                href = await apply_button.get_attribute("href")
                if href:
                    return urljoin(self.base_url, href)
            
            return None
            
        except Exception:
            return None
