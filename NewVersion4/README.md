# StokTree v4 — Controle de Estoque com Busca Inteligente

Sistema desktop de estoque para laboratório, em **Python + Tkinter + SQLite**.
Encontra o produto mesmo com erro de digitação, sem acento, no plural ou por sinônimo.

> **Autores:** Marcus Rodrigues e Caio Vinicius Santana · IF264 Métodos Computacionais · UFPE · 2026
> Guia para quem vai usar: [`COMO_USAR.md`](COMO_USAR.md) (também abre pelo botão **Como usar** do programa).

---

## 1. O que mudou da v3 para a v4

| Mudança | Onde |
|---|---|
| Fotos saem do banco e vão para a pasta **`imagens/`** (ao lado de `banco/` e `assets/`). O banco guarda só o nome do arquivo. | `imagens.py`, `main.py` (migração 5) |
| **Trocar usuário** encerra o programa e abre de novo, do zero, na tela de login. | `frontend.py`, `main.py` (`reiniciar_programa`) |
| Aba **Filtros** na tela principal: nome, descrição, local, situação do saldo e foto. | `frontend.py` |
| **Filtros no Histórico**: data de/até, hora de/até, produto ou observação, responsável, tipo e situação; atalhos Hoje / 7 / 30 dias. | `frontend.py` (`abrir_historico`, `ler_data`, `ler_hora`) |
| **Prévia da foto** do tamanho exato da imagem (sem faixas vazias), usando o espaço que sobra no painel; janela principal mais alta (1200×820). | `frontend.py`, `imagens.foto_tk` |
| Janela **Como usar** (botão na tela principal e link no login). | `janela_ajuda.py`, `COMO_USAR.md` |
| Backup copia o banco **e** a pasta de imagens. Botão para abrir a pasta de imagens. | `janela_config.py` |
| Novo código `E403` (foto não pôde ser gravada na pasta). | `dialogos.py` |
| Janela **Bibliotecas e recursos**: mostra o que falta (ex: Pillow) e instala pelo pip do mesmo Python. Aviso logo após o login se faltar o Pillow. | `requisitos.py`, `janela_ajuda.py` |
| Texto corrigido: SHA-256 é **hash criptográfico**, não **tabela hash**. | `main.py`, seção 9 |

Bancos da v3 são convertidos sozinhos na primeira execução: cada foto guardada no banco vira um
arquivo em `imagens/` e o espaço é devolvido ao disco (`VACUUM`). Nenhum dado é perdido.

---

## 2. Bibliotecas e instalação

Lista completa em [`REQUISITOS.md`](REQUISITOS.md). Para conferir neste computador:
`python requisitos.py`, ou no programa *Como usar → Bibliotecas e recursos*.

- **Python 3.8 ou superior** com Tkinter (já vem no instalador do Python para Windows).
- Tudo o mais é da biblioteca padrão: `tkinter`, `sqlite3`, `hashlib`, `unicodedata`, `re`,
  `difflib`, `functools`, `pathlib`, `shutil`, `os`, `sys`, `subprocess`, `urllib`,
  `webbrowser`, `csv`, `datetime`, `base64`, `io`.
- **Opcionais** (recomendados):

```bash
python -m pip install -r requirements.txt
```

Use `python -m pip` (e não só `pip`): com mais de um Python no computador, o `pip` sozinho
pode instalar no Python errado, e o StokTree continua sem as fotos completas.

| Biblioteca | Para quê | Sem ela |
|---|---|---|
| `pillow` | Fotos JPG/WEBP/BMP, reduzir para 800 px, colar imagem copiada | só PNG e GIF |
| `openpyxl` | Importar planilha `.xlsx` | só `.csv` |

---

## 3. Como executar

**Windows (recomendado):** dê dois cliques em **`iniciar.bat`**. Na primeira vez ele cria o
ambiente virtual `.venv` na pasta do projeto (com o `uv`, se existir, ou com o `python -m venv`)
e instala o `requirements.txt` nele; depois só abre o programa.

> O ambiente `.venv` é necessário quando o Python foi instalado pelo **uv**: esse Python é
> "externally managed" e recusa `pip install` e `uv pip install` direto nele.

Manualmente:

```bash
uv venv .venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
.venv\Scripts\python.exe main.py
```

