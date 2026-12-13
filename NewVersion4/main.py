"""
Módulo principal (main.py)
Responsável pela configuração do banco de dados SQLite, migrações de esquema,
funções utilitárias (hash criptográfico da senha e normalização de texto) e inicialização
do sistema. Ao trocar de usuário, o programa é encerrado e aberto de novo (reiniciar_programa).

Autores: Marcus Rodrigues e Caio Vinicius Santana
"""

import hashlib
import shutil
import sqlite3
import subprocess
import sys
import tkinter as tk
import unicodedata
from datetime import datetime
from pathlib import Path
from tkinter import messagebox

# --- Localização do banco de dados ---
# O sistema procura uma pasta "banco" (ou nome parecido) que contenha o arquivo estoque.db.
PASTA_PROJETO = Path(__file__).resolve().parent  # Pasta onde estão os arquivos .py
NOME_ARQUIVO_BANCO = "estoque.db"

# Nomes aceitos para a pasta do banco (maiúsculas, acentos, '_' e '-' são ignorados)
NOMES_PASTA_BANCO = ("banco", "banco de dados", "bd", "db", "database")

# Onde procurar, em ordem de prioridade: dentro do projeto e depois na pasta de cima
LOCAIS_DE_BUSCA = (PASTA_PROJETO, PASTA_PROJETO.parent)

# Fotos dos produtos: ficam em arquivos na pasta "imagens", ao lado da pasta "banco"
# (assim como a pasta "assets"). O banco guarda só o nome do arquivo.
NOME_PASTA_IMAGENS = "imagens"

# Preenchidos por conectar(): caminhos em uso e aviso para mostrar na interface
caminho_banco = None
pasta_imagens = None
aviso_banco = ""

# Dicionário que mapeia o nível numérico para o nome exibido na interface
NIVEIS = {
    1: "Visitante",
    2: "Estudante",
    3: "Professor/Pesquisador",
    4: "Administrador",
}

# Dicionário invertido (nome -> nível numérico) para uso nos formulários
NIVEIS_POR_NOME = {v: k for k, v in NIVEIS.items()}

# --- Scripts SQL para criação das tabelas ---

# Tabela principal de produtos em estoque
CRIAR_TABELA_ITENS = """CREATE TABLE IF NOT EXISTS {tabela} (
       id         INTEGER PRIMARY KEY AUTOINCREMENT,
       nome       TEXT    NOT NULL,
       descricao  TEXT    NOT NULL DEFAULT '',
       local      TEXT    NOT NULL,
       quantidade INTEGER NOT NULL DEFAULT 0,
       quantidade_minima INTEGER NOT NULL DEFAULT 0 CHECK (quantidade_minima >= 0),
       UNIQUE (nome, descricao, local)
   )"""

# Tabela de histórico de entradas e saídas (sem CASCADE para manter auditoria após exclusão)
CRIAR_TABELA_MOVIMENTACOES = """CREATE TABLE IF NOT EXISTS {tabela} (
       id           INTEGER PRIMARY KEY AUTOINCREMENT,
       item_id      INTEGER,
       produto_nome TEXT    NOT NULL DEFAULT '',
       tipo         TEXT    NOT NULL CHECK (tipo IN ('ENTRADA', 'SAIDA')),
       quantidade   INTEGER NOT NULL CHECK (quantidade > 0),
       observacao   TEXT    NOT NULL DEFAULT '',
       usuario      TEXT    NOT NULL DEFAULT 'Sistema',
       data_hora    TEXT    NOT NULL
   )"""

# Tabela de auditoria que registra os itens excluídos e quem os removeu
CRIAR_TABELA_REMOVIDOS = """CREATE TABLE IF NOT EXISTS itens_removidos (
       id                 INTEGER PRIMARY KEY AUTOINCREMENT,
       item_id_original   INTEGER NOT NULL,
       nome               TEXT    NOT NULL,
       descricao          TEXT    NOT NULL DEFAULT '',
       local              TEXT    NOT NULL,
       quantidade_final   INTEGER NOT NULL,
       removido_por       TEXT    NOT NULL,
       data_hora          TEXT    NOT NULL
   )"""

