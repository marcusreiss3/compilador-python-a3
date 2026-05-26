# -*- coding: utf-8 -*-
"""
Analisador Léxico (Scanner / Lexer)
-----------------------------------
Transforma o código-fonte (texto bruto) em uma lista de Tokens.
Cada Token guarda: tipo, valor, linha, coluna.

Esta etapa NÃO é o foco do trabalho (que é a Análise Sintática), mas é
necessária para alimentar o parser. Também serve para o parser receber
tokens "já prontos" — basta instanciar Token(...) manualmente.
"""

from dataclasses import dataclass
from typing import List, Optional


# ---------- Tipos de Token ----------
class TipoToken:
    TIPO       = "TIPO"        # int, float
    ID         = "ID"          # nomes de variáveis
    NUM        = "NUM"         # literais numéricos
    ASSIGN     = "ASSIGN"      # =
    PLUS       = "PLUS"        # +
    MINUS      = "MINUS"       # -
    STAR       = "STAR"        # *
    SLASH      = "SLASH"       # /
    LPAREN     = "LPAREN"      # (
    RPAREN     = "RPAREN"      # )
    SEMI       = "SEMI"        # ;
    EOF        = "EOF"         # fim de arquivo


@dataclass
class Token:
    tipo: str
    valor: str
    linha: int = 0
    coluna: int = 0

    def __repr__(self) -> str:
        return f"Token({self.tipo}, '{self.valor}', L{self.linha}:C{self.coluna})"


# ---------- Palavras-chave reservadas ----------
PALAVRAS_RESERVADAS = {
    "int":   TipoToken.TIPO,
    "float": TipoToken.TIPO,
}


class ErroLexico(Exception):
    """Erro de caractere inválido / token não reconhecido."""
    pass


class Lexer:
    """
    Lexer simples baseado em varredura caractere a caractere.
    Implementa um AFD implícito (cada `if` é um estado).
    """

    def __init__(self, codigo: str):
        self.codigo = codigo
        self.pos = 0
        self.linha = 1
        self.coluna = 1

    # ---- utilidades de navegação ----
    def _olhar(self, offset: int = 0) -> Optional[str]:
        p = self.pos + offset
        if p >= len(self.codigo):
            return None
        return self.codigo[p]

    def _avancar(self) -> str:
        c = self.codigo[self.pos]
        self.pos += 1
        if c == "\n":
            self.linha += 1
            self.coluna = 1
        else:
            self.coluna += 1
        return c

    # ---- reconhecedores ----
    def _ler_numero(self) -> Token:
        ini_linha, ini_col = self.linha, self.coluna
        buf = ""
        while self._olhar() is not None and self._olhar().isdigit():
            buf += self._avancar()
        # parte fracionária opcional (float literal)
        if self._olhar() == "." and self._olhar(1) is not None and self._olhar(1).isdigit():
            buf += self._avancar()  # consome '.'
            while self._olhar() is not None and self._olhar().isdigit():
                buf += self._avancar()
        return Token(TipoToken.NUM, buf, ini_linha, ini_col)

    def _ler_identificador(self) -> Token:
        ini_linha, ini_col = self.linha, self.coluna
        buf = ""
        while self._olhar() is not None and (self._olhar().isalnum() or self._olhar() == "_"):
            buf += self._avancar()
        tipo = PALAVRAS_RESERVADAS.get(buf, TipoToken.ID)
        return Token(tipo, buf, ini_linha, ini_col)

    # ---- API principal ----
    def tokenizar(self) -> List[Token]:
        tokens: List[Token] = []
        while self.pos < len(self.codigo):
            c = self._olhar()

            # espaços em branco e quebras de linha
            if c.isspace():
                self._avancar()
                continue

            # comentários de linha estilo // ... \n
            if c == "/" and self._olhar(1) == "/":
                while self._olhar() is not None and self._olhar() != "\n":
                    self._avancar()
                continue

            ini_linha, ini_col = self.linha, self.coluna

            if c.isdigit():
                tokens.append(self._ler_numero())
                continue
            if c.isalpha() or c == "_":
                tokens.append(self._ler_identificador())
                continue

            # símbolos de um caractere
            simbolos = {
                "=": TipoToken.ASSIGN,
                "+": TipoToken.PLUS,
                "-": TipoToken.MINUS,
                "*": TipoToken.STAR,
                "/": TipoToken.SLASH,
                "(": TipoToken.LPAREN,
                ")": TipoToken.RPAREN,
                ";": TipoToken.SEMI,
            }
            if c in simbolos:
                self._avancar()
                tokens.append(Token(simbolos[c], c, ini_linha, ini_col))
                continue

            raise ErroLexico(
                f"Caractere inválido '{c}' na linha {self.linha}, coluna {self.coluna}"
            )

        tokens.append(Token(TipoToken.EOF, "<EOF>", self.linha, self.coluna))
        return tokens


# ---------- helper para depuração ----------
def imprimir_tokens(tokens: List[Token]) -> None:
    print("\n=== TOKENS GERADOS ===")
    for i, t in enumerate(tokens):
        print(f"  [{i:>2}] {t}")
    print()


if __name__ == "__main__":
    # teste rápido
    src = "int x = 10;\nfloat y = (x + 3) * 2;"
    toks = Lexer(src).tokenizar()
    imprimir_tokens(toks)
