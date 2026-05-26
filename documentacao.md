# Análise Sintática — Documentação Técnica

> Projeto de TCC — Compiladores
> Etapa: **Análise Sintática (Parsing)**
> Fluxo do compilador: `código-fonte → léxico → SINTÁTICO → semântico → geração de código`

---

## 1. Visão geral da etapa

A análise sintática é a segunda fase do compilador. Ela **recebe os tokens** produzidos pela análise léxica e responde a duas perguntas centrais:

1. **A ordem dos tokens é válida?** (a frase segue a gramática da linguagem?)
2. **Como esses tokens se organizam hierarquicamente?** (qual é a estrutura de sub-expressões?)

A saída é uma **Árvore de Sintaxe Abstrata (AST)** — uma estrutura hierárquica onde cada nó representa uma construção da linguagem (uma declaração, uma soma, uma chamada de função, etc.). Essa árvore é o "esqueleto" do programa, e é o que será usado pelas próximas fases.

| Entrada | Processo | Saída |
|---|---|---|
| Lista de tokens (`TIPO("int")`, `ID("x")`, `ASSIGN("=")`, `NUM("10")`, `SEMI(";")`) | Validar estrutura segundo a gramática + montar AST | Árvore (`Programa → Declaracao → tipo/id/expressão`) |

---

## 2. Os três passos implementados

### 2.1. Receber tokens

O parser recebe uma `List[Token]` (cada `Token` tem `tipo`, `valor`, `linha`, `coluna`). Há duas formas de obtê-los neste projeto:

1. **Pelo lexer interno** — escrevemos um código como `int x = 10;` e o módulo `lexer.py` faz a varredura caractere a caractere, classificando cada lexema (`int` → palavra-chave `TIPO`, `x` → `ID`, `10` → `NUM`, etc.).
2. **Tokens já prontos** — para fins de teste, é possível injetar uma lista de tokens manualmente, sem passar pelo lexer. Útil para isolar bugs e para apresentações didáticas.

O lexer implementa, na prática, um **Autômato Finito Determinístico (AFD)** — cada bloco `if/elif` é um estado, e cada caractere lido provoca uma transição. Isso ecoa exatamente o que está nas aulas 03/06/07 sobre AFDs.

### 2.2. Validar a estrutura

O parser percorre os tokens conferindo se eles formam uma sentença válida da gramática. A gramática é o "contrato" que define o que pode existir na linguagem. A gramática usada (em EBNF):

```ebnf
<programa>   ::= <comando>+
<comando>    ::= <declaracao> | <atribuicao>
<declaracao> ::= TIPO ID "=" <expressao> ";"
<atribuicao> ::= ID "=" <expressao> ";"
<expressao>  ::= <termo>  (("+" | "-") <termo>)*
<termo>      ::= <fator>  (("*" | "/") <fator>)*
<fator>      ::= NUM | ID | "(" <expressao> ")"
```

> Essa gramática é **Livre de Contexto (Tipo 2 na Hierarquia de Chomsky)**, exatamente o tipo que aulas 08 e 09 tratam. O motor teórico que processa GLCs é o **Autômato de Pilha** — e a pilha aparece literalmente no parser Bottom-Up (Shift-Reduce).

Se a estrutura não bate (faltou `;`, parêntese não fechou, operador sem operando…), o parser lança um erro com **linha e coluna exatas** do token problemático.

### 2.3. Construir a AST

Conforme a gramática vai sendo casada, cada regra reconhecida gera um nó da árvore. Para o código:

```
int x = 10;
float y = (x + 3) * 2;
```

A AST final é:

```
Programa
├── Declaracao
│   ├── tipo: int
│   ├── id: x
│   └── 10
└── Declaracao
    ├── tipo: float
    ├── id: y
    └── *
        ├── +
        │   ├── x
        │   └── 3
        └── 2
```

Repare como a **precedência** aparece naturalmente na forma da árvore: `*` está mais perto da raiz da expressão do que `+`, então `(x + 3)` é avaliado antes — exatamente o que esperamos da aritmética.

