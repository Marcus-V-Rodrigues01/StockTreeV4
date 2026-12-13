"""
Caixas de mensagem do StokTree (dialogos.py)

Substituem o messagebox e o simpledialog do Tkinter, que no Windows aparecem
com o visual padrão do sistema (fundo branco). Aqui elas seguem o tema escuro
e todo erro ou aviso mostra um CÓDIGO, para facilitar relatar e achar o problema.

Funções (todas esperam a resposta antes de continuar, como o messagebox):
    info(titulo, mensagem)                          -> None
    aviso(titulo, mensagem, codigo=...)             -> None
    erro(titulo, mensagem, codigo=...)              -> None
    confirmar(titulo, mensagem, perigo=False)       -> True / False
    escolher(titulo, mensagem)                      -> True (Sim) / False (Não) / None (Cancelar)
    pedir_inteiro(titulo, mensagem, minimo=None)    -> int ou None
    pedir_texto(titulo, mensagem)                   -> str ou None

Autores: Marcus Rodrigues e Caio Vinicius Santana
"""

import tkinter as tk
from tkinter import ttk

import tema

# Catálogo dos códigos de erro e aviso usados no sistema
CODIGOS = {
    "E101": "Usuário ou senha inválidos",
    "E102": "Conta aguardando aprovação do administrador",
    "E103": "Conta rejeitada pelo administrador",
    "E104": "Nome de usuário já existe",
    "E105": "Usuário ou senha não preenchidos",
    "E106": "As senhas não conferem",
    "E107": "Senha curta demais",
    "E108": "Nome de usuário reservado pelo sistema",
    "E201": "Produto duplicado (mesmo nome, descrição e local)",
    "E202": "Nome ou local do produto não preenchido",
    "E203": "Saldo inicial inválido",
    "E204": "Quantidade mínima inválida",
    "E301": "Saldo insuficiente para a saída",
    "E401": "Imagem inválida ou formato não suportado",
    "E402": "Arquivo de imagem não pôde ser aberto",
    "E403": "Foto não pôde ser gravada na pasta imagens",
    "E501": "Ação não permitida no próprio usuário logado",
    "E601": "Planilha vazia ou só com o cabeçalho",
    "E602": "Planilha sem as colunas obrigatórias (nome e local)",
    "E603": "Arquivo .xlsx sem a biblioteca openpyxl instalada",
    "E604": "Planilha com linhas inválidas (importação bloqueada)",
    "E605": "Arquivo de planilha não pôde ser lido ou gravado",
}

# Símbolo e cor de cada tipo de caixa
_VISUAL = {
    "info": ("ⓘ", tema.AZUL_CLARO),
    "pergunta": ("?", tema.AZUL_CLARO),
    "aviso": ("⚠", tema.AMARELO),
    "erro": ("✖", tema.ALERTA),
}


