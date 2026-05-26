# -*- coding: utf-8 -*-
"""
Visualizador da AST em tempo real (Tkinter).

Abre uma janela e redesenha a árvore (ou a floresta de subárvores) a
cada notificação do parser. Funciona com os dois parsers:

  - Top-Down  → desenha a árvore crescendo da RAIZ para as FOLHAS.
  - Bottom-Up → desenha várias subárvores na pilha que vão se FUNDINDO
                em uma única árvore conforme as reduções acontecem.

Uso típico:
    viz = Visualizador(modo="topdown", parser=p, titulo="Top-Down", delay=0.45)
    p.observer = viz.notificar
    arvore = p.analisar()
    viz.finalizar()  # mantém a janela aberta até o usuário fechar
"""

import time
import tkinter as tk
from typing import List, Optional, Tuple

from ast_node import NoAST


# ---------- cores / estilo ----------
COR_FUNDO       = "#0f172a"   # slate-900
COR_PAINEL      = "#1e293b"   # slate-800
COR_TEXTO_INFO  = "#e2e8f0"
COR_LINHA       = "#94a3b8"
COR_NO_INTERNO  = "#7c3aed"   # roxo (não-terminais)
COR_NO_FOLHA    = "#10b981"   # verde (terminais / valores)
COR_NO_BORDA    = "#f8fafc"
COR_NO_TEXTO    = "#ffffff"

LARGURA_NO   = 110
ALTURA_NO    = 40
ESPACO_H     = 24
ESPACO_V     = 70


