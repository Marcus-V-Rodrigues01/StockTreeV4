"""
Módulo de tema visual (tema.py)
Centraliza cores, fontes, símbolos e estilos ttk do sistema (preto, azul e verde).
Para mudar a aparência do programa inteiro, basta alterar as constantes deste arquivo.

Autores: Marcus Rodrigues e Caio Vinicius Santana
"""

import sys
import tkinter as tk
from pathlib import Path
from tkinter import ttk

# Assinatura dos autores, exibida no login e no cabeçalho da tela principal
AUTORES = "Marcus Rodrigues e Caio Vinicius Santana"
ASSINATURA = f"Desenvolvido por {AUTORES}"

# Pasta com o logo StokTree em PNG (ícones, emblema da árvore e nome da marca)
PASTA_ASSETS = Path(__file__).resolve().parent / "assets"
TAMANHOS_ICONE = (16, 24, 32, 48, 64, 128, 256)

# =============================================================================
# PALETA DE CORES
# =============================================================================
PRETO = "#0d1117"          # Fundo das janelas
PAINEL = "#161b22"         # Fundo de cartões, painéis e tabela
LINHA_ALTERNADA = "#1b222c"  # Linhas ímpares da tabela (efeito "zebra")
CAMPO = "#090c10"          # Fundo das caixas de texto
BORDA = "#30363d"          # Bordas e separadores
TEXTO = "#e6edf3"          # Texto principal
TEXTO_SUAVE = "#8b949e"    # Dicas, rótulos secundários
DESABILITADO = "#484f58"   # Texto de botões/campos desabilitados

AZUL = "#1f6feb"
AZUL_CLARO = "#58a6ff"
AZUL_ESCURO = "#1553b6"
AZUL_FUNDO = "#122339"     # Destaque suave (linhas pendentes, hover)

VERDE = "#238636"
VERDE_CLARO = "#3fb950"
VERDE_ESCURO = "#196c2e"

# Usado apenas para ações destrutivas (Remover/Rejeitar) e produtos sem estoque
ALERTA = "#f85149"
ALERTA_ESCURO = "#b62324"
AMARELO = "#e3b341"        # Estoque abaixo do mínimo e avisos

# =============================================================================
# FONTES
# =============================================================================
FONTE = "Segoe UI"  # Padrão do Windows; em outros sistemas o Tk usa uma equivalente

F_NORMAL = (FONTE, 10)
F_NEGRITO = (FONTE, 10, "bold")
F_PEQUENA = (FONTE, 9)
F_CAMPO = (FONTE, 12)
F_BUSCA = (FONTE, 15)
F_ICONE_BUSCA = (FONTE, 18)
F_TITULO = (FONTE, 18, "bold")
F_SECAO = (FONTE, 11, "bold")
F_CARTAO = (FONTE, 22, "bold")

# =============================================================================
# SÍMBOLOS (caracteres Unicode simples, que o Tk exibe em qualquer Windows)
# =============================================================================
SIMBOLOS = {
    "logo": "◆",  # Usado só se a pasta assets não existir
    "busca": "⌕",
    "fechar": "✕",
    "salvar": "✔",
    "novo": "✚",
    "editar": "✎",
    "arquivo": "▣",
    "colar": "⎘",
    "remover": "✖",
    "entrada": "▲",
    "saida": "▼",
    "historico": "☰",
    "removidos": "⊘",
    "usuarios": "◉",
    "config": "⚙",
    "trocar": "⇄",
    "sessao": "●",
    "usuario": "◉",
    "senha": "⚿",
    "ajuda": "ⓘ",
    "filtro": "▽",
}

# Imagens já carregadas (o Tk apaga a imagem da tela se o Python perder a referência)
_imagens = {}


def imagem(nome: str, master: tk.Misc = None):
    """
    Carrega assets/<nome>.png uma única vez e devolve o PhotoImage.
    Devolve None se o arquivo não existir (a interface usa texto no lugar).
    """
    if nome not in _imagens:
        arquivo = PASTA_ASSETS / f"{nome}.png"
        try:
            _imagens[nome] = tk.PhotoImage(master=master, file=str(arquivo))
        except (tk.TclError, OSError):
            _imagens[nome] = None
    return _imagens[nome]


def logo(parent: tk.Misc, nome_imagem: str, texto_reserva: str = "", estilo: str = "TLabel"):
    """Label com uma imagem do logo; se a imagem faltar, mostra o texto de reserva."""
    img = imagem(nome_imagem, parent)
    if img is not None:
        return ttk.Label(parent, image=img, style=estilo)
    return ttk.Label(parent, text=texto_reserva, style=estilo)


