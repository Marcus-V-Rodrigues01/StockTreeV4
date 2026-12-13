"""
Importação e exportação de planilhas (planilhas.py)

Importar (CSV ou XLSX) acontece em três etapas, para nunca gravar metade de um arquivo:
    1. ler_planilha(caminho)  -> linhas da planilha como dicionários
    2. validar(linhas)        -> produtos válidos + lista de erros com o número da linha
    3. importar(con, ...)     -> grava tudo numa transação (só se não houver erros)

Produto que já existe (mesmo nome, descrição e local) segue o modo escolhido:
    "somar"      soma a quantidade da planilha ao estoque (vira uma ENTRADA)
    "substituir" troca a quantidade pela da planilha (inventário: ENTRADA ou SAIDA da diferença)
    "pular"      não mexe no produto

Colunas aceitas (maiúsculas, acentos e "_" não importam):
    nome*, local*, descricao, quantidade, quantidade_minima      (* obrigatórias)

CSV usa só a biblioteca padrão. XLSX precisa do openpyxl (pip install openpyxl).

Autores: Marcus Rodrigues e Caio Vinicius Santana
"""

import csv
from datetime import datetime
from pathlib import Path

from main import normalizar

try:  # openpyxl é opcional: sem ele, só CSV
    from openpyxl import load_workbook

    TEM_OPENPYXL = True
except ImportError:
    TEM_OPENPYXL = False

COLUNAS = ("nome", "descricao", "local", "quantidade", "quantidade_minima")
OBRIGATORIAS = ("nome", "local")
MODOS = {
    "somar": "Somar à quantidade atual",
    "substituir": "Substituir a quantidade (inventário)",
    "pular": "Pular (não mexer)",
}
FORMATOS_ARQUIVO = (
    [("Planilhas", "*.csv *.xlsx"), ("CSV", "*.csv"), ("Excel", "*.xlsx")]
    if TEM_OPENPYXL
    else [("Planilhas CSV", "*.csv")]
)

# Nomes de coluna que a planilha pode usar para cada campo
_APELIDOS = {
    "nome": "nome", "produto": "nome", "item": "nome",
    "descricao": "descricao", "detalhes": "descricao",
    "local": "local", "localizacao": "local", "lugar": "local",
    "quantidade": "quantidade", "qtd": "quantidade", "saldo": "quantidade",
    "estoque": "quantidade",
    "quantidade minima": "quantidade_minima", "qtd minima": "quantidade_minima",
    "minimo": "quantidade_minima", "estoque minimo": "quantidade_minima",
}


class ErroPlanilha(Exception):
    """Problema no arquivo como um todo. 'codigo' vai para a caixa de erro."""

    def __init__(self, mensagem: str, codigo: str):
        super().__init__(mensagem)
        self.codigo = codigo


# =============================================================================
# 1. LER
# =============================================================================

def _coluna(cabecalho: str) -> str:
    """Traduz o nome da coluna da planilha para o campo do banco ('' se desconhecida)."""
    chave = " ".join(normalizar(cabecalho).replace("_", " ").split())
    return _APELIDOS.get(chave, "")


def _ler_csv(caminho: Path) -> list:
    bruto = caminho.read_bytes()
    try:
        texto = bruto.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = bruto.decode("cp1252")  # CSV comum salvo pelo Excel no Windows
    primeira = texto.splitlines()[0] if texto.strip() else ""
    separador = ";" if primeira.count(";") > primeira.count(",") else ","  # Excel em português usa ";"
    return list(csv.reader(texto.splitlines(), delimiter=separador))


def _ler_xlsx(caminho: Path) -> list:
    if not TEM_OPENPYXL:
        raise ErroPlanilha(
            "Arquivos .xlsx precisam da biblioteca openpyxl.\n\n"
            "Instale com:  pip install openpyxl\n"
            "ou salve a planilha como CSV (Arquivo › Salvar como › CSV).",
            "E603",
        )
    planilha = load_workbook(caminho, read_only=True, data_only=True)
    try:
        folha = planilha.active
        return [
            ["" if valor is None else str(valor) for valor in linha]
            for linha in folha.iter_rows(values_only=True)
        ]
    finally:
        planilha.close()


