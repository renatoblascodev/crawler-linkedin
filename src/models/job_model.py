"""
Modelos de dados para jobs do LinkedIn
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, HttpUrl, Field
from enum import Enum


class JobType(str, Enum):
    """Tipos de trabalho"""
    FULL_TIME = "full-time"
    PART_TIME = "part-time"
    CONTRACT = "contract"
    TEMPORARY = "temporary"
    INTERNSHIP = "internship"


class ExperienceLevel(str, Enum):
    """Níveis de experiência"""
    ENTRY = "entry"
    ASSOCIATE = "associate"
    MID = "mid"
    SENIOR = "senior"
    DIRECTOR = "director"
    EXECUTIVE = "executive"


class RemoteType(str, Enum):
    """Tipos de trabalho remoto"""
    ON_SITE = "on-site"
    REMOTE = "remote"
    HYBRID = "hybrid"


class Company(BaseModel):
    """Informações da empresa"""
    name: str
    url: Optional[HttpUrl] = None
    industry: Optional[str] = None
    size: Optional[str] = None
    logo_url: Optional[HttpUrl] = None
    linkedin_url: Optional[HttpUrl] = None


class JobCriteria(BaseModel):
    """Critérios específicos do job"""
    seniority_level: Optional[ExperienceLevel] = None
    employment_type: Optional[JobType] = None
    job_function: Optional[List[str]] = None
    industries: Optional[List[str]] = None


class LinkedInJob(BaseModel):
    """Modelo principal para jobs do LinkedIn"""
    
    # Identificação
    job_id: Optional[str] = None
    title: str
    company: Company
    
    # Localização
    location: str
    remote_type: Optional[RemoteType] = None
    
    # URLs
    job_url: HttpUrl
    apply_url: Optional[HttpUrl] = None
    
    # Detalhes do job
    description: Optional[str] = None
    requirements: Optional[List[str]] = None
    benefits: Optional[List[str]] = None
    
    # Critérios
    criteria: Optional[JobCriteria] = None
    
    # Metadados
    posted_date: Optional[datetime] = None
    scraped_at: datetime = Field(default_factory=datetime.now)
    salary_range: Optional[str] = None
    
    # Aplicação
    easy_apply: bool = False
    applicants_count: Optional[int] = None
    
    # Keywords encontradas
    matching_keywords: List[str] = Field(default_factory=list)
    
    # Dados brutos (para debug)
    raw_data: Optional[Dict[str, Any]] = None
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            HttpUrl: lambda v: str(v)
        }
        
    def to_dict(self) -> Dict[str, Any]:
        """Converte para dicionário"""
        return self.dict(by_alias=True, exclude_none=True)
    
    def to_csv_row(self) -> Dict[str, Any]:
        """Converte para linha CSV (dados planificados)"""
        return {
            "job_id": self.job_id,
            "title": self.title,
            "company_name": self.company.name,
            "company_url": (str(self.company.url)
                            if self.company.url else None),
            "location": self.location,
            "remote_type": self.remote_type,
            "job_url": str(self.job_url),
            # Limita descrição
            "description": (self.description[:500]
                            if self.description else None),
            "posted_date": (self.posted_date.isoformat()
                            if self.posted_date else None),
            "scraped_at": self.scraped_at.isoformat(),
            "salary_range": self.salary_range,
            "easy_apply": self.easy_apply,
            "applicants_count": self.applicants_count,
            "matching_keywords": ", ".join(self.matching_keywords),
            "employment_type": (self.criteria.employment_type
                                if self.criteria else None),
            "seniority_level": (self.criteria.seniority_level
                                if self.criteria else None),
        }


class SearchResult(BaseModel):
    """Resultado de uma busca completa"""
    
    # Metadados da busca
    search_query: str
    search_location: str
    search_date: datetime = Field(default_factory=datetime.now)
    
    # Resultados
    jobs: List[LinkedInJob] = Field(default_factory=list)
    total_found: int = 0
    total_scraped: int = 0
    
    # Estatísticas
    success_rate: float = 0.0
    errors: List[str] = Field(default_factory=list)
    
    # Tempo de execução
    execution_time: Optional[float] = None
    
    def add_job(self, job: LinkedInJob):
        """Adiciona um job ao resultado"""
        self.jobs.append(job)
        self.total_scraped = len(self.jobs)
    
    def calculate_success_rate(self):
        """Calcula taxa de sucesso"""
        if self.total_found > 0:
            self.success_rate = (self.total_scraped / self.total_found) * 100
        return self.success_rate
    
    def get_summary(self) -> Dict[str, Any]:
        """Retorna resumo da busca"""
        return {
            "search_query": self.search_query,
            "search_location": self.search_location,
            "search_date": self.search_date.isoformat(),
            "total_found": self.total_found,
            "total_scraped": self.total_scraped,
            "success_rate": f"{self.success_rate:.2f}%",
            "execution_time": (f"{self.execution_time:.2f}s"
                               if self.execution_time else None),
            "errors_count": len(self.errors),
            "companies": list(set([job.company.name for job in self.jobs])),
            "locations": list(set([job.location for job in self.jobs])),
        }