def aplicar_icone(janela: tk.Misc):
    """
    Troca a 'pena' padrão do Tk pela árvore do StokTree.
    Com default=True, todas as janelas criadas depois (login, histórico...) usam o mesmo ícone.
    """
    icones = [imagem(f"icone_{lado}", janela) for lado in TAMANHOS_ICONE]
    icones = [i for i in icones if i is not None]
    if not icones:  # Sem a pasta assets: ícone transparente (pelo menos some a pena)
        icones = [tk.PhotoImage(master=janela, width=1, height=1)]
        _imagens["_vazio"] = icones[0]
    # Maior primeiro: o Windows usa o pequeno na barra de título e o grande na barra de tarefas.
    # (O stoktree.ico da pasta assets não é usado aqui; serve para gerar um .exe com PyInstaller.)
    janela.iconphoto(True, *reversed(icones))


def barra_titulo_escura(janela: tk.Misc):
    """No Windows 10/11, deixa a barra de título preta para combinar com o tema."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        janela.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(janela.winfo_id())
        valor = ctypes.c_int(1)
        # 20 = DWMWA_USE_IMMERSIVE_DARK_MODE (Win11/Win10 20H1+); 19 = builds antigos
        for atributo in (20, 19):
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, atributo, ctypes.byref(valor), ctypes.sizeof(valor)
            ) == 0:
                break
    except Exception:
        pass  # Recurso apenas estético: se falhar, mantém a barra padrão


def _estilo_botao(style: ttk.Style, nome: str, cor: str, hover: str, press: str, texto="white"):
    """Cria um estilo de botão 'chapado' com cores de fundo, hover e clique."""
    style.configure(
        nome,
        background=cor,
        foreground=texto,
        bordercolor=cor,
        lightcolor=cor,
        darkcolor=cor,
        focuscolor=cor,
        font=F_NEGRITO,
        padding=(14, 8),
        relief="flat",
    )
    style.map(
        nome,
        background=[("disabled", PAINEL), ("pressed", press), ("active", hover)],
        foreground=[("disabled", DESABILITADO)],
        bordercolor=[("disabled", BORDA), ("pressed", press), ("active", hover)],
        lightcolor=[("disabled", PAINEL), ("pressed", press), ("active", hover)],
        darkcolor=[("disabled", PAINEL), ("pressed", press), ("active", hover)],
        focuscolor=[("pressed", press), ("active", hover)],
    )


def aplicar_tema(root: tk.Tk):
    """Aplica cores, fontes e estilos em todo o programa. Chamar uma vez, logo após criar o Tk."""
    root.configure(bg=PRETO)
    aplicar_icone(root)
    barra_titulo_escura(root)
    # Toda Toplevel (login, histórico, usuários, diálogos) também recebe a barra escura
    root.bind_class("Toplevel", "<Map>", lambda e: barra_titulo_escura(e.widget), add="+")

    # --- Widgets clássicos do Tk (usados pelas janelas de simpledialog) ---
    root.option_add("*Toplevel.background", PRETO)
    root.option_add("*Frame.background", PRETO)
    root.option_add("*Label.background", PRETO)
    root.option_add("*Label.foreground", TEXTO)
    root.option_add("*Label.font", F_NORMAL)
    root.option_add("*Entry.background", CAMPO)
    root.option_add("*Entry.foreground", TEXTO)
    root.option_add("*Entry.insertBackground", TEXTO)
    root.option_add("*Entry.font", F_CAMPO)
    root.option_add("*Button.background", AZUL)
    root.option_add("*Button.foreground", "white")
    root.option_add("*Button.activeBackground", AZUL_ESCURO)
    root.option_add("*Button.activeForeground", "white")
    root.option_add("*Button.relief", "flat")
    root.option_add("*Button.font", F_NEGRITO)
    # Lista que abre nos Combobox
    root.option_add("*TCombobox*Listbox.background", CAMPO)
    root.option_add("*TCombobox*Listbox.foreground", TEXTO)
    root.option_add("*TCombobox*Listbox.selectBackground", AZUL)
    root.option_add("*TCombobox*Listbox.selectForeground", "white")
    root.option_add("*TCombobox*Listbox.font", F_NORMAL)

    style = ttk.Style(root)
    style.theme_use("clam")  # Tema base que aceita personalização de cores

    # --- Padrões gerais ---
    style.configure(
        ".",
        background=PRETO,
        foreground=TEXTO,
        font=F_NORMAL,
        bordercolor=BORDA,
        lightcolor=PAINEL,
        darkcolor=PAINEL,
        troughcolor=PRETO,
        focuscolor=AZUL,
        selectbackground=AZUL,
        selectforeground="white",
        insertcolor=TEXTO,
    )

    # --- Frames e painéis ---
    style.configure("TFrame", background=PRETO)
    style.configure("Painel.TFrame", background=PAINEL)
    style.configure(
        "Cartao.TFrame", background=PAINEL, bordercolor=BORDA, relief="solid", borderwidth=1
    )
    for nome, cor in (("Busca.TFrame", BORDA), ("BuscaFoco.TFrame", AZUL)):
        style.configure(
            nome,
            background=CAMPO,
            bordercolor=cor,
            lightcolor=cor,
            darkcolor=cor,
            relief="solid",
            borderwidth=2,
        )

    # --- Textos ---
    style.configure("TLabel", background=PRETO, foreground=TEXTO)
    style.configure("Titulo.TLabel", font=F_TITULO, foreground=TEXTO)
    style.configure("Logo.TLabel", font=F_TITULO, foreground=VERDE_CLARO)
    style.configure("Sessao.TLabel", font=F_NORMAL, foreground=AZUL_CLARO)
    style.configure("Dica.TLabel", font=F_PEQUENA, foreground=TEXTO_SUAVE)
    style.configure("Rodape.TLabel", font=F_PEQUENA, foreground=TEXTO_SUAVE)
    style.configure("Mensagem.TLabel", font=(FONTE, 11), foreground=TEXTO)
    style.configure("Codigo.TLabel", font=(FONTE, 9, "bold"))
    style.configure("Painel.TLabel", background=PAINEL, foreground=TEXTO)
    style.configure("PainelDica.TLabel", background=PAINEL, foreground=TEXTO_SUAVE, font=F_PEQUENA)
    style.configure("Secao.TLabel", background=PAINEL, foreground=AZUL_CLARO, font=F_SECAO)
    style.configure("Campo.TLabel", background=PAINEL, foreground=TEXTO_SUAVE, font=F_NEGRITO)
    style.configure("PainelAzul.TLabel", background=PAINEL, foreground=AZUL_CLARO, font=F_NORMAL)
    style.configure("PreviaNome.TLabel", background=PAINEL, foreground=TEXTO, font=(FONTE, 13, "bold"))
    style.configure("PreviaSaldo.TLabel", background=PAINEL, foreground=VERDE_CLARO, font=F_NEGRITO)
    style.configure("CartaoRotulo.TLabel", background=PAINEL, foreground=TEXTO_SUAVE, font=F_PEQUENA)
    style.configure("CartaoAzul.TLabel", background=PAINEL, foreground=AZUL_CLARO, font=F_CARTAO)
    style.configure("CartaoVerde.TLabel", background=PAINEL, foreground=VERDE_CLARO, font=F_CARTAO)
    style.configure("CartaoAlerta.TLabel", background=PAINEL, foreground=ALERTA, font=F_CARTAO)
    style.configure("CartaoTexto.TLabel", background=PAINEL, foreground=TEXTO, font=F_CARTAO)
    style.configure("BuscaIcone.TLabel", background=CAMPO, foreground=AZUL_CLARO, font=F_ICONE_BUSCA)

    # --- Caixas de texto ---
    style.configure(
        "TEntry",
        fieldbackground=CAMPO,
        foreground=TEXTO,
        bordercolor=BORDA,
        lightcolor=BORDA,
        darkcolor=BORDA,
        insertcolor=TEXTO,
        padding=(8, 6),
    )
    style.map(
        "TEntry",
        bordercolor=[("focus", AZUL)],
        lightcolor=[("focus", AZUL)],
        darkcolor=[("focus", AZUL)],
        fieldbackground=[("disabled", PAINEL)],
        foreground=[("disabled", DESABILITADO)],
    )
    # Caixa de busca: sem borda própria (a borda é do frame em volta, que muda de cor no foco)
    style.configure(
        "Busca.TEntry",
        fieldbackground=CAMPO,
        bordercolor=CAMPO,
        lightcolor=CAMPO,
        darkcolor=CAMPO,
        padding=(4, 6),
    )
    style.map(
        "Busca.TEntry",
        bordercolor=[("focus", CAMPO)],
        lightcolor=[("focus", CAMPO)],
        darkcolor=[("focus", CAMPO)],
    )

    # --- Combobox ---
    style.configure(
        "TCombobox",
        fieldbackground=CAMPO,
        background=PAINEL,
        foreground=TEXTO,
        arrowcolor=AZUL_CLARO,
        bordercolor=BORDA,
        lightcolor=BORDA,
        darkcolor=BORDA,
        padding=(8, 5),
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", CAMPO)],
        foreground=[("readonly", TEXTO)],
        selectbackground=[("readonly", CAMPO)],
        selectforeground=[("readonly", TEXTO)],
        bordercolor=[("focus", AZUL)],
        background=[("active", BORDA)],
    )

    # --- Botões ---
    _estilo_botao(style, "TButton", PAINEL, BORDA, PRETO, texto=TEXTO)
    style.configure("TButton", bordercolor=BORDA)
    _estilo_botao(style, "Azul.TButton", AZUL, AZUL_CLARO, AZUL_ESCURO)
    _estilo_botao(style, "Verde.TButton", VERDE, VERDE_CLARO, VERDE_ESCURO)
    _estilo_botao(style, "Perigo.TButton", PAINEL, ALERTA_ESCURO, ALERTA_ESCURO, texto=ALERTA)
    style.configure("Perigo.TButton", bordercolor=ALERTA_ESCURO)
    style.map("Perigo.TButton", foreground=[("disabled", DESABILITADO), ("active", "white")])
    _estilo_botao(style, "Icone.TButton", CAMPO, BORDA, PRETO, texto=TEXTO_SUAVE)
    style.configure("Icone.TButton", padding=(6, 2), font=(FONTE, 12))
    _estilo_botao(style, "Link.TButton", PRETO, PRETO, PRETO, texto=VERDE_CLARO)
    style.configure("Link.TButton", font=(FONTE, 9, "underline"), padding=(4, 2))
    style.map("Link.TButton", foreground=[("active", AZUL_CLARO)])

    # --- Tabelas (Treeview) ---
    style.configure(
        "Treeview",
        background=PAINEL,
        fieldbackground=PAINEL,
        foreground=TEXTO,
        rowheight=30,
        bordercolor=PAINEL,
        lightcolor=PAINEL,
        darkcolor=PAINEL,
        font=F_NORMAL,
    )
    style.map(
        "Treeview",
        background=[("selected", AZUL)],
        foreground=[("selected", "white")],
    )
    style.configure(
        "Treeview.Heading",
        background=PRETO,
        foreground=AZUL_CLARO,
        font=F_NEGRITO,
        relief="flat",
        padding=(8, 8),
        bordercolor=BORDA,
        lightcolor=PRETO,
        darkcolor=PRETO,
    )
    style.map("Treeview.Heading", background=[("active", PAINEL)])
    # Remove a borda 3D em volta da tabela
    style.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])

    # --- Barra de rolagem, separador e moldura com título ---
    style.configure(
        "Vertical.TScrollbar",
        background=PAINEL,
        troughcolor=PRETO,
        bordercolor=PRETO,
        lightcolor=PAINEL,
        darkcolor=PAINEL,
        arrowcolor=TEXTO_SUAVE,
    )
    style.map("Vertical.TScrollbar", background=[("active", BORDA)])
    style.configure("TSeparator", background=BORDA)
    # --- Botões de opção (modo da importação de planilha) ---
    style.configure(
        "TRadiobutton", background=PRETO, foreground=TEXTO, font=F_NORMAL,
        indicatorbackground=CAMPO, indicatorforeground=VERDE_CLARO, focuscolor=PRETO,
    )
    style.map(
        "TRadiobutton",
        background=[("active", PRETO)],
        indicatorbackground=[("selected", CAMPO), ("active", BORDA)],
        foreground=[("disabled", DESABILITADO)],
    )

    # --- Abas (janela de histórico e estoque baixo) ---
    style.configure("TNotebook", background=PRETO, bordercolor=BORDA, tabmargins=(0, 0, 0, 0))
    style.configure(
        "TNotebook.Tab", background=PAINEL, foreground=TEXTO_SUAVE, font=F_NEGRITO,
        padding=(18, 8), bordercolor=BORDA, lightcolor=PAINEL, darkcolor=PAINEL,
    )
    style.map(
        "TNotebook.Tab",
        background=[("selected", AZUL), ("active", BORDA)],
        foreground=[("selected", "white"), ("active", TEXTO)],
        lightcolor=[("selected", AZUL)],
        darkcolor=[("selected", AZUL)],
    )
    style.configure("Assinatura.TLabel", font=(FONTE, 9, "italic"), foreground=TEXTO_SUAVE)

    style.configure("TLabelframe", background=PAINEL, bordercolor=BORDA, relief="solid")
    style.configure("TLabelframe.Label", background=PAINEL, foreground=AZUL_CLARO, font=F_SECAO)


def configurar_zebra(tree: ttk.Treeview):
    """Cria as tags de linhas alternadas usadas pelas tabelas."""
    tree.tag_configure("par", background=PAINEL)
    tree.tag_configure("impar", background=LINHA_ALTERNADA)


def tag_zebra(indice: int) -> str:
    """Devolve a tag de cor da linha conforme a posição (par/ímpar)."""
    return "par" if indice % 2 == 0 else "impar"
