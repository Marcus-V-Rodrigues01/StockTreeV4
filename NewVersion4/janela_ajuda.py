"""
Janela "Como usar" (janela_ajuda.py)

Mostra o guia do arquivo COMO_USAR.md dentro do programa, no tema escuro.
O mesmo arquivo pode ser lido no GitHub ou em qualquer editor de texto:
assim existe um texto só para manter.

Abre pelo botão "Como usar" da tela principal e pelo link da tela de login.
Formatação aceita: "# título", "## seção", "### subseção", "- item", **negrito** e `código`.

Também tem a janela "Bibliotecas e recursos" (JanelaRequisitos): mostra o que está instalado,
o que falta (ex: Pillow) e instala com o pip do mesmo Python que roda o programa.

Autores: Marcus Rodrigues e Caio Vinicius Santana
"""

import re
import threading
import tkinter as tk
from pathlib import Path
from tkinter import ttk

import dialogos
import requisitos
import tema
from tema import SIMBOLOS as S

ARQUIVO_GUIA = Path(__file__).resolve().parent / "COMO_USAR.md"

# Trechos **negrito** e `código` dentro de uma linha
_DESTAQUES = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`)")


class JanelaAjuda(tk.Toplevel):
    """Janela com o guia de uso. Com modal=True (tela de login), bloqueia a janela de trás."""

    def __init__(self, parent, modal: bool = False, ao_reiniciar=None):
        super().__init__(parent)
        self.ao_reiniciar = ao_reiniciar  # Reabre o programa (só na tela principal)
        self.withdraw()
        self.title("Como usar — StokTree")
        self.transient(parent)
        self.bind("<Escape>", lambda _e: self.destroy())

        raiz = ttk.Frame(self, padding=(18, 14, 18, 14))
        raiz.pack(fill="both", expand=True)
        topo = ttk.Frame(raiz)
        topo.pack(fill="x", pady=(0, 10))
        ttk.Label(topo, text=f"{S['ajuda']}  Como usar o StokTree", style="Titulo.TLabel").pack(
            side="left"
        )
        ttk.Button(topo, text="Fechar", command=self.destroy).pack(side="right")
        ttk.Button(
            topo, text=f"{S['config']}  Bibliotecas e recursos", style="Azul.TButton",
            command=lambda: JanelaRequisitos(self, ao_reiniciar=self.ao_reiniciar),
        ).pack(side="right", padx=(0, 8))

        area = ttk.Frame(raiz)
        area.pack(fill="both", expand=True)
        self.texto = tk.Text(
            area, wrap="word", font=tema.F_NORMAL, bg=tema.PAINEL, fg=tema.TEXTO,
            relief="flat", highlightthickness=1, highlightbackground=tema.BORDA,
            padx=18, pady=14, spacing1=2, spacing3=2, cursor="arrow",
        )
        rolagem = ttk.Scrollbar(area, orient="vertical", command=self.texto.yview)
        self.texto.configure(yscrollcommand=rolagem.set)
        rolagem.pack(side="right", fill="y")
        self.texto.pack(side="left", fill="both", expand=True)

        self.configurar_estilos()
        self.carregar()
        self.texto.configure(state="disabled")  # Somente leitura

        largura = min(900, self.winfo_screenwidth() - 80)
        altura = min(680, self.winfo_screenheight() - 100)
        x = (self.winfo_screenwidth() - largura) // 2
        y = max(0, (self.winfo_screenheight() - altura) // 2 - 20)
        self.geometry(f"{largura}x{altura}+{x}+{y}")
        self.deiconify()
        self.lift()
        self.focus_force()

        if modal:  # Chamado pelo login: espera fechar e devolve o controle ao login
            self.grab_set()
            self.wait_window(self)
            if parent.winfo_exists():
                parent.grab_set()

    def configurar_estilos(self):
        """Fontes e cores de cada tipo de linha do guia."""
        self.texto.tag_configure("h1", font=(tema.FONTE, 16, "bold"), foreground=tema.VERDE_CLARO,
                                 spacing1=4, spacing3=8)
        self.texto.tag_configure("h2", font=(tema.FONTE, 13, "bold"), foreground=tema.AZUL_CLARO,
                                 spacing1=14, spacing3=4)
        self.texto.tag_configure("h3", font=tema.F_SECAO, foreground=tema.TEXTO, spacing1=8)
        self.texto.tag_configure("item", lmargin1=14, lmargin2=30)
        self.texto.tag_configure("negrito", font=tema.F_NEGRITO)
        self.texto.tag_configure("codigo", font=("Consolas", 10), foreground=tema.AMARELO)

    def carregar(self):
        """Lê o COMO_USAR.md e escreve cada linha com o estilo certo."""
        try:
            linhas = ARQUIVO_GUIA.read_text(encoding="utf-8").splitlines()
        except OSError:
            linhas = ["# Guia não encontrado", "",
                      f"O arquivo `{ARQUIVO_GUIA.name}` deve ficar na mesma pasta do main.py."]
        for linha in linhas:
            if linha.strip() == "---":
                continue
            for marca, estilo in (("### ", "h3"), ("## ", "h2"), ("# ", "h1")):
                if linha.startswith(marca):
                    self.escrever(linha[len(marca):], estilo)
                    break
            else:
                if linha.lstrip().startswith("- "):
                    self.escrever("•  " + linha.lstrip()[2:], "item")
                elif re.match(r"^\d+\. ", linha.lstrip()):
                    self.escrever(linha.lstrip(), "item")
                else:
                    self.escrever(linha, None)

    def escrever(self, linha: str, estilo):
        """Escreve uma linha, aplicando **negrito** e `código` nos trechos marcados."""
        base = (estilo,) if estilo else ()
        for trecho in _DESTAQUES.split(linha):
            if trecho.startswith("**") and trecho.endswith("**") and len(trecho) > 4:
                self.texto.insert("end", trecho[2:-2], base + ("negrito",))
            elif trecho.startswith("`") and trecho.endswith("`") and len(trecho) > 2:
                self.texto.insert("end", trecho[1:-1], base + ("codigo",))
            elif trecho:
                self.texto.insert("end", trecho, base)
        self.texto.insert("end", "\n", base)


class JanelaRequisitos(tk.Toplevel):
    """Lista bibliotecas e recursos (instalado / faltando) e instala o que falta pelo pip."""

    def __init__(self, parent, ao_reiniciar=None):
        super().__init__(parent)
        self.withdraw()
        self.title("Bibliotecas e recursos — StokTree")
        self.transient(parent)
        self.bind("<Escape>", lambda _e: self.destroy())
        self.ao_reiniciar = ao_reiniciar
        self.resultado = None  # (deu_certo, saída) preenchido pela instalação em segundo plano
        self.var_resumo = tk.StringVar()

        raiz = ttk.Frame(self, padding=16)
        raiz.pack(fill="both", expand=True)
        ttk.Label(raiz, text=f"{S['config']}  Bibliotecas e recursos", style="Titulo.TLabel").pack(
            anchor="w"
        )
        ttk.Label(raiz, textvariable=self.var_resumo, style="Dica.TLabel", wraplength=820,
                  justify="left").pack(anchor="w", pady=(4, 10))

        self.tabela = ttk.Treeview(raiz, columns=("nome", "situacao", "versao", "uso"),
                                   show="headings", height=17)
        for coluna, titulo, largura, ancora in (
            ("nome", "Biblioteca / recurso", 210, "w"), ("situacao", "Situação", 150, "center"),
            ("versao", "Versão", 80, "center"), ("uso", "Para que serve / onde", 420, "w"),
        ):
            self.tabela.heading(coluna, text=titulo)
            self.tabela.column(coluna, width=largura, anchor=ancora)
        tema.configurar_zebra(self.tabela)
        self.tabela.tag_configure("ok", foreground=tema.VERDE_CLARO)
        self.tabela.tag_configure("opcional", foreground=tema.AMARELO)
        self.tabela.tag_configure("falta", foreground=tema.ALERTA)
        self.tabela.pack(fill="both", expand=True)

        botoes = ttk.Frame(raiz)
        botoes.pack(fill="x", pady=(12, 0))
        self.btn_instalar = ttk.Button(botoes, text=f"{S['salvar']}  Instalar o que falta",
                                       style="Verde.TButton", command=self.instalar)
        self.btn_instalar.pack(side="left")
        ttk.Button(botoes, text="Copiar comando pip", command=self.copiar_comando).pack(
            side="left", padx=8
        )
        ttk.Button(botoes, text="↻  Verificar de novo", command=self.carregar).pack(side="left")
        ttk.Button(botoes, text="Fechar", command=self.destroy).pack(side="right")

        self.carregar()
        self.update_idletasks()
        self.geometry(f"{max(900, self.winfo_reqwidth())}x{self.winfo_reqheight()}")
        self.deiconify()
        anterior = self.grab_current()  # Ex: janela do produto, que já era modal
        self.grab_set()
        self.bind("<Destroy>", lambda e: e.widget is self and anterior is not None
                  and anterior.winfo_exists() and anterior.grab_set(), add="+")

    def carregar(self):
        """Confere tudo de novo e preenche a tabela."""
        self.tabela.delete(*self.tabela.get_children())
        linha = 0
        for modulo, pacote, obrigatoria, uso, instalada, versao in requisitos.verificar_bibliotecas():
            if instalada:
                situacao, tag = "✔ instalada", "ok"
            elif obrigatoria:
                situacao, tag = "✖ FALTANDO", "falta"
            else:
                situacao, tag = "⚠ falta (opcional)", "opcional"
            nome = pacote or f"{modulo} (vem com o Python)"
            self.tabela.insert("", "end", values=(nome, situacao, versao, uso),
                               tags=(tema.tag_zebra(linha), tag))
            linha += 1
        for recurso, ok, detalhe in requisitos.verificar_recursos():
            self.tabela.insert("", "end", values=(recurso, "✔ ok" if ok else "✖ problema", "", detalhe),
                               tags=(tema.tag_zebra(linha), "ok" if ok else "falta"))
            linha += 1

        pacotes = requisitos.faltando()
        if pacotes and requisitos.gerenciado_externamente():
            self.var_resumo.set(f"Falta instalar: {', '.join(pacotes)}. " + requisitos.AVISO_GERENCIADO)
            self.btn_instalar.configure(state="disabled")
        elif pacotes:
            self.var_resumo.set(
                f"Falta instalar: {', '.join(pacotes)}. Clique em “Instalar o que falta” "
                f"(usa o pip deste Python) ou rode no terminal:\n{requisitos.texto_comando(pacotes)}"
            )
            self.btn_instalar.configure(state="normal")
        else:
            self.var_resumo.set("Tudo instalado. Python em uso: " + requisitos.sys.executable)
            self.btn_instalar.configure(state="disabled")

    def copiar_comando(self):
        pacotes = requisitos.faltando() or ["pillow", "openpyxl"]
        self.clipboard_clear()
        self.clipboard_append(requisitos.texto_comando(pacotes))
        self.var_resumo.set("Comando copiado. Cole no terminal (Prompt de Comando ou PowerShell).")

    def instalar(self):
        """Roda o pip em segundo plano (a janela não trava) e avisa no fim."""
        pacotes = requisitos.faltando()
        if not pacotes:
            return
        self.btn_instalar.configure(state="disabled")
        self.configure(cursor="watch")
        self.var_resumo.set(f"Instalando {', '.join(pacotes)}... pode levar até um minuto.")
        self.resultado = None
        threading.Thread(target=lambda: setattr(self, "resultado", requisitos.instalar(pacotes)),
                         daemon=True).start()
        self.after(300, self.esperar_instalacao)

    def esperar_instalacao(self):
        if not self.winfo_exists():
            return
        if self.resultado is None:
            self.after(300, self.esperar_instalacao)
            return
        self.configure(cursor="")
        deu_certo, saida = self.resultado
        if not deu_certo:
            self.carregar()
            dialogos.erro("Instalação", "O pip não conseguiu instalar.\n\n" + saida[-700:],
                          parent=self)
            return
        self.carregar()
        mensagem = ("Instalado com sucesso.\n\nO programa precisa ser reaberto para usar a "
                    "biblioteca nova.")
        if self.ao_reiniciar and dialogos.confirmar(
            "Instalação", mensagem + "\n\nReabrir agora?", parent=self, sim="Reabrir", nao="Depois",
        ):
            self.ao_reiniciar()
        elif not self.ao_reiniciar:
            dialogos.info("Instalação", mensagem + " Feche e abra o StokTree de novo.", parent=self)
