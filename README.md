# Parser TCC — Análise Sintática com AST em tempo real

Projeto de TCC de Compiladores que implementa a **etapa de Análise Sintática** de um compilador, com:

- ✅ Análise Léxica (tokenizer) — aceita também tokens "prontos" via entrada manual.
- ✅ Análise Sintática **Top-Down** (Descendente Recursivo).
- ✅ Análise Sintática **Bottom-Up** (Shift-Reduce com pilha visível).
- ✅ **Visualização da AST em tempo real** (janela Tkinter) — a árvore vai sendo desenhada conforme o parser a constrói.
- ✅ Mensagens de erro com linha e coluna exatas.

A documentação completa está em [`documentacao.md`](./documentacao.md).

## Como rodar

Requer apenas Python 3.8+ (Tkinter já vem na instalação padrão).

```bash
python3 main.py
```

O menu oferece:

1. **Exemplos prontos** (`int x = 10;`, expressões com precedência, parênteses, erros propositais, etc.) ou **entrada manual**.
2. Escolha do **parser** (Top-Down, Bottom-Up, ou ambos em sequência).
3. **Velocidade da animação** (lento, normal, rápido, instantâneo).

A janela Tkinter abre e desenha a árvore nó a nó.

## Gramática implementada (EBNF)

```ebnf
<programa>   ::= <comando>+
<comando>    ::= <declaracao> | <atribuicao>
<declaracao> ::= TIPO ID "=" <expressao> ";"
<atribuicao> ::= ID "=" <expressao> ";"
<expressao>  ::= <termo>  (("+" | "-") <termo>)*
<termo>      ::= <fator>  (("*" | "/") <fator>)*
<fator>      ::= NUM | ID | "(" <expressao> ")"
```

Suporta:
- Tipos: `int`, `float`
- Identificadores `[a-zA-Z_][a-zA-Z0-9_]*`
- Operadores aritméticos com **precedência** (`*`/`/` ligam mais forte que `+`/`-`).
- Parênteses para agrupamento.
- Comentários `// ...`.

## Estrutura

| Arquivo | Responsabilidade |
|---|---|
| `lexer.py` | Tokenizador (caractere → Token). |
| `ast_node.py` | Definição do nó da AST. |
| `parser_topdown.py` | Parser Descendente Recursivo. |
| `parser_bottomup.py` | Parser Shift-Reduce com pilha + histórico. |
| `visualizer.py` | Janela Tkinter que redesenha a AST a cada notificação. |
| `main.py` | Menu interativo. |
| `documentacao.md` | Documentação técnica completa (entregável do TCC). |

## Próxima etapa

A AST gerada por este módulo é a entrada da **Análise Semântica**, que vai:
- Construir uma **Tabela de Símbolos** (nomes declarados, tipos, escopos).
- Fazer **checagem de tipos** (ex.: `int x = 3.14` deve dar erro).
- Verificar uso de variáveis não declaradas.

Detalhes em [`documentacao.md`](./documentacao.md) seção 5.
