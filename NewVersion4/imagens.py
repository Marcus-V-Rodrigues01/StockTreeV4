"""
Módulo de imagens dos produtos (imagens.py)

Guarda uma foto por produto como ARQUIVO na pasta "imagens" (ao lado de "banco" e "assets").
O banco (tabela 'imagens') guarda só o nome do arquivo, o formato, quando e quem trocou.
    imagens/produto_12.jpg   <-   imagens.arquivo = 'produto_12.jpg'

De onde a imagem pode vir:
    1. Arquivo do computador (botão "Escolher arquivo").
    2. Área de transferência (botão "Colar"):
         - a própria imagem copiada (ex: botão direito → "Copiar imagem" no navegador);
         - um link copiado (botão direito → "Copiar endereço da imagem"), que é baixado;
         - um caminho de arquivo copiado no Explorador de Arquivos.
    3. Google Imagens: abre o navegador já pesquisando o nome do produto;
       depois é só copiar a imagem escolhida e clicar em "Colar".

Pillow é OPCIONAL, mas recomendado (instale em Como usar → Bibliotecas e recursos):
    - Com Pillow:  aceita JPG, PNG, GIF, WEBP, BMP; reduz a imagem (máx. 800 px)
                   antes de salvar, e cola imagens copiadas direto da área de transferência.
    - Sem Pillow:  aceita só PNG e GIF (formatos que o Tk lê sozinho) e não redimensiona.

Autores: Marcus Rodrigues e Caio Vinicius Santana
"""

import base64
import io
import os
import re
import urllib.parse
import urllib.request
import webbrowser
from datetime import datetime
from pathlib import Path
import tkinter as tk

import main as banco

try:  # Pillow é opcional
    from PIL import Image, ImageGrab, ImageOps, ImageTk

    TEM_PILLOW = True
except ImportError:
    TEM_PILLOW = False

LADO_MAXIMO = 800                    # Maior lado salvo na pasta (px)
TAMANHO_MAXIMO = 8 * 1024 * 1024     # Limite de download/arquivo (8 MB)
FORMATOS_ARQUIVO = (
    [("Imagens", "*.png *.jpg *.jpeg *.gif *.webp *.bmp"), ("Todos os arquivos", "*.*")]
    if TEM_PILLOW
    else [("Imagens PNG/GIF", "*.png *.gif"), ("Todos os arquivos", "*.*")]
)


class ErroImagem(Exception):
    """Erro com mensagem pronta para mostrar ao usuário."""


# =============================================================================
# IDENTIFICAÇÃO E PREPARO
# =============================================================================

