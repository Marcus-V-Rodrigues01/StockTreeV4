"""
Janela de importação de planilha (janela_importacao.py)

Fluxo:
    1. Escolhe o arquivo (CSV ou XLSX).
    2. Mostra uma PRÉVIA: o que vai acontecer com cada linha (novo, somar, substituir, pular).
    3. Se alguma linha tiver erro, lista os erros e NÃO deixa importar (nada pela metade).
    4. "Importar" grava tudo numa transação e atualiza a tela principal e o histórico.

Autores: Marcus Rodrigues e Caio Vinicius Santana
"""

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

import dialogos
import planilhas
import tema
from tema import SIMBOLOS as S

ROTULO_ACAO = {"novo": "Novo produto", "somar": "Somar", "substituir": "Substituir", "pular": "Pular"}


class JanelaImportacao(tk.Toplevel):
    """Prévia e confirmação da importação de uma planilha."""

    def __init__(self, parent, con, usuario: str, ao_concluir=None):
        super().__init__(parent)
        self.withdraw()
        self.con = con
        self.usuario = usuario
        self.ao_concluir = ao_concluir
        self.produtos, self.erros = [], []
        self.var_modo = tk.StringVar(value="somar")
        self.var_resumo = tk.StringVar()

        caminho = filedialog.askopenfilename(
            parent=parent, title="Escolher planilha para importar",
            filetypes=planilhas.FORMATOS_ARQUIVO,
        )
        if not caminho:
            self.destroy()
            return
        try:
            self.produtos, self.erros = planilhas.validar(planilhas.ler_planilha(caminho))
        except planilhas.ErroPlanilha as erro:
            self.destroy()
            dialogos.erro("Importar planilha", str(erro), parent=parent, codigo=erro.codigo)
            return

        self.title(f"Importar planilha — {Path(caminho).name}")
        self.geometry("980x600")
        self.minsize(820, 480)
        self.transient(parent)
        self.montar(Path(caminho).name)
        self.atualizar_previa()
        self.deiconify()
        self.grab_set()

    def montar(self, nome_arquivo: str):
        raiz = ttk.Frame(self, padding=16)
        raiz.pack(fill="both", expand=True)

        ttk.Label(raiz, text=f"{S['arquivo']}  {nome_arquivo}", style="Titulo.TLabel").pack(anchor="w")
        ttk.Label(raiz, textvariable=self.var_resumo, style="Sessao.TLabel").pack(anchor="w", pady=(4, 10))

        # Rodapé com os botões (antes do corpo, para nunca sumir)
        rodape = ttk.Frame(raiz)
        rodape.pack(side="bottom", fill="x", pady=(12, 0))
        ttk.Button(rodape, text="Cancelar", command=self.destroy).pack(side="right")
        self.btn_importar = ttk.Button(
            rodape, text=f"{S['salvar']}  Importar", style="Verde.TButton", command=self.importar
        )
        self.btn_importar.pack(side="right", padx=(0, 8))
        self.var_dica = tk.StringVar()
        ttk.Label(rodape, textvariable=self.var_dica, style="Dica.TLabel").pack(side="left")

        # Escolha do que fazer com produtos que já existem
        modos = ttk.Frame(raiz)
        modos.pack(fill="x", pady=(0, 10))
        ttk.Label(modos, text="Produto que já existe:", style="Campo.TLabel").pack(side="left", padx=(0, 12))
        for valor, texto in planilhas.MODOS.items():
            ttk.Radiobutton(
                modos, text=texto, value=valor, variable=self.var_modo,
                command=self.atualizar_previa,
            ).pack(side="left", padx=(0, 16))

        # Lista de erros (só aparece se houver)
        if self.erros:
            caixa = ttk.Frame(raiz, style="Cartao.TFrame", padding=12)
            caixa.pack(fill="x", pady=(0, 10))
            ttk.Label(
                caixa, text=f"✖  {len(self.erros)} linha(s) com erro — corrija a planilha e importe de novo",
                foreground=tema.ALERTA, background=tema.PAINEL, font=tema.F_NEGRITO,
            ).pack(anchor="w")
            texto = "\n".join(self.erros[:8]) + (
                f"\n… e mais {len(self.erros) - 8}" if len(self.erros) > 8 else ""
            )
            ttk.Label(caixa, text=texto, style="Painel.TLabel", justify="left").pack(anchor="w", pady=(6, 0))

        # Prévia linha a linha
        area = ttk.Frame(raiz, style="Cartao.TFrame", padding=1)
        area.pack(fill="both", expand=True)
        colunas = (
            ("linha", "Linha", 60, "center"), ("acao", "O que acontece", 140, "center"),
            ("nome", "Produto", 230, "w"), ("local", "Local", 160, "w"),
            ("planilha", "Na planilha", 100, "center"), ("antes", "Hoje", 80, "center"),
            ("depois", "Depois", 80, "center"),
        )
        self.tree = ttk.Treeview(area, columns=[c[0] for c in colunas], show="headings")
        for coluna, titulo, largura, ancora in colunas:
            self.tree.heading(coluna, text=titulo)
            self.tree.column(coluna, width=largura, anchor=ancora)
        rolagem = ttk.Scrollbar(area, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=rolagem.set)
        rolagem.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        tema.configurar_zebra(self.tree)
        self.tree.tag_configure("novo", foreground=tema.VERDE_CLARO)
        self.tree.tag_configure("somar", foreground=tema.AZUL_CLARO)
        self.tree.tag_configure("substituir", foreground=tema.AMARELO)
        self.tree.tag_configure("pular", foreground=tema.TEXTO_SUAVE)

    def atualizar_previa(self):
        """Recalcula a prévia com o modo escolhido (nada é gravado aqui)."""
        self.tree.delete(*self.tree.get_children())
        plano = planilhas.planejar(self.con, self.produtos, self.var_modo.get())
        contagem = {"novo": 0, "somar": 0, "substituir": 0, "pular": 0}
        for i, (p, acao, atual, final) in enumerate(plano):
            contagem[acao] += 1
            self.tree.insert(
                "", "end",
                values=(p["linha"], ROTULO_ACAO[acao], p["nome"], p["local"], p["quantidade"],
                        "—" if atual is None else atual, final),
                tags=(tema.tag_zebra(i), acao),
            )
        partes = [f"{contagem['novo']} novos"]
        if self.var_modo.get() != "pular":
            partes.append(f"{contagem['somar'] + contagem['substituir']} atualizados")
        else:
            partes.append(f"{contagem['pular']} pulados")
        if self.erros:
            partes.append(f"{len(self.erros)} com erro")
        self.var_resumo.set(f"{len(self.produtos) + len(self.erros)} linhas   ·   " + "   ·   ".join(partes))

        pode = bool(self.produtos) and not self.erros
        self.btn_importar.configure(state="normal" if pode else "disabled")
        self.var_dica.set(
            "Nada foi gravado ainda. Confira a prévia e clique em Importar."
            if pode
            else "Importação bloqueada: corrija os erros listados acima."
            if self.erros
            else "Nenhum produto válido na planilha."
        )

    def importar(self):
        if self.erros or not self.produtos:
            return
        try:
            contagem = planilhas.importar(self.con, self.produtos, self.var_modo.get(), self.usuario)
        except Exception as erro:  # A transação foi desfeita: o banco continua como estava
            dialogos.erro(
                "Importar planilha",
                f"A importação foi cancelada e nada foi gravado.\n\nDetalhe: {erro}",
                parent=self, codigo="E605",
            )
            return
        pai = self.master
        self.destroy()
        dialogos.info(
            "Importação concluída",
            f"{contagem['novo']} produto(s) novo(s)\n"
            f"{contagem['somar'] + contagem['substituir']} atualizado(s)\n"
            f"{contagem['pular']} pulado(s)\n\n"
            "As mudanças de quantidade foram registradas no histórico.",
            parent=pai,
        )
        if self.ao_concluir:
            self.ao_concluir()
