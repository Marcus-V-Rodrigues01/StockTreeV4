"""
Janela de configurações (janela_config.py)

Reúne as ferramentas que não precisam ficar na tela principal:
    Dados ........ importar planilha, baixar modelo, exportar estoque e histórico (CSV)
    Manutenção ... backup (banco + fotos), abrir as pastas do banco e das imagens,
                   limpar histórico (só Administrador)
    Sobre ........ autores, caminho do banco e lista de códigos de erro

Aberta pelo botão "Configurações" (Professor/Pesquisador e Administrador).

Autores: Marcus Rodrigues e Caio Vinicius Santana
"""

import os
import shutil
import sqlite3
import subprocess
import sys
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, ttk

import dialogos
from janela_ajuda import JanelaRequisitos
import main as banco
import planilhas
import tema
from tema import SIMBOLOS as S


def pasta_backups() -> Path:
    """banco/backups/ (criada na primeira vez que for usada)."""
    pasta = Path(banco.caminho_banco).parent / "backups"
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


def carimbo() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def abrir_pasta(pasta: Path):
    """Abre a pasta no Explorador de Arquivos (Windows), Finder (macOS) ou equivalente."""
    if sys.platform == "win32":
        os.startfile(pasta)  # noqa: S606 (abre só a pasta do próprio banco)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(pasta)])
    else:
        subprocess.Popen(["xdg-open", str(pasta)])


def fazer_backup(con: sqlite3.Connection) -> Path:
    """
    Cópia completa e consistente do banco (API de backup do SQLite) e, ao lado,
    uma cópia da pasta 'imagens' (as fotos não ficam mais dentro do banco).
    """
    marca = carimbo()
    destino = pasta_backups() / f"estoque_{marca}.db"
    copia = sqlite3.connect(destino)
    try:
        con.backup(copia)
    finally:
        copia.close()
    shutil.copytree(banco.pasta_imagens, pasta_backups() / f"imagens_{marca}")
    return destino


