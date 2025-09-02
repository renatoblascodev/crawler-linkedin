# Configuração do Pre-commit para LinkedIn Crawler

## ✅ **CONFIGURAÇÃO DO PRE-COMMIT CONCLUÍDA**

### 🎯 **Status Atual:**
- ✅ **Pre-commit instalado** e funcionando
- ✅ **Hooks configurados** (trailing-whitespace, black, isort, flake8)
- ✅ **Formatação automática** habilitada
- ⚠️ **Avisos de qualidade** detectados (complexidade, imports, etc.)

### 🔧 **Hooks Ativos:**

**Formatação e Correção Automática:**
- **trailing-whitespace**: Remove espaços no final das linhas ✅
- **end-of-file-fixer**: Garante linha em branco no final ✅
- **Black**: Formatação automática do código Python ✅
- **isort**: Organização dos imports ✅

**Verificações de Qualidade:**
- **check-ast**: Valida sintaxe Python ✅
- **check-json/yaml**: Valida arquivos de configuração ✅
- **check-merge-conflict**: Detecta conflitos de merge ✅
- **flake8**: Verificação de estilo PEP8 ⚠️ (detectou problemas)

### 📊 **Problemas Detectados pelo Flake8:**
- **E402**: Imports não estão no topo dos arquivos
- **C901**: Funções muito complexas (main, busca_python_senior_pleno_remoto)
- **F541**: F-strings desnecessárias
- **E722**: Uso de `except` sem especificar exceção
- **F841**: Variáveis definidas mas não usadas

### 🚀 **Como Usar Agora:**

```bash
# Ativa ambiente e executa pre-commit
source venv/bin/activate

# Executa em todos os arquivos
pre-commit run --all-files

# Executa automaticamente antes de cada commit
git add .
git commit -m "Sua mensagem"
```

### 💡 **Recomendações para Melhorar Qualidade:**

1. **Mover imports** para o topo dos arquivos
2. **Dividir funções complexas** em funções menores
3. **Especificar exceções** em vez de usar `except:` genérico
4. **Remover f-strings** desnecessárias
5. **Remover variáveis** não utilizadas

## 🚀 **Como Instalar e Configurar**

### 1. Instalar o pre-commit
```bash
# Com o ambiente virtual ativado
source venv/bin/activate
pip install pre-commit
```

### 2. Instalar os hooks
```bash
# Na raiz do projeto
pre-commit install
```

### 3. Executar pela primeira vez (opcional)
```bash
# Executa em todos os arquivos
pre-commit run --all-files
```

## 🔧 **Hooks Configurados**

### **Formatação e Estilo:**
- **Black**: Formatação automática do código Python
- **isort**: Organização dos imports
- **flake8**: Verificação de estilo PEP8

### **Qualidade e Segurança:**
- **bandit**: Verificação de vulnerabilidades de segurança
- **safety**: Verificação de dependências vulneráveis
- **mypy**: Verificação de tipos (opcional)

### **Verificações Gerais:**
- **trailing-whitespace**: Remove espaços no final das linhas
- **end-of-file-fixer**: Garante linha em branco no final
- **check-json/yaml**: Valida sintaxe de arquivos
- **detect-secrets**: Detecta credenciais expostas

## 📝 **Como Usar**

### Fluxo Normal:
```bash
git add .
git commit -m "Sua mensagem"
# Os hooks executam automaticamente!
```

### Se algum hook falhar:
```bash
# Corrige os problemas automaticamente (quando possível)
git add .
git commit -m "Sua mensagem"
# Tenta novamente
```

### Executar manualmente:
```bash
# Executa todos os hooks
pre-commit run --all-files

# Executa um hook específico
pre-commit run black
pre-commit run flake8
```

### Pular hooks (não recomendado):
```bash
git commit --no-verify -m "Emergência: pula verificações"
```

## ⚙️ **Configurações Personalizadas**

### Arquivos de Configuração:
- `.pre-commit-config.yaml`: Configuração principal
- `.flake8`: Configurações específicas do flake8
- `.secrets.baseline`: Baseline para detecção de secrets

### Exclusões Configuradas:
- `venv/` e `.venv/`: Ambientes virtuais
- `__pycache__/`: Cache Python
- `migrations/`: Migrações de banco
- `linkedin_session.json`: Arquivo de sessão

## 🔥 **Comandos Úteis**

```bash
# Atualizar hooks para versões mais recentes
pre-commit autoupdate

# Limpar cache do pre-commit
pre-commit clean

# Desinstalar hooks
pre-commit uninstall

# Verificar configuração
pre-commit --version
```

## 🐛 **Resolução de Problemas**

### Hook falha mas código parece correto:
```bash
# Limpa cache e reinstala
pre-commit clean
pre-commit install
```

### Erro de dependência:
```bash
# Reinstala dependências
pip install -r requirements.txt
pre-commit install --install-hooks
```

### Ignorar arquivo específico:
Edite `.pre-commit-config.yaml` e adicione na seção `exclude`:
```yaml
exclude: 'meu_arquivo_especial\.py$'
```

## 📈 **Benefícios**

- ✅ **Consistência**: Código sempre formatado igual
- ✅ **Qualidade**: Detecta problemas antes do commit
- ✅ **Segurança**: Previne vazamento de credenciais
- ✅ **Produtividade**: Feedback imediato
- ✅ **Colaboração**: Padrões uniformes para toda equipe

## 🚨 **Importante**

- **Nunca commitee credenciais**: Use `.env` para dados sensíveis
- **Mantenha hooks atualizados**: Execute `pre-commit autoupdate` regularmente  
- **Configure seu editor**: IDEs como VSCode têm integração nativa
- **Time alignment**: Toda equipe deve usar as mesmas configurações

---

**💡 Dica**: Configure seu editor para executar black e isort automaticamente ao salvar!