# Tabela de imagens dos produtos (separada de 'itens' para a tabela principal continuar leve).
# A foto em si fica na pasta "imagens"; aqui ficam o nome do arquivo, o formato e quem trocou.
CRIAR_TABELA_IMAGENS = """CREATE TABLE IF NOT EXISTS {tabela} (
       item_id        INTEGER PRIMARY KEY,
       arquivo        TEXT    NOT NULL,
       tipo           TEXT    NOT NULL,
       atualizado_em  TEXT    NOT NULL,
       atualizado_por TEXT    NOT NULL DEFAULT ''
   )"""

# Situação da conta de um usuário (fluxo de aprovação pelo administrador)
STATUS_PENDENTE = "PENDENTE"    # Conta criada na tela de login, aguardando o admin
STATUS_APROVADO = "APROVADO"    # Conta liberada: pode fazer login
STATUS_REJEITADO = "REJEITADO"  # Conta recusada pelo admin: login bloqueado

# Níveis que um novo usuário pode solicitar ao se cadastrar
# (Visitante não precisa de conta e Administrador só é concedido pelo admin)
NIVEIS_SOLICITAVEIS = [NIVEIS[2], NIVEIS[3]]

# Tabela de usuários, seus níveis de permissão (1 a 4) e a situação da conta
CRIAR_TABELA_USUARIOS = """CREATE TABLE IF NOT EXISTS usuarios (
       id          INTEGER PRIMARY KEY AUTOINCREMENT,
       username    TEXT    NOT NULL UNIQUE,
       senha_hash  TEXT    NOT NULL,
       nivel       INTEGER NOT NULL CHECK (nivel IN (1, 2, 3, 4)),
       status      TEXT    NOT NULL DEFAULT 'PENDENTE'
                   CHECK (status IN ('PENDENTE', 'APROVADO', 'REJEITADO')),
       criado_em   TEXT    NOT NULL DEFAULT '',
       aprovado_por TEXT   NOT NULL DEFAULT ''
   )"""


def hash_senha(senha: str) -> str:
    """
    Recebe uma senha em texto puro e retorna seu hash SHA-256 em hexadecimal.
    SHA-256 é um hash CRIPTOGRÁFICO (função de mão única): não dá para voltar à senha.
    Não confundir com TABELA hash (dict/set do Python), que é uma estrutura de dados.
    Evita que senhas reais fiquem expostas no banco de dados.
    """
    return hashlib.sha256(senha.encode("utf-8")).hexdigest()


