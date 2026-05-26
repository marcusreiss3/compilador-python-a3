# -*- coding: utf-8 -*-
"""
Entrypoint do projeto de Análise Sintática.

Uso:
    python main.py

Permite:
  1. Digitar/colar um código-fonte ou usar exemplos prontos
  2. Ver os tokens gerados pela análise léxica
  3. Escolher o parser (Top-Down ou Bottom-Up)
  4. Ver a AST sendo construída em tempo real (janela Tkinter)
  5. Ver a árvore final em modo texto + o histórico de passos (bottom-up)
"""

import sys
import traceback

from lexer import Lexer, imprimir_tokens, ErroLexico
from parser_topdown import ParserTopDown, ErroSintatico as ErroTD
from parser_bottomup import ParserBottomUp, ErroSintatico as ErroBU
from visualizer import Visualizador


EXEMPLOS = {
    "1": ("Declaração simples", "int x = 10;"),
    "2": ("Expressão com precedência", "int y = 2 + 3 * 4;"),
    "3": ("Múltiplos comandos", "int a = 5;\nint b = a + 2;\nb = b * 3;"),
    "4": ("Com parênteses", "float z = (10 + 2) * (3 - 1);"),
    "5": ("Erro sintático (faltando ;)", "int x = 10\nint y = 20;"),
}


def banner(texto: str, char: str = "=") -> None:
    print()
    print(char * 70)
    print(texto)
    print(char * 70)


def escolher_codigo() -> str:
    banner("ANÁLISE SINTÁTICA — TCC Compiladores")
    print("Escolha a fonte do código-fonte:")
    print("  [1-5] Exemplos prontos")
    print("  [m]   Digitar/colar manualmente")
    print("  [t]   Receber TOKENS já prontos (sem passar pelo lexer)")
    print()
    for k, (titulo, src) in EXEMPLOS.items():
        print(f"   {k}. {titulo:<30}  ->  {src.replace(chr(10), ' ⏎ ')}")
    print()
    op = input(">>> ").strip().lower()

    if op in EXEMPLOS:
        _, src = EXEMPLOS[op]
        return src
    if op == "m":
        print("Cole o código (termine com uma linha contendo apenas '###'):")
        linhas = []
        while True:
            try:
                ln = input()
            except EOFError:
                break
            if ln.strip() == "###":
                break
            linhas.append(ln)
        return "\n".join(linhas)
    if op == "t":
        # Modo "tokens prontos": permite injetar tokens manualmente.
        # Aceitamos um pseudo-código simples para criar tokens à mão.
        print("Digite os tokens, um por linha, no formato:  TIPO valor")
        print("Tipos válidos: TIPO ID NUM ASSIGN PLUS MINUS STAR SLASH "
              "LPAREN RPAREN SEMI EOF")
        print("Termine com uma linha 'EOF'.")
        from lexer import Token, TipoToken
        toks = []
        while True:
            try:
                ln = input().strip()
            except EOFError:
                break
            if not ln:
                continue
            partes = ln.split(maxsplit=1)
            if partes[0].upper() == "EOF":
                toks.append(Token(TipoToken.EOF, "<EOF>"))
                break
            tipo = partes[0].upper()
            valor = partes[1] if len(partes) > 1 else tipo
            toks.append(Token(tipo, valor))
        return toks  # retornamos a lista direto (curto-circuito)
    return EXEMPLOS["1"][1]


def escolher_parser() -> str:
    print()
    print("Escolha o parser:")
    print("  [1] Top-Down  (Descendente Recursivo)")
    print("  [2] Bottom-Up (Shift-Reduce)")
    print("  [3] Os DOIS em sequência (compara visualmente)")
    op = input(">>> ").strip()
    return {"1": "td", "2": "bu", "3": "ambos"}.get(op, "td")


def escolher_delay() -> float:
    print()
    print("Velocidade da animação (segundos por passo):")
    print("  [1] Lento   0.8s")
    print("  [2] Normal  0.45s (default)")
    print("  [3] Rápido  0.15s")
    print("  [4] Instantâneo  0s")
    op = input(">>> ").strip()
    return {"1": 0.8, "2": 0.45, "3": 0.15, "4": 0.0}.get(op, 0.45)


def executar_topdown(tokens, delay):
    banner("PARSER TOP-DOWN (Descendente Recursivo)", "-")
    parser = ParserTopDown(tokens)
    viz = Visualizador(modo="topdown", parser=parser,
                       titulo="Top-Down — AST em construção",
                       delay=delay)
    parser.observer = viz.notificar
    try:
        arvore = parser.analisar()
    except ErroTD as e:
        print(f"\n❌  {e}\n")
        viz.lbl_status.config(text=f"ERRO: {e}")
        viz.finalizar(mensagem=f"ERRO: {e}")
        return None
    print("\nÁrvore final:\n")
    print(arvore.imprimir())
    viz.finalizar()
    return arvore


def executar_bottomup(tokens, delay):
    banner("PARSER BOTTOM-UP (Shift-Reduce)", "-")
    parser = ParserBottomUp(tokens)
    viz = Visualizador(modo="bottomup", parser=parser,
                       titulo="Bottom-Up — AST em construção (Shift-Reduce)",
                       delay=delay)
    parser.observer = viz.notificar
    try:
        arvore = parser.analisar()
    except ErroBU as e:
        print(f"\n❌  {e}\n")
        viz.lbl_status.config(text=f"ERRO: {e}")
        viz.finalizar(mensagem=f"ERRO: {e}")
        return None
    print("\nÁrvore final:\n")
    print(arvore.imprimir())
    print("\nHistórico de passos do Shift-Reduce:\n")
    print(parser.imprimir_passos())
    viz.finalizar()
    return arvore


def main():
    fonte = escolher_codigo()

    # Modo "tokens prontos" — fonte já é uma lista de Token
    if isinstance(fonte, list):
        tokens = fonte
        print(f"\nUsando {len(tokens)} tokens fornecidos manualmente.")
    else:
        print(f"\nCódigo-fonte:\n---\n{fonte}\n---")
        try:
            tokens = Lexer(fonte).tokenizar()
        except ErroLexico as e:
            print(f"\n❌  Erro léxico: {e}")
            sys.exit(1)
        imprimir_tokens(tokens)

    qual = escolher_parser()
    delay = escolher_delay()

    if qual == "td":
        executar_topdown(tokens, delay)
    elif qual == "bu":
        executar_bottomup(tokens, delay)
    else:
        executar_topdown(tokens, delay)
        executar_bottomup(tokens, delay)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[interrompido]")
    except Exception as e:
        print(f"\nErro inesperado: {e}")
        traceback.print_exc()
