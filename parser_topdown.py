# -*- coding: utf-8 -*-
"""
Parser Top-Down — Análise Descendente Recursiva.

Cada não-terminal da gramática vira uma função. A árvore é construída
das raízes para as folhas: começamos por `programa()`, que chama
`comando()`, que chama `expressao()`, etc.

Gramática implementada (EBNF):
    <programa>   ::= <comando>+
    <comando>    ::= <declaracao> | <atribuicao>
    <declaracao> ::= TIPO ID "=" <expressao> ";"
    <atribuicao> ::= ID "=" <expressao> ";"
    <expressao>  ::= <termo> (("+" | "-") <termo>)*
    <termo>      ::= <fator> (("*" | "/") <fator>)*
    <fator>      ::= NUM | ID | "(" <expressao> ")"

O `observer` (callback) é chamado a cada nó terminado — usado pelo
visualizador para desenhar a AST em tempo real.
"""

from typing import Callable, List, Optional
from lexer import Token, TipoToken
from ast_node import NoAST


class ErroSintatico(Exception):
    pass


class ParserTopDown:
    def __init__(
        self,
        tokens: List[Token],
        observer: Optional[Callable[[NoAST, str], None]] = None,
    ):
        self.tokens = tokens
        self.pos = 0
        # observer(no, evento) onde evento ∈ {"entrar", "criar", "concluir"}
        self.observer = observer or (lambda no, ev: None)
        # raiz_em_construcao: o visualizador consulta isto para desenhar
        # o estado atual da árvore enquanto o parser desce recursivamente.
        self.raiz_em_construcao: Optional[NoAST] = None

    # ---------- utilidades ----------
    def _atual(self) -> Token:
        return self.tokens[self.pos]

    def _consumir(self, tipo_esperado: str) -> Token:
        tok = self._atual()
        if tok.tipo != tipo_esperado:
            raise ErroSintatico(
                f"Erro sintático em L{tok.linha}:C{tok.coluna} — "
                f"esperado {tipo_esperado}, encontrado {tok.tipo} ('{tok.valor}')"
            )
        self.pos += 1
        return tok

    # ---------- não-terminais ----------
    def programa(self) -> NoAST:
        no = NoAST("Programa")
        self.raiz_em_construcao = no
        self.observer(no, "criar")
        while self._atual().tipo != TipoToken.EOF:
            no.adicionar(self.comando())
            self.observer(no, "concluir")
        return no

    def comando(self) -> NoAST:
        if self._atual().tipo == TipoToken.TIPO:
            return self.declaracao()
        if self._atual().tipo == TipoToken.ID:
            return self.atribuicao()
        t = self._atual()
        raise ErroSintatico(
            f"Erro sintático em L{t.linha}:C{t.coluna} — "
            f"esperado início de comando (tipo ou identificador), "
            f"encontrado {t.tipo} ('{t.valor}')"
        )

    def declaracao(self) -> NoAST:
        no = NoAST("Declaracao")
        self.observer(no, "criar")

        tipo_tok = self._consumir(TipoToken.TIPO)
        no.adicionar(NoAST(f"tipo: {tipo_tok.valor}", token=tipo_tok))
        self.observer(no, "concluir")

        id_tok = self._consumir(TipoToken.ID)
        no.adicionar(NoAST(f"id: {id_tok.valor}", token=id_tok))
        self.observer(no, "concluir")

        self._consumir(TipoToken.ASSIGN)
        no.adicionar(self.expressao())
        self.observer(no, "concluir")

        self._consumir(TipoToken.SEMI)
        return no

    def atribuicao(self) -> NoAST:
        no = NoAST("Atribuicao")
        self.observer(no, "criar")

        id_tok = self._consumir(TipoToken.ID)
        no.adicionar(NoAST(f"id: {id_tok.valor}", token=id_tok))
        self.observer(no, "concluir")

        self._consumir(TipoToken.ASSIGN)
        no.adicionar(self.expressao())
        self.observer(no, "concluir")

        self._consumir(TipoToken.SEMI)
        return no

    def expressao(self) -> NoAST:
        # <termo> (("+" | "-") <termo>)*
        esq = self.termo()
        while self._atual().tipo in (TipoToken.PLUS, TipoToken.MINUS):
            op_tok = self._consumir(self._atual().tipo)
            no_op = NoAST(op_tok.valor, token=op_tok)
            no_op.adicionar(esq)
            self.observer(no_op, "criar")
            dir_ = self.termo()
            no_op.adicionar(dir_)
            self.observer(no_op, "concluir")
            esq = no_op
        return esq

    def termo(self) -> NoAST:
        # <fator> (("*" | "/") <fator>)*
        esq = self.fator()
        while self._atual().tipo in (TipoToken.STAR, TipoToken.SLASH):
            op_tok = self._consumir(self._atual().tipo)
            no_op = NoAST(op_tok.valor, token=op_tok)
            no_op.adicionar(esq)
            self.observer(no_op, "criar")
            dir_ = self.fator()
            no_op.adicionar(dir_)
            self.observer(no_op, "concluir")
            esq = no_op
        return esq

    def fator(self) -> NoAST:
        tok = self._atual()
        if tok.tipo == TipoToken.NUM:
            self._consumir(TipoToken.NUM)
            no = NoAST(tok.valor, token=tok)
            self.observer(no, "criar")
            return no
        if tok.tipo == TipoToken.ID:
            self._consumir(TipoToken.ID)
            no = NoAST(tok.valor, token=tok)
            self.observer(no, "criar")
            return no
        if tok.tipo == TipoToken.LPAREN:
            self._consumir(TipoToken.LPAREN)
            no = self.expressao()
            self._consumir(TipoToken.RPAREN)
            return no
        raise ErroSintatico(
            f"Erro sintático em L{tok.linha}:C{tok.coluna} — "
            f"esperado NUM, ID ou '(', encontrado {tok.tipo} ('{tok.valor}')"
        )

    # ---------- entrada ----------
    def analisar(self) -> NoAST:
        raiz = self.programa()
        if self._atual().tipo != TipoToken.EOF:
            t = self._atual()
            raise ErroSintatico(
                f"Erro sintático em L{t.linha}:C{t.coluna} — "
                f"tokens restantes após fim do programa: {t}"
            )
        return raiz
