"""
Gerenciador de User Agents e headers para evitar detecção
"""
import random
from typing import Dict, List, Optional

try:
    from fake_useragent import UserAgent
except ImportError:
    UserAgent = None


class UserAgentManager:
    """Gerencia rotação de User Agents"""
    
    def __init__(self, custom_agents: Optional[List[str]] = None):
        """
        Args:
            custom_agents: Lista customizada de user agents
        """
        if UserAgent:
            self.ua = UserAgent()
        else:
            self.ua = None
        self.custom_agents = custom_agents or []
        
        # User agents específicos para LinkedIn
        self.linkedin_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36",
            
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) "
            "Gecko/20100101 Firefox/120.0",
            
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:120.0) "
            "Gecko/20100101 Firefox/120.0",
        ]
        
        self.current_agent = None
    
    def get_random_agent(self, browser: str = None) -> str:
        """
        Retorna um user agent aleatório
        
        Args:
            browser: Navegador específico (chrome, firefox, safari)
        
        Returns:
            User agent string
        """
        try:
            if self.custom_agents:
                return random.choice(self.custom_agents)
            
            if browser and self.ua:
                agent = getattr(self.ua, browser)
            else:
                # Prefere user agents testados com LinkedIn
                if random.choice([True, False]):
                    agent = random.choice(self.linkedin_agents)
                elif self.ua:
                    agent = self.ua.random
                else:
                    agent = random.choice(self.linkedin_agents)
            
            self.current_agent = agent
            return agent
            
        except Exception:
            # Fallback para agent estático
            return self.linkedin_agents[0]
    
    def get_current_agent(self) -> str:
        """Retorna o user agent atual"""
        return self.current_agent or self.get_random_agent()
    
    def generate_headers(
            self,
            referer: Optional[str] = None,
            accept_language: str = "pt-BR,pt;q=0.9,en;q=0.8"
    ) -> Dict[str, str]:
        """
        Gera headers HTTP realistas
        
        Args:
            referer: URL de referência
            accept_language: Idiomas aceitos
        
        Returns:
            Dicionário com headers
        """
        headers = {
            "User-Agent": (self.get_current_agent() or
                           self.get_random_agent()),
            "Accept": ("text/html,application/xhtml+xml,application/xml;"
                       "q=0.9,image/webp,*/*;q=0.8"),
            "Accept-Language": accept_language,
            "Accept-Encoding": "gzip, deflate, br",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none" if not referer else "same-origin",
            "Cache-Control": "max-age=0",
        }
        
        if referer:
            headers["Referer"] = referer
        
        # Adiciona headers específicos do Chrome
        if "Chrome" in headers["User-Agent"]:
            headers.update({
                "sec-ch-ua": ('"Not_A Brand";v="8", "Chromium";v="120", '
                              '"Google Chrome";v="120"'),
                "sec-ch-ua-mobile": "?0",
                "sec-ch-ua-platform": '"Windows"',
            })
        
        return headers


class ProxyManager:
    """Gerencia rotação de proxies (opcional)"""
    
    def __init__(self, proxies: List[Dict[str, str]] = None):
        """
        Args:
            proxies: Lista de proxies no formato
                    [{"http": "http://proxy:port",
                      "https": "https://proxy:port"}]
        """
        self.proxies = proxies or []
        self.current_proxy_index = 0
        self.failed_proxies = set()
    
    def get_proxy(self) -> Optional[Dict[str, str]]:
        """Retorna próximo proxy da rotação"""
        if not self.proxies:
            return None
        
        available_proxies = [
            proxy for i, proxy in enumerate(self.proxies)
            if i not in self.failed_proxies
        ]
        
        if not available_proxies:
            # Reset failed proxies se todos falharam
            self.failed_proxies.clear()
            available_proxies = self.proxies
        
        if available_proxies:
            index = (self.current_proxy_index + 1) % len(available_proxies)
            self.current_proxy_index = index
            return available_proxies[self.current_proxy_index]
        
        return None
    
    def mark_proxy_failed(self, proxy: Dict[str, str]):
        """Marca um proxy como falhado"""
        try:
            proxy_index = self.proxies.index(proxy)
            self.failed_proxies.add(proxy_index)
        except ValueError:
            pass
    
    def reset_failed_proxies(self):
        """Remove marcação de falha de todos os proxies"""
        self.failed_proxies.clear()


def get_realistic_viewport() -> Dict[str, int]:
    """Retorna viewport realista"""
    viewports = [
        {"width": 1920, "height": 1080},
        {"width": 1366, "height": 768},
        {"width": 1536, "height": 864},
        {"width": 1440, "height": 900},
        {"width": 1280, "height": 720},
    ]
    return random.choice(viewports)


def generate_browser_args(headless: bool = True) -> List[str]:
    """
    Gera argumentos do navegador para máxima discrição
    
    Args:
        headless: Se deve rodar em modo headless
    
    Returns:
        Lista de argumentos do navegador
    """
    args = [
        "--no-sandbox",
        "--disable-dev-shm-usage",
        "--disable-gpu",
        "--disable-web-security",
        "--disable-blink-features=AutomationControlled",
        "--disable-extensions",
        "--disable-plugins",
        "--disable-images",  # Acelera carregamento
        "--disable-javascript",  # Para sites que funcionam sem JS
        ("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
         "AppleWebKit/537.36 (KHTML, like Gecko) "
         "Chrome/120.0.0.0 Safari/537.36"),
    ]
    
    if headless:
        args.append("--headless")
    
    return args
