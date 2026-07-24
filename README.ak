# LinkedIn Jobs Crawler

Um crawler robusto e eficiente para capturar vagas de emprego do LinkedIn usando Playwright + Python.

## 🚀 Características

- **Headless**: Executa em background no servidor
- **Rate Limiting**: Respeita limites do LinkedIn
- **Anti-Detection**: User agents rotativos e delays inteligentes
- **Retry Logic**: Tentativas automáticas em caso de erro
- **Múltiplos Formatos**: Salva em JSON, CSV
- **Detalhes Completos**: Extrai descrições, critérios, empresa
- **Busca Inteligente**: Múltiplas palavras-chave e filtros

## 📋 Pré-requisitos

- Python 3.8+
- Chrome/Chromium instalado
- Conexão com internet

## 🔧 Instalação

### 1. Clone e Configure o Ambiente

```bash
cd /home/renato/taon/linkedin

# Crie ambiente virtual
python3 -m venv venv
source venv/bin/activate

# Instale dependências
pip install -r requirements.txt

# Instale browsers do Playwright
playwright install chromium
```

### 2. Configuração (Opcional)

Edite `config/settings.py` para personalizar:

- Palavras-chave padrão
- Delays entre requests
- Formatos de output
- Configurações de proxy

## 🎯 Uso Básico

### Linha de Comando

```bash
# Busca básica
python main.py --keywords python django --location "São Paulo, Brasil" --max-jobs 50

# Busca completa com detalhes
python main.py --keywords "data engineer" "python" --max-jobs 100 --location "Brasil"

# Modo debug (com interface)
python main.py --keywords python --no-headless --max-jobs 10

# Sem extração de detalhes (mais rápido)
python main.py --keywords python --no-details --max-jobs 100
```

### Programático

```python
import asyncio
from src.crawler.linkedin_crawler import LinkedInCrawler

async def buscar_vagas():
    async with LinkedInCrawler(headless=True) as crawler:
        result = await crawler.search_jobs(
            keywords=["python", "django", "backend"],
            location="São Paulo, Brasil",
            max_jobs=50,
            include_details=True
        )
        
        # Salva resultados
        files = crawler.save_results(result)
        
        print(f"Encontrados: {result.total_scraped} jobs")
        print(f"Arquivos: {files}")
        
        return result

# Executa
result = asyncio.run(buscar_vagas())
```

### Exemplos Pré-configurados

```python
from main import example_python_jobs, example_data_engineer_jobs

# Busca vagas de Python
result = await example_python_jobs()

# Busca vagas de Data Engineer
result = await example_data_engineer_jobs()
```

## 📁 Estrutura de Saída

### JSON (Completo)
```json
{
  "search_query": "python OR django",
  "search_location": "São Paulo, Brasil",
  "total_found": 45,
  "total_scraped": 45,
  "jobs": [
    {
      "job_id": "3786543210",
      "title": "Desenvolvedor Python Sênior",
      "company": {
        "name": "Tech Company",
        "url": "https://linkedin.com/company/tech-company"
      },
      "location": "São Paulo, SP",
      "remote_type": "hybrid",
      "job_url": "https://linkedin.com/jobs/view/3786543210",
      "description": "Descrição completa do job...",
      "posted_date": "2025-09-01T10:00:00",
      "salary_range": "R$ 8.000 - R$ 12.000",
      "easy_apply": true,
      "matching_keywords": ["python", "django"]
    }
  ]
}
```

### CSV (Planificado)
```csv
job_id,title,company_name,location,remote_type,salary_range,easy_apply,matching_keywords
3786543210,Desenvolvedor Python Sênior,Tech Company,São Paulo SP,hybrid,R$ 8.000 - R$ 12.000,true,python django
```

## ⚙️ Configurações Avançadas

### Rate Limiting
```python
# config/settings.py
CRAWLER_CONFIG = {
    "delay_range": (3, 7),  # 3-7 segundos entre requests
    "max_retries": 5,
    "concurrent_limit": 1,  # Mais conservativo
}
```

### Proxy (Opcional)
```python
PROXY_CONFIG = {
    "enabled": True,
    "proxies": [
        {"http": "http://proxy1:port", "https": "https://proxy1:port"},
        {"http": "http://proxy2:port", "https": "https://proxy2:port"},
    ]
}
```