class _Dialogo(tk.Toplevel):
    """Janela modal genérica: ícone, mensagem, código opcional, campo opcional e botões."""

    def __init__(self, parent, titulo, mensagem, tipo, botoes, codigo=None,
                 campo=False, validar=None, foco=0):
        parent = parent or tk._default_root
        super().__init__(parent)
        self.withdraw()  # Monta escondida para centralizar antes de aparecer
        self.title(titulo)
        self.resizable(False, False)
        self.configure(bg=tema.PRETO)
        self.transient(parent.winfo_toplevel())

        self.resultado = None
        self.validar = validar            # Função que confere o texto digitado
        self.cancelar = botoes[-1][1]     # Valor ao fechar no X ou com Esc
        self.var_erro = tk.StringVar()
        self.foco = foco                  # Índice do botão que começa selecionado

        raiz = ttk.Frame(self, padding=(24, 22, 24, 18))
        raiz.pack(fill="both", expand=True)

        linha = ttk.Frame(raiz)
        linha.pack(fill="x")
        simbolo, cor = _VISUAL[tipo]
        ttk.Label(linha, text=simbolo, foreground=cor, font=(tema.FONTE, 26, "bold")).pack(
            side="left", anchor="n", padx=(0, 18)
        )
        textos = ttk.Frame(linha)
        textos.pack(side="left", fill="both", expand=True)
        ttk.Label(
            textos, text=mensagem, style="Mensagem.TLabel", wraplength=440, justify="left"
        ).pack(anchor="w")
        if codigo:
            ttk.Label(
                textos, text=f"Código: {codigo}", style="Codigo.TLabel", foreground=cor
            ).pack(anchor="w", pady=(12, 0))

        self.entrada = None
        if campo:
            self.var_texto = tk.StringVar()
            self.entrada = ttk.Entry(textos, textvariable=self.var_texto, font=tema.F_CAMPO)
            self.entrada.pack(fill="x", pady=(14, 0), ipady=2)
            ttk.Label(textos, textvariable=self.var_erro, foreground=tema.ALERTA).pack(
                anchor="w", pady=(4, 0)
            )

        # Botões alinhados à direita: o primeiro da lista é o principal (fica mais à direita)
        area = ttk.Frame(raiz)
        area.pack(fill="x", pady=(20, 0))
        self.botoes = []
        for texto, valor, estilo in botoes:
            botao = ttk.Button(area, text=texto, style=estilo,
                               command=lambda v=valor: self.responder(v))
            botao.pack(side="right", padx=(8, 0))
            botao.bind("<Return>", lambda _e, v=valor: self.responder(v))
            self.botoes.append(botao)

        self.protocol("WM_DELETE_WINDOW", lambda: self.responder(self.cancelar))
        self.bind("<Escape>", lambda _e: self.responder(self.cancelar))
        if self.entrada is not None:
            self.entrada.bind("<Return>", lambda _e: self.responder(botoes[0][1]))

        self._mostrar(parent)

    def _mostrar(self, parent):
        """Centraliza sobre a janela de origem (ou na tela), torna modal e espera a resposta."""
        self.update_idletasks()
        largura = max(self.winfo_reqwidth(), 380)
        altura = self.winfo_reqheight()
        dono = parent.winfo_toplevel()
        if dono.winfo_viewable() and dono.winfo_x() > -1000:
            x = dono.winfo_rootx() + (dono.winfo_width() - largura) // 2
            y = dono.winfo_rooty() + (dono.winfo_height() - altura) // 3
        else:  # Dono escondido (ex: tela principal durante o login)
            x = (self.winfo_screenwidth() - largura) // 2
            y = (self.winfo_screenheight() - altura) // 3
        self.geometry(f"{largura}x{altura}+{max(0, x)}+{max(0, y)}")
        self.deiconify()

        anterior = self.grab_current()  # Janela que já era modal (ex: detalhes do produto)
        self.grab_set()
        (self.entrada or self.botoes[self.foco]).focus_set()
        self.lift()
        self.wait_window(self)
        if anterior is not None and anterior.winfo_exists():
            anterior.grab_set()  # Devolve o modo modal para quem tinha

    def responder(self, valor):
        if self.entrada is not None and valor is not self.cancelar and self.validar:
            ok, convertido, problema = self.validar(self.var_texto.get())
            if not ok:
                self.var_erro.set(problema)
                self.entrada.focus_set()
                return
            valor = convertido
        self.resultado = valor
        self.destroy()


def _botao_ok():
    return [("OK", None, "Azul.TButton")]


def info(titulo, mensagem, parent=None):
    _Dialogo(parent, titulo, mensagem, "info", _botao_ok())


def aviso(titulo, mensagem, parent=None, codigo=None):
    _Dialogo(parent, titulo, mensagem, "aviso", _botao_ok(), codigo=codigo)


def erro(titulo, mensagem, parent=None, codigo=None):
    _Dialogo(parent, titulo, mensagem, "erro", _botao_ok(), codigo=codigo)


def confirmar(titulo, mensagem, parent=None, perigo=False, sim="Sim", nao="Não") -> bool:
    """Pergunta Sim/Não. Com perigo=True, o botão Sim fica vermelho e o foco começa no Não."""
    botoes = [(sim, True, "Perigo.TButton" if perigo else "Azul.TButton"), (nao, False, "TButton")]
    dialogo = _Dialogo(parent, titulo, mensagem, "aviso" if perigo else "pergunta", botoes,
                       foco=1 if perigo else 0)
    return bool(dialogo.resultado)


def escolher(titulo, mensagem, parent=None):
    """Sim / Não / Cancelar. Devolve True, False ou None."""
    botoes = [("Sim", True, "Azul.TButton"), ("Não", False, "TButton"), ("Cancelar", None, "TButton")]
    return _Dialogo(parent, titulo, mensagem, "pergunta", botoes).resultado


def pedir_inteiro(titulo, mensagem, parent=None, minimo=None):
    """Pede um número inteiro (com valor mínimo opcional). Devolve o número ou None."""
    def validar(texto):
        try:
            numero = int(texto.strip())
        except ValueError:
            return False, None, "Digite um número inteiro."
        if minimo is not None and numero < minimo:
            return False, None, f"O valor mínimo é {minimo}."
        return True, numero, ""

    botoes = [("OK", "ok", "Azul.TButton"), ("Cancelar", None, "TButton")]
    return _Dialogo(parent, titulo, mensagem, "pergunta", botoes, campo=True,
                    validar=validar).resultado


def pedir_texto(titulo, mensagem, parent=None):
    """Pede um texto livre. Devolve o texto (pode ser vazio) ou None se cancelar."""
    botoes = [("OK", "ok", "Azul.TButton"), ("Cancelar", None, "TButton")]
    return _Dialogo(parent, titulo, mensagem, "pergunta", botoes, campo=True,
                    validar=lambda texto: (True, texto, "")).resultado
