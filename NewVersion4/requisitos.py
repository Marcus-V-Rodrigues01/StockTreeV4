"""
Bibliotecas e recursos do StokTree (requisitos.py)

Confere o que o sistema precisa para funcionar e o que está faltando neste computador.
    - Na tela: Como usar → "Bibliotecas e recursos" (ou Configurações → Sobre).
    - No terminal:  python requisitos.py

A instalação usa sempre o MESMO Python que roda o StokTree (sys.executable): pelo uv,
se existir, ou pelo pip. Assim a biblioteca vai para o lugar certo, mesmo com vários Pythons.

Python instalado pelo uv ("externally managed") não aceita bibliotecas novas. Nesse caso
o certo é abrir pelo iniciar.bat, que cria o ambiente virtual .venv na pasta do projeto
e instala o requirements.txt nele.

Autores: Marcus Rodrigues e Caio Vinicius Santana
"""

import importlib
import importlib.metadata
import os
import shutil
import subprocess
import sys
from pathlib import Path

PASTA_PROJETO = Path(__file__).resolve().parent
VERSAO_MINIMA = (3, 8)

# (módulo, pacote do pip ou None se já vem com o Python, obrigatória?, para que serve)
BIBLIOTECAS = [
    ("tkinter", None, True, "telas e janelas"),
    ("sqlite3", None, True, "banco de dados (estoque.db)"),
    ("hashlib", None, True, "hash criptográfico SHA-256 das senhas"),
    ("unicodedata", None, True, "busca: tirar acentos"),
    ("re", None, True, "busca: quebrar o texto em palavras"),
    ("difflib", None, True, "busca: sugestão “Você quis dizer”"),
    ("functools", None, True, "busca: lru_cache (memória cache)"),
    ("pathlib", None, True, "pastas banco, imagens e assets"),
    ("shutil", None, True, "backup do banco e das fotos"),
    ("subprocess", None, True, "reabrir o programa ao trocar de usuário"),
    ("urllib", None, True, "baixar foto por link copiado"),
    ("webbrowser", None, True, "abrir o Google Imagens"),
    ("csv", None, True, "importar e exportar planilhas CSV"),
    ("PIL", "pillow", False, "fotos JPG/WEBP/BMP, reduzir para 800 px e COLAR imagem copiada"),
    ("openpyxl", "openpyxl", False, "importar planilhas .xlsx (Excel)"),
]


def verificar_bibliotecas() -> list:
    """Devolve (módulo, pacote, obrigatória, uso, instalada, versão) para cada biblioteca."""
    resultado = []
    for modulo, pacote, obrigatoria, uso in BIBLIOTECAS:
        try:
            importlib.import_module(modulo)
            instalada = True
        except ImportError:
            instalada = False
        versao = ""
        if instalada and pacote:
            try:
                versao = importlib.metadata.version(pacote)
            except importlib.metadata.PackageNotFoundError:
                versao = "?"
        resultado.append((modulo, pacote, obrigatoria, uso, instalada, versao))
    return resultado


def _pode_gravar(pasta: Path) -> bool:
    try:
        pasta.mkdir(parents=True, exist_ok=True)
        teste = pasta / ".teste_gravacao"
        teste.write_bytes(b"ok")
        teste.unlink()
        return True
    except OSError:
        return False