Na primeira execução são criados `banco/estoque.db` e a pasta `imagens/`.
Login inicial (banco novo): **`admin` / `admin`**. Troque a senha criando outro administrador
em *Usuários* e excluindo o `admin`.

---
 
### Caso o programa seja baixado por um arquivo zip, a segurança do Windows pode não deixar executar, causando o seguinte erro: PSSecurityException – Execução de scripts desabilitada no PowerShell

**Tipo de erro:** Erro de segurança do PowerShell (`UnauthorizedAccess`).

**Causa:** O PowerShell está configurado para bloquear a execução de scripts (`.ps1`), impedindo a ativação do ambiente virtual Python (`.venv`).

**Como resolver:** No terminal PowerShell, execute o comando abaixo para permitir temporariamente a execução de scripts na sessão atual:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Em seguida, ative novamente o ambiente virtual:

```powershell
.\.venv\Scripts\Activate.ps1
```

**Observação:** Essa alteração é temporária e deixa de valer quando a sessão do PowerShell é encerrada.

## 4. Estrutura de pastas

```
NewVersion4/
├── main.py               # início, banco, migrações, hash da senha, reinício do programa
├── frontend.py           # tela principal (abas Busca e Filtros), permissões e janelas auxiliares
├── login.py              # login e pedido de conta
├── janela_produto.py     # cadastro, edição e foto
├── janela_ajuda.py       # janelas "Como usar" e "Bibliotecas e recursos"
├── requisitos.py         # confere bibliotecas e pastas; instala o que falta (python requisitos.py)
├── janela_config.py      # configurações: planilhas, backup, pastas, códigos de erro
├── janela_importacao.py  # prévia e confirmação da importação de planilha
├── busca.py              # busca inteligente (237 linhas, 10 funções, só biblioteca padrão)
├── imagens.py            # ler, reduzir, colar e guardar fotos na pasta imagens/
├── planilhas.py          # importar e exportar CSV/XLSX
├── dialogos.py           # mensagens no tema escuro com código de erro (dicionário CODIGOS)
├── tema.py               # cores, fontes, símbolos, logo e ícone
├── COMO_USAR.md          # guia de uso
├── REQUISITOS.md         # bibliotecas e recursos necessários
├── requirements.txt
├── iniciar.bat           # Windows: cria o .venv, instala as bibliotecas e abre o programa
├── assets/               # logo e ícones do programa
├── banco/estoque.db      # o banco SQLite (backups em banco/backups/)
└── imagens/              # fotos dos produtos: produto_<id>.jpg / .png ...
```

Arquitetura em três camadas, igual à v3:
**Interface** (`frontend`, `login`, `janela_*`, `dialogos`, `tema`) →
**Lógica** (`busca`, `imagens`, `planilhas`) →
**Dados** (`main` + `banco/estoque.db` + `imagens/`).

---

## 5. Banco de dados (5 tabelas em `banco/estoque.db`)

| Tabela | O que guarda | Detalhe importante |
|---|---|---|
| `itens` | nome, descrição, local, saldo e mínimo | `UNIQUE (nome, descricao, local)` evita duplicados |
| `movimentacoes` | entradas e saídas | guarda o nome do produto: o histórico sobrevive à remoção |
| `itens_removidos` | auditoria de exclusões | quem removeu, quando e com qual saldo final |
| `usuarios` | contas e níveis 1 a 4 | status `PENDENTE`, `APROVADO` ou `REJEITADO` |
| `imagens` | uma foto por produto: **nome do arquivo**, formato, quando e quem trocou | a foto fica em `imagens/`; o banco continua leve |

Migrações automáticas (lidas com `PRAGMA table_info`, cada uma numa transação):
1. `descricao` nos itens · 2. nome do produto e usuário nas movimentações ·
3. status de aprovação nas contas · 4. `quantidade_minima` nos itens ·
5. fotos do banco (BLOB) para a pasta `imagens/`.

---

## 6. Regras principais

- **Níveis:** Visitante (consulta) · Estudante (+ cadastro, edição, entrada/saída) ·
  Professor/Pesquisador (+ histórico, estoque baixo, remover, configurações) ·
  Administrador (+ itens removidos e contas). O botão fica desabilitado **e** a função confere o nível.
