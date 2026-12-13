"""
Módulo de busca inteligente (busca.py)

Encontra produtos mesmo quando o usuário digita com erros, sem acento,
em maiúsculas/minúsculas, no plural ou usando um sinônimo.

Como cada palavra digitada é comparada com as palavras de um produto
(da mais forte para a mais fraca):
    1. Igual ............... "resistor"  = "resistor"        nota 1.00
    2. Começo da palavra ... "resis"     → "resistor"        nota 0.97  (busca enquanto digita)
    3. Contida na palavra .. "stor"      → "resistor"        nota 0.85
    4. Sinônimo ............ "fio"       → "cabo"            nota 0.90  (aproximado)
    5. Erro de digitação ... "rezistor"  → "resistor"        nota 0.78  (aproximado)
                             "resitsor"  → "resistor"  (letras trocadas contam como 1 erro)

Regras gerais:
    - Acentos e maiúsculas são ignorados ("Eletrolítico" = "eletrolitico").
    - Plural e singular são equivalentes ("resistores" = "resistor", "leds" = "led").
    - Termos com números exigem correspondência exata ou de começo ("10k" não acha "100k").
    - Todas as palavras digitadas precisam ser encontradas (lógica E).
    - Palavras no nome valem mais que na descrição, que valem mais que no local.
    - Resultados são ordenados pela nota (mais parecido primeiro).

Complexidade (para o relatório):
    - Distância de edição (Damerau-Levenshtein) por programação dinâmica: O(m·n),
      com m e n = tamanho das duas palavras (palavras curtas → muito rápido).
    - Busca completa: O(N · P · T) comparações, com N produtos, P palavras por produto
      e T palavras digitadas. Resultados repetidos ficam em cache (lru_cache).

Autores: Marcus Rodrigues e Caio Vinicius Santana
"""

import re
import unicodedata
from difflib import get_close_matches
from functools import lru_cache

# Nota mínima para considerar que uma palavra digitada foi encontrada
NOTA_MINIMA = 0.6

# Resultados aproximados muito abaixo do melhor resultado são descartados
# (ex: "trasistor" acha "Transistor" e não mostra "Resistor")
MARGEM_APROXIMADOS = 0.1

# Peso de cada campo do produto (nome é o mais importante)
PESO_NOME, PESO_DESCRICAO, PESO_LOCAL = 1.0, 0.9, 0.85

# Grupos de palavras tratadas como equivalentes (escreva sem acento, no singular).
# Adicione os termos usados no seu laboratório.
SINONIMOS = [
    {"cabo", "fio"},
    {"interruptor", "chave", "switch"},
    {"ci", "chip", "integrado"},
    {"bateria", "pilha"},
    {"armario", "estante"},
    {"maleta", "caixa", "organizador"},
    {"protoboard", "breadboard"},
]
_GRUPO_SINONIMO = {palavra: i for i, grupo in enumerate(SINONIMOS) for palavra in grupo}

# Regras simples de plural → singular em português (ordem importa)
_PLURAIS = (
    ("oes", "ao"), ("aes", "ao"), ("ais", "al"), ("eis", "el"), ("ois", "ol"),
    ("ns", "m"), ("res", "r"), ("zes", "z"), ("s", ""),
)


# =============================================================================
# NORMALIZAÇÃO DO TEXTO
# =============================================================================

def normalizar(texto: str) -> str:
    """Remove acentos e converte para minúsculas: 'Eletrolítico' -> 'eletrolitico'."""
    sem_acentos = unicodedata.normalize("NFKD", str(texto))
    return "".join(c for c in sem_acentos if not unicodedata.combining(c)).casefold()


def singular(palavra: str) -> str:
    """Reduz plurais comuns ao singular: 'resistores' -> 'resistor', 'leds' -> 'led'."""
    if len(palavra) <= 3 or any(c.isdigit() for c in palavra):
        return palavra
    for fim, troca in _PLURAIS:
        if palavra.endswith(fim) and len(palavra) - len(fim) >= 3:
            return palavra[: -len(fim)] + troca
    return palavra


def palavras(texto: str) -> list:
    """Quebra o texto em palavras normalizadas (mantém '2.2uf', '10k', 'org.1.12.1')."""
    return [p.strip(".") for p in re.findall(r"[\w.]+", normalizar(texto)) if p.strip(".")]


# =============================================================================
# COMPARAÇÃO ENTRE DUAS PALAVRAS
# =============================================================================

def distancia(a: str, b: str, limite: int) -> int:
    """
    Distância de Damerau-Levenshtein (versão OSA): quantas inserções, remoções,
    substituições ou trocas de letras vizinhas transformam 'a' em 'b'.
    Para cedo quando passa do 'limite' (economiza tempo).
    """
    if abs(len(a) - len(b)) > limite:
        return limite + 1
    linha_antes_anterior = None
    linha_anterior = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        linha = [i] + [0] * len(b)
        for j in range(1, len(b) + 1):
            custo = 0 if a[i - 1] == b[j - 1] else 1
            linha[j] = min(
                linha_anterior[j] + 1,          # remoção
                linha[j - 1] + 1,               # inserção
                linha_anterior[j - 1] + custo,  # substituição
            )
            # Troca de duas letras vizinhas ('resitsor' x 'resistor')
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                linha[j] = min(linha[j], linha_antes_anterior[j - 2] + 1)
        if min(linha) > limite:
            return limite + 1
        linha_antes_anterior, linha_anterior = linha_anterior, linha
    return linha_anterior[-1]