---

## 3. Top-Down vs Bottom-Up

O projeto implementa as **duas famílias clássicas** de parsers. Mesma gramática, mesma AST final, abordagens opostas.

### 3.1. Top-Down — Análise Descendente Recursiva

**Filosofia:** começa pela raiz (símbolo inicial da gramática) e **expande para as folhas**, predizendo qual regra aplicar com base no próximo token.

**Algoritmo:** uma função por não-terminal. `programa()` chama `comando()`, que chama `declaracao()` ou `atribuicao()`, que chama `expressao()`, e por aí vai. A pilha de chamadas do Python já É a pilha do parser.

**Trace de `int x = 10;`:**

```
chama programa()
└─ chama comando()
   └─ chama declaracao()
      ├─ consome TIPO "int"   → cria nó "tipo: int"
      ├─ consome ID  "x"      → cria nó "id: x"
      ├─ consome ASSIGN
      └─ chama expressao()
         └─ chama termo()
            └─ chama fator()
               └─ consome NUM "10"  → cria nó "10"
      ├─ consome SEMI
      └─ retorna nó Declaracao
```

**Vantagens:**
- Código direto, próximo da gramática (uma função por regra).
- Fácil de escrever à mão.
- Erros podem ser tratados de forma muito específica (sabemos exatamente o que estávamos tentando reconhecer quando falhou).

**Desvantagens:**
- Não lida com **recursão à esquerda** (`E ::= E + T | T` trava o parser num loop infinito). É preciso reescrever a gramática (foi o que fizemos: usamos repetição `(...)*` em vez de recursão à esquerda).
- Para gramáticas ambíguas ou com lookahead grande, fica complicado.

**Quando usar:** linguagens com gramática "limpa", protótipos didáticos, DSLs internas. Linguagens reais que usam descendente recursivo: **Python (CPython), Go, Rust, V8 JavaScript** — porque o controle fino dos erros vale o esforço.

### 3.2. Bottom-Up — Shift-Reduce

**Filosofia:** começa pelas **folhas** (os tokens) e **reduz** trechos da pilha em não-terminais cada vez maiores, até sobrar só o símbolo inicial.

**Algoritmo (Shift-Reduce):**

- **SHIFT** — empurra o próximo token para uma pilha.
- **REDUCE** — quando os símbolos no topo da pilha casam com o lado direito de uma regra (`<lhs> ::= α`), troca-se `α` por `<lhs>`, criando um nó da AST.

A escolha entre SHIFT e REDUCE é feita olhando o **próximo token (lookahead)** — é assim que se resolve a precedência.

**Trace de `int x = 2 + 3 * 4;`** (extraído real do projeto, simplificado):

| # | Pilha | Próximo | Ação |
|---|---|---|---|
| 0 | ε | TIPO | INÍCIO |
| 1 | TIPO | ID | SHIFT TIPO |
| 2 | TIPO ID | = | SHIFT ID |
| 3 | TIPO ID = | NUM(2) | SHIFT = |
| 4 | TIPO ID = NUM | + | SHIFT NUM |
| 5 | TIPO ID = F | + | REDUCE NUM → F |
| 6 | TIPO ID = T | + | REDUCE F → T |
| 7 | TIPO ID = E | + | REDUCE T → E |
| 8 | TIPO ID = E + | NUM(3) | SHIFT + |
| 9 | TIPO ID = E + NUM | * | SHIFT NUM |
| 10 | TIPO ID = E + F | * | REDUCE NUM → F |
| 11 | TIPO ID = E + T | * | REDUCE F → T |
| **12** | **TIPO ID = E + T** | **\*** | **(nada faz — precedência manda esperar)** |
| 13 | TIPO ID = E + T * | NUM(4) | SHIFT * |
| 14 | TIPO ID = E + T * NUM | ; | SHIFT NUM |
| 15 | TIPO ID = E + T * F | ; | REDUCE NUM → F |
| **16** | **TIPO ID = E + T** | **;** | **REDUCE T * F → T** ← multiplicação primeiro! |
| 17 | TIPO ID = E | ; | REDUCE E + T → E |
| 18 | TIPO ID = E ; | EOF | SHIFT ; |
| 19 | C | EOF | REDUCE TIPO ID = E ; → C |