### Filtros de Busca
```python
DEFAULT_SEARCH_PARAMS = {
    "keywords": ["python", "backend", "django"],
    "location": "Brasil",
    "date_posted": "past-week",  # past-24h, past-week, past-month
    "experience_level": ["entry", "associate", "mid"],
    "job_type": ["full-time", "contract"],
    "remote": True,
}
```

## 🔍 Parâmetros de Busca

| Parâmetro | Descrição | Exemplo |
|-----------|-----------|---------|
| `--keywords` | Palavras-chave (OR logic) | `python django flask` |
| `--location` | Localização | `"São Paulo, Brasil"` |
| `--max-jobs` | Máximo de jobs | `100` |
| `--headless` | Modo headless | `--headless` |
| `--no-details` | Pular detalhes (mais rápido) | `--no-details` |
| `--output-dir` | Diretório de saída | `data/custom` |
| `--concurrent` | Navegadores simultâneos | `2` |

## 📊 Monitoramento e Logs

### Logs em Tempo Real
```bash
# Acompanhar logs
tail -f logs/crawler.log

# Logs com timestamp
python main.py --keywords python 2>&1 | tee logs/execution.log
```

### Estatísticas
O crawler fornece estatísticas detalhadas:
- Jobs encontrados vs coletados
- Taxa de sucesso
- Tempo de execução
- Distribuição por empresa
- Erros e warnings

## 🤖 Execução em Servidor

### Como Daemon
```bash
# Usando nohup
nohup python main.py --keywords python --max-jobs 100 > logs/crawler.out 2>&1 &

# Usando screen
screen -S linkedin-crawler
python main.py --keywords python --max-jobs 100
# Ctrl+A+D para desconectar
```

### Cron Job
```bash
# Editar crontab
crontab -e

# Executar diariamente às 9h
0 9 * * * cd /home/renato/taon/linkedin && /usr/bin/python3 main.py --keywords python --max-jobs 50 >> logs/daily.log 2>&1
```

### Systemd Service
```bash
# Criar arquivo de serviço
sudo nano /etc/systemd/system/linkedin-crawler.service

# Habilitar e iniciar
sudo systemctl enable linkedin-crawler
sudo systemctl start linkedin-crawler

# Verificar status
sudo systemctl status linkedin-crawler
```

## 🛠️ Troubleshooting

### Problemas Comuns

**1. Erro de Browser**
```bash
# Reinstalar browsers
playwright install chromium
```

**2. Rate Limiting**
```python
# Aumentar delays em config/settings.py
CRAWLER_CONFIG = {
    "delay_range": (5, 10),  # Delays maiores
}
```

**3. Detecção de Bot**
```python
# Usar proxies ou reduzir velocidade
PROXY_CONFIG = {"enabled": True}
```

**4. Dependências**
```bash
# Reinstalar dependências
pip install -r requirements.txt --force-reinstall
```

### Debug Mode
```bash
# Executar com interface para debug
python main.py --keywords python --no-headless --max-jobs 5
```

## 📈 Performance

### Benchmarks Típicos
- **50 jobs sem detalhes**: ~2-3 minutos
- **50 jobs com detalhes**: ~8-12 minutos
- **100 jobs com detalhes**: ~15-25 minutos

### Otimizações
- Use `--no-details` para busca rápida
- Aumente `concurrent` para mais velocidade (cuidado com rate limiting)
- Configure delays menores se não houver problemas

## 🔒 Considerações Éticas

- **Respeite os ToS** do LinkedIn
- **Use rate limiting** apropriado
- **Não sobrecarregue** os servidores
- **Use dados responsavelmente**

## 📝 Contribuição

1. Fork o projeto
2. Crie feature branch
3. Commit suas mudanças
4. Push para branch
5. Abra Pull Request

## 📄 Licença

Este projeto é para fins educacionais e de pesquisa. Use responsavelmente.

## 🆘 Suporte

- **Issues**: Para bugs e melhorias
- **Discussions**: Para dúvidas e ideias
- **Email**: Para suporte direto

---

**Última atualização**: Setembro 2025
