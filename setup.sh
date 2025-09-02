#!/bin/bash

# Setup Script para LinkedIn Crawler
# Execute: chmod +x setup.sh && ./setup.sh

set -e  # Para execução em caso de erro

echo "🚀 Configurando LinkedIn Crawler..."

# Cores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Função para log
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Verifica se Python está instalado
check_python() {
    if ! command -v python3 &> /dev/null; then
        log_error "Python 3 não encontrado. Instale Python 3.8+ primeiro."
        exit 1
    fi
    
    PYTHON_VERSION=$(python3 --version | cut -d' ' -f2 | cut -d'.' -f1,2)
    log_info "Python $PYTHON_VERSION encontrado"
}

# Verifica se pip está instalado
check_pip() {
    if ! command -v pip3 &> /dev/null; then
        log_error "pip3 não encontrado. Instale pip primeiro."
        exit 1
    fi
    log_info "pip3 encontrado"
}

# Cria ambiente virtual
create_venv() {
    log_info "Criando ambiente virtual..."
    
    if [ -d "venv" ]; then
        log_warn "Ambiente virtual já existe. Removendo..."
        rm -rf venv
    fi
    
    python3 -m venv venv
    source venv/bin/activate
    
    log_info "Ambiente virtual criado e ativado"
}

# Instala dependências Python
install_dependencies() {
    log_info "Instalando dependências Python..."
    
    # Atualiza pip
    pip install --upgrade pip
    
    # Instala dependências
    pip install -r requirements.txt
    
    log_info "Dependências Python instaladas"
}

# Instala browsers do Playwright
install_browsers() {
    log_info "Instalando browsers do Playwright..."
    
    # Instala browsers
    playwright install chromium
    
    # Instala dependências de sistema (Ubuntu/Debian)
    if command -v apt-get &> /dev/null; then
        log_info "Instalando dependências de sistema (Ubuntu/Debian)..."
        sudo apt-get update
        sudo apt-get install -y \
            libnss3-dev \
            libatk-bridge2.0-dev \
            libdrm-dev \
            libxcomposite-dev \
            libxdamage-dev \
            libxrandr-dev \
            libgbm-dev \
            libxss-dev \
            libasound2-dev
    fi
    
    log_info "Browsers instalados"
}

# Cria diretórios necessários
create_directories() {
    log_info "Criando diretórios..."
    
    mkdir -p data/outputs
    mkdir -p logs
    
    log_info "Diretórios criados"
}

# Cria arquivo .env
create_env_file() {
    if [ ! -f ".env" ]; then
        log_info "Criando arquivo .env..."
        cp .env.example .env
        log_info "Arquivo .env criado. Edite conforme necessário."
    else
        log_warn "Arquivo .env já existe"
    fi
}

# Testa instalação
test_installation() {
    log_info "Testando instalação..."
    
    # Testa import dos módulos principais
    python3 -c "
import sys
try:
    from playwright.async_api import async_playwright
    from bs4 import BeautifulSoup
    from pydantic import BaseModel
    print('✅ Todos os módulos importados com sucesso')
except ImportError as e:
    print(f'❌ Erro ao importar módulo: {e}')
    sys.exit(1)
"
    
    # Testa se Chromium está disponível
    python3 -c "
import asyncio
from playwright.async_api import async_playwright

async def test_browser():
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            await browser.close()
            print('✅ Browser Chromium funcionando')
    except Exception as e:
        print(f'❌ Erro no browser: {e}')
        exit(1)

asyncio.run(test_browser())
"
    
    log_info "Instalação testada com sucesso!"
}

# Mostra instruções de uso
show_usage() {
    echo
    log_info "🎉 Setup concluído com sucesso!"
    echo
    echo "📋 Próximos passos:"
    echo "1. Ative o ambiente virtual: source venv/bin/activate"
    echo "2. Edite .env se necessário"
    echo "3. Execute o crawler:"
    echo
    echo "   # Busca básica"
    echo "   python main.py --keywords python django --location 'São Paulo, Brasil'"
    echo
    echo "   # Busca com mais opções"
    echo "   python main.py --keywords 'data engineer' python --max-jobs 100"
    echo
    echo "   # Help"
    echo "   python main.py --help"
    echo
    echo "📖 Veja README.md para documentação completa"
    echo
}

# Função principal
main() {
    echo "🔍 Verificando pré-requisitos..."
    check_python
    check_pip
    
    echo
    echo "📦 Configurando ambiente..."
    create_venv
    install_dependencies
    install_browsers
    create_directories
    create_env_file
    
    echo
    echo "🧪 Testando instalação..."
    test_installation
    
    show_usage
}

# Tratamento de erro
trap 'log_error "Setup interrompido"' INT

# Executa setup
main "$@"
