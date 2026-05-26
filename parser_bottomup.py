# -*- coding: utf-8 -*-
"""
Parser Bottom-Up — Análise Ascendente Shift-Reduce.

Diferente do top-down (que constrói a árvore da raiz para as folhas),
o bottom-up monta a árvore das folhas para a raiz, usando uma pilha:

    SHIFT  — empilha o próximo token da entrada.
    REDUCE — quando o topo da pilha casa com o lado direito de uma regra
             gramatical, troca-se aquele trecho pelo lado esquerdo da
             regra, criando o nó correspondente da AST.

A decisão SHIFT vs REDUCE é resolvida com 1 token de lookahead (estilo
LR(1)), respeitando precedência: '*' e '/' têm precedência maior que
'+' e '-', então não reduzimos F→T se o próximo token for '*' ou '/'.

Esta implementação é didática (LR "manual"); ferramentas de produção
(Yacc/Bison/ANTLR) geram tabelas de ACTION/GOTO automaticamente.

O `observer` é chamado a cada redução — usado para desenhar a AST em
tempo real conforme os nós são CRIADOS de baixo para cima.
"""

from typing import Callable, List, Optional, Tuple
from lexer import Token, TipoToken
from ast_node import NoAST


class ErroSintatico(Exception):
    pass


class ItemPilha:
    """Item da pilha: ou é um terminal (com Token), ou um não-terminal (com NoAST)."""

    def __init__(self, simbolo: str, no: Optional[NoAST] = None, token: Optional[Token] = None):
        self.simbolo = simbolo
        self.no = no
        self.token = token

    def __repr__(self) -> str:
        if self.token and self.no is None:
            return f"{self.simbolo}"
        return self.simbolo


