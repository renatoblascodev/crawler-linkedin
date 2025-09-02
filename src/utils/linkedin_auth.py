"""
Módulo de autenticação para LinkedIn
"""
import os
from typing import Optional
from playwright.async_api import Page, Browser, BrowserContext
import logging

logger = logging.getLogger(__name__)


class LinkedInAuth:
    """Gerenciador de autenticação do LinkedIn"""
    
    def __init__(self):
        self.email = os.getenv('LINKEDIN_LOGIN_EMAIL')
        self.password = os.getenv('LINKEDIN_LOGIN_PASSWORD')
        self.is_authenticated = False
        
    async def login(self, page: Page) -> bool:
        """
        Realiza login no LinkedIn
        
        Args:
            page: Página do Playwright
            
        Returns:
            bool: True se login foi bem-sucedido
        """
        if not self.email or not self.password:
            logger.error("Credenciais do LinkedIn não encontradas no .env")
            return False
            
        try:
            logger.info("Iniciando processo de login no LinkedIn...")
            
            # Navega para página de login
            await page.goto(
                "https://www.linkedin.com/login",
                wait_until="networkidle"
            )
            await page.wait_for_timeout(3000)
            
            # Verifica se já está logado
            if await self._check_login_success(page):
                logger.info("Usuário já está logado!")
                self.is_authenticated = True
                return True
            
            # Preenche email
            try:
                email_input = await page.wait_for_selector(
                    'input[name="session_key"]',
                    timeout=10000
                )
                await email_input.fill("")  # Limpa campo
                await email_input.fill(self.email)
                await page.wait_for_timeout(1000)
                logger.info("Email preenchido")
            except Exception as e:
                logger.error(f"Erro ao preencher email: {e}")
                return False
            
            # Preenche senha
            try:
                password_input = await page.wait_for_selector(
                    'input[name="session_password"]',
                    timeout=10000
                )
                await password_input.fill("")  # Limpa campo
                await password_input.fill(self.password)
                await page.wait_for_timeout(1000)
                logger.info("Senha preenchida")
            except Exception as e:
                logger.error(f"Erro ao preencher senha: {e}")
                return False
            
            # Clica no botão de login
            try:
                login_button = await page.wait_for_selector(
                    'button[type="submit"]',
                    timeout=10000
                )
                await login_button.click()
                logger.info("Botão de login clicado")
            except Exception as e:
                logger.error(f"Erro ao clicar no botão de login: {e}")
                return False
            
            # Aguarda resposta do login
            await page.wait_for_timeout(5000)
            
            # Verifica se há verificação de segurança
            if not await self.handle_security_check(page):
                return False
            
            # Verifica se login foi bem-sucedido
            login_attempts = 0
            max_attempts = 10
            
            while login_attempts < max_attempts:
                if await self._check_login_success(page):
                    logger.info("✅ Login realizado com sucesso!")
                    self.is_authenticated = True
                    return True
                
                await page.wait_for_timeout(1000)
                login_attempts += 1
            
            # Se chegou aqui, login falhou
            current_url = page.url
            logger.error(f"Login falhou. URL atual: {current_url}")
            
            # Verifica erro específico
            error_msg = await page.query_selector('.form__label--error')
            if error_msg:
                error_text = await error_msg.text_content()
                logger.error(f"Erro do LinkedIn: {error_text}")
            
            return False
                
        except Exception as e:
            logger.error(f"Erro durante login: {e}")
            return False
    
    async def _check_login_success(self, page: Page) -> bool:
        """Verifica se o login foi bem-sucedido"""
        try:
            current_url = page.url
            
            # Se ainda estiver na página de login, falhou
            if "login" in current_url:
                return False
            
            # Se foi redirecionado para feed ou home, sucesso
            if any(path in current_url for path in ["/feed", "/in/", "/home"]):
                return True
            
            # Verifica se há elementos que indicam sucesso
            selectors_success = [
                '.feed-identity-module',
                '[data-test-global-nav-profile]',
                '.global-nav__primary-link-me',
                '.nav-item__profile-member-photo',
                '.global-nav__primary-link',
                'button[aria-label*="profile"]'
            ]
            
            for selector in selectors_success:
                element = await page.query_selector(selector)
                if element:
                    return True
            
            return False
            
        except Exception:
            return False
    
    async def handle_security_check(self, page: Page) -> bool:
        """
        Tenta lidar com verificações de segurança
        """
        try:
            # Lista de possíveis verificações de segurança
            security_selectors = [
                '.captcha-container',
                '[data-test="security-challenge"]',
                '.challenge-page',
                '.verification-page',
                '.two-step-verification',
                'input[name="challengeId"]',
                'div[data-test-id="challenge-form"]'
            ]
            
            # Verifica se há alguma verificação de segurança
            security_detected = False
            for selector in security_selectors:
                element = await page.query_selector(selector)
                if element:
                    security_detected = True
                    break
            
            if security_detected:
                logger.warning(
                    "⚠️  Verificação de segurança detectada. "
                    "Aguardando resolução..."
                )
                
                # Aguarda até 60 segundos para resolução
                for i in range(60):
                    await page.wait_for_timeout(1000)
                    
                    # Verifica se a verificação foi resolvida
                    if await self._check_login_success(page):
                        logger.info("✅ Verificação de segurança resolvida!")
                        return True
                    
                    # Verifica se ainda há verificação pendente
                    still_has_security = False
                    for selector in security_selectors:
                        element = await page.query_selector(selector)
                        if element:
                            still_has_security = True
                            break
                    
                    if not still_has_security:
                        break
                
                # Se ainda há verificação após timeout
                if still_has_security:
                    logger.error(
                        "❌ Tempo limite para verificação de segurança"
                    )
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Erro ao lidar com verificação de segurança: {e}")
            return False
    
    async def ensure_authenticated(self, page: Page) -> bool:
        """
        Garante que a página está autenticada
        """
        # Verifica se já está logado
        if await self._check_login_success(page):
            self.is_authenticated = True
            return True
        
        # Tenta fazer login
        return await self.login(page)
    
    async def save_session(
        self,
        context: BrowserContext,
        session_file: str = "linkedin_session.json"
    ) -> bool:
        """
        Salva a sessão para reutilização
        """
        try:
            session_data = await context.storage_state()
            
            import json
            with open(session_file, 'w') as f:
                json.dump(session_data, f)
            
            logger.info(f"Sessão salva em {session_file}")
            return True
            
        except Exception as e:
            logger.error(f"Erro ao salvar sessão: {e}")
            return False
    
    async def load_session(
        self,
        browser: Browser,
        session_file: str = "linkedin_session.json"
    ) -> Optional[BrowserContext]:
        """
        Carrega sessão salva
        """
        try:
            import json
            if os.path.exists(session_file):
                with open(session_file, 'r') as f:
                    session_data = json.load(f)
                
                context = await browser.new_context(storage_state=session_data)
                logger.info("Sessão carregada com sucesso")
                return context
            else:
                logger.info("Arquivo de sessão não encontrado")
                return None
                
        except Exception as e:
            logger.error(f"Erro ao carregar sessão: {e}")
            return None