- **Contas:** quem cria conta fica `PENDENTE` até o administrador aprovar.
- **Saldo:** só muda por entrada e saída; saída maior que o saldo é recusada (`E301`);
  saldo e histórico são gravados na mesma transação.
- **Remover:** copia para `itens_removidos`, apaga o produto e o registro da foto na mesma
  transação; o arquivo da foto é apagado da pasta; as movimentações continuam no histórico como "Removido".
- **Trocar usuário:** fecha todas as janelas e a conexão, encerra o processo e abre um novo.
- **Senhas:** o banco guarda só o hash SHA-256; consultas usam parâmetros `?` (sem injeção de SQL).

---

## 7. Busca inteligente (`busca.py`)

Normaliza (tira acentos e maiúsculas) → quebra em palavras (`[\w.]+`) → passa para o singular →
compara palavra a palavra (igual 1.00, começo 0.97, sinônimo 0.90, contida 0.85,
1 erro 0.78, 2 erros 0.66; mínimo 0.6) → pontua com peso do campo
(nome 1.0, descrição 0.9, local 0.85) e ordena. Erros de digitação usam a distância de edição
(Damerau-Levenshtein) por programação dinâmica, O(m·n), guardando só três linhas da matriz.
Cerca de 40–50 ms por busca com 3.000 produtos.

A aba **Filtros** é aplicada antes da busca: os dois se combinam (lógica E).

---

## 8. Códigos de erro (`dialogos.CODIGOS`)

| Código | Significado |
|---|---|
| `E101` | Usuário ou senha inválidos |
| `E102` | Conta aguardando aprovação do administrador |
| `E103` | Conta rejeitada pelo administrador |
| `E104` | Nome de usuário já existe |
| `E105` | Usuário ou senha não preenchidos |
| `E106` | As senhas não conferem |
| `E107` | Senha curta demais |
| `E108` | Nome de usuário reservado pelo sistema |
| `E201` | Produto duplicado (mesmo nome, descrição e local) |
| `E202` | Nome ou local do produto não preenchido |
| `E203` | Saldo inicial inválido |
| `E204` | Quantidade mínima inválida |
| `E301` | Saldo insuficiente para a saída |
| `E401` | Imagem inválida ou formato não suportado |
| `E402` | Arquivo de imagem não pôde ser aberto |
| `E403` | Foto não pôde ser gravada na pasta imagens |
| `E501` | Ação não permitida no próprio usuário logado |
| `E601` | Planilha vazia ou só com o cabeçalho |
| `E602` | Planilha sem as colunas obrigatórias (nome e local) |
| `E603` | Arquivo .xlsx sem a biblioteca openpyxl instalada |
| `E604` | Planilha com linhas inválidas (importação bloqueada) |
| `E605` | Arquivo de planilha não pôde ser lido ou gravado |

---

## 9. Conteúdos de IF264 no projeto

| Conteúdo | Onde aparece |
|---|---|
| Memória | banco e fotos no disco (memória auxiliar); `lru_cache` como memória cache |
| Arranjos e matrizes | distância de edição numa matriz `d[i][j]`, guardando só três linhas |
| Pesquisa | busca sequencial item por item, com testes rápidos antes |
| Ordenação | `sort` do Python (Timsort: merge + inserção) por nota e nome |
| Tabelas hash | `dict` e `set` do Python: sinônimos, `lru_cache` e conjunto de produtos com foto |
| Complexidade | O(m·n) por comparação; O(N·P·T) comparações por busca |

> **Correção:** o SHA-256 das senhas **não** é tabela hash. É um **hash criptográfico**
> (função de mão única usada em segurança). Tabela hash é a estrutura de dados (`dict`/`set`).
> O nome parecido vem da mesma ideia de "resumir" um valor, mas os objetivos são diferentes.

---

## 10. Limitações e próximos passos

| Hoje | Próximo passo |
|---|---|
| Banco SQLite em um computador só | MySQL num servidor, para vários usuários ao mesmo tempo |
| Senha com SHA-256 sem sal | `pbkdf2_hmac` com sal aleatório, também nativo |
| Busca percorre todos os produtos | índice de trigramas se o estoque passar de milhares |
| Plural por regras simples | sinônimos e regras editáveis pelo administrador |
| ~~Fotos dentro do banco~~ | **feito na v4:** pasta `imagens/` |