def verificar_recursos() -> list:
    """Devolve (recurso, ok, detalhe) para Python, pastas e arquivos do projeto."""
    import main as banco  # Caminhos do banco e das imagens (preenchidos por conectar())

    versao_ok = sys.version_info[:2] >= VERSAO_MINIMA
    pasta_banco = Path(banco.caminho_banco).parent if banco.caminho_banco else PASTA_PROJETO / "banco"
    pasta_imagens = Path(banco.pasta_imagens) if banco.pasta_imagens else PASTA_PROJETO / "imagens"
    return [
        ("Python 3.8 ou superior", versao_ok, f"{sys.version.split()[0]}  ({sys.executable})"),
        ("Pasta banco (gravação)", _pode_gravar(pasta_banco), str(pasta_banco)),
        ("Pasta imagens (gravação)", _pode_gravar(pasta_imagens), str(pasta_imagens)),
        ("Pasta assets (logo e ícones)", (PASTA_PROJETO / "assets").is_dir(),
         str(PASTA_PROJETO / "assets")),
        ("Guia COMO_USAR.md", (PASTA_PROJETO / "COMO_USAR.md").is_file(),
         str(PASTA_PROJETO / "COMO_USAR.md")),
        ("Internet (opcional)", True, "só para baixar foto por link e abrir o Google Imagens"),
    ]


def faltando() -> list:
    """Pacotes do pip que não estão instalados (ex: ['pillow'])."""
    return [pacote for _m, pacote, _o, _u, instalada, _v in verificar_bibliotecas()
            if pacote and not instalada]


def comando_instalar(pacotes: list) -> list:
    """Comando pip do MESMO Python que está rodando o programa."""
    return [sys.executable, "-m", "pip", "install", "--upgrade", *pacotes]


def texto_comando(pacotes: list) -> str:
    """Comando para copiar e colar no terminal."""
    return " ".join(f'"{p}"' if " " in p else p for p in comando_instalar(pacotes))


def _rodar(comando: list) -> tuple:
    extras = {"creationflags": 0x08000000} if os.name == "nt" else {}  # Sem janela preta no Windows
    try:
        processo = subprocess.run(comando, capture_output=True, text=True, timeout=600, **extras)
    except (OSError, subprocess.TimeoutExpired) as erro:
        return False, str(erro)
    return processo.returncode == 0, (processo.stdout + processo.stderr).strip()


def gerenciado_externamente() -> bool:
    """True se este Python não aceita bibliotecas novas (ex: Python instalado pelo uv)."""
    import sysconfig

    return (Path(sysconfig.get_path("stdlib")) / "EXTERNALLY-MANAGED").is_file()


AVISO_GERENCIADO = (
    "Este Python é gerenciado pelo uv (ou pelo sistema) e não aceita instalar bibliotecas.\n\n"
    "Feche o StokTree e abra pelo arquivo iniciar.bat da pasta do projeto: ele cria o "
    "ambiente virtual .venv e instala o Pillow e o openpyxl nele."
)


def instalar(pacotes: list) -> tuple:
    """Instala no Python em uso (pelo uv, se existir, ou pelo pip). Devolve (deu_certo, saída)."""
    if gerenciado_externamente():
        return False, AVISO_GERENCIADO
    if shutil.which("uv"):  # Funciona também em ambiente .venv criado pelo uv (que não tem pip)
        ok, saida = _rodar(["uv", "pip", "install", "--python", sys.executable, *pacotes])
        if ok:
            return ok, saida
    ok, saida = _rodar(comando_instalar(pacotes))
    if not ok and "externally-managed" in saida:
        return False, AVISO_GERENCIADO
    return ok, saida


if __name__ == "__main__":
    import main

    main.conectar().close()
    print("StokTree — bibliotecas e recursos\n")
    for modulo, pacote, obrigatoria, uso, instalada, versao in verificar_bibliotecas():
        situacao = "OK " if instalada else ("FALTA" if obrigatoria else "falta (opcional)")
        nome = pacote or modulo
        print(f"  [{situacao:^5}] {nome:<12} {versao:<8} {uso}")
    print()
    for recurso, ok, detalhe in verificar_recursos():
        print(f"  [{'OK' if ok else 'ERRO':^5}] {recurso:<30} {detalhe}")
    pacotes = faltando()
    if pacotes and gerenciado_externamente():
        print("\n" + AVISO_GERENCIADO)
    elif pacotes:
        print("\nPara instalar o que falta, rode:\n  " + texto_comando(pacotes))