def detectar_tipo(dados: bytes) -> str:
    """Descobre o formato pelos primeiros bytes do arquivo (não confia na extensão)."""
    if dados.startswith(b"\x89PNG"):
        return "png"
    if dados[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if dados.startswith(b"\xff\xd8"):
        return "jpeg"
    if dados[:4] == b"RIFF" and dados[8:12] == b"WEBP":
        return "webp"
    if dados.startswith(b"BM"):
        return "bmp"
    return ""


def _de_pillow(img) -> tuple:
    """Reduz uma imagem do Pillow e converte para bytes (JPEG, ou PNG se tiver transparência)."""
    img = ImageOps.exif_transpose(img)  # Corrige fotos de celular "deitadas"
    img.thumbnail((LADO_MAXIMO, LADO_MAXIMO))
    saida = io.BytesIO()
    tem_transparencia = img.mode in ("RGBA", "LA") or (
        img.mode == "P" and "transparency" in img.info
    )
    if tem_transparencia:
        img.convert("RGBA").save(saida, "PNG", optimize=True)
        return saida.getvalue(), "png"
    img.convert("RGB").save(saida, "JPEG", quality=85, optimize=True)
    return saida.getvalue(), "jpeg"


def preparar(dados: bytes) -> tuple:
    """Valida os bytes de uma imagem e devolve (bytes_para_salvar, tipo)."""
    if len(dados) > TAMANHO_MAXIMO:
        raise ErroImagem("A imagem é muito grande (máximo de 8 MB).")
    tipo = detectar_tipo(dados)
    if not tipo:
        raise ErroImagem("O arquivo não parece ser uma imagem (PNG, JPG, GIF, WEBP ou BMP).")
    if TEM_PILLOW:
        try:
            return _de_pillow(Image.open(io.BytesIO(dados)))
        except Exception as erro:
            raise ErroImagem(f"Não foi possível ler a imagem: {erro}")
    if tipo not in ("png", "gif"):
        raise ErroImagem(
            f"Imagens {tipo.upper()} precisam do Pillow.\n\n"
            "Instale em: Como usar → Bibliotecas e recursos → Instalar o que falta\n"
            "ou salve a imagem como PNG."
        )
    return dados, tipo


def de_arquivo(caminho: str) -> tuple:
    """Lê uma imagem de um arquivo do computador."""
    arquivo = Path(caminho)
    if arquivo.stat().st_size > TAMANHO_MAXIMO:
        raise ErroImagem("A imagem é muito grande (máximo de 8 MB).")
    return preparar(arquivo.read_bytes())


def de_link(link: str) -> tuple:
    """Baixa uma imagem de um link http(s) ou decodifica um link 'data:image/...;base64,'."""
    link = link.strip()
    if link.startswith("data:image"):
        try:
            return preparar(base64.b64decode(link.split(",", 1)[1]))
        except (IndexError, ValueError):
            raise ErroImagem("O link copiado está incompleto.")
    pedido = urllib.request.Request(link, headers={"User-Agent": "Mozilla/5.0 StokTree"})
    try:
        with urllib.request.urlopen(pedido, timeout=15) as resposta:
            dados = resposta.read(TAMANHO_MAXIMO + 1)
    except Exception as erro:
        raise ErroImagem(f"Não foi possível baixar a imagem:\n{erro}")
    return preparar(dados)


def da_area_de_transferencia(janela: tk.Misc) -> tuple:
    """
    Pega a imagem da área de transferência. Tenta, nesta ordem:
    imagem copiada (Pillow) → arquivo copiado → link copiado → caminho de arquivo em texto.
    """
    if TEM_PILLOW:
        try:
            conteudo = ImageGrab.grabclipboard()
        except Exception:
            conteudo = None
        if isinstance(conteudo, Image.Image):
            return _de_pillow(conteudo)
        if isinstance(conteudo, list) and conteudo:  # Arquivos copiados no Explorador
            return de_arquivo(conteudo[0])

    try:
        texto = janela.clipboard_get().strip().strip('"')
    except tk.TclError:
        texto = ""
    if re.match(r"^(https?://|data:image)", texto):
        return de_link(texto)
    if texto and Path(texto).is_file():
        return de_arquivo(texto)

    dica = "" if TEM_PILLOW else "\n\n(Para colar a imagem em si, instale o Pillow: Como usar → Bibliotecas e recursos → Instalar o que falta)"
    raise ErroImagem(
        "Nenhuma imagem encontrada na área de transferência.\n\n"
        "No navegador, clique com o botão direito na imagem e escolha\n"
        "“Copiar imagem” ou “Copiar endereço da imagem”, e depois clique em Colar." + dica
    )


# =============================================================================
# EXIBIÇÃO NO TKINTER
# =============================================================================

def foto_tk(dados: bytes, tipo: str, lado: int, master: tk.Misc, altura: int = None):
    """
    Cria uma imagem do Tk que cabe em 'lado' x 'altura' px (sem altura: quadrado),
    mantendo a proporção. Devolve None se não der.
    """
    altura = altura or lado
    if TEM_PILLOW:
        try:
            img = Image.open(io.BytesIO(dados))
            escala = min(lado / img.width, altura / img.height)  # Aumenta ou diminui até caber
            novo = (max(1, round(img.width * escala)), max(1, round(img.height * escala)))
            img = img.resize(novo, Image.LANCZOS)
            return ImageTk.PhotoImage(img, master=master)
        except Exception:
            return None
    if tipo not in ("png", "gif"):
        return None  # Ex: JPEG salvo num computador com Pillow, aberto em outro sem
    try:
        foto = tk.PhotoImage(master=master, data=base64.b64encode(dados))
    except tk.TclError:
        return None
    fator = max(1, -(-foto.width() // lado), -(-foto.height() // altura))  # Arredonda p/ cima
    return foto.subsample(fator) if fator > 1 else foto


# =============================================================================
# PASTA "imagens" + TABELA "imagens"
# =============================================================================

def caminho(arquivo: str) -> Path:
    """Caminho completo de um arquivo da pasta de imagens."""
    return Path(banco.pasta_imagens) / arquivo


def apagar_arquivo(arquivo: str):
    """Apaga o arquivo da foto (se já não existir, não faz nada)."""
    try:
        caminho(arquivo).unlink(missing_ok=True)
    except OSError:
        pass  # Arquivo aberto em outro programa: fica sobrando na pasta, sem afetar o sistema


def ler(con, item_id: int):
    """Devolve (dados, tipo) da foto do produto, ou None (sem foto ou arquivo apagado)."""
    linha = con.execute("SELECT arquivo, tipo FROM imagens WHERE item_id = ?", (item_id,)).fetchone()
    if not linha:
        return None
    try:
        return caminho(linha[0]).read_bytes(), linha[1]
    except OSError:
        return None


def salvar(con, item_id: int, dados: bytes, tipo: str, usuario: str):
    """Grava (ou substitui) a foto do produto na pasta e no banco. Use dentro de 'with con:'."""
    arquivo = banco.nome_arquivo_imagem(item_id, tipo)
    antigo = con.execute("SELECT arquivo FROM imagens WHERE item_id = ?", (item_id,)).fetchone()
    con.execute(
        """INSERT INTO imagens (item_id, arquivo, tipo, atualizado_em, atualizado_por)
           VALUES (?, ?, ?, ?, ?)
           ON CONFLICT(item_id) DO UPDATE SET
               arquivo = excluded.arquivo, tipo = excluded.tipo,
               atualizado_em = excluded.atualizado_em, atualizado_por = excluded.atualizado_por""",
        (item_id, arquivo, tipo, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), usuario or ""),
    )
    # Grava num arquivo temporário e troca no fim: nunca fica uma foto pela metade
    Path(banco.pasta_imagens).mkdir(parents=True, exist_ok=True)
    temporario = caminho(arquivo + ".tmp")
    temporario.write_bytes(dados)
    temporario.replace(caminho(arquivo))
    if antigo and antigo[0] != arquivo:  # Ex: era produto_3.png e agora é produto_3.jpg
        apagar_arquivo(antigo[0])


def remover(con, item_id: int):
    """Apaga a foto do produto (registro e arquivo). Use dentro de 'with con:'."""
    linha = con.execute("SELECT arquivo FROM imagens WHERE item_id = ?", (item_id,)).fetchone()
    con.execute("DELETE FROM imagens WHERE item_id = ?", (item_id,))
    if linha:
        apagar_arquivo(linha[0])


def ids_com_imagem(con) -> set:
    """Conjunto com os ids dos produtos que têm foto na pasta (para marcar na tabela)."""
    try:
        existentes = set(os.listdir(banco.pasta_imagens))  # set: consulta O(1) em média
    except OSError:
        return set()
    return {item_id for item_id, arquivo in con.execute("SELECT item_id, arquivo FROM imagens")
            if arquivo in existentes}


# =============================================================================
# GOOGLE IMAGENS
# =============================================================================

def abrir_google_imagens(*termos: str):
    """Abre o navegador no Google Imagens pesquisando o produto (sem API e sem custo)."""
    consulta = " ".join(t.strip().splitlines()[0] for t in termos if t and t.strip())
    webbrowser.open("https://www.google.com/search?tbm=isch&q=" + urllib.parse.quote_plus(consulta))