def erros_tolerados(tamanho: int) -> int:
    """Palavras curtas não aceitam erro; médias aceitam 1; longas aceitam 2."""
    if tamanho <= 3:
        return 0
    return 1 if tamanho <= 6 else 2


@lru_cache(maxsize=100_000)
def comparar(termo: str, palavra: str):
    """Compara uma palavra digitada com uma palavra do produto. Devolve (nota, aproximado)."""
    if termo == palavra:
        return 1.0, False
    if len(termo) == 1:
        # Letra solta: vale inteira se for a palavra ("Armário A"), e pouco se for só o começo
        return (0.65, False) if palavra.startswith(termo) else (0.0, False)
    if palavra.startswith(termo):
        return 0.97, False
    if len(termo) >= 3 and termo in palavra:
        return 0.85, False

    grupo = _GRUPO_SINONIMO.get(termo)
    if grupo is not None and grupo == _GRUPO_SINONIMO.get(palavra):
        return 0.90, True

    # Números e códigos precisam bater exatamente (10k ≠ 100k, org.1 ≠ org.7)
    if any(c.isdigit() for c in termo):
        return 0.0, False

    limite = erros_tolerados(len(termo))
    if limite == 0:
        return 0.0, False

    nota = 0.0
    erros = distancia(termo, palavra, limite)  # palavra inteira com erro
    if erros <= limite:
        nota = 0.90 - 0.12 * erros
    if len(palavra) > len(termo):  # começo da palavra com erro (ainda digitando)
        erros = distancia(termo, palavra[: len(termo)], limite)
        if erros <= limite:
            nota = max(nota, 0.85 - 0.12 * erros)
    return nota, nota > 0


# =============================================================================
# BUSCA NOS PRODUTOS
# =============================================================================

def indexar(nome: str, descricao: str, local: str) -> list:
    """Prepara as palavras de um produto (forma original e singular) com o peso do campo."""
    return [
        (peso, [(p, singular(p)) for p in palavras(texto)])
        for peso, texto in ((PESO_NOME, nome), (PESO_DESCRICAO, descricao), (PESO_LOCAL, local))
    ]


def pontuar(termos: list, indice: list):
    """
    Dá uma nota de 0 a 1 para o produto. Devolve (nota, aproximado) ou None
    se alguma palavra digitada não foi encontrada.
    """
    soma, aproximado = 0.0, False
    for termo in termos:
        termo_singular = singular(termo)
        melhor, melhor_aprox = 0.0, False
        for peso, lista in indice:
            for original, sing in lista:
                nota, aprox = max(
                    comparar(termo, original),
                    comparar(termo_singular, sing),
                    key=lambda r: (r[0], not r[1]),  # empate: prefere o não aproximado
                )
                if nota * peso > melhor:
                    melhor, melhor_aprox = nota * peso, aprox
        if melhor < NOTA_MINIMA:
            return None
        soma += melhor
        aproximado = aproximado or melhor_aprox
    return soma / len(termos), aproximado


def buscar(consulta: str, itens) -> list:
    """
    Filtra e ordena os produtos.
    itens: sequência de tuplas (id, nome, descricao, local, quantidade).
    Devolve lista de (item, nota, aproximado), do mais parecido para o menos parecido.
    Sem texto digitado, devolve todos os itens na ordem original.
    """
    termos = palavras(consulta)
    if not termos:
        return [(item, 1.0, False) for item in itens]

    resultados = []
    for item in itens:
        _, nome, descricao, local, _ = item
        resultado = pontuar(termos, indexar(nome, descricao, local))
        if resultado:
            resultados.append((item, *resultado))
    resultados.sort(key=lambda r: (-r[1], normalizar(r[0][1])))
    if resultados:
        corte = resultados[0][1] - MARGEM_APROXIMADOS
        resultados = [r for r in resultados if not r[2] or r[1] >= corte]
    return resultados


def sugerir(consulta: str, itens) -> str:
    """Quando nada é encontrado, sugere a palavra cadastrada mais parecida ('Você quis dizer...')."""
    vocabulario = {p for _, nome, desc, local, _ in itens for p in palavras(f"{nome} {desc} {local}")}
    sugestao = []
    for termo in palavras(consulta):
        parecidas = get_close_matches(termo, vocabulario, n=1, cutoff=0.6)
        sugestao.append(parecidas[0] if parecidas else termo)
    texto = " ".join(sugestao)
    return texto if texto != " ".join(palavras(consulta)) else ""
