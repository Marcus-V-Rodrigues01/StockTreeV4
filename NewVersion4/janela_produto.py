"""
Janela de detalhes do produto (janela_produto.py)

Abre com DUPLO CLIQUE na tabela, pelo botão "Editar / detalhes" ou "Novo produto".
    - Novo produto (item_id=None): cadastra nome, local, descrição, saldo inicial e imagem.
    - Estudante ou superior: edita nome, local, descrição (várias linhas) e imagem.
    - Visitante: apenas visualiza.
O saldo não é editado aqui: ele só muda por Entrada/Saída (para manter o histórico correto).
Nada é gravado até clicar em "Salvar alterações".

Autores: Marcus Rodrigues e Caio Vinicius Santana
"""

import sqlite3
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, ttk

import imagens
from janela_ajuda import JanelaRequisitos
import dialogos
import tema
from tema import SIMBOLOS as S

LADO_IMAGEM = 260  # Tamanho do quadro da imagem (px)


class JanelaProduto(tk.Toplevel):
    """Janela modal com todas as informações de um produto."""

    def __init__(self, parent, con: sqlite3.Connection, item_id: int, usuario: str,
                 pode_editar: bool, ao_salvar=None):
        super().__init__(parent)
        self.con = con
        self.item_id = item_id
        self.usuario = usuario
        self.pode_editar = pode_editar
        self.ao_salvar = ao_salvar      # Função chamada depois de salvar (atualiza a tabela)

        # Alterações de imagem ficam pendentes até o usuário salvar
        self.nova_imagem = None         # (dados, tipo) escolhida agora
        self.apagar_imagem = False      # True se clicou em "Remover imagem"
        self.foto = None                # Referência da imagem exibida (o Tk precisa dela)

        self.novo = item_id is None
        if self.novo:
            nome = descricao = local = ""
            qtd = minimo = 0
            self.imagem_salva = None
            modo = "Novo produto"
        else:
            nome, descricao, local, qtd, minimo = con.execute(
                """SELECT nome, descricao, local, quantidade, quantidade_minima
                   FROM itens WHERE id = ?""",
                (item_id,),
            ).fetchone()
            self.imagem_salva = imagens.ler(con, item_id)
            modo = "Editar produto" if pode_editar else "Detalhes do produto"
        self.original = (nome, descricao, local, str(minimo))

        self.title(f"{modo} — {nome}" if nome else modo)
        self.withdraw()  # Fica invisível até montar tudo e calcular o tamanho
        self.transient(parent)
        self.protocol("WM_DELETE_WINDOW", self.fechar)
        self.bind("<Escape>", lambda _e: self.fechar())
        if pode_editar:
            self.bind("<Control-Return>", lambda _e: self.salvar())

        self.var_nome = tk.StringVar(value=nome)
        self.var_local = tk.StringVar(value=local)
        self.var_status_imagem = tk.StringVar()
        self.var_qtd = tk.StringVar(value="0")  # Usado só no cadastro de produto novo
        self.var_minimo = tk.StringVar(value=str(minimo))  # Abaixo disso: "estoque baixo"

        raiz = ttk.Frame(self, padding=18)
        raiz.pack(fill="both", expand=True)

        # --- Cabeçalho ---
        topo = ttk.Frame(raiz)
        topo.pack(fill="x", pady=(0, 12))
        icone = S["novo"] if self.novo else (S["editar"] if pode_editar else S["historico"])
        ttk.Label(topo, text=f"{icone}  {modo}", style="Titulo.TLabel").pack(side="left")
        if not self.novo:
            ttk.Label(
                topo, text=f"Saldo atual: {qtd}   ·   Mínimo: {minimo}   ·   ID {item_id}",
                style="Sessao.TLabel",
            ).pack(side="right", anchor="s", pady=(0, 4))

        # --- Rodapé com botões (empacotado antes do corpo para nunca sumir) ---
        rodape = ttk.Frame(raiz)
        rodape.pack(side="bottom", fill="x", pady=(14, 0))
        if pode_editar:
            dica = "Ctrl+Enter salva  ·  Esc fecha"
            if not self.novo:
                dica = "O saldo muda apenas por Entrada/Saída  ·  " + dica
            ttk.Label(rodape, text=dica, style="Dica.TLabel").pack(side="left")
            ttk.Button(rodape, text="Cancelar", command=self.fechar).pack(side="right")
            ttk.Button(
                rodape,
                text=f"{S['salvar']}  {'Cadastrar produto' if self.novo else 'Salvar alterações'}",
                style="Verde.TButton",
                command=self.salvar,
            ).pack(side="right", padx=(0, 8))
        else:
            ttk.Label(
                rodape, text="Modo visitante: apenas visualização.", style="Dica.TLabel"
            ).pack(side="left")
            ttk.Button(rodape, text="Fechar", command=self.destroy).pack(side="right")

        corpo = ttk.Frame(raiz)
        corpo.pack(fill="both", expand=True)
        self.montar_area_imagem(corpo)
        self.montar_campos(corpo, descricao)
        self.mostrar_imagem()
        self.ajustar_tamanho()

    def ajustar_tamanho(self):
        """Usa o tamanho que o conteúdo pede (nada cortado) e centraliza na tela."""
        self.update_idletasks()
        largura = max(900, self.winfo_reqwidth())
        altura = min(max(560, self.winfo_reqheight()), self.winfo_screenheight() - 80)
        x = (self.winfo_screenwidth() - largura) // 2
        y = max(0, (self.winfo_screenheight() - altura) // 2 - 20)
        self.geometry(f"{largura}x{altura}+{x}+{y}")
        self.minsize(780, min(altura, 520))
        self.deiconify()
        self.grab_set()

    # =========================================================================
    # MONTAGEM DA TELA
    # =========================================================================

    def montar_area_imagem(self, corpo):
        """Coluna da esquerda: quadro da imagem e botões para trocar a imagem."""
        esquerda = ttk.Frame(corpo, style="Painel.TFrame", padding=14)
        esquerda.pack(side="left", fill="y")

        ttk.Label(esquerda, text="Imagem", style="Secao.TLabel").pack(anchor="w", pady=(0, 8))
        moldura = tk.Frame(
            esquerda, bg=tema.CAMPO, width=LADO_IMAGEM, height=LADO_IMAGEM,
            highlightthickness=1, highlightbackground=tema.BORDA,
        )
        moldura.pack()
        moldura.pack_propagate(False)  # Mantém o quadro com tamanho fixo
        self.lbl_imagem = tk.Label(
            moldura, bg=tema.CAMPO, fg=tema.TEXTO_SUAVE, font=tema.F_PEQUENA,
            justify="center", wraplength=LADO_IMAGEM - 40,
        )
        self.lbl_imagem.pack(fill="both", expand=True)

        ttk.Label(
            esquerda, textvariable=self.var_status_imagem, style="PainelDica.TLabel",
            wraplength=LADO_IMAGEM,
        ).pack(anchor="w", pady=(6, 0))

        if not self.pode_editar:
            return

        botoes = ttk.Frame(esquerda, style="Painel.TFrame")
        botoes.pack(fill="x", pady=(8, 0))
        botoes.columnconfigure((0, 1), weight=1, uniform="b")
        acoes = [
            (f"{S['arquivo']}  Arquivo", self.escolher_arquivo, "TButton"),
            (f"{S['colar']}  Colar", self.colar, "TButton"),
            (f"{S['busca']}  Buscar no Google", self.buscar_google, "Azul.TButton"),
            (f"{S['remover']}  Remover", self.remover_imagem, "Perigo.TButton"),
        ]
        for i, (texto, comando, estilo) in enumerate(acoes):
            ttk.Button(botoes, text=texto, command=comando, style=estilo).grid(
                row=i // 2, column=i % 2, sticky="ew", padx=(0 if i % 2 == 0 else 3, 0 if i % 2 else 3),
                pady=3,
            )
        if not imagens.TEM_PILLOW:
            ttk.Label(
                esquerda, text="Sem Pillow: só PNG e GIF, e o Colar\nnão pega imagem copiada.",
                style="PainelDica.TLabel", foreground=tema.AMARELO,
            ).pack(anchor="w", pady=(8, 0))
            ttk.Button(
                esquerda, text="Instalar o Pillow", style="Azul.TButton",
                command=lambda: JanelaRequisitos(self),
            ).pack(fill="x", pady=(4, 0))

    def montar_campos(self, corpo, descricao: str):
        """Coluna da direita: nome, local e descrição em várias linhas."""
        direita = ttk.Frame(corpo, style="Painel.TFrame", padding=16)
        direita.pack(side="left", fill="both", expand=True, padx=(14, 0))
        estado = "normal" if self.pode_editar else "readonly"

        ttk.Label(direita, text="Nome *", style="Campo.TLabel").pack(anchor="w")
        entry_nome = ttk.Entry(direita, textvariable=self.var_nome, font=tema.F_CAMPO, state=estado)
        entry_nome.pack(fill="x", ipady=3, pady=(2, 10))

        ttk.Label(direita, text="Local *", style="Campo.TLabel").pack(anchor="w")
        locais = [l[0] for l in self.con.execute("SELECT DISTINCT local FROM itens ORDER BY local")]
        ttk.Combobox(
            direita, textvariable=self.var_local, values=locais, font=tema.F_CAMPO,
            state="normal" if self.pode_editar else "disabled",
        ).pack(fill="x", pady=(2, 10))

        # Linha com os números: saldo inicial (só no cadastro) e quantidade mínima
        numeros = ttk.Frame(direita, style="Painel.TFrame")
        numeros.pack(fill="x", pady=(0, 10))
        if self.novo:  # Saldo inicial só existe no cadastro (depois, só Entrada/Saída)
            coluna = ttk.Frame(numeros, style="Painel.TFrame")
            coluna.pack(side="left", padx=(0, 24))
            ttk.Label(coluna, text="Saldo inicial *", style="Campo.TLabel").pack(anchor="w")
            ttk.Entry(coluna, textvariable=self.var_qtd, font=tema.F_CAMPO, width=12).pack(
                anchor="w", ipady=3, pady=(2, 0)
            )
        coluna = ttk.Frame(numeros, style="Painel.TFrame")
        coluna.pack(side="left")
        ttk.Label(coluna, text="Quantidade mínima", style="Campo.TLabel").pack(anchor="w")
        ttk.Entry(
            coluna, textvariable=self.var_minimo, font=tema.F_CAMPO, width=12, state=estado
        ).pack(anchor="w", ipady=3, pady=(2, 0))
        ttk.Label(
            numeros, text="Saldo abaixo do mínimo aparece em “Estoque baixo”.",
            style="PainelDica.TLabel",
        ).pack(side="left", anchor="s", padx=(16, 0), pady=(0, 6))

        ttk.Label(direita, text="Descrição", style="Campo.TLabel").pack(anchor="w")
        caixa = ttk.Frame(direita, style="Painel.TFrame")
        caixa.pack(fill="both", expand=True, pady=(2, 0))
        self.txt_descricao = tk.Text(
            caixa, wrap="word", undo=True, font=tema.F_CAMPO, height=8,
            bg=tema.CAMPO, fg=tema.TEXTO, insertbackground=tema.TEXTO,
            selectbackground=tema.AZUL, selectforeground="white",
            relief="flat", highlightthickness=1, highlightbackground=tema.BORDA,
            highlightcolor=tema.AZUL, padx=10, pady=8,
        )
        rolagem = ttk.Scrollbar(caixa, orient="vertical", command=self.txt_descricao.yview)
        self.txt_descricao.configure(yscrollcommand=rolagem.set)
        rolagem.pack(side="right", fill="y")
        self.txt_descricao.pack(side="left", fill="both", expand=True)
        self.txt_descricao.insert("1.0", descricao)
        self.txt_descricao.edit_reset()  # O "desfazer" começa a partir do texto original
        if not self.pode_editar:
            self.txt_descricao.configure(state="disabled")
        else:
            entry_nome.focus_set()

    # =========================================================================
    # IMAGEM
    # =========================================================================

    def imagem_atual(self):
        """Imagem que aparece agora: a nova escolhida, a salva no banco, ou nenhuma."""
        if self.nova_imagem:
            return self.nova_imagem
        if self.apagar_imagem:
            return None
        return self.imagem_salva

    def mostrar_imagem(self):
        """Atualiza o quadro da imagem e o texto de situação embaixo dele."""
        atual = self.imagem_atual()
        self.foto = imagens.foto_tk(*atual, LADO_IMAGEM - 8, self) if atual else None
        if self.foto is not None:
            self.lbl_imagem.configure(image=self.foto, text="")
        else:
            if atual:
                aviso = "Esta imagem precisa do Pillow para ser exibida.\n\nInstale pelo botão abaixo."
            elif self.pode_editar:
                aviso = (
                    f"{S['arquivo']}\n\nSem imagem\n\n"
                    "Escolha um arquivo, cole uma imagem copiada ou busque no Google."
                )
            else:
                aviso = f"{S['arquivo']}\n\nSem imagem cadastrada"
            self.lbl_imagem.configure(image="", text=aviso)

        if self.nova_imagem:
            tamanho = len(self.nova_imagem[0]) / 1024
            self.var_status_imagem.set(f"Nova imagem ({tamanho:.0f} KB) — ainda não salva.")
        elif self.apagar_imagem and self.imagem_salva:
            self.var_status_imagem.set("A imagem será removida ao salvar.")
        else:
            self.var_status_imagem.set("")

    def _receber_imagem(self, funcao, *args):
        """Executa uma forma de obter imagem, mostrando erros de forma amigável."""
        self.configure(cursor="watch")
        self.update_idletasks()
        try:
            self.nova_imagem = funcao(*args)
            self.apagar_imagem = False
            self.mostrar_imagem()
        except imagens.ErroImagem as erro:
            dialogos.aviso("Imagem", str(erro), parent=self, codigo="E401")
        except OSError as erro:
            dialogos.aviso(
                "Imagem", f"Não foi possível abrir o arquivo:\n{erro}", parent=self, codigo="E402"
            )
        finally:
            self.configure(cursor="")

    def escolher_arquivo(self):
        caminho = filedialog.askopenfilename(
            parent=self, title="Escolher imagem do produto", filetypes=imagens.FORMATOS_ARQUIVO
        )
        if caminho:
            self._receber_imagem(imagens.de_arquivo, caminho)

    def colar(self):
        self._receber_imagem(imagens.da_area_de_transferencia, self)

    def buscar_google(self):
        """Abre o Google Imagens com o nome do produto e explica como trazer a imagem."""
        imagens.abrir_google_imagens(self.var_nome.get())
        self.var_status_imagem.set(
            "Google Imagens aberto no navegador. Clique com o botão direito na imagem, "
            "escolha “Copiar imagem” (ou “Copiar endereço da imagem”) e depois clique em Colar."
        )

    def remover_imagem(self):
        self.nova_imagem = None
        self.apagar_imagem = True
        self.mostrar_imagem()

    # =========================================================================
    # SALVAR / FECHAR
    # =========================================================================

    def valores(self):
        descricao = self.txt_descricao.get("1.0", "end-1c").strip()
        return (
            self.var_nome.get().strip(), descricao, self.var_local.get().strip(),
            self.var_minimo.get().strip(),
        )

    def houve_alteracao(self) -> bool:
        return self.pode_editar and (
            self.valores() != self.original
            or self.nova_imagem is not None
            or (self.apagar_imagem and self.imagem_salva is not None)
        )

    def salvar(self):
        nome, descricao, local, minimo_texto = self.valores()
        if not nome or not local:
            dialogos.aviso("Atenção", "Preencha o nome e o local.", parent=self, codigo="E202")
            return
        try:
            minimo = int(minimo_texto or "0")
            if minimo < 0:
                raise ValueError
        except ValueError:
            dialogos.aviso(
                "Atenção", "A quantidade mínima deve ser um número inteiro (0 ou mais).",
                parent=self, codigo="E204",
            )
            return
        if self.novo:
            try:
                qtd = int(self.var_qtd.get().strip() or "0")
                if qtd < 0:
                    raise ValueError
            except ValueError:
                dialogos.aviso(
                    "Atenção", "O saldo inicial deve ser um número inteiro (0 ou mais).", parent=self,
                    codigo="E203",
                )
                return
        try:
            with self.con:
                if self.novo:
                    self.cadastrar(nome, descricao, local, qtd, minimo)
                else:
                    self.atualizar(nome, descricao, local, minimo)
                if self.nova_imagem:
                    imagens.salvar(self.con, self.item_id, *self.nova_imagem, self.usuario)
                elif self.apagar_imagem:
                    imagens.remover(self.con, self.item_id)
        except sqlite3.IntegrityError:
            dialogos.erro(
                "Erro", "Já existe um produto com esse mesmo nome, descrição e local.", parent=self,
                codigo="E201",
            )
            if self.novo:
                self.item_id = None  # A inserção foi desfeita
            return
        except OSError as erro:  # Pasta 'imagens' sem permissão de escrita, disco cheio...
            dialogos.erro(
                "Erro", f"Não foi possível gravar a foto na pasta de imagens:\n{erro}",
                parent=self, codigo="E403",
            )
            if self.novo:
                self.item_id = None  # Nada foi gravado no banco
            return
        self.destroy()
        if self.ao_salvar:
            self.ao_salvar(self.item_id)

    def cadastrar(self, nome: str, descricao: str, local: str, qtd: int, minimo: int):
        """Insere o produto novo e registra o saldo inicial no histórico."""
        cursor = self.con.execute(
            """INSERT INTO itens (nome, descricao, local, quantidade, quantidade_minima)
               VALUES (?, ?, ?, ?, ?)""",
            (nome, descricao, local, qtd, minimo),
        )
        self.item_id = cursor.lastrowid
        if qtd > 0:
            self.con.execute(
                """INSERT INTO movimentacoes
                   (item_id, produto_nome, tipo, quantidade, observacao, usuario, data_hora)
                   VALUES (?, ?, 'ENTRADA', ?, 'Saldo inicial', ?, ?)""",
                (self.item_id, nome, qtd, self.usuario,
                 datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
            )

    def atualizar(self, nome: str, descricao: str, local: str, minimo: int):
        """Atualiza um produto existente (o nome novo também vai para o histórico)."""
        self.con.execute(
            """UPDATE itens SET nome = ?, descricao = ?, local = ?, quantidade_minima = ?
               WHERE id = ?""",
            (nome, descricao, local, minimo, self.item_id),
        )
        self.con.execute(
            "UPDATE movimentacoes SET produto_nome = ? WHERE item_id = ?", (nome, self.item_id)
        )

    def fechar(self):
        """Fecha a janela, perguntando antes se há alterações não salvas."""
        if self.houve_alteracao() and not dialogos.confirmar(
            "Descartar alterações?",
            "Existem alterações que não foram salvas.\nDeseja fechar mesmo assim?",
            parent=self,
            perigo=True,
            sim="Descartar",
            nao="Continuar editando",
        ):
            return
        self.destroy()