def ler_planilha(caminho: str) -> list:
    """Lê a planilha e devolve uma lista de dicionários {campo: texto, '_linha': n}."""
    arquivo = Path(caminho)
    try:
        linhas = _ler_xlsx(arquivo) if arquivo.suffix.lower() == ".xlsx" else _ler_csv(arquivo)
    except ErroPlanilha:
        raise
    except Exception as erro:
        raise ErroPlanilha(f"Não foi possível ler o arquivo:\n{erro}", "E605")

    linhas = [l for l in linhas if any(str(c).strip() for c in l)]  # Ignora linhas vazias
    if len(linhas) < 2:
        raise ErroPlanilha(
            "A planilha está vazia ou só tem o cabeçalho.\n"
            "A primeira linha deve ter os nomes das colunas e as seguintes, os produtos.",
            "E601",
        )

    campos = [_coluna(c) for c in linhas[0]]
    faltando = [c for c in OBRIGATORIAS if c not in campos]
    if faltando:
        raise ErroPlanilha(
            f"Faltam as colunas obrigatórias: {', '.join(faltando)}.\n\n"
            f"Colunas esperadas: {', '.join(COLUNAS)}.\n"
            "Dica: use o modelo em Configurações › Baixar modelo de planilha.",
            "E602",
        )

    resultado = []
    for numero, valores in enumerate(linhas[1:], start=2):  # Linha 1 é o cabeçalho
        registro = {"_linha": numero}
        for campo, valor in zip(campos, valores):
            if campo:
                registro[campo] = str(valor).strip()
        resultado.append(registro)
    return resultado


# =============================================================================
# 2. VALIDAR
# =============================================================================

def _inteiro(texto: str):
    """'10', '10.0' ou '10,0' -> 10. Vazio -> 0. Devolve None se não for inteiro >= 0."""
    texto = (texto or "").strip().replace(",", ".")
    if not texto:
        return 0
    try:
        numero = float(texto)
    except ValueError:
        return None
    if not numero.is_integer() or numero < 0:
        return None
    return int(numero)


def validar(linhas: list) -> tuple:
    """Confere cada linha. Devolve (produtos, erros); produtos = dicionários prontos para gravar."""
    produtos, erros = [], []
    for registro in linhas:
        n = registro["_linha"]
        nome, local = registro.get("nome", ""), registro.get("local", "")
        problemas = []
        if not nome:
            problemas.append("nome vazio")
        if not local:
            problemas.append("local vazio")
        qtd = _inteiro(registro.get("quantidade", ""))
        minimo = _inteiro(registro.get("quantidade_minima", ""))
        if qtd is None:
            problemas.append(f"quantidade inválida ({registro.get('quantidade')!r})")
        if minimo is None:
            problemas.append(f"quantidade mínima inválida ({registro.get('quantidade_minima')!r})")
        if problemas:
            erros.append(f"Linha {n}: " + ", ".join(problemas))
            continue
        produtos.append({
            "linha": n, "nome": nome, "descricao": registro.get("descricao", ""),
            "local": local, "quantidade": qtd, "quantidade_minima": minimo,
        })
    return produtos, erros


# =============================================================================
# 3. PLANEJAR E IMPORTAR
# =============================================================================

def _existente(con, produto: dict):
    return con.execute(
        "SELECT id, quantidade FROM itens WHERE nome = ? AND descricao = ? AND local = ?",
        (produto["nome"], produto["descricao"], produto["local"]),
    ).fetchone()


