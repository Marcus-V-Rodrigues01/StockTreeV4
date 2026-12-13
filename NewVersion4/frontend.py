"""
Módulo de interface gráfica (frontend.py)
Contém a janela principal do sistema de estoque, formulários, tabela de consulta,
abas de Busca inteligente e Filtros (nome, descrição, local, saldo e foto),
controle visual de permissões e janelas auxiliares (Histórico, Removidos, Usuários e Como usar).
Trocar de usuário encerra o programa e abre de novo (nada do usuário anterior fica aberto).
A aparência (cores, fontes e símbolos) fica centralizada em tema.py.

Autores: Marcus Rodrigues e Caio Vinicius Santana
"""

import sqlite3
import tkinter as tk
from datetime import datetime, timedelta
from tkinter import font as tkfont
from tkinter import ttk

import busca
import dialogos
import imagens
import main as banco
import planilhas
import tema
from janela_config import abrir_configuracoes, carimbo, pasta_backups
import requisitos
from janela_ajuda import JanelaAjuda, JanelaRequisitos
from janela_importacao import JanelaImportacao
from janela_produto import JanelaProduto
from login import TelaLogin
from main import (
    NIVEIS,
    NIVEIS_POR_NOME,
    STATUS_APROVADO,
    STATUS_PENDENTE,
    STATUS_REJEITADO,
    agora_iso,
    conectar,
    hash_senha,
)
from tema import SIMBOLOS as S

# Tamanho padrão da janela principal
LARGURA, ALTURA = 1200, 820  # Mais alta que a v3: sobra espaço para a foto da prévia
FORA_DA_TELA = f"{LARGURA}x{ALTURA}+-3000+-3000"
LARGURA_PREVIA = 300            # Largura do painel "Produto selecionado"
LARGURA_FOTO_PREVIA = LARGURA_PREVIA - 34   # Largura máxima da foto (painel menos margens)
LADO_PREVIA = 150               # Altura do quadro "Sem imagem"
ALTURA_MIN_FOTO = 90            # A foto nunca fica menor que isso
ALTURA_MAX_FOTO = 420           # Nem maior que isso, mesmo em tela grande
LINHAS_DESCRICAO_RESERVADAS = 3  # Linhas da descrição que a foto nunca cobre
LIMITE_DESCRICAO_PREVIA = 320   # Caracteres da descrição mostrados na prévia

# Opções dos filtros do Histórico
TODOS_RESPONSAVEIS = "Todos"
OPCOES_TIPO = ("Todos", "Entrada", "Saída")
OPCOES_STATUS = ("Todos", "Ativo", "Removido")


