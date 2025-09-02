"""
Utilitários para gerenciamento de delays e rate limiting
"""
import asyncio
import random
import time
from typing import Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class DelayManager:
    """Gerencia delays inteligentes para evitar detecção"""
    
    def __init__(self,
                 base_delay: Tuple[float, float] = (2.0, 5.0),
                 escalation_factor: float = 1.5,
                 max_delay: float = 30.0):
        """
        Args:
            base_delay: Range de delay base em segundos (min, max)
            escalation_factor: Fator de escalonamento em caso de erro
            max_delay: Delay máximo em segundos
        """
        self.base_delay = base_delay
        self.escalation_factor = escalation_factor
        self.max_delay = max_delay
        self.current_delay = base_delay
        self.error_count = 0
        self.last_request_time = 0
        
    async def wait(self, force_delay: Optional[float] = None):
        """
        Aplica delay antes da próxima ação
        
        Args:
            force_delay: Força um delay específico em segundos
        """
        if force_delay:
            delay = force_delay
        else:
            delay = random.uniform(*self.current_delay)
        
        # Garante tempo mínimo entre requests
        time_since_last = time.time() - self.last_request_time
        if time_since_last < delay:
            actual_delay = delay - time_since_last
            logger.debug(f"Aguardando {actual_delay:.2f}s "
                         f"antes da próxima ação")
            await asyncio.sleep(actual_delay)
        
        self.last_request_time = time.time()
    
    def on_success(self):
        """Chama quando uma operação é bem-sucedida"""
        if self.error_count > 0:
            self.error_count = max(0, self.error_count - 1)
            self._adjust_delay()
    
    def on_error(self, error_type: str = "general"):
        """
        Chama quando uma operação falha
        
        Args:
            error_type: Tipo do erro para ajuste específico
        """
        self.error_count += 1
        logger.warning(f"Erro detectado ({error_type}). "
                       f"Count: {self.error_count}")
        self._adjust_delay()
    
    def _adjust_delay(self):
        """Ajusta delay baseado no número de erros"""
        if self.error_count > 0:
            # Aumenta delay progressivamente
            multiplier = self.escalation_factor ** self.error_count
            new_min = min(self.base_delay[0] * multiplier, self.max_delay)
            new_max = min(self.base_delay[1] * multiplier, self.max_delay)
            self.current_delay = (new_min, new_max)
            logger.info(f"Delay ajustado para {self.current_delay}")
        else:
            # Volta ao delay base
            self.current_delay = self.base_delay
    
    def reset(self):
        """Reseta o gerenciador de delays"""
        self.error_count = 0
        self.current_delay = self.base_delay
        logger.info("DelayManager resetado")


class RateLimiter:
    """Rate limiter baseado em token bucket"""
    
    def __init__(self,
                 max_requests: int = 10,
                 time_window: float = 60.0):
        """
        Args:
            max_requests: Máximo de requests no time_window
            time_window: Janela de tempo em segundos
        """
        self.max_requests = max_requests
        self.time_window = time_window
        self.requests = []
    
    async def acquire(self):
        """Adquire permissão para fazer request"""
        now = time.time()
        
        # Remove requests antigos
        self.requests = [req_time for req_time in self.requests
                         if now - req_time < self.time_window]
        
        # Verifica se pode fazer request
        if len(self.requests) >= self.max_requests:
            # Calcula tempo de espera
            oldest_request = min(self.requests)
            wait_time = self.time_window - (now - oldest_request)
            
            logger.info(f"Rate limit atingido. "
                        f"Aguardando {wait_time:.2f}s")
            await asyncio.sleep(wait_time)
            
            # Remove o request mais antigo
            self.requests.remove(oldest_request)
        
        # Registra novo request
        self.requests.append(now)
    
    def get_remaining_requests(self) -> int:
        """Retorna número de requests restantes na janela atual"""
        now = time.time()
        recent_requests = [req_time for req_time in self.requests
                           if now - req_time < self.time_window]
        return max(0, self.max_requests - len(recent_requests))


class RetryManager:
    """Gerencia tentativas de retry com backoff exponencial"""
    
    def __init__(self,
                 max_retries: int = 3,
                 base_delay: float = 1.0,
                 max_delay: float = 60.0,
                 exponential_base: float = 2.0):
        """
        Args:
            max_retries: Número máximo de tentativas
            base_delay: Delay base em segundos
            max_delay: Delay máximo em segundos
            exponential_base: Base para backoff exponencial
        """
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.exponential_base = exponential_base
    
    async def retry_with_backoff(self, func, *args, **kwargs):
        """
        Executa função com retry e backoff exponencial
        
        Args:
            func: Função a ser executada
            *args: Argumentos da função
            **kwargs: Argumentos nomeados da função
        
        Returns:
            Resultado da função
        
        Raises:
            Exception: Última exceção se todas as tentativas falharem
        """
        last_exception = None
        
        for attempt in range(self.max_retries + 1):
            try:
                if attempt > 0:
                    # Calcula delay com jitter
                    delay = min(
                        (self.base_delay *
                         (self.exponential_base ** (attempt - 1))),
                        self.max_delay
                    )
                    # Adiciona jitter (±25%)
                    jitter = random.uniform(0.75, 1.25)
                    actual_delay = delay * jitter
                    
                    logger.info(f"Tentativa {attempt + 1}/"
                                f"{self.max_retries + 1} "
                                f"após {actual_delay:.2f}s")
                    await asyncio.sleep(actual_delay)
                
                if asyncio.iscoroutinefunction(func):
                    result = await func(*args, **kwargs)
                else:
                    result = func(*args, **kwargs)
                
                if attempt > 0:
                    logger.info(f"Sucesso na tentativa {attempt + 1}")
                
                return result
                
            except Exception as e:
                last_exception = e
                logger.warning(f"Tentativa {attempt + 1} falhou: {str(e)}")
                
                if attempt == self.max_retries:
                    logger.error(f"Todas as {self.max_retries + 1} "
                                 f"tentativas falharam")
                    break
        
        raise last_exception