def planejar(con, produtos: list, modo: str) -> list:
    """
    Simula a importação sem gravar nada (para a prévia).
    Devolve lista de (produto, acao, quantidade_atual, quantidade_final).
    Linhas repetidas na própria planilha são levadas em conta em ordem.
    """
    plano, simulado = [], {}  # simulado: chave do produto -> quantidade depois das linhas anteriores
    for p in produtos:
        chave = (p["nome"], p["descricao"], p["local"])
        if chave in simulado:
            atual = simulado[chave]
        else:
            linha = _existente(con, p)
            atual = linha[1] if linha else None
        if atual is None:
            acao, final = "novo", p["quantidade"]
        elif modo == "somar":
            acao, final = "somar", atual + p["quantidade"]
        elif modo == "substituir":
            acao, final = "substituir", p["quantidade"]
        else:
            acao, final = "pular", atual
        simulado[chave] = final
        plano.append((p, acao, atual, final))
    return plano


def importar(con, produtos: list, modo: str, usuario: str) -> dict:
    """Grava a planilha numa única transação. Devolve a contagem por ação."""
    contagem = {"novo": 0, "somar": 0, "substituir": 0, "pular": 0}
    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def movimento(item_id, nome, tipo, quantidade, observacao):
        con.execute(
            """INSERT INTO movimentacoes
               (item_id, produto_nome, tipo, quantidade, observacao, usuario, data_hora)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (item_id, nome, tipo, quantidade, observacao, usuario, agora),
        )

    with con:  # Tudo ou nada
        for p in produtos:
            linha = _existente(con, p)
            if linha is None:
                cursor = con.execute(
                    """INSERT INTO itens (nome, descricao, local, quantidade, quantidade_minima)
                       VALUES (?, ?, ?, ?, ?)""",
                    (p["nome"], p["descricao"], p["local"], p["quantidade"], p["quantidade_minima"]),
                )
                if p["quantidade"] > 0:
                    movimento(cursor.lastrowid, p["nome"], "ENTRADA", p["quantidade"],
                              "Importado de planilha")
                contagem["novo"] += 1
                continue

            item_id, atual = linha
            if modo == "pular":
                contagem["pular"] += 1
                continue
            final = atual + p["quantidade"] if modo == "somar" else p["quantidade"]
            con.execute(
                "UPDATE itens SET quantidade = ?, quantidade_minima = ? WHERE id = ?",
                (final, p["quantidade_minima"], item_id),
            )
            diferenca = final - atual
            if diferenca:
                movimento(item_id, p["nome"], "ENTRADA" if diferenca > 0 else "SAIDA",
                          abs(diferenca), f"Importado de planilha ({modo}): {atual} → {final}")
            contagem[modo] += 1
    return contagem


# =============================================================================
# MODELO E EXPORTAÇÕES (CSV com ";" e UTF-8, que o Excel em português abre direto)
# =============================================================================

def _gravar_csv(caminho: str, cabecalho: list, linhas):
    with open(caminho, "w", newline="", encoding="utf-8-sig") as arquivo:
        escritor = csv.writer(arquivo, delimiter=";")
        escritor.writerow(cabecalho)
        escritor.writerows(linhas)


def salvar_modelo(caminho: str):
    """Planilha modelo com o cabeçalho certo e dois exemplos."""
    _gravar_csv(caminho, list(COLUNAS), [
        ["Resistor", "10k 1/4W", "Armário A", 50, 10],
        ["LED vermelho", "5mm", "Maleta org.1.12.1", 100, 20],
    ])


def exportar_estoque(con, caminho: str) -> int:
    linhas = con.execute(
        """SELECT nome, descricao, local, quantidade, quantidade_minima
           FROM itens ORDER BY nome, descricao, local"""
    ).fetchall()
    _gravar_csv(caminho, list(COLUNAS), linhas)  # Mesmo formato da importação
    return len(linhas)


def exportar_historico(con, caminho: str) -> int:
    linhas = con.execute(
        """SELECT data_hora, produto_nome, tipo, quantidade, usuario, observacao
           FROM movimentacoes ORDER BY id"""
    ).fetchall()
    _gravar_csv(caminho, ["data_hora", "produto", "tipo", "quantidade", "responsavel", "observacao"],
                linhas)
    return len(linhas)