def agora_iso() -> str:
    """Data/hora atual no formato gravado no banco (AAAA-MM-DD HH:MM:SS)."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def normalizar(texto: str) -> str:
    """
    Remove acentos e converte o texto para minúsculas (casefold).
    Usada na barra de busca para encontrar palavras independentemente de acentuação.
    """
    sem_acentos = unicodedata.normalize("NFKD", str(texto))
    return "".join(c for c in sem_acentos if not unicodedata.combining(c)).casefold()


def nome_arquivo_imagem(item_id: int, tipo: str) -> str:
    """Nome do arquivo da foto na pasta 'imagens': produto_12.jpg, produto_7.png..."""
    extensao = "jpg" if tipo == "jpeg" else tipo
    return f"produto_{item_id}.{extensao}"


def _chave_pasta(nome: str) -> str:
    """Padroniza o nome de uma pasta para comparação ('Banco_de-Dados' -> 'banco de dados')."""
    return " ".join(normalizar(nome).replace("_", " ").replace("-", " ").split())


def _pastas_do_banco() -> list:
    """Lista as pastas com nome aceito, na ordem de LOCAIS_DE_BUSCA e de NOMES_PASTA_BANCO."""
    prioridade = {_chave_pasta(n): i for i, n in enumerate(NOMES_PASTA_BANCO)}
    encontradas = []
    for local in LOCAIS_DE_BUSCA:
        try:
            pastas = [p for p in local.iterdir() if p.is_dir() and _chave_pasta(p.name) in prioridade]
        except OSError:  # Pasta inexistente ou sem permissão de leitura
            continue
        encontradas += sorted(pastas, key=lambda p: prioridade[_chave_pasta(p.name)])
    return encontradas


def localizar_banco():
    """
    Decide qual arquivo de banco usar e devolve (caminho, aviso).
    1. Uma pasta 'banco' (ou parecida) que já contenha o estoque.db -> usa ela.
    2. Um estoque.db antigo solto na pasta do projeto -> move para a pasta 'banco'.
    3. Nada encontrado -> cria um banco novo dentro da pasta 'banco' e avisa.
    """
    pastas = _pastas_do_banco()

    for pasta in pastas:
        arquivo = pasta / NOME_ARQUIVO_BANCO
        if arquivo.is_file():
            return arquivo, ""

    # Usa a primeira pasta 'banco' encontrada (mesmo vazia) ou cria uma no projeto
    pasta_destino = pastas[0] if pastas else PASTA_PROJETO / "banco"
    destino = pasta_destino / NOME_ARQUIVO_BANCO

    # Versões anteriores salvavam o estoque.db solto, na pasta de execução
    for antigo in (PASTA_PROJETO / NOME_ARQUIVO_BANCO, Path.cwd() / NOME_ARQUIVO_BANCO):
        if antigo.is_file():
            pasta_destino.mkdir(parents=True, exist_ok=True)
            shutil.move(str(antigo), str(destino))
            return destino, f"O banco de dados existente foi movido para:\n{destino}"

    pasta_destino.mkdir(parents=True, exist_ok=True)
    return destino, (
        "Nenhum banco de dados foi encontrado.\n"
        f"Um banco NOVO (vazio) foi criado em:\n{destino}\n\n"
        "Se você já tinha um estoque.db, feche o programa e coloque-o dentro de uma "
        "pasta chamada 'banco' ao lado do projeto.\n\nLogin inicial: admin / admin"
    )


def conectar() -> sqlite3.Connection:
    """
    Localiza o banco (pasta 'banco'), abre a conexão SQLite, cria as tabelas necessárias,
    executa migrações de versões antigas e garante a existência do usuário 'admin'.
    """
    global caminho_banco, pasta_imagens, aviso_banco
    caminho_banco, aviso_banco = localizar_banco()
    pasta_imagens = caminho_banco.parent.parent / NOME_PASTA_IMAGENS  # Ao lado da pasta 'banco'
    pasta_imagens.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(caminho_banco)
    con.execute("PRAGMA foreign_keys = OFF")

    # Criação das tabelas base caso ainda não existam
    con.execute(CRIAR_TABELA_ITENS.format(tabela="itens"))
    con.execute(CRIAR_TABELA_REMOVIDOS)
    con.execute(CRIAR_TABELA_USUARIOS)
    con.execute(CRIAR_TABELA_IMAGENS.format(tabela="imagens"))

    # --- Migração 1: Adiciona coluna 'descricao' em bancos antigos ---
    colunas_itens = [linha[1] for linha in con.execute("PRAGMA table_info(itens)")]
    if "descricao" not in colunas_itens:
        con.execute("BEGIN")
        try:
            con.execute(CRIAR_TABELA_ITENS.format(tabela="itens_novo"))
            con.execute(
                """INSERT INTO itens_novo (id, nome, descricao, local, quantidade)
                   SELECT id, nome, '', local, quantidade FROM itens"""
            )
            con.execute("DROP TABLE itens")
            con.execute("ALTER TABLE itens_novo RENAME TO itens")
            con.commit()
        except Exception:
            con.rollback()
            raise

    # --- Migração 4: Adiciona 'quantidade_minima' (alerta de estoque baixo) em bancos antigos ---
    colunas_itens = [linha[1] for linha in con.execute("PRAGMA table_info(itens)")]
    if "quantidade_minima" not in colunas_itens:
        with con:
            con.execute(
                """ALTER TABLE itens ADD COLUMN quantidade_minima INTEGER NOT NULL DEFAULT 0
                   CHECK (quantidade_minima >= 0)"""
            )

    # --- Migração 2: Atualiza 'movimentacoes' para guardar nome do produto e usuário ---
    con.execute(CRIAR_TABELA_MOVIMENTACOES.format(tabela="movimentacoes"))
    colunas_mov = [linha[1] for linha in con.execute("PRAGMA table_info(movimentacoes)")]
    if "produto_nome" not in colunas_mov or "usuario" not in colunas_mov:
        con.execute("BEGIN")
        try:
            con.execute("DROP TABLE IF EXISTS movimentacoes_novo")
            con.execute(CRIAR_TABELA_MOVIMENTACOES.format(tabela="movimentacoes_novo"))
            con.execute(
                """INSERT INTO movimentacoes_novo
                   (id, item_id, produto_nome, tipo, quantidade, observacao, usuario, data_hora)
                   SELECT m.id, m.item_id, COALESCE(i.nome, '(Item removido)'),
                          m.tipo, m.quantidade, COALESCE(m.observacao, ''), 'Sistema', m.data_hora
                   FROM movimentacoes m
                   LEFT JOIN itens i ON i.id = m.item_id"""
            )
            con.execute("DROP TABLE movimentacoes")
            con.execute("ALTER TABLE movimentacoes_novo RENAME TO movimentacoes")
            con.commit()
        except Exception:
            con.rollback()
            raise

    # --- Migração 3: Adiciona o fluxo de aprovação de contas em 'usuarios' ---
    # Usuários que já existiam antes desta versão são considerados aprovados.
    colunas_usr = [linha[1] for linha in con.execute("PRAGMA table_info(usuarios)")]
    if "status" not in colunas_usr:
        with con:
            con.execute(
                """ALTER TABLE usuarios ADD COLUMN status TEXT NOT NULL DEFAULT 'PENDENTE'
                   CHECK (status IN ('PENDENTE', 'APROVADO', 'REJEITADO'))"""
            )
            con.execute("ALTER TABLE usuarios ADD COLUMN criado_em TEXT NOT NULL DEFAULT ''")
            con.execute("ALTER TABLE usuarios ADD COLUMN aprovado_por TEXT NOT NULL DEFAULT ''")
            con.execute(
                "UPDATE usuarios SET status = ?, aprovado_por = 'Sistema'",
                (STATUS_APROVADO,),
            )

    # --- Migração 5: as fotos saem do banco (BLOB) e vão para arquivos na pasta 'imagens' ---
    colunas_img = [linha[1] for linha in con.execute("PRAGMA table_info(imagens)")]
    if "dados" in colunas_img:
        con.execute("BEGIN")
        try:
            con.execute("DROP TABLE IF EXISTS imagens_novo")
            con.execute(CRIAR_TABELA_IMAGENS.format(tabela="imagens_novo"))
            fotos = con.execute(
                "SELECT item_id, dados, tipo, atualizado_em, atualizado_por FROM imagens"
            ).fetchall()
            for item_id, dados, tipo, quando, quem in fotos:
                arquivo = nome_arquivo_imagem(item_id, tipo)
                (pasta_imagens / arquivo).write_bytes(dados)  # Cada BLOB vira um arquivo
                con.execute(
                    """INSERT INTO imagens_novo (item_id, arquivo, tipo, atualizado_em, atualizado_por)
                       VALUES (?, ?, ?, ?, ?)""",
                    (item_id, arquivo, tipo, quando, quem),
                )
            con.execute("DROP TABLE imagens")
            con.execute("ALTER TABLE imagens_novo RENAME TO imagens")
            con.commit()
        except Exception:
            con.rollback()
            raise
        con.execute("VACUUM")  # Devolve ao disco o espaço que as fotos ocupavam no banco

    # --- Seed inicial: Cria o usuário administrador padrão se a tabela estiver vazia ---
    qtd_users = con.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]
    if qtd_users == 0:
        con.execute(
            """INSERT INTO usuarios (username, senha_hash, nivel, status, criado_em, aprovado_por)
               VALUES (?, ?, ?, ?, ?, 'Sistema')""",
            ("admin", hash_senha("admin"), 4, STATUS_APROVADO, agora_iso()),
        )
        con.commit()

    return con


def reiniciar_programa():
    """
    Abre o StokTree de novo, num processo novo (usado ao trocar de usuário).
    O processo atual termina logo depois: nenhuma janela, conexão ou variável do
    usuário anterior continua aberta.
    """
    if getattr(sys, "frozen", False):  # Programa empacotado (.exe do PyInstaller)
        comando = [sys.executable] + sys.argv[1:]
    else:
        comando = [sys.executable, str(PASTA_PROJETO / "main.py")] + sys.argv[1:]
    subprocess.Popen(comando, cwd=str(PASTA_PROJETO))


if __name__ == "__main__":
    # Importação local para evitar referência circular entre main.py e frontend.py
    from frontend import App

    try:
        app = App()
        app.mainloop()
        if app.reiniciar:  # "Trocar usuário": encerra este processo e abre outro do zero
            reiniciar_programa()
    except Exception as erro:
        # Exibe janela gráfica de alerta caso ocorra alguma falha crítica na inicialização
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Erro ao iniciar", f"Ocorreu um erro:\n{erro}")