**Observe o passo 12:** com `E + T` na pilha e `*` à frente, o parser **não reduz `E + T → E`**, porque sabe que perderia o `T` necessário para `T * F → T`. Essa é exatamente a regra de precedência codificada via lookahead.

**Vantagens:**
- Reconhece gramáticas mais amplas (LALR(1) cobre quase qualquer linguagem real).
- Aceita recursão à esquerda nativamente.
- É o que ferramentas como **Yacc/Bison/CUP** geram automaticamente (LR).

**Desvantagens:**
- Difícil de implementar à mão. Em produção, usa-se gerador.
- Mensagens de erro genéricas ("conflito shift/reduce") se a gramática for ambígua.

**Quando usar:** linguagens com gramáticas complexas, geração automática a partir de especificação. **C, C++, Java** (parsers gerados por Bison ou ferramentas LALR).

### 3.3. Comparação rápida

| Característica | Top-Down | Bottom-Up |
|---|---|---|
| Direção | Raiz → folhas | Folhas → raiz |
| Estrutura interna | Recursão (pilha de chamadas) | Pilha explícita |
| Decisão | "Qual regra expandir?" | "Posso reduzir agora ou devo empilhar?" |
| Recursão à esquerda | ❌ Não suporta | ✅ Suporta |
| Mensagens de erro | Mais específicas | Mais genéricas |
| Implementação manual | ✅ Direta | ⚠️ Trabalhosa |
| Uso em ferramentas | ANTLR, parsers handwritten (Python, Go, Rust) | Yacc, Bison, ANTLR (modo LR) |

---

## 4. Erros comuns na análise sintática

Erros nesta etapa são chamados **erros sintáticos**. São diferentes de erros léxicos (caractere inválido) e semânticos (variável não declarada). Os mais frequentes:

### 4.1. Token inesperado / fora de ordem
Exemplo: `int = 10;` — falta o identificador.
**Mensagem do parser:** `esperado ID, encontrado ASSIGN ('=') em L1:C5`

### 4.2. Delimitador faltando (`;`, `}`, `)`)
Exemplo:
```
int x = 10
int y = 20;
```
O parser vai esperar `;` mas encontra `int`. Esse é o erro **mais comum** em programadores iniciantes.
**Mensagem:** `esperado SEMI, encontrado TIPO ('int') em L2:C1`

### 4.3. Parênteses desbalanceados
Exemplo: `int x = (10 + 2;`
A pilha (no parser Bottom-Up, literal; no Top-Down, a recursão) "promete" um `)` que nunca vem.

### 4.4. Operador sem operando
Exemplo: `int x = 10 +;` — depois de `+` espera-se NUM, ID ou `(`, mas vem `;`.

### 4.5. Recursão à esquerda em parsers Top-Down
Não é erro do usuário, mas erro de modelagem da gramática. Se a regra é `E ::= E + T | T` e o parser é descendente recursivo, ele entra em loop infinito chamando `E()` que chama `E()`. **Solução:** reescrever como `E ::= T (+ T)*`.

### 4.6. Ambiguidade
A mesma sentença pode gerar duas árvores diferentes. O clássico: o "**dangling else**" — em `if A then if B then X else Y`, o `else` casa com qual `if`? Resolve-se com regras de associatividade na gramática.

### 4.7. Conflitos Shift/Reduce e Reduce/Reduce (só em LR)
A pilha tem duas ações possíveis e a tabela LR não sabe escolher. Ferramentas como Bison alertam:
> *warning: 1 shift/reduce conflict*

Resolve-se com declarações de precedência ou refatorando a gramática.