class Visualizador:
    def __init__(
        self,
        modo: str,
        parser,
        titulo: str = "AST em construção",
        delay: float = 0.45,
        largura: int = 1200,
        altura: int = 700,
    ):
        assert modo in ("topdown", "bottomup")
        self.modo = modo
        self.parser = parser
        self.delay = delay

        self.root = tk.Tk()
        self.root.title(titulo)
        self.root.configure(bg=COR_FUNDO)
        self.root.geometry(f"{largura}x{altura}")

        # ---- cabeçalho / status ----
        topo = tk.Frame(self.root, bg=COR_PAINEL, height=46)
        topo.pack(fill="x", side="top")
        self.lbl_titulo = tk.Label(
            topo, text=titulo, font=("Helvetica", 14, "bold"),
            fg=COR_TEXTO_INFO, bg=COR_PAINEL, padx=12, pady=10,
        )
        self.lbl_titulo.pack(side="left")
        self.lbl_status = tk.Label(
            topo, text="aguardando…", font=("Helvetica", 11),
            fg="#cbd5e1", bg=COR_PAINEL, padx=12, pady=10,
        )
        self.lbl_status.pack(side="right")

        # ---- canvas com scroll ----
        wrapper = tk.Frame(self.root, bg=COR_FUNDO)
        wrapper.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(wrapper, bg=COR_FUNDO, highlightthickness=0)
        self.canvas.pack(side="left", fill="both", expand=True)

        scroll_y = tk.Scrollbar(wrapper, orient="vertical", command=self.canvas.yview)
        scroll_y.pack(side="right", fill="y")
        scroll_x = tk.Scrollbar(self.root, orient="horizontal", command=self.canvas.xview)
        scroll_x.pack(side="bottom", fill="x")
        self.canvas.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

        self.root.update_idletasks()

    # ---------- API pública ----------
    def notificar(self, *args, **kwargs) -> None:
        """Chamado pelo parser após cada criação/conclusão de nó."""
        floresta = self._pegar_floresta()
        self._desenhar(floresta)
        try:
            self.root.update()
        except tk.TclError:
            # janela foi fechada
            return
        time.sleep(self.delay)

    def finalizar(self, mensagem: str = "Análise concluída ✓") -> None:
        self.lbl_status.config(text=mensagem)
        try:
            self.root.mainloop()
        except tk.TclError:
            pass

    # ---------- coleta de estado ----------
    def _pegar_floresta(self) -> List[NoAST]:
        if self.modo == "topdown":
            raiz = getattr(self.parser, "raiz_em_construcao", None)
            return [raiz] if raiz is not None else []
        # bottomup: cada item da pilha com nó vira uma subárvore
        return [it.no for it in getattr(self.parser, "pilha", []) if it.no is not None]

    # ---------- layout ----------
    def _calcular_largura_subarvore(self, no: NoAST) -> int:
        if not no.filhos:
            return LARGURA_NO + ESPACO_H
        return sum(self._calcular_largura_subarvore(f) for f in no.filhos)

    def _posicionar(self, no: NoAST, x: int, y: int, posicoes: dict) -> int:
        """
        Posiciona recursivamente cada nó da subárvore enraizada em `no`,
        começando em x. Retorna a largura ocupada por essa subárvore.
        """
        if not no.filhos:
            largura = LARGURA_NO + ESPACO_H
            cx = x + largura // 2
            posicoes[id(no)] = (cx, y)
            return largura

        # posiciona filhos primeiro
        x_filho = x
        centros = []
        for filho in no.filhos:
            larg = self._posicionar(filho, x_filho, y + ESPACO_V, posicoes)
            centros.append(posicoes[id(filho)][0])
            x_filho += larg

        # centro do pai = média dos centros dos filhos
        cx = (centros[0] + centros[-1]) // 2
        posicoes[id(no)] = (cx, y)
        return x_filho - x

    # ---------- desenho ----------
    def _desenhar(self, floresta: List[NoAST]) -> None:
        self.canvas.delete("all")

        if not floresta:
            self.canvas.create_text(
                30, 30, anchor="nw", fill=COR_TEXTO_INFO,
                text="(árvore ainda vazia — aguardando primeiro nó)",
                font=("Helvetica", 12, "italic"),
            )
            return

        # Posicionar cada árvore lado a lado
        posicoes: dict = {}
        x_corrente = 30
        for arv in floresta:
            larg = self._posicionar(arv, x_corrente, 30, posicoes)
            x_corrente += larg + 30

        # Desenhar arestas primeiro, depois os nós (para que fiquem por cima)
        for arv in floresta:
            self._desenhar_arestas(arv, posicoes)
        for arv in floresta:
            self._desenhar_nos(arv, posicoes)

        # Ajustar área de scroll
        bbox = self.canvas.bbox("all")
        if bbox:
            x0, y0, x1, y1 = bbox
            self.canvas.configure(scrollregion=(x0 - 20, y0 - 20, x1 + 20, y1 + 20))

    def _desenhar_arestas(self, no: NoAST, pos: dict) -> None:
        if id(no) not in pos:
            return
        x, y = pos[id(no)]
        for filho in no.filhos:
            if id(filho) in pos:
                fx, fy = pos[id(filho)]
                self.canvas.create_line(
                    x, y + ALTURA_NO // 2,
                    fx, fy - ALTURA_NO // 2,
                    fill=COR_LINHA, width=1.5,
                )
            self._desenhar_arestas(filho, pos)

    def _desenhar_nos(self, no: NoAST, pos: dict) -> None:
        if id(no) not in pos:
            return
        x, y = pos[id(no)]
        eh_folha = not no.filhos
        cor = COR_NO_FOLHA if eh_folha else COR_NO_INTERNO
        self.canvas.create_rectangle(
            x - LARGURA_NO // 2, y - ALTURA_NO // 2,
            x + LARGURA_NO // 2, y + ALTURA_NO // 2,
            fill=cor, outline=COR_NO_BORDA, width=1.5,
        )
        self.canvas.create_text(
            x, y, text=no.rotulo, fill=COR_NO_TEXTO,
            font=("Helvetica", 10, "bold"),
            width=LARGURA_NO - 10,
        )
        for filho in no.filhos:
            self._desenhar_nos(filho, pos)