class ParserBottomUp:
    def __init__(
        self,
        tokens: List[Token],
        observer: Optional[Callable[[NoAST, str], None]] = None,
    ):
        self.tokens = tokens
        self.pos = 0
        self.pilha: List[ItemPilha] = []
        self.observer = observer or (lambda no, ev: None)
        # histórico de passos: (snapshot da pilha, token atual, ação)
        self.passos: List[Tuple[List[str], Token, str]] = []

    # ---------- utilidades ----------
    def _atual(self) -> Token:
        return self.tokens[self.pos]

    def _registrar(self, acao: str) -> None:
        snapshot = [it.simbolo for it in self.pilha]
        self.passos.append((snapshot, self._atual(), acao))

    def _shift(self) -> None:
        tok = self._atual()
        # cria nó-folha já para NUM e ID (serão usados na construção da AST)
        no = NoAST(tok.valor, token=tok) if tok.tipo in (TipoToken.NUM, TipoToken.ID) else None
        self.pilha.append(ItemPilha(tok.tipo, no=no, token=tok))
        self.pos += 1
        self._registrar(f"SHIFT {tok.tipo}")

    def _reduzir(self, n: int, novo_simbolo: str, criar_no: Callable) -> None:
        topo = self.pilha[-n:]
        self.pilha = self.pilha[:-n]
        novo_no = criar_no(topo)
        self.pilha.append(ItemPilha(novo_simbolo, no=novo_no))
        if novo_no is not None:
            self.observer(novo_no, "criar")
        regra_str = " ".join(it.simbolo for it in topo)
        self._registrar(f"REDUCE  {regra_str}  →  {novo_simbolo}")

    # ---------- tabela de regras de redução ----------
    def _tentar_reduzir(self) -> bool:
        """
        Tenta aplicar a primeira regra possível olhando o topo da pilha
        e o lookahead. Retorna True se reduziu, False caso contrário.
        """
        if not self.pilha:
            return False

        topo = self.pilha[-1].simbolo
        prox = self._atual().tipo
        n = len(self.pilha)

        # ----- Comandos completos (statements) -----
        # Declaração:  TIPO ID = E ;   →  C
        if n >= 5 \
           and self.pilha[-5].simbolo == TipoToken.TIPO \
           and self.pilha[-4].simbolo == TipoToken.ID \
           and self.pilha[-3].simbolo == TipoToken.ASSIGN \
           and self.pilha[-2].simbolo == "E" \
           and self.pilha[-1].simbolo == TipoToken.SEMI:
            def criar(its):
                no = NoAST("Declaracao")
                no.adicionar(NoAST(f"tipo: {its[0].token.valor}", token=its[0].token))
                no.adicionar(NoAST(f"id: {its[1].token.valor}", token=its[1].token))
                no.adicionar(its[3].no)
                return no
            self._reduzir(5, "C", criar)
            return True

        # Atribuição:  ID = E ;   →  C
        # (cuidado: só vale quando o item ANTES do ID NÃO é TIPO)
        if n >= 4 \
           and self.pilha[-4].simbolo == TipoToken.ID \
           and self.pilha[-3].simbolo == TipoToken.ASSIGN \
           and self.pilha[-2].simbolo == "E" \
           and self.pilha[-1].simbolo == TipoToken.SEMI \
           and not (n >= 5 and self.pilha[-5].simbolo == TipoToken.TIPO):
            def criar(its):
                no = NoAST("Atribuicao")
                no.adicionar(NoAST(f"id: {its[0].token.valor}", token=its[0].token))
                no.adicionar(its[2].no)
                return no
            self._reduzir(4, "C", criar)
            return True

        # ----- Expressões aritméticas -----
        # T * F → T    |    T / F → T
        if n >= 3 \
           and self.pilha[-3].simbolo == "T" \
           and self.pilha[-2].simbolo in (TipoToken.STAR, TipoToken.SLASH) \
           and self.pilha[-1].simbolo == "F":
            def criar(its):
                op = its[1].token.valor
                no = NoAST(op, token=its[1].token)
                no.adicionar(its[0].no)
                no.adicionar(its[2].no)
                return no
            self._reduzir(3, "T", criar)
            return True

        # E + T → E    |    E - T → E
        # Só reduz se o próximo não for '*' ou '/' (precedência mais alta)
        if n >= 3 \
           and self.pilha[-3].simbolo == "E" \
           and self.pilha[-2].simbolo in (TipoToken.PLUS, TipoToken.MINUS) \
           and self.pilha[-1].simbolo == "T" \
           and prox not in (TipoToken.STAR, TipoToken.SLASH):
            def criar(its):
                op = its[1].token.valor
                no = NoAST(op, token=its[1].token)
                no.adicionar(its[0].no)
                no.adicionar(its[2].no)
                return no
            self._reduzir(3, "E", criar)
            return True

        # ( E ) → F
        if n >= 3 \
           and self.pilha[-3].simbolo == TipoToken.LPAREN \
           and self.pilha[-2].simbolo == "E" \
           and self.pilha[-1].simbolo == TipoToken.RPAREN:
            self._reduzir(3, "F", lambda its: its[1].no)
            return True

        # ----- Folhas e promoções F → T → E -----
        # NUM → F    (sempre seguro)
        if topo == TipoToken.NUM:
            self._reduzir(1, "F", lambda its: its[0].no)
            return True

        # ID → F  — MAS não reduzir se o ID inicia uma atribuição (ID =)
        if topo == TipoToken.ID and prox != TipoToken.ASSIGN:
            self._reduzir(1, "F", lambda its: its[0].no)
            return True

        # F → T   — INCONDICIONAL. A precedência é garantida porque a regra
        # T * F → T é verificada ANTES desta (e remove o F antes que ele
        # vire T). Se chegamos aqui com F no topo, é porque não há um
        # 'T *' embaixo aguardando.
        if topo == "F":
            self._reduzir(1, "T", lambda its: its[0].no)
            return True

        # T → E   — só reduz se o próximo NÃO for '*' ou '/'
        if topo == "T" and prox not in (TipoToken.STAR, TipoToken.SLASH):
            self._reduzir(1, "E", lambda its: its[0].no)
            return True

        return False

    # ---------- entrada ----------
    def analisar(self) -> NoAST:
        self._registrar("INÍCIO")

        while True:
            # 1) sempre tenta reduzir o máximo possível
            if self._tentar_reduzir():
                continue

            # 2) se não consegue reduzir, e ainda há entrada, faz shift
            if self._atual().tipo != TipoToken.EOF:
                self._shift()
                continue

            # 3) sem entrada e sem redução: ou aceitamos ou erro
            break

        # No fim, a pilha deve conter apenas itens C (comandos completos)
        if not self.pilha or any(it.simbolo != "C" for it in self.pilha):
            simbolos = [it.simbolo for it in self.pilha]
            t = self._atual()
            raise ErroSintatico(
                f"Erro sintático ao finalizar — pilha inesperada {simbolos} "
                f"em L{t.linha}:C{t.coluna}. "
                f"Há tokens não absorvidos ou expressão incompleta."
            )

        # Constrói o nó raiz Programa agregando todos os comandos
        raiz = NoAST("Programa")
        for it in self.pilha:
            raiz.adicionar(it.no)
        self.observer(raiz, "criar")
        return raiz

    # ---------- impressão dos passos (debug / relatório) ----------
    def imprimir_passos(self) -> str:
        linhas = []
        linhas.append(f"{'#':>3} | {'PILHA':<55} | {'LOOKAHEAD':<15} | AÇÃO")
        linhas.append("-" * 110)
        for i, (pilha, tok, acao) in enumerate(self.passos):
            pilha_str = " ".join(pilha) if pilha else "ε"
            if len(pilha_str) > 53:
                pilha_str = "…" + pilha_str[-52:]
            linhas.append(f"{i:>3} | {pilha_str:<55} | {tok.tipo:<15} | {acao}")
        return "\n".join(linhas)