### 4.8. Recuperação de erro
Compiladores reais não param no primeiro erro — tentam **continuar** para reportar vários erros de uma vez. Estratégias:
- **Modo pânico:** descarta tokens até encontrar um "ponto de sincronização" (ex.: `;`, `}`).
- **Inserção/remoção de tokens:** finge que faltava ou sobrou algo plausível.

Este projeto usa a abordagem mais simples: **falha rápido** (fail-fast) no primeiro erro, com mensagem precisa de linha/coluna. É a recomendação para projetos didáticos.

---

## 5. Passagem para a Análise Semântica

A AST é a **interface entre o parser e o próximo estágio**. O analisador semântico recebe a árvore pronta e a percorre (geralmente em pós-ordem) para responder perguntas que a gramática **não consegue** capturar:

| Pergunta | Por que a gramática não responde | O que a semântica faz |
|---|---|---|
| `x` foi declarado antes de ser usado? | Gramática não tem conceito de "estado" / "histórico" | Mantém uma **Tabela de Símbolos** com nomes já declarados |
| O tipo de `x` (`int`) bate com o valor `3.14`? | Gramática não diferencia tipos numéricos | Faz **checagem de tipos** nó a nó |
| `x` é usado mas nunca atribuído? | Gramática só vê estrutura, não fluxo | **Análise de fluxo** (variant: live variable analysis) |
| A função foi chamada com o número certo de argumentos? | Gramática aceita qualquer quantidade | Compara contagem com a declaração armazenada |

### 5.1. O que muda na AST?

A análise semântica **enriquece** a AST. Antes:

```
Declaracao
├── tipo: int
├── id: x
└── 10
```

Depois da análise semântica, o nó `x` ganha **anotações**:

```
Declaracao
├── tipo: int
├── id: x      ← agora linkado ao símbolo na tabela: { nome:x, tipo:INT, escopo:global }
└── 10        ← anotado com tipo INT, compatível com o tipo declarado
```

A Tabela de Símbolos é uma estrutura paralela à AST, indexada por nome (e escopo aninhado), que armazena o que o compilador "sabe" sobre cada identificador.

### 5.2. Exemplo de erro semântico que o parser **não** pegaria

```python
int x = 10;
y = x + 1;     # 'y' nunca foi declarado
```

Sintaticamente esse código está **perfeito** — segue a gramática. O parser aceita. É a análise semântica que vai consultar a Tabela de Símbolos, perceber que `y` não está lá, e emitir:
> *Erro semântico: variável 'y' não declarada em L2:C1*

### 5.3. Por que separar as etapas?

Poderíamos fazer tudo de uma vez, mas separar permite:
- **Mensagens de erro mais úteis** — "erro sintático" vs "erro de tipo" são diagnósticos diferentes.
- **Reuso da AST** — a mesma árvore alimenta verificação de tipos, otimização, geração de código.
- **Independência de linguagens** — várias linguagens-alvo podem compartilhar o mesmo front-end.

---

## 6. Estrutura do projeto

```
parser_project/
├── README.md                 # como rodar
├── main.py                   # menu interativo
├── lexer.py                  # tokenizador (Análise Léxica)
├── ast_node.py               # estrutura do nó da AST
├── parser_topdown.py         # parser descendente recursivo
├── parser_bottomup.py        # parser shift-reduce
├── visualizer.py             # janela Tkinter com árvore em tempo real
└── documentacao.md           # este documento
```

Como rodar:
```bash
python3 main.py
```

E seguir o menu: escolher um exemplo, escolher o parser, escolher a velocidade da animação. A janela Tkinter abre e mostra a árvore sendo construída.

---

## 7. Referências internas (material do curso)

- Aulas 01–02: A complexidade das linguagens, Hierarquia de Chomsky.
- Aulas 03, 05–07: AFD/AFN e expressões regulares (base do lexer).
- Aulas 08–09: Gramáticas Livres de Contexto, Autômatos de Pilha (base do parser bottom-up).
- Aula 04: Construindo um Compilador — diagrama das fases, pseudocódigo do parser preditivo recursivo.