def ler_data(texto: str):
    """'13/12/2026', '13/12/26' ou '13/12' (ano atual) -> '2026-12-13'. Vazio -> ''. Inválida -> None."""
    texto = texto.strip()
    if not texto:
        return ""
    for formato in ("%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(texto, formato).strftime("%Y-%m-%d")
        except ValueError:
            pass
    try:
        return datetime.strptime(f"{texto}/{datetime.now().year}", "%d/%m/%Y").strftime("%Y-%m-%d")
    except ValueError:
        return None


def ler_hora(texto: str):
    """'8', '08:30' ou '8h30' -> '08:30'. Vazio -> ''. Inválida -> None."""
    texto = texto.strip().lower().replace("h", ":").rstrip(":")
    if not texto:
        return ""
    for formato in ("%H:%M", "%H"):
        try:
            return datetime.strptime(texto, formato).strftime("%H:%M")
        except ValueError:
            pass
    return None


# Opções da aba "Filtros" (a primeira de cada lista significa "não filtrar")
TODOS_LOCAIS = "Todos os locais"
OPCOES_SALDO = ("Todos", "Com estoque", "Abaixo do mínimo", "Sem estoque")
OPCOES_FOTO = ("Todos", "Com foto", "Sem foto")


class App(tk.Tk):
    """Janela principal do Sistema de Controle de Estoque."""

    def __init__(self):
        super().__init__()
        tema.aplicar_tema(self)  # Cores, fontes e remoção do ícone padrão do Tk
        self.geometry(FORA_DA_TELA)  # Fica escondida até o login terminar
        self.protocol("WM_DELETE_WINDOW", self.fechar)

        self.con = conectar()

        # Dados da sessão do usuário autenticado
        self.usuario_atual = None
        self.nivel_atual = 1

        # Variáveis reativas vinculadas aos campos da interface
        self.total = tk.StringVar()
        self.busca = tk.StringVar()
        self.info_sessao = tk.StringVar()
        self.prev_foto = None  # Imagem exibida na prévia (o Tk precisa da referência)
        self.janelas = {}  # Janelas secundárias abertas: chave -> Toplevel
        self.reiniciar = False  # True ao "Trocar usuário": main.py abre o programa de novo

        # Campos da aba "Filtros" (combinam entre si e com a busca inteligente)
        self.f_nome = tk.StringVar()
        self.f_descricao = tk.StringVar()
        self.f_local = tk.StringVar(value=TODOS_LOCAIS)
        self.f_saldo = tk.StringVar(value=OPCOES_SALDO[0])
        self.f_foto = tk.StringVar(value=OPCOES_FOTO[0])
        self.recarregar_historico = None  # Função de recarga do histórico, se aberto

        # Valores exibidos nos cartões de resumo
        self.card_produtos = tk.StringVar(value="0")
        self.card_itens = tk.StringVar(value="0")
        self.card_zerados = tk.StringVar(value="0")
        self.card_exibindo = tk.StringVar(value="0")

        # Monta todos os componentes da tela e ativa o filtro dinâmico da busca
        self.montar_tela()
        for variavel in (self.busca, self.f_nome, self.f_descricao, self.f_local, self.f_saldo,
                         self.f_foto):
            variavel.trace_add("write", lambda *_: self.atualizar_tabela())

        # Desloca a janela principal para fora da área visível enquanto o login ocorre
        self.geometry(FORA_DA_TELA)
        self.update_idletasks()

        # Avisa se o banco foi criado do zero ou movido para a pasta 'banco'
        if banco.aviso_banco:
            dialogos.info("Banco de dados", banco.aviso_banco, parent=self)

        # Se o usuário fechar o login sem entrar, encerra o programa
        if not self.realizar_login():
            self.fechar()
            return

        self.centralizar_janela()
        self.atualizar_tabela()
        self.avisar_bibliotecas()
        self.avisar_pendentes()

    # =========================================================================
    # CONTROLE DE JANELA E SESSÃO
    # =========================================================================

    def centralizar_janela(self):
        """Posiciona a janela principal no centro da tela do computador."""
        largura = min(LARGURA, self.winfo_screenwidth() - 40)
        altura = min(ALTURA, self.winfo_screenheight() - 80)
        x = (self.winfo_screenwidth() // 2) - (largura // 2)
        y = max(0, (self.winfo_screenheight() // 2) - (altura // 2) - 20)
        self.geometry(f"{largura}x{altura}+{x}+{y}")
        self.lift()
        self.focus_force()

    def realizar_login(self) -> bool:
        """Abre a janela modal de login e aplica as permissões do usuário retornado."""
        login = TelaLogin(self, self.con)
        self.wait_window(login)
        if not login.usuario_logado:
            return False

        self.usuario_atual, self.nivel_atual = login.usuario_logado
        self.aplicar_permissoes()
        return True

    def trocar_usuario(self):
        """
        Encerra o programa e abre de novo, já na tela de login (feito por main.py).
        Rodar do zero garante que nenhuma janela, conexão ou dado do usuário anterior
        continue aberto.
        """
        self.reiniciar = True
        self.fechar()
        if not getattr(self, "fechado", False):  # Preferiu voltar (alterações não salvas)
            self.reiniciar = False

    def abrir_como_usar(self):
        """Abre o guia 'Como usar' (texto do arquivo COMO_USAR.md)."""
        if self.janela_aberta("ajuda"):
            return
        self.registrar_janela("ajuda", JanelaAjuda(self, ao_reiniciar=self.trocar_usuario))

    def avisar_bibliotecas(self):
        """Ao entrar, avisa se falta o Pillow (sem ele as fotos ficam limitadas)."""
        if "pillow" not in requisitos.faltando():
            return
        if dialogos.confirmar(
            "Fotos limitadas",
            "A biblioteca Pillow não está instalada neste Python.\n\n"
            "Sem ela as fotos só aceitam PNG e GIF, e não dá para colar uma imagem copiada "
            "do navegador.\n\nAbrir “Bibliotecas e recursos” para instalar agora?",
            parent=self, sim="Abrir", nao="Agora não",
        ):
            JanelaRequisitos(self, ao_reiniciar=self.trocar_usuario)

    def fechar(self):
        """Fecha todas as janelas abertas, a conexão com o banco e encerra o programa."""
        if not self.fechar_janelas():
            return
        if getattr(self, "con", None) is not None:
            self.con.close()
            self.con = None
        self.destroy()
        self.fechado = True

    # =========================================================================
    # JANELAS SECUNDÁRIAS ABERTAS (fechadas junto com a principal)
    # =========================================================================

    def registrar_janela(self, chave: str, janela: tk.Toplevel):
        """Guarda a janela na lista de abertas; ela sai da lista sozinha ao ser fechada."""
        self.janelas[chave] = janela
        janela.bind(
            "<Destroy>",
            lambda e: e.widget is janela and self.janelas.pop(chave, None),
            add="+",
        )

    def janela_aberta(self, chave: str) -> bool:
        """Se a janela já está aberta, traz para a frente e devolve True (evita duplicatas)."""
        janela = self.janelas.get(chave)
        if janela is not None and janela.winfo_exists():
            janela.deiconify()
            janela.lift()
            janela.focus_force()
            return True
        return False

    def nova_janela(self, chave: str, titulo: str, geometria: str):
        """Cria uma janela secundária registrada, ou devolve None se ela já estava aberta."""
        if self.janela_aberta(chave):
            return None
        janela = tk.Toplevel(self)
        janela.title(titulo)
        janela.geometry(geometria)
        janela.transient(self)  # Minimiza e fica junto da janela principal
        self.registrar_janela(chave, janela)
        return janela

    def fechar_janelas(self) -> bool:
        """
        Fecha todas as janelas secundárias (histórico, usuários, detalhes de produto...).
        Se alguma janela de produto tiver alterações não salvas, pergunta antes.
        Devolve False se o usuário preferir voltar.
        """
        abertas = [j for j in self.winfo_children() if isinstance(j, tk.Toplevel) and j.winfo_exists()]
        pendentes = [j for j in abertas if isinstance(j, JanelaProduto) and j.houve_alteracao()]
        if pendentes and not dialogos.confirmar(
            "Alterações não salvas",
            "Há uma janela de produto com alterações que não foram salvas.\n\n"
            "Fechar todas as janelas mesmo assim?",
            parent=self,
            perigo=True,
            sim="Fechar tudo",
            nao="Voltar",
        ):
            pendentes[0].lift()
            return False
        for janela in abertas:
            if janela.winfo_exists():
                janela.destroy()
        self.janelas.clear()
        self.recarregar_historico = None
        return True

    def contar_pendentes(self) -> int:
        """Quantidade de contas aguardando aprovação de um administrador."""
        return self.con.execute(
            "SELECT COUNT(*) FROM usuarios WHERE status = ?", (STATUS_PENDENTE,)
        ).fetchone()[0]

    def atualizar_aviso_pendentes(self):
        """Mostra no botão 'Usuários' quantas solicitações estão pendentes."""
        qtd = self.contar_pendentes() if self.nivel_atual >= 4 else 0
        texto = f"{S['usuarios']}  Usuários"
        if qtd:
            texto += f"  ({qtd} pendente{'s' if qtd > 1 else ''})"
        self.btn_usuarios.configure(
            text=texto, style="Verde.TButton" if qtd else "Azul.TButton"
        )

    def avisar_pendentes(self):
        """Ao entrar, avisa o administrador se há contas esperando aprovação."""
        if self.nivel_atual < 4:
            return
        qtd = self.contar_pendentes()
        if qtd and dialogos.confirmar(
            "Solicitações de acesso",
            f"Há {qtd} conta(s) aguardando aprovação.\n\n"
            "Deseja abrir o gerenciamento de usuários agora?",
            parent=self,
        ):
            self.abrir_usuarios()

    # =========================================================================
    # CONSTRUÇÃO DA INTERFACE E PERMISSÕES
    # =========================================================================

    def montar_tela(self):
        """
        Organiza a tela principal em blocos:
        cabeçalho → cartões de resumo → busca → (tabela | painel do produto) → rodapé.
        """
        self.title("StokTree — Controle de Estoque")
        self.minsize(1140, 640)  # Cabe a barra de botões inteira

        # --- 1. Cabeçalho: título, sessão e ações de conta ---
        topo = ttk.Frame(self, padding=(22, 16, 22, 6))
        topo.pack(fill="x")

        # Marca StokTree: árvore + nome (com texto de reserva se faltar a pasta assets)
        tema.logo(topo, "emblema_56", S["logo"], "Logo.TLabel").pack(side="left", padx=(0, 12))
        bloco_titulo = ttk.Frame(topo)
        bloco_titulo.pack(side="left")
        tema.logo(bloco_titulo, "nome_30", "StokTree", "Titulo.TLabel").pack(anchor="w")
        ttk.Label(bloco_titulo, textvariable=self.info_sessao, style="Sessao.TLabel").pack(
            anchor="w", pady=(4, 0)
        )

        # Lado direito: botões de conta e, embaixo, a assinatura dos autores
        lado_direito = ttk.Frame(topo)
        lado_direito.pack(side="right", anchor="n")
        botoes_conta = ttk.Frame(lado_direito)
        botoes_conta.pack(anchor="e")
        ttk.Button(botoes_conta, text=f"{S['fechar']}  Sair", command=self.fechar).pack(side="right")
        ttk.Button(
            botoes_conta, text=f"{S['trocar']}  Trocar usuário", command=self.trocar_usuario
        ).pack(side="right", padx=(0, 8))
        ttk.Button(
            botoes_conta, text=f"{S['ajuda']}  Como usar", style="Verde.TButton",
            command=self.abrir_como_usar,
        ).pack(side="right", padx=(0, 8))
        self.btn_usuarios = ttk.Button(
            botoes_conta, text=f"{S['usuarios']}  Usuários", style="Azul.TButton",
            command=self.abrir_usuarios,
        )
        self.btn_usuarios.pack(side="right", padx=8)
        self.btn_config = ttk.Button(
            botoes_conta, text=f"{S['config']}  Configurações",
            command=lambda: abrir_configuracoes(self),
        )
        self.btn_config.pack(side="right", padx=(0, 8))
        ttk.Label(lado_direito, text=tema.ASSINATURA, style="Assinatura.TLabel").pack(
            anchor="e", pady=(6, 0)
        )

        # --- 2. Cartões de resumo (cada um com uma faixa colorida à esquerda) ---
        cartoes = ttk.Frame(self, padding=(22, 10, 22, 4))
        cartoes.pack(fill="x")
        dados_cartoes = [
            ("PRODUTOS CADASTRADOS", self.card_produtos, "CartaoAzul.TLabel", tema.AZUL),
            ("ITENS EM ESTOQUE", self.card_itens, "CartaoVerde.TLabel", tema.VERDE),
            ("SEM ESTOQUE", self.card_zerados, "CartaoAlerta.TLabel", tema.ALERTA),
            ("EXIBINDO NA TABELA", self.card_exibindo, "CartaoTexto.TLabel", tema.BORDA),
        ]
        for col, (rotulo, var, estilo, cor) in enumerate(dados_cartoes):
            cartoes.columnconfigure(col, weight=1, uniform="cartao")
            cartao = ttk.Frame(cartoes, style="Cartao.TFrame")
            cartao.grid(row=0, column=col, sticky="nsew", padx=(0 if col == 0 else 12, 0))
            tk.Frame(cartao, bg=cor, width=4).pack(side="left", fill="y")
            miolo = ttk.Frame(cartao, style="Painel.TFrame", padding=(14, 10))
            miolo.pack(side="left", fill="both", expand=True)
            ttk.Label(miolo, text=rotulo, style="CartaoRotulo.TLabel").pack(anchor="w")
            ttk.Label(miolo, textvariable=var, style=estilo).pack(anchor="w")

        # --- 3. Abas: "Busca inteligente" e "Filtros" (as duas valem ao mesmo tempo) ---
        self.abas_consulta = ttk.Notebook(self)
        self.abas_consulta.pack(fill="x", padx=22, pady=(10, 0))
        area_busca = ttk.Frame(self.abas_consulta, padding=(10, 8, 10, 6))
        self.aba_filtros = ttk.Frame(self.abas_consulta, padding=(10, 8, 10, 6))
        self.abas_consulta.add(area_busca, text=f"{S['busca']}  Busca inteligente")
        self.abas_consulta.add(self.aba_filtros, text=f"{S['filtro']}  Filtros")
        self.montar_filtros(self.aba_filtros)

        self.caixa_busca = ttk.Frame(area_busca, style="Busca.TFrame", padding=(14, 4))
        self.caixa_busca.pack(fill="x")
        ttk.Label(self.caixa_busca, text=S["busca"], style="BuscaIcone.TLabel").pack(side="left")
        self.campo_busca = ttk.Entry(
            self.caixa_busca, textvariable=self.busca, style="Busca.TEntry", font=tema.F_BUSCA
        )
        self.campo_busca.pack(side="left", fill="x", expand=True, padx=10, ipady=5)
        ttk.Button(
            self.caixa_busca, text=S["fechar"], style="Icone.TButton", command=self.limpar_busca
        ).pack(side="left")
        ttk.Label(
            area_busca,
            text=(
                "Busca inteligente: ignora acentos e maiúsculas, entende plural, sinônimos e "
                "erros de digitação (≈)  ·  Ctrl+F buscar  ·  Esc limpar"
            ),
            style="Dica.TLabel",
        ).pack(anchor="w", pady=(4, 0))

        # A borda da busca fica azul enquanto o campo está em foco
        self.campo_busca.bind(
            "<FocusIn>", lambda _e: self.caixa_busca.configure(style="BuscaFoco.TFrame")
        )
        self.campo_busca.bind(
            "<FocusOut>", lambda _e: self.caixa_busca.configure(style="Busca.TFrame")
        )
        # Atalhos: Esc limpa a busca e Ctrl+F foca no campo de pesquisa
        self.campo_busca.bind("<Escape>", lambda _e: self.limpar_busca())
        self.bind("<Control-f>", lambda _e: self.focar_busca())

        # --- 4. Barra de ações sobre o produto selecionado ---
        acoes = ttk.Frame(self, padding=(22, 12, 22, 0))
        acoes.pack(fill="x")
        self.btn_novo = ttk.Button(
            acoes, text=f"{S['novo']}  Novo produto", style="Verde.TButton", command=self.novo_produto
        )
        self.btn_novo.pack(side="left")
        self.btn_detalhes = ttk.Button(
            acoes, text=f"{S['editar']}  Editar / detalhes", style="Azul.TButton",
            command=self.abrir_detalhes,
        )
        self.btn_detalhes.pack(side="left", padx=(8, 0))
        ttk.Separator(acoes, orient="vertical").pack(side="left", fill="y", padx=12)
        self.btn_entrada = ttk.Button(
            acoes, text=f"{S['entrada']}  Entrada", command=lambda: self.movimentar("ENTRADA")
        )
        self.btn_entrada.pack(side="left")
        self.btn_saida = ttk.Button(
            acoes, text=f"{S['saida']}  Saída", command=lambda: self.movimentar("SAIDA")
        )
        self.btn_saida.pack(side="left", padx=(8, 0))
        ttk.Separator(acoes, orient="vertical").pack(side="left", fill="y", padx=12)
        self.btn_historico = ttk.Button(
            acoes, text=f"{S['historico']}  Histórico", command=self.abrir_historico
        )
        self.btn_historico.pack(side="left")
        self.btn_removidos = ttk.Button(
            acoes, text=f"{S['removidos']}  Itens removidos", command=self.abrir_removidos
        )
        self.btn_removidos.pack(side="left", padx=(8, 0))
        self.btn_remover = ttk.Button(
            acoes, text=f"{S['remover']}  Remover", style="Perigo.TButton", command=self.remover
        )
        self.btn_remover.pack(side="right")

        # --- 5. Rodapé (empacotado antes do corpo para nunca sumir ao redimensionar) ---
        rodape = ttk.Frame(self, padding=(22, 4, 22, 10))
        rodape.pack(side="bottom", fill="x")
        ttk.Label(rodape, textvariable=self.total, style="Rodape.TLabel").pack(side="left")
        ttk.Label(
            rodape,
            text=f"Banco: {banco.caminho_banco}",
            style="Rodape.TLabel",
        ).pack(side="right")

        # --- 6. Corpo: tabela à esquerda e prévia do produto à direita ---
        corpo = ttk.Frame(self, padding=(22, 12, 22, 0))
        corpo.pack(fill="both", expand=True)

        lateral = ttk.Frame(corpo, style="Painel.TFrame", padding=16, width=LARGURA_PREVIA)
        lateral.pack(side="right", fill="y", padx=(14, 0))
        lateral.pack_propagate(False)  # Largura fixa; o conteúdo se ajusta dentro
        self.lateral = lateral
        self.altura_lateral = 0
        self.montar_previa(lateral)
        # Janela maior ou menor: a foto da prévia é refeita no novo tamanho
        lateral.bind("<Configure>", self.ao_redimensionar_previa)

        frame_tabela = ttk.Frame(corpo, style="Cartao.TFrame", padding=1)
        frame_tabela.pack(side="left", fill="both", expand=True)

        self.tabela = ttk.Treeview(
            frame_tabela,
            columns=("nome", "descricao", "local", "quantidade", "foto"),
            show="headings",
            selectmode="browse",
        )
        self.tabela.heading("nome", text="Nome", anchor="w")
        self.tabela.heading("descricao", text="Descrição", anchor="w")
        self.tabela.heading("local", text="Local", anchor="w")
        self.tabela.heading("quantidade", text="Saldo")
        self.tabela.heading("foto", text="Foto")

        self.tabela.column("nome", width=190, minwidth=120)
        self.tabela.column("descricao", width=250, minwidth=120)
        self.tabela.column("local", width=140, minwidth=100)
        self.tabela.column("quantidade", width=80, anchor="center", stretch=False)
        self.tabela.column("foto", width=52, anchor="center", stretch=False)

        tema.configurar_zebra(self.tabela)
        self.tabela.tag_configure("zerado", foreground=tema.ALERTA)
        self.tabela.tag_configure("aproximado", foreground=tema.AZUL_CLARO)

        scroll = ttk.Scrollbar(frame_tabela, orient="vertical", command=self.tabela.yview)
        self.tabela.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.tabela.pack(side="left", fill="both", expand=True)

        self.tabela.bind("<<TreeviewSelect>>", self.selecionar)
        # Duplo clique ou Enter abrem a janela de detalhes (descrição completa e imagem)
        self.tabela.bind("<Double-1>", self.duplo_clique)
        self.tabela.bind("<Return>", lambda _e: self.abrir_detalhes())

    def montar_filtros(self, aba: ttk.Frame):
        """Aba "Filtros": nome, descrição, local, situação do saldo e foto."""
        fonte = tema.F_NORMAL
        campos = [
            ("Nome contém", ttk.Entry(aba, textvariable=self.f_nome, font=fonte, width=14)),
            ("Descrição contém", ttk.Entry(aba, textvariable=self.f_descricao, font=fonte, width=14)),
            ("Local", ttk.Combobox(aba, textvariable=self.f_local, state="readonly", width=18,
                                   font=fonte, values=[TODOS_LOCAIS])),
            ("Situação do saldo", ttk.Combobox(aba, textvariable=self.f_saldo, state="readonly",
                                               width=16, font=fonte, values=OPCOES_SALDO)),
            ("Foto", ttk.Combobox(aba, textvariable=self.f_foto, state="readonly", width=9,
                                  font=fonte, values=OPCOES_FOTO)),
        ]
        aba.columnconfigure((0, 1), weight=1)  # Os campos de texto crescem com a janela
        for coluna, (rotulo, campo) in enumerate(campos):
            ttk.Label(aba, text=rotulo, style="Sessao.TLabel").grid(
                row=0, column=coluna, sticky="w", padx=(0, 10)
            )
            campo.grid(row=1, column=coluna, sticky="ew", padx=(0, 10), ipady=2)
        self.combo_local = campos[2][1]
        ttk.Button(aba, text=f"{S['fechar']}  Limpar filtros", command=self.limpar_filtros).grid(
            row=1, column=len(campos), sticky="w"
        )
        ttk.Label(
            aba,
            text="Os filtros combinam entre si e com a Busca inteligente. "
                 "“Abaixo do mínimo” = saldo menor que a quantidade mínima.",
            style="Dica.TLabel",
        ).grid(row=2, column=0, columnspan=len(campos) + 1, sticky="w", pady=(4, 0))

    def filtros_ativos(self) -> int:
        """Quantos filtros estão em uso (aparece no nome da aba)."""
        return sum((
            bool(self.f_nome.get().strip()),
            bool(self.f_descricao.get().strip()),
            self.f_local.get() != TODOS_LOCAIS,
            self.f_saldo.get() != OPCOES_SALDO[0],
            self.f_foto.get() != OPCOES_FOTO[0],
        ))

    def passa_nos_filtros(self, nome, descricao, local, qtd, minimo, tem_foto) -> bool:
        """Confere um produto contra a aba Filtros (todas as condições precisam valer)."""
        texto_nome = busca.normalizar(self.f_nome.get().strip())
        texto_desc = busca.normalizar(self.f_descricao.get().strip())
        saldo, foto = self.f_saldo.get(), self.f_foto.get()
        if texto_nome and texto_nome not in busca.normalizar(nome):
            return False
        if texto_desc and texto_desc not in busca.normalizar(descricao):
            return False
        if self.f_local.get() != TODOS_LOCAIS and local != self.f_local.get():
            return False
        if saldo == "Com estoque" and qtd == 0:
            return False
        if saldo == "Abaixo do mínimo" and not qtd < minimo:
            return False
        if saldo == "Sem estoque" and qtd != 0:
            return False
        if foto == "Com foto" and not tem_foto:
            return False
        if foto == "Sem foto" and tem_foto:
            return False
        return True

    def limpar_filtros(self):
        """Volta todos os campos da aba Filtros ao padrão (sem filtro)."""
        self.f_nome.set("")
        self.f_descricao.set("")
        self.f_local.set(TODOS_LOCAIS)
        self.f_saldo.set(OPCOES_SALDO[0])
        self.f_foto.set(OPCOES_FOTO[0])

    def focar_busca(self):
        """Ctrl+F: abre a aba de busca e coloca o cursor no campo."""
        self.abas_consulta.select(0)
        self.campo_busca.focus_set()

    def montar_previa(self, lateral: ttk.Frame):
        """Painel da direita: mostra imagem, nome, local, saldo e descrição do item selecionado."""
        self.prev_titulo = ttk.Label(lateral, text="Produto selecionado", style="Secao.TLabel")
        self.prev_titulo.pack(anchor="w")
        # Empacotada antes do resto para nunca ser cortada quando a janela é baixa
        self.prev_dica = ttk.Label(
            lateral, text="Duplo clique na tabela abre os detalhes", style="PainelDica.TLabel"
        )
        self.prev_dica.pack(side="bottom", anchor="w")
        # Moldura da foto: com foto, fica do tamanho exato da imagem; sem foto, quadro fixo
        self.prev_moldura = tk.Frame(
            lateral, bg=tema.CAMPO, width=LARGURA_FOTO_PREVIA, height=LADO_PREVIA,
            highlightthickness=1, highlightbackground=tema.BORDA,
        )
        self.prev_moldura.pack(pady=(8, 10))
        self.prev_imagem = tk.Label(
            self.prev_moldura, bg=tema.CAMPO, fg=tema.TEXTO_SUAVE, font=tema.F_PEQUENA,
            justify="center", wraplength=LARGURA_PREVIA - 60, borderwidth=0, padx=0, pady=0,
        )
        self.prev_imagem.pack(fill="both", expand=True)

        largura_texto = LARGURA_PREVIA - 34
        self.prev_nome = ttk.Label(lateral, style="PreviaNome.TLabel", wraplength=largura_texto)
        self.prev_nome.pack(anchor="w")
        self.prev_local = ttk.Label(lateral, style="PainelAzul.TLabel", wraplength=largura_texto)
        self.prev_local.pack(anchor="w", pady=(2, 0))
        self.prev_saldo = ttk.Label(lateral, style="PreviaSaldo.TLabel", wraplength=largura_texto)
        self.prev_saldo.pack(anchor="w", pady=(2, 0))

        self.prev_separador = ttk.Separator(lateral)
        self.prev_separador.pack(fill="x", pady=10)
        self.prev_descricao = ttk.Label(
            lateral, style="Painel.TLabel", wraplength=largura_texto, justify="left"
        )
        self.prev_descricao.pack(anchor="w", fill="x")
        self.mostrar_previa()

    def mostrar_previa(self):
        """Atualiza a prévia com o item selecionado (ou mostra a instrução se não houver)."""
        selecionado = self.tabela.selection() if hasattr(self, "tabela") else ()
        linha = None
        if selecionado:
            linha = self.con.execute(
                """SELECT nome, descricao, local, quantidade, quantidade_minima
                   FROM itens WHERE id = ?""",
                (int(selecionado[0]),),
            ).fetchone()
        if not linha:
            self.prev_foto = None
            self.moldura_sem_foto(f"{S['arquivo']}\n\nSelecione um produto na tabela")
            for rotulo in (self.prev_nome, self.prev_local, self.prev_saldo, self.prev_descricao):
                rotulo.configure(text="")
            return

        nome, descricao, local, qtd, minimo = linha
        # 1º os textos (a foto usa o espaço que sobrar depois deles)
        self.prev_nome.configure(text=nome)
        self.prev_local.configure(text=f"Local: {local}")
        if qtd == 0:
            situacao, cor = "  (sem estoque)", tema.ALERTA
        elif qtd < minimo:
            situacao, cor = "  (abaixo do mínimo)", tema.AMARELO
        else:
            situacao, cor = "", tema.VERDE_CLARO
        minimo_txt = f"   ·   Mínimo: {minimo}" if minimo else ""
        self.prev_saldo.configure(text=f"Saldo: {qtd}{minimo_txt}{situacao}", foreground=cor)
        texto = descricao.strip() or "Sem descrição."
        if len(texto) > LIMITE_DESCRICAO_PREVIA:
            texto = texto[:LIMITE_DESCRICAO_PREVIA].rstrip() + "…"
        self.prev_descricao.configure(text=texto)

        # 2º a foto, do tamanho exato que cabe no painel
        imagem = imagens.ler(self.con, int(selecionado[0]))
        self.prev_foto = (
            imagens.foto_tk(*imagem, LARGURA_FOTO_PREVIA, self, self.altura_foto_previa())
            if imagem else None
        )
        if self.prev_foto is not None:
            # Moldura do tamanho exato da foto (sem faixas vazias em volta)
            self.prev_moldura.pack_propagate(True)
            self.prev_moldura.configure(width=0, height=0)
            self.prev_imagem.configure(image=self.prev_foto, text="")
        else:
            self.moldura_sem_foto(f"{S['arquivo']}\n\nSem imagem")

    def moldura_sem_foto(self, texto: str):
        """Quadro de tamanho fixo com um aviso no lugar da foto."""
        self.prev_moldura.pack_propagate(False)
        self.prev_moldura.configure(width=LARGURA_FOTO_PREVIA, height=LADO_PREVIA)
        self.prev_imagem.configure(image="", text=texto)

    def altura_foto_previa(self) -> int:
        """Altura máxima da foto: a altura do painel menos a dos textos já preenchidos."""
        self.lateral.update_idletasks()
        altura_linha = tkfont.Font(root=self, font=tema.F_NORMAL).metrics("linespace")
        textos = sum(w.winfo_reqheight() for w in (
            self.prev_titulo, self.prev_nome, self.prev_local, self.prev_saldo, self.prev_dica
        ))
        descricao = min(self.prev_descricao.winfo_reqheight(), LINHAS_DESCRICAO_RESERVADAS * altura_linha)
        margens = 32 + 18 + 4 + 22 + 4  # padding do painel, moldura, local/saldo, separador, borda
        sobra = self.lateral.winfo_height() - textos - descricao - margens
        return max(ALTURA_MIN_FOTO, min(ALTURA_MAX_FOTO, sobra))

    def ao_redimensionar_previa(self, evento):
        """Quando a altura do painel muda, refaz a foto (com uma pequena espera)."""
        if evento.widget is not self.lateral or evento.height == self.altura_lateral:
            return
        self.altura_lateral = evento.height
        if getattr(self, "_espera_previa", None):
            self.after_cancel(self._espera_previa)
        self._espera_previa = self.after(120, self.mostrar_previa)

    def aplicar_permissoes(self):
        """
        Habilita ou desabilita botões e campos de acordo com a hierarquia:
        1: Visitante | 2: Estudante | 3: Professor/Pesquisador | 4: Administrador
        """
        nivel = self.nivel_atual
        nome_nivel = NIVEIS[nivel]
        self.info_sessao.set(f"{S['sessao']}  {self.usuario_atual}   ·   {nome_nivel}")

        # Permissões a partir do nível 2 (Estudante ou superior)
        estado_estudante = "normal" if nivel >= 2 else "disabled"
        for botao in (self.btn_novo, self.btn_entrada, self.btn_saida):
            botao.configure(state=estado_estudante)
        # Visitante também abre a janela, mas só para ver os detalhes
        self.btn_detalhes.configure(
            text=f"{S['editar']}  Editar / detalhes" if nivel >= 2 else f"{S['historico']}  Ver detalhes"
        )

        # Permissões a partir do nível 3 (Professor/Pesquisador ou superior)
        estado_professor = "normal" if nivel >= 3 else "disabled"
        self.btn_remover.configure(state=estado_professor)
        self.btn_historico.configure(state=estado_professor)
        self.btn_config.configure(state=estado_professor)

        # Permissões exclusivas do nível 4 (Administrador)
        estado_admin = "normal" if nivel >= 4 else "disabled"
        self.btn_removidos.configure(state=estado_admin)
        self.btn_usuarios.configure(state=estado_admin)
        self.atualizar_aviso_pendentes()

    # =========================================================================
    # OPERAÇÕES DE ESTOQUE (CONSULTA, CADASTRO, MOVIMENTAÇÃO E REMOÇÃO)
    # =========================================================================

    def atualizar_tabela(self):
        """Recarrega os itens do banco, aplica a busca inteligente e atualiza cartões e rodapé."""
        selecionado = self.tabela.selection()
        self.tabela.delete(*self.tabela.get_children())
        consulta = self.busca.get()

        todos = self.con.execute(
            """SELECT id, nome, descricao, local, quantidade, quantidade_minima FROM itens
               ORDER BY nome, descricao, local"""
        ).fetchall()
        itens = [linha[:5] for linha in todos]  # (id, nome, descricao, local, quantidade)
        com_imagem = imagens.ids_com_imagem(self.con)

        # 1º a aba Filtros, 2º a busca inteligente (que ordena por relevância)
        locais = sorted({linha[3] for linha in todos}, key=busca.normalizar)
        self.combo_local.configure(values=[TODOS_LOCAIS] + locais)
        qtd_filtros = self.filtros_ativos()
        filtrados = [
            linha[:5] for linha in todos
            if self.passa_nos_filtros(*linha[1:6], linha[0] in com_imagem)
        ] if qtd_filtros else itens
        resultados = busca.buscar(consulta, filtrados)
        self.abas_consulta.tab(
            self.aba_filtros,
            text=f"{S['filtro']}  Filtros ({qtd_filtros})" if qtd_filtros else f"{S['filtro']}  Filtros",
        )

        aproximados = total_filtrado = 0
        for posicao, ((id_, nome, descricao, local, qtd), _nota, aproximado) in enumerate(
            resultados
        ):
            tags = [tema.tag_zebra(posicao)]
            if qtd == 0:
                tags.append("zerado")
            if aproximado:
                aproximados += 1
                tags.append("aproximado")
                nome = f"≈ {nome}"  # Marca resultados achados por erro de digitação/sinônimo
            descricao_curta = " ".join(descricao.split())  # Várias linhas viram uma só na tabela
            foto = S["arquivo"] if id_ in com_imagem else ""
            self.tabela.insert(
                "", "end", iid=str(id_), values=(nome, descricao_curta, local, qtd, foto), tags=tags
            )
            total_filtrado += qtd

        # Cartões de resumo (sempre do estoque inteiro, exceto "Exibindo")
        registros, encontrados = len(itens), len(resultados)
        filtrando = bool(busca.palavras(consulta)) or qtd_filtros > 0
        self.card_produtos.set(str(registros))
        self.card_itens.set(str(sum(item[4] for item in itens)))
        self.card_zerados.set(str(sum(1 for item in itens if item[4] == 0)))
        self.card_exibindo.set(f"{encontrados} de {registros}" if filtrando else str(registros))

        # Rodapé conforme haja filtro ativo ou não
        if not filtrando:
            self.total.set(
                f"Produtos cadastrados: {registros}  ·  "
                f"Total de itens em estoque: {self.card_itens.get()}"
            )
        elif not resultados:
            sugestao = busca.sugerir(consulta, itens) if busca.palavras(consulta) else ""
            texto = "Nenhum produto encontrado."
            if sugestao:
                texto += f"  Você quis dizer: “{sugestao}”?"
            if qtd_filtros:
                texto += f"  ·  {qtd_filtros} filtro(s) ativo(s) na aba Filtros"
            self.total.set(texto)
        else:
            texto = f"{encontrados} de {registros} produtos encontrados"
            if aproximados:
                texto += f"  ·  ≈ {aproximados} por aproximação"
            if qtd_filtros:
                texto += f"  ·  {qtd_filtros} filtro(s) ativo(s)"
            self.total.set(f"{texto}  ·  saldo somado dos resultados: {total_filtrado}")

        # Mantém a seleção anterior caso o item continue visível na tabela
        if selecionado:
            if self.tabela.exists(selecionado[0]):
                self.tabela.selection_set(selecionado[0])
            else:
                self.limpar()

    def limpar_busca(self):
        """Limpa o campo de pesquisa e restaura a exibição completa da tabela."""
        self.busca.set("")

    def movimentar(self, tipo: str):
        """Registra uma ENTRADA ou SAIDA para o item selecionado e grava no histórico."""
        if self.nivel_atual < 2:
            return

        selecionado = self.tabela.selection()
        if not selecionado:
            dialogos.info(
                "Movimentação", "Selecione um produto na tabela para registrar a movimentação."
            )
            return

        item_id = int(selecionado[0])
        nome, saldo_atual = self.con.execute(
            "SELECT nome, quantidade FROM itens WHERE id = ?", (item_id,)
        ).fetchone()

        acao = "Entrada" if tipo == "ENTRADA" else "Saída"
        qtd_mov = dialogos.pedir_inteiro(
            f"Registrar {acao}",
            f"Produto: {nome}\nSaldo atual: {saldo_atual}\n\nQuantidade de {acao.lower()}:",
            parent=self,
            minimo=1,
        )
        if not qtd_mov:
            return

        # Impede que o estoque fique negativo em caso de saída
        if tipo == "SAIDA" and qtd_mov > saldo_atual:
            dialogos.erro(
                "Saldo Insuficiente",
                f"Não é possível dar saída de {qtd_mov} unidades.\nSaldo disponível: {saldo_atual}.",
                parent=self,
                codigo="E301",
            )
            return

        obs = ""  # Sem pergunta de observação: entrada e saída são registradas direto

        novo_saldo = saldo_atual + qtd_mov if tipo == "ENTRADA" else saldo_atual - qtd_mov
        agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        with self.con:
            self.con.execute(
                "UPDATE itens SET quantidade = ? WHERE id = ?", (novo_saldo, item_id)
            )
            self.con.execute(
                """INSERT INTO movimentacoes
                   (item_id, produto_nome, tipo, quantidade, observacao, usuario, data_hora)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (item_id, nome, tipo, qtd_mov, obs, self.usuario_atual, agora),
            )

        self.atualizar_tabela()
        self.mostrar_previa()
        self.atualizar_historico()

    def remover(self):
        """Remove o produto selecionado e salva um log de auditoria em 'itens_removidos'."""
        if self.nivel_atual < 3:
            return

        selecionado = self.tabela.selection()
        if not selecionado:
            dialogos.info("Remover", "Selecione um item na tabela.")
            return

        item_id = int(selecionado[0])
        nome, descricao, local, qtd = self.con.execute(
            "SELECT nome, descricao, local, quantidade FROM itens WHERE id = ?",
            (item_id,),
        ).fetchone()

        if dialogos.confirmar(
            "Remover",
            f"Remover o produto '{nome}'?\n\n"
            "O registro de auditoria e o histórico de movimentações serão mantidos.",
            parent=self,
            perigo=True,
            sim="Remover",
            nao="Cancelar",
        ):
            agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            with self.con:
                self.con.execute(
                    """INSERT INTO itens_removidos
                       (item_id_original, nome, descricao, local, quantidade_final, removido_por, data_hora)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (item_id, nome, descricao, local, qtd, self.usuario_atual, agora),
                )
                self.con.execute("DELETE FROM itens WHERE id = ?", (item_id,))
                imagens.remover(self.con, item_id)
            self.limpar()
            self.atualizar_tabela()
            self.atualizar_historico()  # O produto passa a aparecer como "Removido"

    def selecionar(self, _evento):
        """Ao clicar numa linha da tabela, mostra o produto na prévia da direita."""
        self.mostrar_previa()

    def duplo_clique(self, evento):
        """Abre os detalhes da linha clicada (ignora clique duplo no cabeçalho)."""
        linha = self.tabela.identify_row(evento.y)
        if linha:
            self.tabela.selection_set(linha)
            self.abrir_detalhes()

    def abrir_detalhes(self):
        """Janela com descrição completa e imagem (edição para Estudante ou superior)."""
        selecionado = self.tabela.selection()
        if not selecionado:
            dialogos.info("Detalhes", "Selecione um produto na tabela.", parent=self)
            return
        chave = f"produto-{selecionado[0]}"
        if self.janela_aberta(chave):
            return
        janela = JanelaProduto(
            self,
            self.con,
            int(selecionado[0]),
            self.usuario_atual,
            pode_editar=self.nivel_atual >= 2,
            ao_salvar=self.depois_de_editar,
        )
        self.registrar_janela(chave, janela)

    def novo_produto(self):
        """Abre a janela de cadastro de um produto novo (com saldo inicial)."""
        if self.nivel_atual < 2 or self.janela_aberta("produto-novo"):
            return
        janela = JanelaProduto(
            self, self.con, None, self.usuario_atual, pode_editar=True,
            ao_salvar=self.depois_de_editar,
        )
        self.registrar_janela("produto-novo", janela)

    def depois_de_editar(self, item_id: int):
        """Recarrega a tabela e seleciona o produto salvo na janela de detalhes."""
        self.atualizar_tabela()
        if self.tabela.exists(str(item_id)):
            self.tabela.selection_set(str(item_id))
            self.tabela.see(str(item_id))
        self.mostrar_previa()
        self.atualizar_historico()  # Um cadastro novo pode ter gerado a entrada inicial

    def limpar(self):
        """Tira a seleção da tabela e esvazia a prévia."""
        self.tabela.selection_remove(self.tabela.selection())
        self.mostrar_previa()

    # =========================================================================
    # JANELAS SECUNDÁRIAS (HISTÓRICO, AUDITORIA E GERENCIAMENTO DE USUÁRIOS)
    # =========================================================================

    def abrir_historico(self):
        """
        Janela com duas abas, para Professor/Pesquisador e Administrador:
          - Movimentações: todas as entradas e saídas de todos os produtos, numa lista só,
            com filtros por data, hora do dia, produto/observação, responsável, tipo e situação.
          - Estoque baixo: produtos com saldo MENOR que a quantidade mínima cadastrada.
        """
        if self.nivel_atual < 3:
            return
        janela = self.nova_janela("historico", "Histórico e Estoque Baixo", "1100x640")
        if janela is None:
            return  # Já estava aberta: foi trazida para a frente

        topo = ttk.Frame(janela, padding=(14, 12, 14, 6))
        topo.pack(fill="x")
        ttk.Label(
            topo, text=f"{S['historico']}  Histórico e estoque baixo",
            font=tema.F_SECAO, foreground=tema.AZUL_CLARO,
        ).pack(side="left")
        ttk.Button(topo, text="↻  Atualizar", command=lambda: carregar()).pack(side="right")
        if self.nivel_atual >= 4:  # Apagar o histórico é exclusivo do Administrador
            ttk.Button(
                topo, text=f"{S['remover']}  Limpar histórico", style="Perigo.TButton",
                command=lambda: self.limpar_historico(parent=janela),
            ).pack(side="right", padx=(0, 8))

        abas = ttk.Notebook(janela)
        abas.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        aba_mov = ttk.Frame(abas, padding=(0, 8, 0, 0))
        aba_baixo = ttk.Frame(abas, padding=(0, 8, 0, 0))
        abas.add(aba_mov, text="Movimentações")
        abas.add(aba_baixo, text="Estoque baixo")

        def criar_tabela(pai, colunas):
            """Cria uma tabela com barra de rolagem e linhas zebradas."""
            area = ttk.Frame(pai)
            area.pack(fill="both", expand=True)
            tree = ttk.Treeview(area, columns=[c[0] for c in colunas], show="headings")
            for coluna, titulo, largura, ancora in colunas:
                tree.heading(coluna, text=titulo)
                tree.column(coluna, width=largura, anchor=ancora)
            rolagem = ttk.Scrollbar(area, orient="vertical", command=tree.yview)
            tree.configure(yscrollcommand=rolagem.set)
            tree.pack(side="left", fill="both", expand=True)
            rolagem.pack(side="right", fill="y")
            tema.configurar_zebra(tree)
            return tree

        # --- Aba 1: todas as movimentações, com filtros ---
        f_data_de, f_data_ate = tk.StringVar(), tk.StringVar()
        f_hora_de, f_hora_ate = tk.StringVar(), tk.StringVar()
        f_texto = tk.StringVar()
        f_usuario = tk.StringVar(value=TODOS_RESPONSAVEIS)
        f_tipo = tk.StringVar(value=OPCOES_TIPO[0])
        f_status = tk.StringVar(value=OPCOES_STATUS[0])

        barra = ttk.Frame(aba_mov)
        barra.pack(fill="x", pady=(0, 6))
        fonte = tema.F_NORMAL
        campos = (
            ("Data de", ttk.Entry(barra, textvariable=f_data_de, width=11, font=fonte)),
            ("Data até", ttk.Entry(barra, textvariable=f_data_ate, width=11, font=fonte)),
            ("Hora de", ttk.Entry(barra, textvariable=f_hora_de, width=6, font=fonte)),
            ("Hora até", ttk.Entry(barra, textvariable=f_hora_ate, width=6, font=fonte)),
            ("Produto ou observação", ttk.Entry(barra, textvariable=f_texto, width=16, font=fonte)),
            ("Responsável", ttk.Combobox(barra, textvariable=f_usuario, state="readonly", width=12,
                                         font=fonte, values=[TODOS_RESPONSAVEIS])),
            ("Tipo", ttk.Combobox(barra, textvariable=f_tipo, state="readonly", width=8,
                                  font=fonte, values=OPCOES_TIPO)),
            ("Produto está", ttk.Combobox(barra, textvariable=f_status, state="readonly", width=9,
                                          font=fonte, values=OPCOES_STATUS)),
        )
        barra.columnconfigure(4, weight=1)  # O campo de texto cresce com a janela
        for coluna, (rotulo, campo) in enumerate(campos):
            ttk.Label(barra, text=rotulo, style="Sessao.TLabel").grid(
                row=0, column=coluna, sticky="w", padx=(0, 8)
            )
            campo.grid(row=1, column=coluna, sticky="ew", padx=(0, 8), ipady=2)
        combo_usuario = campos[5][1]

        def periodo(dias):
            """Atalhos: hoje (dias=0), últimos 7 ou 30 dias."""
            hoje = datetime.now()
            f_data_de.set((hoje - timedelta(days=dias)).strftime("%d/%m/%Y"))
            f_data_ate.set(hoje.strftime("%d/%m/%Y"))

        def limpar_filtros_historico():
            for variavel in (f_data_de, f_data_ate, f_hora_de, f_hora_ate, f_texto):
                variavel.set("")
            f_usuario.set(TODOS_RESPONSAVEIS)
            f_tipo.set(OPCOES_TIPO[0])
            f_status.set(OPCOES_STATUS[0])

        atalhos = ttk.Frame(aba_mov)
        atalhos.pack(fill="x", pady=(0, 6))
        for texto, dias in (("Hoje", 0), ("Últimos 7 dias", 6), ("Últimos 30 dias", 29)):
            ttk.Button(atalhos, text=texto, command=lambda d=dias: periodo(d)).pack(
                side="left", padx=(0, 6)
            )
        ttk.Button(atalhos, text=f"{S['fechar']}  Limpar filtros",
                   command=limpar_filtros_historico).pack(side="left", padx=(6, 0))
        ttk.Label(atalhos, text="Datas: dd/mm/aaaa  ·  Horas: hh:mm (ex: 08:00 até 12:00, qualquer dia)",
                  style="Dica.TLabel").pack(side="right")

        resumo_mov = tk.StringVar()
        ttk.Label(aba_mov, textvariable=resumo_mov, style="Dica.TLabel").pack(anchor="w", pady=(0, 6))
        tree_mov = criar_tabela(aba_mov, (
            ("data", "Data / Hora", 130, "center"),
            ("produto", "Produto", 200, "w"),
            ("tipo", "Tipo", 100, "center"),
            ("qtd", "Qtd", 60, "center"),
            ("usuario", "Responsável", 120, "center"),
            ("obs", "Observação", 230, "w"),
            ("status", "Produto está", 100, "center"),
        ))
        tree_mov.tag_configure("ENTRADA", foreground=tema.VERDE_CLARO)
        tree_mov.tag_configure("SAIDA", foreground=tema.AZUL_CLARO)
        tree_mov.tag_configure("Removido", foreground=tema.TEXTO_SUAVE)
        rotulo_tipo = {"ENTRADA": f"{S['entrada']} Entrada", "SAIDA": f"{S['saida']} Saída"}

        # --- Aba 2: produtos abaixo da quantidade mínima ---
        resumo_baixo = tk.StringVar()
        ttk.Label(aba_baixo, textvariable=resumo_baixo, style="Dica.TLabel").pack(
            anchor="w", pady=(0, 6)
        )
        tree_baixo = criar_tabela(aba_baixo, (
            ("produto", "Produto", 260, "w"),
            ("local", "Local", 200, "w"),
            ("saldo", "Saldo atual", 110, "center"),
            ("minimo", "Mínimo", 100, "center"),
            ("faltam", "Faltam", 100, "center"),
        ))
        tree_baixo.tag_configure("zerado", foreground=tema.ALERTA)
        tree_baixo.tag_configure("baixo", foreground=tema.AMARELO)

        def carregar():
            """(Re)carrega as duas abas a partir do banco."""
            if not tree_mov.winfo_exists():
                return

            # Aba 1: o LEFT JOIN mantém as movimentações de produtos já removidos
            tree_mov.delete(*tree_mov.get_children())
            contagem = {"ENTRADA": [0, 0], "SAIDA": [0, 0]}  # [movimentações, unidades]

            # Lê os filtros (campo inválido é avisado e ignorado)
            data_de, data_ate = ler_data(f_data_de.get()), ler_data(f_data_ate.get())
            hora_de, hora_ate = ler_hora(f_hora_de.get()), ler_hora(f_hora_ate.get())
            invalidos = [nome for nome, valor in (("Data de", data_de), ("Data até", data_ate),
                                                  ("Hora de", hora_de), ("Hora até", hora_ate))
                         if valor is None]
            texto = busca.normalizar(f_texto.get().strip())
            usuario_f, tipo_f, status_f = f_usuario.get(), f_tipo.get(), f_status.get()
            tipo_f = {"Entrada": "ENTRADA", "Saída": "SAIDA"}.get(tipo_f, "")
            combo_usuario.configure(values=[TODOS_RESPONSAVEIS] + [
                u for (u,) in self.con.execute(
                    "SELECT DISTINCT usuario FROM movimentacoes WHERE usuario <> '' ORDER BY usuario")
            ])

            def passa(data_iso, produto, tipo, usuario, obs, status) -> bool:
                """Uma movimentação passa se atender a TODOS os filtros preenchidos."""
                dia, hora = data_iso[:10], data_iso[11:16]  # 'AAAA-MM-DD HH:MM:SS'
                if data_de and dia < data_de:
                    return False
                if data_ate and dia > data_ate:
                    return False
                if hora_de and hora < hora_de:
                    return False
                if hora_ate and hora > hora_ate:
                    return False
                if texto and texto not in busca.normalizar(f"{produto} {obs}"):
                    return False
                if usuario_f != TODOS_RESPONSAVEIS and usuario != usuario_f:
                    return False
                if tipo_f and tipo != tipo_f:
                    return False
                return status_f == OPCOES_STATUS[0] or status == status_f

            total_mov = 0
            linhas = self.con.execute(
                """SELECT m.data_hora, m.produto_nome, m.tipo, m.quantidade, m.usuario,
                          m.observacao,
                          CASE WHEN i.id IS NULL THEN 'Removido' ELSE 'Ativo' END
                   FROM movimentacoes m
                   LEFT JOIN itens i ON i.id = m.item_id
                   ORDER BY m.id DESC"""
            )
            i = 0
            for data_iso, produto, tipo, qtd, usuario, obs, status in linhas:
                total_mov += 1
                if not passa(data_iso, produto, tipo, usuario, obs, status):
                    continue
                data_br = datetime.strptime(data_iso, "%Y-%m-%d %H:%M:%S").strftime(
                    "%d/%m/%Y %H:%M"
                )
                tags = [tema.tag_zebra(i), tipo] + (["Removido"] if status == "Removido" else [])
                tree_mov.insert(
                    "", "end",
                    values=(data_br, produto, rotulo_tipo.get(tipo, tipo), qtd, usuario, obs, status),
                    tags=tags,
                )
                if tipo in contagem:
                    contagem[tipo][0] += 1
                    contagem[tipo][1] += qtd
                i += 1
            (ent, ent_un), (sai, sai_un) = contagem["ENTRADA"], contagem["SAIDA"]
            texto_resumo = (
                f"{ent + sai} de {total_mov} movimentações   ·   {ent} entradas ({ent_un} unidades)"
                f"   ·   {sai} saídas ({sai_un} unidades)"
            )
            if invalidos:
                texto_resumo += f"   ·   ⚠ ignorado (formato inválido): {', '.join(invalidos)}"
            resumo_mov.set(texto_resumo)

            # Aba 2: verificação simples, produto por produto
            tree_baixo.delete(*tree_baixo.get_children())
            abaixo = []
            for nome, local, saldo, minimo in self.con.execute(
                "SELECT nome, local, quantidade, quantidade_minima FROM itens"
            ):
                if saldo < minimo:  # Menor que o mínimo: entra na lista; senão, não entra
                    abaixo.append((nome, local, saldo, minimo, minimo - saldo))
            abaixo.sort(key=lambda item: (-item[4], item[0]))  # Quem falta mais aparece primeiro
            for i, (nome, local, saldo, minimo, faltam) in enumerate(abaixo):
                tree_baixo.insert(
                    "", "end", values=(nome, local, saldo, minimo, faltam),
                    tags=(tema.tag_zebra(i), "zerado" if saldo == 0 else "baixo"),
                )
            resumo_baixo.set(
                f"{len(abaixo)} produto(s) com saldo menor que a quantidade mínima"
                if abaixo
                else "Nenhum produto abaixo da quantidade mínima."
            )
            abas.tab(aba_baixo, text=f"Estoque baixo ({len(abaixo)})")

        for variavel in (f_data_de, f_data_ate, f_hora_de, f_hora_ate, f_texto, f_usuario,
                         f_tipo, f_status):
            variavel.trace_add("write", lambda *_: carregar())  # Filtra enquanto digita

        self.recarregar_historico = carregar
        carregar()

    def limpar_historico(self, parent=None):
        """Apaga todas as movimentações (só Administrador), salvando antes uma cópia em CSV."""
        if self.nivel_atual < 4:
            return
        parent = parent or self
        total = self.con.execute("SELECT COUNT(*) FROM movimentacoes").fetchone()[0]
        if total == 0:
            dialogos.info("Limpar histórico", "O histórico já está vazio.", parent=parent)
            return
        if not dialogos.confirmar(
            "Limpar histórico",
            f"Apagar as {total} movimentações do histórico?\n\n"
            "Os produtos e as quantidades NÃO mudam. Antes de apagar, uma cópia do "
            "histórico é salva em CSV na pasta banco/backups.",
            parent=parent, perigo=True, sim="Limpar histórico", nao="Cancelar",
        ):
            return
        copia = pasta_backups() / f"historico_{carimbo()}.csv"
        planilhas.exportar_historico(self.con, str(copia))  # Cópia de segurança primeiro
        with self.con:
            self.con.execute("DELETE FROM movimentacoes")
        self.atualizar_historico()
        dialogos.info(
            "Histórico limpo",
            f"{total} movimentações apagadas.\n\nCópia de segurança salva em:\n{copia}",
            parent=parent,
        )

    def importar_planilha(self):
        """Abre a importação de planilha (Professor/Pesquisador e Administrador)."""
        if self.nivel_atual < 3 or self.janela_aberta("importacao"):
            return
        janela = JanelaImportacao(self, self.con, self.usuario_atual, ao_concluir=self.depois_de_importar)
        if janela.winfo_exists():  # Fecha sozinha se o usuário cancelar a escolha do arquivo
            self.registrar_janela("importacao", janela)

    def depois_de_importar(self):
        self.atualizar_tabela()
        self.mostrar_previa()
        self.atualizar_historico()

    def atualizar_historico(self):
        """Se o histórico estiver aberto, recarrega (chamado após entrada, saída ou remoção)."""
        janela = self.janelas.get("historico")
        if janela is not None and janela.winfo_exists() and self.recarregar_historico:
            self.recarregar_historico()

    def abrir_removidos(self):
        """Abre janela exclusiva para Administradores com o histórico de itens excluídos."""
        if self.nivel_atual < 4:
            return

        janela = self.nova_janela("removidos", "Auditoria — Itens Removidos", "940x460")
        if janela is None:
            return

        ttk.Label(
            janela,
            text=f"{S['removidos']}  Registro de Produtos Removidos do Estoque",
            padding=(14, 12),
            font=tema.F_SECAO,
            foreground=tema.AZUL_CLARO,
        ).pack(anchor="w")

        frame = ttk.Frame(janela)
        frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        cols = ("data", "nome", "descricao", "local", "qtd", "responsavel")
        tree = ttk.Treeview(frame, columns=cols, show="headings")
        tree.heading("data", text="Data / Hora")
        tree.heading("nome", text="Produto")
        tree.heading("descricao", text="Descrição")
        tree.heading("local", text="Local")
        tree.heading("qtd", text="Saldo na Exclusão")
        tree.heading("responsavel", text="Removido por")

        tree.column("data", width=130, anchor="center")
        tree.column("nome", width=160)
        tree.column("descricao", width=220)
        tree.column("local", width=120)
        tree.column("qtd", width=110, anchor="center")
        tree.column("responsavel", width=110, anchor="center")

        scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        linhas = self.con.execute(
            """SELECT data_hora, nome, descricao, local, quantidade_final, removido_por
               FROM itens_removidos ORDER BY id DESC"""
        )
        tema.configurar_zebra(tree)
        for i, (data_iso, nome, desc, local, qtd, resp) in enumerate(linhas):
            data_br = datetime.strptime(data_iso, "%Y-%m-%d %H:%M:%S").strftime(
                "%d/%m/%Y %H:%M"
            )
            tree.insert(
                "", "end", values=(data_br, nome, desc, local, qtd, resp),
                tags=(tema.tag_zebra(i),),
            )

    def abrir_usuarios(self):
        """
        Abre janela exclusiva para Administradores gerenciarem contas:
        criar contas já aprovadas, aprovar/rejeitar solicitações, alterar nível e excluir.
        """
        if self.nivel_atual < 4:
            return

        janela = self.nova_janela("usuarios", "Gerenciar Usuários", "820x520")
        if janela is None:
            return
        # Ao fechar a janela, atualiza o contador de pendências no botão principal
        janela.bind(
            "<Destroy>",
            lambda e: e.widget is janela
            and self.btn_usuarios.winfo_exists()
            and self.atualizar_aviso_pendentes(),
            add="+",
        )

        # --- Formulário de criação direta (contas criadas pelo admin já nascem aprovadas) ---
        form = ttk.LabelFrame(janela, text="Novo Usuário (já aprovado)", padding=10)
        form.pack(fill="x", padx=10, pady=10)

        var_u = tk.StringVar()
        var_s = tk.StringVar()
        var_n = tk.StringVar(value="Estudante")

        ttk.Label(form, text="Usuário:", style="Painel.TLabel").grid(row=0, column=0, sticky="w", padx=4)
        ttk.Entry(form, textvariable=var_u, width=16).grid(row=1, column=0, padx=4)

        ttk.Label(form, text="Senha:", style="Painel.TLabel").grid(row=0, column=1, sticky="w", padx=4)
        ttk.Entry(form, textvariable=var_s, show="*", width=16).grid(
            row=1, column=1, padx=4
        )

        ttk.Label(form, text="Nível de Acesso:", style="Painel.TLabel").grid(row=0, column=2, sticky="w", padx=4)
        ttk.Combobox(
            form,
            textvariable=var_n,
            values=list(NIVEIS_POR_NOME.keys()),
            state="readonly",
            width=21,
        ).grid(row=1, column=2, padx=4)

        # --- Lista de usuários (pendentes aparecem primeiro e destacados) ---
        ttk.Label(
            janela,
            text="Contas cadastradas — solicitações pendentes aparecem no topo",
            font=tema.F_SECAO,
            foreground=tema.AZUL_CLARO,
        ).pack(anchor="w", padx=10)

        frame_lista = ttk.Frame(janela)
        frame_lista.pack(fill="both", expand=True, padx=10, pady=(4, 6))

        cols = ("id", "user", "nivel", "status", "criado", "aprovado_por")
        tree = ttk.Treeview(frame_lista, columns=cols, show="headings", height=8)
        tree.heading("id", text="ID")
        tree.heading("user", text="Usuário")
        tree.heading("nivel", text="Nível de Acesso")
        tree.heading("status", text="Situação")
        tree.heading("criado", text="Solicitado em")
        tree.heading("aprovado_por", text="Avaliado por")
        tree.column("id", width=40, anchor="center")
        tree.column("user", width=140)
        tree.column("nivel", width=150)
        tree.column("status", width=90, anchor="center")
        tree.column("criado", width=120, anchor="center")
        tree.column("aprovado_por", width=100, anchor="center")
        tree.tag_configure(STATUS_PENDENTE, background=tema.AZUL_FUNDO, foreground=tema.AZUL_CLARO)
        tree.tag_configure(STATUS_APROVADO, foreground=tema.VERDE_CLARO)
        tree.tag_configure(STATUS_REJEITADO, foreground=tema.TEXTO_SUAVE)

        scroll = ttk.Scrollbar(frame_lista, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        # --- Barra de ações sobre o usuário selecionado ---
        acoes = ttk.Frame(janela, padding=(10, 0, 10, 10))
        acoes.pack(fill="x")

        ttk.Label(acoes, text="Nível:").pack(side="left")
        var_nivel_sel = tk.StringVar(value="Estudante")
        ttk.Combobox(
            acoes,
            textvariable=var_nivel_sel,
            values=list(NIVEIS_POR_NOME.keys()),
            state="readonly",
            width=21,
        ).pack(side="left", padx=(4, 10))

        def carregar_lista():
            """Atualiza a tabela de usuários (pendentes primeiro, depois por nível)."""
            tree.delete(*tree.get_children())
            for uid, uname, univel, status, criado, avaliador in self.con.execute(
                """SELECT id, username, nivel, status, criado_em, aprovado_por
                   FROM usuarios
                   ORDER BY CASE status WHEN 'PENDENTE' THEN 0
                                        WHEN 'APROVADO' THEN 1 ELSE 2 END,
                            nivel DESC, username"""
            ):
                criado_br = (
                    datetime.strptime(criado, "%Y-%m-%d %H:%M:%S").strftime("%d/%m/%Y %H:%M")
                    if criado
                    else "—"
                )
                tree.insert(
                    "",
                    "end",
                    iid=str(uid),
                    values=(uid, uname, NIVEIS[univel], status.capitalize(), criado_br,
                            avaliador or "—"),
                    tags=(status,),
                )

        def usuario_selecionado():
            """Retorna (id, username) da linha selecionada ou None, com as validações comuns."""
            sel = tree.selection()
            if not sel:
                dialogos.info("Usuários", "Selecione um usuário na lista.", parent=janela)
                return None
            uid = int(sel[0])
            uname = tree.item(sel[0], "values")[1]
            if uname == self.usuario_atual:
                dialogos.erro(
                    "Erro",
                    "Você não pode alterar ou excluir o próprio usuário logado.",
                    parent=janela,
                    codigo="E501",
                )
                return None
            return uid, uname

        def ao_selecionar(_evento):
            """Sincroniza o combo de nível com o nível atual/solicitado do usuário."""
            sel = tree.selection()
            if sel:
                var_nivel_sel.set(tree.item(sel[0], "values")[2])

        tree.bind("<<TreeviewSelect>>", ao_selecionar)

        def criar_usuario():
            """Valida os campos e insere um novo usuário já aprovado."""
            u = var_u.get().strip()
            s = var_s.get()
            n = NIVEIS_POR_NOME[var_n.get()]
            if not u or not s:
                dialogos.aviso("Atenção", "Preencha usuário e senha.", parent=janela, codigo="E105")
                return
            try:
                with self.con:
                    self.con.execute(
                        """INSERT INTO usuarios
                           (username, senha_hash, nivel, status, criado_em, aprovado_por)
                           VALUES (?, ?, ?, ?, ?, ?)""",
                        (u, hash_senha(s), n, STATUS_APROVADO, agora_iso(), self.usuario_atual),
                    )
                var_u.set("")
                var_s.set("")
                carregar_lista()
            except sqlite3.IntegrityError:
                dialogos.erro("Erro", "Esse nome de usuário já existe.", parent=janela, codigo="E104")

        def definir_status(novo_status: str):
            """Aprova ou rejeita a conta selecionada, gravando o nível escolhido no combo."""
            alvo = usuario_selecionado()
            if not alvo:
                return
            uid, uname = alvo
            nivel = NIVEIS_POR_NOME[var_nivel_sel.get()]
            if novo_status == STATUS_APROVADO:
                pergunta = f"Aprovar '{uname}' com nível '{NIVEIS[nivel]}'?"
            else:
                pergunta = f"Rejeitar a conta '{uname}'? Ela não conseguirá fazer login."
            if not dialogos.confirmar("Confirmar", pergunta, parent=janela):
                return
            with self.con:
                self.con.execute(
                    "UPDATE usuarios SET status = ?, nivel = ?, aprovado_por = ? WHERE id = ?",
                    (novo_status, nivel, self.usuario_atual, uid),
                )
            carregar_lista()

        def alterar_nivel():
            """Altera apenas o nível de acesso do usuário selecionado."""
            alvo = usuario_selecionado()
            if not alvo:
                return
            uid, uname = alvo
            nivel = NIVEIS_POR_NOME[var_nivel_sel.get()]
            with self.con:
                self.con.execute("UPDATE usuarios SET nivel = ? WHERE id = ?", (nivel, uid))
            carregar_lista()
            dialogos.info(
                "Usuários", f"Nível de '{uname}' alterado para '{NIVEIS[nivel]}'.", parent=janela
            )

        def excluir_usuario():
            """Remove o usuário selecionado, impedindo que o admin apague a si mesmo."""
            alvo = usuario_selecionado()
            if not alvo:
                return
            uid, uname = alvo
            if dialogos.confirmar(
                "Confirmar", f"Excluir o usuário '{uname}'?", parent=janela,
                perigo=True, sim="Excluir", nao="Cancelar",
            ):
                with self.con:
                    self.con.execute("DELETE FROM usuarios WHERE id = ?", (uid,))
                carregar_lista()

        ttk.Button(form, text=f"{S['novo']}  Criar", style="Azul.TButton", command=criar_usuario).grid(
            row=1, column=3, padx=6
        )

        ttk.Button(acoes, text=f"{S['salvar']}  Aprovar", style="Verde.TButton", command=lambda: definir_status(STATUS_APROVADO)).pack(
            side="left", padx=2
        )
        ttk.Button(acoes, text=f"{S['remover']}  Rejeitar", style="Perigo.TButton", command=lambda: definir_status(STATUS_REJEITADO)).pack(
            side="left", padx=2
        )
        ttk.Button(acoes, text="Alterar Nível", command=alterar_nivel).pack(side="left", padx=2)
        ttk.Button(acoes, text="Excluir", style="Perigo.TButton", command=excluir_usuario).pack(side="right", padx=2)

        carregar_lista()
