# -*- coding: utf-8 -*-
"""
Estrutura da Árvore Sintática Abstrata (AST).

Um único tipo de nó genérico, com:
- rotulo: rótulo legível (ex: "Programa", "Declaracao", "+", "10", "x")
- filhos: lista de NoAST
- token: opcional, referência ao token léxico que originou o nó (para
         apontar erros com linha/coluna na análise semântica)
"""

from dataclasses import dataclass, field
from typing import List, Optional
from lexer import Token


@dataclass
class NoAST:
    rotulo: str
    filhos: List["NoAST"] = field(default_factory=list)
    token: Optional[Token] = None

    def adicionar(self, filho: "NoAST") -> "NoAST":
        self.filhos.append(filho)
        return self

    # ---------- impressão em árvore (texto) ----------
    def imprimir(self, prefixo: str = "", eh_ultimo: bool = True) -> str:
        linha = prefixo + ("└── " if eh_ultimo else "├── ") + self.rotulo + "\n"
        novo_prefixo = prefixo + ("    " if eh_ultimo else "│   ")
        for i, filho in enumerate(self.filhos):
            linha += filho.imprimir(novo_prefixo, i == len(self.filhos) - 1)
        return linha

    def __repr__(self) -> str:
        return self.imprimir()