def abrir_configuracoes(app):
    """Monta a janela de configurações para a tela principal 'app' (frontend.App)."""
    if app.nivel_atual < 3:
        return
    janela = app.nova_janela("config", "Configurações — StokTree", "980x560")
    if janela is None:
        return  # Já estava aberta
    admin = app.nivel_atual >= 4

    raiz = ttk.Frame(janela, padding=18)
    raiz.pack(fill="both", expand=True)
    ttk.Label(raiz, text=f"{S['config']}  Configurações", style="Titulo.TLabel").pack(anchor="w")
    ttk.Label(
        raiz, text="Ferramentas de dados e manutenção do sistema.", style="Dica.TLabel"
    ).pack(anchor="w", pady=(2, 14))

    # Duas colunas: Dados à esquerda; Manutenção e Sobre à direita
    colunas = ttk.Frame(raiz)
    colunas.pack(fill="both", expand=True)
    esquerda = ttk.Frame(colunas)
    esquerda.pack(side="left", fill="both", expand=True, padx=(0, 10))
    direita = ttk.Frame(colunas)
    direita.pack(side="left", fill="both", expand=True, padx=(10, 0))

    def secao(pai, titulo: str):
        ttk.Label(pai, text=titulo, font=tema.F_SECAO, foreground=tema.AZUL_CLARO).pack(
            anchor="w", pady=(4, 6)
        )

    def opcao(pai, titulo: str, descricao: str, texto_botao: str, comando, estilo="TButton",
              liberado=True, motivo=""):
        """Uma linha: título e descrição à esquerda, botão à direita."""
        linha = ttk.Frame(pai, style="Painel.TFrame", padding=(14, 10))
        linha.pack(fill="x", pady=(0, 6))
        botao = ttk.Button(linha, text=texto_botao, style=estilo, command=comando,
                           state="normal" if liberado else "disabled")
        botao.pack(side="right")
        textos = ttk.Frame(linha, style="Painel.TFrame")
        textos.pack(side="left", fill="x", expand=True, padx=(0, 16))
        ttk.Label(textos, text=titulo, style="Painel.TLabel", font=tema.F_NEGRITO,
                  wraplength=270, justify="left").pack(anchor="w")
        ttk.Label(
            textos, text=descricao if liberado else f"{descricao} {motivo}",
            style="PainelDica.TLabel", wraplength=270, justify="left",
        ).pack(anchor="w")

    # ------------------------------------------------------------------ ações
    def baixar_modelo():
        caminho = filedialog.asksaveasfilename(
            parent=janela, title="Salvar modelo de planilha", defaultextension=".csv",
            initialfile="modelo_importacao.csv", filetypes=[("CSV", "*.csv")],
        )
        if caminho:
            planilhas.salvar_modelo(caminho)
            dialogos.info("Modelo salvo", f"Modelo salvo em:\n{caminho}\n\n"
                          "Abra no Excel, preencha uma linha por produto e importe.", parent=janela)

    def exportar(tipo: str):
        nome = f"{tipo}_{carimbo()}.csv"
        caminho = filedialog.asksaveasfilename(
            parent=janela, title="Exportar para CSV", defaultextension=".csv",
            initialfile=nome, filetypes=[("CSV", "*.csv")],
        )
        if not caminho:
            return
        funcao = planilhas.exportar_estoque if tipo == "estoque" else planilhas.exportar_historico
        total = funcao(app.con, caminho)
        dialogos.info("Exportado", f"{total} linha(s) exportada(s) para:\n{caminho}", parent=janela)

    def backup():
        try:
            destino = fazer_backup(app.con)
        except OSError as erro:
            dialogos.erro("Backup", f"Não foi possível criar o backup:\n{erro}", parent=janela)
            return
        dialogos.info("Backup criado", f"Cópia do banco e das fotos salva em:\n{destino.parent}",
                      parent=janela)

    def codigos():
        lista = "\n".join(f"{codigo}  {texto}" for codigo, texto in dialogos.CODIGOS.items())
        dialogos.info("Códigos de erro", lista, parent=janela)

    # ------------------------------------------------------------------ seções
    secao(esquerda, "Dados")
    opcao(esquerda, "Importar planilha", "Adiciona ou atualiza produtos a partir de um arquivo CSV ou Excel. "
          "Mostra uma prévia antes de gravar.",
          f"{S['arquivo']}  Importar", app.importar_planilha, "Verde.TButton")
    opcao(esquerda, "Modelo de planilha", "Arquivo com as colunas certas (nome, descricao, local, "
          "quantidade, quantidade_minima) para preencher no Excel.",
          "Baixar modelo", baixar_modelo)
    opcao(esquerda, "Exportar estoque", "Salva todos os produtos em CSV, no mesmo formato da importação.",
          "Exportar", lambda: exportar("estoque"))
    opcao(esquerda, "Exportar histórico", "Salva todas as entradas e saídas em CSV.",
          "Exportar", lambda: exportar("historico"))

    secao(direita, "Manutenção")
    opcao(direita, "Backup", "Copia o estoque.db e a pasta imagens para banco/backups.",
          "Fazer backup", backup, "Azul.TButton")
    opcao(direita, "Pasta do banco", str(banco.caminho_banco), "Abrir pasta",
          lambda: abrir_pasta(Path(banco.caminho_banco).parent))
    opcao(direita, "Pasta das imagens", str(banco.pasta_imagens), "Abrir pasta",
          lambda: abrir_pasta(Path(banco.pasta_imagens)))
    opcao(direita, "Limpar histórico", "Apaga todas as entradas e saídas registradas. "
          "Uma cópia em CSV é salva em banco/backups antes.",
          f"{S['remover']}  Limpar", lambda: app.limpar_historico(parent=janela), "Perigo.TButton",
          liberado=admin, motivo="(apenas Administrador)")

    secao(direita, "Sobre")
    opcao(direita, f"StokTree · {tema.ASSINATURA}", "Controle de estoque de laboratório com busca "
          "inteligente. IF264 · Métodos Computacionais · UFPE.",
          "Códigos de erro", codigos)
    opcao(direita, "Bibliotecas e recursos", "Mostra o que está instalado (Pillow, openpyxl...) "
          "e instala o que falta.", "Verificar",
          lambda: JanelaRequisitos(janela, ao_reiniciar=app.trocar_usuario), "Azul.TButton")

    # Ajusta a altura ao conteúdo (nada cortado), sem passar da tela
    janela.update_idletasks()
    altura = min(janela.winfo_reqheight(), janela.winfo_screenheight() - 80)
    janela.geometry(f"{max(980, janela.winfo_reqwidth())}x{altura}")
