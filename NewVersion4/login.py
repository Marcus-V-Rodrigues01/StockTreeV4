"""
Módulo de autenticação (login.py)
Contém a janela modal de login que valida usuário e senha no banco de dados,
permite o acesso rápido no modo Visitante e a criação de novas contas.

Fluxo de aprovação:
    1. O novo usuário clica em "Criar conta" e preenche usuário, senha e o nível desejado.
    2. A conta é gravada com status PENDENTE e ainda NÃO consegue entrar no sistema.
    3. Um Administrador abre "Gerenciar Usuários", define o nível e aprova (ou rejeita).
    4. Depois de aprovada, a conta faz login normalmente.

Autores: Marcus Rodrigues e Caio Vinicius Santana
"""

import sqlite3
import tkinter as tk
from tkinter import ttk

import dialogos
import tema
from janela_ajuda import JanelaAjuda
from main import (
    NIVEIS_POR_NOME,
    NIVEIS_SOLICITAVEIS,
    STATUS_PENDENTE,
    STATUS_REJEITADO,
    agora_iso,
    hash_senha,
)
from tema import SIMBOLOS as S

# Tamanho mínimo aceito para a senha de uma nova conta
TAMANHO_MIN_SENHA = 4


def centralizar(janela: tk.Toplevel, largura_minima: int = 400):
    """
    Ajusta a janela ao tamanho do conteúdo (nada fica cortado, em qualquer
    escala de tela do Windows) e posiciona no centro do monitor.
    Chamar DEPOIS de criar todos os widgets.
    """
    janela.update_idletasks()
    largura = max(largura_minima, janela.winfo_reqwidth())
    altura = janela.winfo_reqheight()
    x = (janela.winfo_screenwidth() // 2) - (largura // 2)
    y = max(0, (janela.winfo_screenheight() // 2) - (altura // 2))
    janela.geometry(f"{largura}x{altura}+{x}+{y}")


class TelaLogin(tk.Toplevel):
    """Janela modal responsável por autenticar o usuário antes de liberar o sistema."""

    def __init__(self, parent: tk.Tk, con: sqlite3.Connection):
        super().__init__(parent)
        self.con = con
        self.usuario_logado = None  # Armazenará (username, nivel) após login válido

        # --- Configurações básicas da janela ---
        self.title("Login — StokTree")
        self.resizable(False, False)

        # Torna a janela modal (bloqueia interação com a janela principal até fechar)
        self.grab_set()
        self.lift()
        self.focus_force()
        self.protocol("WM_DELETE_WINDOW", self.cancelar)

        # --- Construção dos elementos visuais (Widgets) ---
        frame = ttk.Frame(self, padding=(32, 24))
        frame.pack(fill="both", expand=True)

        # Cabeçalho compacto com o logo StokTree: árvore ao lado do nome (como no logo original)
        marca = ttk.Frame(frame)
        marca.pack()
        tema.logo(marca, "emblema_76", S["logo"], "Logo.TLabel").pack(side="left", padx=(0, 12))
        tema.logo(marca, "nome_completo_48", "StokTree", "Titulo.TLabel").pack(side="left")
        ttk.Label(frame, text="Entre com sua conta para continuar", style="Dica.TLabel").pack(
            pady=(14, 14)
        )

        # Campo de Usuário
        ttk.Label(frame, text=f"{S['usuario']}  Usuário", style="Sessao.TLabel").pack(anchor="w")
        self.var_user = tk.StringVar()
        entry_user = ttk.Entry(frame, textvariable=self.var_user, font=tema.F_CAMPO)
        entry_user.pack(fill="x", pady=(4, 12), ipady=3)
        entry_user.focus_set()

        # Campo de Senha (mascarado com '•')
        ttk.Label(frame, text=f"{S['senha']}  Senha", style="Sessao.TLabel").pack(anchor="w")
        self.var_pass = tk.StringVar()
        entry_pass = ttk.Entry(frame, textvariable=self.var_pass, show="•", font=tema.F_CAMPO)
        entry_pass.pack(fill="x", pady=(4, 18), ipady=3)

        # Atalhos de teclado (Enter pula para senha e depois confirma o login)
        entry_user.bind("<Return>", lambda _e: entry_pass.focus_set())
        entry_pass.bind("<Return>", lambda _e: self.autenticar())

        # Botões de ação
        ttk.Button(frame, text="Entrar", style="Azul.TButton", command=self.autenticar).pack(
            fill="x"
        )
        ttk.Button(frame, text="Entrar como Visitante", command=self.entrar_visitante).pack(
            fill="x", pady=(8, 0)
        )

        # Link para criação de nova conta (fica pendente até um admin aprovar)
        ttk.Button(
            frame, text="Não tem conta? Criar conta", style="Link.TButton",
            command=self.abrir_cadastro,
        ).pack(pady=(12, 0))
        ttk.Button(
            frame, text=f"{S['ajuda']}  Como usar o sistema", style="Link.TButton",
            command=lambda: JanelaAjuda(self, modal=True),
        ).pack(pady=(2, 0))
        ttk.Separator(frame).pack(fill="x", pady=(14, 8))
        ttk.Label(frame, text=tema.ASSINATURA, style="Assinatura.TLabel").pack()

        centralizar(self)  # Tamanho calculado pelo conteúdo: nada fica cortado

    def autenticar(self):
        """Verifica usuário, senha e se a conta já foi aprovada por um administrador."""
        user = self.var_user.get().strip()
        senha = self.var_pass.get()

        if not user or not senha:
            dialogos.aviso("Atenção", "Informe usuário e senha.", parent=self, codigo="E105")
            return

        row = self.con.execute(
            "SELECT username, nivel, status FROM usuarios WHERE username = ? AND senha_hash = ?",
            (user, hash_senha(senha)),
        ).fetchone()

        if not row:
            dialogos.erro("Erro", "Usuário ou senha inválidos.", parent=self, codigo="E101")
            self.var_pass.set("")
            return

        username, nivel, status = row

        # Senha correta, mas a conta ainda não foi liberada pelo administrador
        if status == STATUS_PENDENTE:
            dialogos.aviso(
                "Aguardando aprovação",
                "Sua conta foi criada, mas ainda não foi aprovada por um administrador.\n\n"
                "Tente novamente depois da aprovação.",
                parent=self,
                codigo="E102",
            )
            self.var_pass.set("")
            return

        if status == STATUS_REJEITADO:
            dialogos.erro(
                "Acesso negado",
                "Esta conta foi rejeitada por um administrador.\n"
                "Procure o responsável pelo laboratório.",
                parent=self,
                codigo="E103",
            )
            self.var_pass.set("")
            return

        # Guarda os dados da sessão e fecha a janela de login
        self.usuario_logado = (username, nivel)
        self.destroy()

    def abrir_cadastro(self):
        """Abre o formulário de criação de conta e preenche o usuário criado no login."""
        cadastro = TelaCadastro(self, self.con)
        self.wait_window(cadastro)
        if cadastro.usuario_criado:
            self.var_user.set(cadastro.usuario_criado)
            self.var_pass.set("")
        self.grab_set()  # Devolve o controle modal para a tela de login

    def entrar_visitante(self):
        """Permite acesso imediato sem senha com nível 1 (somente consulta e busca)."""
        self.usuario_logado = ("Visitante", 1)
        self.destroy()

    def cancelar(self):
        """Fecha a janela sem autenticar, encerrando a aplicação."""
        self.usuario_logado = None
        self.destroy()


class TelaCadastro(tk.Toplevel):
    """Formulário para um novo usuário solicitar acesso (conta nasce PENDENTE)."""

    def __init__(self, parent: tk.Toplevel, con: sqlite3.Connection):
        super().__init__(parent)
        self.con = con
        self.usuario_criado = None  # Username cadastrado com sucesso (para o login)

        self.title("Criar conta — StokTree")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.focus_force()

        frame = ttk.Frame(self, padding=(32, 24))
        frame.pack(fill="both", expand=True)

        cabecalho = ttk.Frame(frame)
        cabecalho.pack(fill="x")
        tema.logo(cabecalho, "emblema_56", S["logo"], "Logo.TLabel").pack(side="left", padx=(0, 12))
        ttk.Label(cabecalho, text="Solicitar acesso", style="Titulo.TLabel").pack(
            side="left", anchor="s", pady=(0, 6)
        )
        ttk.Label(
            frame,
            text="A conta só poderá entrar depois de aprovada por um administrador.",
            style="Dica.TLabel",
            wraplength=330,
        ).pack(anchor="w", pady=(2, 14))

        self.var_user = tk.StringVar()
        self.var_pass = tk.StringVar()
        self.var_conf = tk.StringVar()
        self.var_nivel = tk.StringVar(value=NIVEIS_SOLICITAVEIS[0])

        ttk.Label(frame, text=f"{S['usuario']}  Usuário", style="Sessao.TLabel").pack(anchor="w")
        entry_user = ttk.Entry(frame, textvariable=self.var_user, font=tema.F_CAMPO)
        entry_user.pack(fill="x", pady=(4, 10), ipady=3)
        entry_user.focus_set()

        ttk.Label(frame, text=f"{S['senha']}  Senha", style="Sessao.TLabel").pack(anchor="w")
        ttk.Entry(frame, textvariable=self.var_pass, show="•", font=tema.F_CAMPO).pack(
            fill="x", pady=(4, 10), ipady=3
        )

        ttk.Label(frame, text=f"{S['senha']}  Confirmar senha", style="Sessao.TLabel").pack(
            anchor="w"
        )
        entry_conf = ttk.Entry(frame, textvariable=self.var_conf, show="•", font=tema.F_CAMPO)
        entry_conf.pack(fill="x", pady=(4, 10), ipady=3)
        entry_conf.bind("<Return>", lambda _e: self.criar_conta())

        ttk.Label(frame, text=f"{S['usuarios']}  Nível solicitado", style="Sessao.TLabel").pack(
            anchor="w"
        )
        ttk.Combobox(
            frame,
            textvariable=self.var_nivel,
            values=NIVEIS_SOLICITAVEIS,
            state="readonly",
            font=tema.F_CAMPO,
        ).pack(fill="x", pady=(4, 18))

        botoes = ttk.Frame(frame)
        botoes.pack(fill="x")
        ttk.Button(
            botoes, text=f"{S['salvar']}  Solicitar acesso", style="Verde.TButton",
            command=self.criar_conta,
        ).pack(side="left", expand=True, fill="x", padx=(0, 4))
        ttk.Button(botoes, text="Cancelar", command=self.destroy).pack(
            side="left", expand=True, fill="x", padx=(4, 0)
        )

        centralizar(self)  # Tamanho calculado pelo conteúdo: nada fica cortado

    def criar_conta(self):
        """Valida os campos e grava a nova conta com status PENDENTE."""
        user = self.var_user.get().strip()
        senha = self.var_pass.get()
        confirmacao = self.var_conf.get()

        if not user or not senha:
            dialogos.aviso("Atenção", "Preencha usuário e senha.", parent=self, codigo="E105")
            return
        if user.casefold() == "visitante":
            dialogos.aviso(
                "Atenção", "Esse nome de usuário é reservado pelo sistema.", parent=self,
                codigo="E108",
            )
            return
        if len(senha) < TAMANHO_MIN_SENHA:
            dialogos.aviso(
                "Atenção",
                f"A senha deve ter pelo menos {TAMANHO_MIN_SENHA} caracteres.",
                parent=self,
                codigo="E107",
            )
            return
        if senha != confirmacao:
            dialogos.aviso("Atenção", "As senhas não conferem.", parent=self, codigo="E106")
            self.var_conf.set("")
            return

        try:
            with self.con:
                self.con.execute(
                    """INSERT INTO usuarios (username, senha_hash, nivel, status, criado_em)
                       VALUES (?, ?, ?, ?, ?)""",
                    (
                        user,
                        hash_senha(senha),
                        NIVEIS_POR_NOME[self.var_nivel.get()],
                        STATUS_PENDENTE,
                        agora_iso(),
                    ),
                )
        except sqlite3.IntegrityError:
            dialogos.erro("Erro", "Esse nome de usuário já existe.", parent=self, codigo="E104")
            return

        dialogos.info(
            "Solicitação enviada",
            f"Conta '{user}' criada com sucesso!\n\n"
            "Agora é preciso aguardar a aprovação de um administrador para entrar.",
            parent=self,
        )
        self.usuario_criado = user
        self.destroy()
