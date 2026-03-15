# ExportadorElog — Exportador de Histórico de Relatórios

Aplicação de terminal para consultar a API da Logística na Web e exportar os dados em Excel.

---

## Sumário

- [Como executar](#como-executar)
- [Fluxo da aplicação](#fluxo-da-aplicação)
- [Estrutura de arquivos](#estrutura-de-arquivos)
- [Módulos e funções](#módulos-e-funções)
- [Onde o Excel é salvo](#onde-o-excel-é-salvo)
- [Recompilar o executável](#recompilar-o-executável)
- [Dependências](#dependências)

---

## Como executar

### Executável (distribuição para a equipe)
Basta rodar o arquivo gerado — não precisa instalar nada:
```
dist/ExportadorElog.exe
```

### Modo desenvolvimento (com Python)
```bash
# Ativar o ambiente virtual
source venv/Scripts/activate        # Git Bash
venv\Scripts\Activate.ps1           # PowerShell
venv\Scripts\activate.bat           # CMD

# Rodar
python main.py
```

---

## Fluxo da aplicação

```
1. Login
   └── Solicita e-mail e senha
   └── Chama POST /api/login → obtém token

2. Período
   └── Solicita data de início e data de fim (formato DD/MM/AAAA)
   └── Valida: data fim >= data início
   └── Valida: período máximo de 31 dias

3. Divisão (opcional)
   └── Menu numerado:
       1 - Todos        (padrão — não envia filtro na API)
       2 - Poli Macaé
       3 - TT Rio
       4 - TT Macaé

4. Consulta à API
   └── Chama GET /api/reports/list com token + datas + divisão
   └── Exibe spinner de progresso

5. Exportação Excel
   └── Gera arquivo .xlsx com nome automático
   └── Aplica estilo no cabeçalho (azul escuro + negrito)
   └── Ajusta largura das colunas automaticamente
   └── Abre a pasta do arquivo ao finalizar

6. Nova consulta
   └── Pergunta se deseja realizar outra consulta
   └── Sim → reinicia o fluxo a partir do passo 2
   └── Não → encerra
```

---

## Estrutura de arquivos

```
ExportDataApiHistoryElog/
├── main.py          # Ponto de entrada — menu e fluxo principal
├── auth.py          # Autenticação na API
├── api.py           # Consulta de dados da API
├── exporter.py      # Geração do arquivo Excel
├── config.py        # URLs da API e constantes
├── requirements.txt # Dependências Python
├── ExportadorElog.spec  # Spec gerado pelo PyInstaller
├── dist/
│   └── ExportadorElog.exe   # Executável para distribuição
├── build/           # Arquivos temporários do PyInstaller (ignorar)
├── exports/         # Relatórios gerados em modo dev
└── venv/            # Ambiente virtual Python
```

---

## Módulos e funções

### `config.py`
Constantes globais da aplicação.

| Constante | Valor | Descrição |
|---|---|---|
| `URL_LOGIN` | `https://transporte-api.logisticanaweb.com.br/api/login` | Endpoint de autenticação |
| `URL_DATA` | `https://transporte-api.logisticanaweb.com.br/api/reports/list` | Endpoint de relatórios |
| `DIVISAO_OPTIONS` | dict `{1..4}` | Opções de divisão do menu |
| `MAX_PERIOD_DAYS` | `31` | Período máximo de consulta em dias |

---

### `auth.py`

#### `login(email, password) -> str`
Autentica na API e retorna o token de acesso.

| Parâmetro | Tipo | Descrição |
|---|---|---|
| `email` | `str` | E-mail do usuário |
| `password` | `str` | Senha do usuário |

- Retorna: `str` — token JWT
- Lança `PermissionError` se credenciais inválidas (HTTP 401)
- Lança `ConnectionError` para outros erros de HTTP

---

### `api.py`

#### `fetch_data(token, start_date, end_date, divisao=None) -> list[dict]`
Consulta os dados do relatório na API.

| Parâmetro | Tipo | Obrigatório | Descrição |
|---|---|---|---|
| `token` | `str` | Sim | Token obtido no login |
| `start_date` | `date` | Sim | Data de início |
| `end_date` | `date` | Sim | Data de fim |
| `divisao` | `str \| None` | Não | Divisão (None = Todos) |

- Retorna: `list[dict]` — lista de registros da API
- Envia `divisao` no parâmetro apenas quando não for `None` / `"Todos"`
- Suporta resposta da API nos formatos: lista direta, ou objeto com chave `data`, `records`, `results`, `items` ou `list`
- Lança `PermissionError` se token inválido/expirado (HTTP 401)
- Lança `ConnectionError` para outros erros de HTTP

---

### `exporter.py`

#### `export_to_excel(records, start_date, end_date, divisao) -> str`
Gera o arquivo `.xlsx` com os dados retornados pela API.

| Parâmetro | Tipo | Descrição |
|---|---|---|
| `records` | `list[dict]` | Dados retornados pela API |
| `start_date` | `date` | Data de início (usada no nome do arquivo) |
| `end_date` | `date` | Data de fim (usada no nome do arquivo) |
| `divisao` | `str \| None` | Divisão selecionada (usada no nome do arquivo) |

- Retorna: `str` — caminho completo do arquivo gerado
- Nome do arquivo: `relatorio_<divisao>_<inicio>_<fim>_<timestamp>.xlsx`
- Cabeçalho estilizado: fundo azul escuro `#1F4E79`, texto branco, negrito, centralizado
- Colunas ajustadas automaticamente (máximo 60 caracteres de largura)
- Se não houver registros, cria planilha com mensagem informativa

#### `_get_exports_dir() -> str` *(interno)*
Determina a pasta de destino conforme o modo de execução:
- **Executável `.exe`**: `C:\Users\<usuario>\Downloads`
- **Script Python**: subpasta `exports/` ao lado do `main.py`

---

### `main.py`
Orquestra todo o fluxo via terminal com interface visual usando a biblioteca **Rich**.

| Função | Descrição |
|---|---|
| `run()` | Função principal — executa todo o fluxo da aplicação |
| `ask_credentials()` | Solicita e-mail e senha (senha oculta com `getpass`) |
| `ask_dates()` | Solicita e valida o período de consulta |
| `ask_divisao()` | Exibe o menu de divisão e retorna a seleção |
| `print_header()` | Exibe o cabeçalho da aplicação |
| `print_step()` | Exibe etapa numerada com destaque amarelo |
| `print_success()` | Exibe mensagem de sucesso em verde |
| `print_error()` | Exibe mensagem de erro em vermelho |
| `print_info()` | Exibe informação em ciano |

---

## Onde o Excel é salvo

| Modo de execução | Pasta de destino |
|---|---|
| `ExportadorElog.exe` | `C:\Users\<usuario>\Downloads\` |
| `python main.py` | `ExportDataApiHistoryElog\exports\` |

---

## Recompilar o executável

Sempre que alterar qualquer arquivo `.py`, recompile para atualizar o `.exe`:

```bash
source venv/Scripts/activate

pyinstaller --onefile --console --name "ExportadorElog" --add-data "config.py;." main.py
```

O novo executável será gerado em `dist/ExportadorElog.exe`.

---

## Dependências

| Pacote | Uso |
|---|---|
| `requests` | Chamadas HTTP para a API |
| `pandas` | Criação do DataFrame e escrita do Excel |
| `openpyxl` | Engine Excel — estilização do arquivo `.xlsx` |
| `rich` | Interface de terminal colorida com spinners |

Instalar todas as dependências:
```bash
pip install -r requirements.txt
```
