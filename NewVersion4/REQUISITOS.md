# StokTree — Bibliotecas e recursos necessários

## Como conferir neste computador

- **No programa:** *Como usar → Bibliotecas e recursos* (também em *Configurações → Sobre*).
  A janela mostra o que está instalado e o que falta, e o botão **Instalar o que falta**
  usa o pip do mesmo Python que roda o StokTree.
- **No terminal**, dentro da pasta do projeto:

```
python requisitos.py
```

Se faltar o Pillow, o programa avisa logo depois do login.

## Python

- **Python 3.8 ou superior** (testado no 3.12 e usado no 3.14), com **Tkinter**.
  No Windows, o Tkinter já vem no instalador oficial do python.org (opção "tcl/tk and IDLE").

## Bibliotecas que já vêm com o Python (não precisa instalar)

| Biblioteca | Para que serve no StokTree |
|---|---|
| `tkinter` | telas e janelas |
| `sqlite3` | banco de dados `banco/estoque.db` |
| `hashlib` | hash criptográfico SHA-256 das senhas |
| `unicodedata`, `re` | busca: tirar acentos e quebrar em palavras |
| `difflib` | busca: sugestão "Você quis dizer" |
| `functools` | busca: `lru_cache` (memória cache) |
| `pathlib`, `os`, `shutil` | pastas `banco`, `imagens` e `assets`; backup |
| `subprocess`, `sys` | reabrir o programa ao trocar de usuário; instalar bibliotecas |
| `urllib`, `webbrowser` | baixar foto por link; abrir o Google Imagens |
| `csv`, `datetime`, `base64`, `io`, `threading`, `importlib` | planilhas, datas, fotos e verificação |

## Bibliotecas para instalar (opcionais, mas recomendadas)

| Pacote | Para que serve | Sem ele |
|---|---|---|
| **`pillow`** | fotos JPG/WEBP/BMP, reduzir para 800 px, **colar imagem copiada** do navegador | só fotos PNG e GIF; o Colar não pega imagem |
| `openpyxl` | importar planilhas `.xlsx` | importação só de `.csv` |

Jeito mais simples no Windows: abrir pelo **`iniciar.bat`**. Ele cria o ambiente virtual
`.venv` na pasta do projeto e instala o `requirements.txt` nele na primeira vez.

Se o seu Python foi instalado pelo **uv**, ele é "externally managed" e recusa instalar
bibliotecas direto nele (nem `pip`, nem `uv pip`). Por isso use o `.venv`:

```
uv venv .venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
.venv\Scripts\python.exe main.py
```

Com o Python do python.org (sem uv), também funciona:

```
python -m pip install -r requirements.txt
```

> Se houver mais de um Python no computador, `pip install pillow` pode instalar no Python errado
> e o StokTree continua sem o Pillow. Por isso use `python -m pip` (ou o botão do programa),
> e confira em *Bibliotecas e recursos* qual Python está em uso.

## Recursos (pastas e arquivos)

| Recurso | Para quê |
|---|---|
| `banco/estoque.db` | banco SQLite (criado sozinho na primeira execução) |
| `imagens/` | fotos dos produtos (criada sozinha; precisa de permissão de gravação) |
| `assets/` | logo e ícones do programa |
| `COMO_USAR.md` | guia mostrado na janela "Como usar" |
| Internet | opcional: só para baixar foto por link e abrir o Google Imagens |
