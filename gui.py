"""
Interface gráfica (tkinter) para busca de soluções Sudoku.

Compara Lista com Saltos (Skip List) e Lista Ordenada (encadeada),
ambas implementadas em C e carregadas via ctypes (sudoku_lib.py).

Cada operação (buscar, inserir, remover) exibe o tempo gasto
em cada estrutura lado a lado para comparação.

Uso:  python3 gui.py
"""

import os
import csv
import threading
import time
import sys

try:
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
except ModuleNotFoundError:
    print("ERRO: tkinter não está instalado.")
    print("Execute: sudo apt install python3-tk")
    sys.exit(1)

from sudoku_lib import SudokuLib

# ── Cores do tema ──────────────────────────────────────────────────────
BG_DARK      = "#1a1a2e"
BG_PANEL     = "#16213e"
BG_GRID      = "#0f3460"
FG_TITLE     = "#e94560"
FG_TEXT      = "#eeeeee"
FG_SOLUTION  = "#00ffcc"
FG_PUZZLE    = "#ffffff"
FG_EMPTY     = "#334466"
FG_HIGHLIGHT = "#533483"
BORDER_THIN  = "#2a2a4a"
BORDER_THICK = "#e94560"
BTN_BG       = "#0f3460"
BTN_FG       = "#00ffcc"
BTN_ACTIVE   = "#533483"

# ── Constantes ─────────────────────────────────────────────────────────
SUDOKU_SIZE = 81
CELL_SIZE   = 42
GRID_SIZE   = CELL_SIZE * 9
PADDING     = 20


# ───────────────────────────────────────────────────────────────────────
#  Widget: SudokuGrid
# ───────────────────────────────────────────────────────────────────────
class SudokuGrid(tk.Canvas):

    def __init__(self, parent, titulo="Sudoku", readonly=False, **kwargs):
        w = GRID_SIZE + PADDING * 2
        super().__init__(parent, width=w, height=w + 50,
                         bg=BG_PANEL, highlightthickness=0, **kwargs)
        self.titulo   = titulo
        self.readonly = readonly
        self._numbers = ["-"] * 81
        self._selected = None
        self._on_change_callback = None

        self._draw()
        self.bind("<Button-1>", self._on_click)
        self.bind("<Key>",      self._on_key)
        self.focus_set()

    def set_on_change(self, callback):
        self._on_change_callback = callback

    def set_puzzle(self, puzzle_str: str):
        if len(puzzle_str) != SUDOKU_SIZE:
            return
        self._numbers  = list(puzzle_str)
        self._selected = None
        self._draw()
        if self._on_change_callback:
            self._on_change_callback()

    def set_solution(self, solution_str: str):
        self.set_puzzle(solution_str)

    def get_puzzle(self) -> str:
        return "".join(self._numbers)

    def clear(self):
        self._numbers  = ["-"] * 81
        self._selected = None
        self._draw()

    def _draw(self):
        self.delete("all")
        ox = PADDING
        oy = PADDING + 30

        self.create_text(GRID_SIZE // 2 + PADDING, PADDING,
                         text=self.titulo, fill=FG_TITLE,
                         font=("Helvetica", 14, "bold"))

        for row in range(9):
            for col in range(9):
                x1 = ox + col * CELL_SIZE
                y1 = oy + row * CELL_SIZE
                x2 = x1 + CELL_SIZE
                y2 = y1 + CELL_SIZE

                fill = FG_HIGHLIGHT if self._selected == (row, col) else BG_GRID
                self.create_rectangle(x1, y1, x2, y2,
                                      fill=fill, outline=BORDER_THIN, width=1)

                val = self._numbers[row * 9 + col]
                if val in ("0", "-"):
                    texto, cor = "-", FG_EMPTY
                elif self.readonly:
                    texto, cor = val, FG_SOLUTION
                else:
                    texto, cor = val, FG_PUZZLE

                self.create_text(x1 + CELL_SIZE // 2, y1 + CELL_SIZE // 2,
                                 text=texto, fill=cor,
                                 font=("Helvetica", 16, "bold"))

        for i in range(4):
            x = ox + i * 3 * CELL_SIZE
            self.create_line(x, oy, x, oy + GRID_SIZE,
                             fill=BORDER_THICK, width=3)
            y = oy + i * 3 * CELL_SIZE
            self.create_line(ox, y, ox + GRID_SIZE, y,
                             fill=BORDER_THICK, width=3)

    def _on_click(self, event):
        if self.readonly:
            return
        col = (event.x - PADDING) // CELL_SIZE
        row = (event.y - PADDING - 30) // CELL_SIZE
        if 0 <= row < 9 and 0 <= col < 9:
            self._selected = (row, col)
            self._draw()
            self.focus_set()

    def _on_key(self, event):
        if self.readonly or self._selected is None:
            return
        row, col = self._selected
        if event.char in "0123456789":
            self._numbers[row * 9 + col] = event.char
            self._draw()
            if self._on_change_callback:
                self._on_change_callback()
        elif event.keysym in ("BackSpace", "Delete"):
            self._numbers[row * 9 + col] = "0"
            self._draw()
        elif event.keysym == "Left":
            self._selected = (row, max(0, col - 1));  self._draw()
        elif event.keysym == "Right":
            self._selected = (row, min(8, col + 1));  self._draw()
        elif event.keysym == "Up":
            self._selected = (max(0, row - 1), col);  self._draw()
        elif event.keysym == "Down":
            self._selected = (min(8, row + 1), col);  self._draw()


# ───────────────────────────────────────────────────────────────────────
#  Aplicação principal
# ───────────────────────────────────────────────────────────────────────
class SudokuApp:

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Sudoku – Lista com Saltos vs Lista Ordenada")
        self.root.configure(bg=BG_DARK)
        self.root.resizable(False, False)

        w  = GRID_SIZE * 2 + PADDING * 4 + 20
        h  = GRID_SIZE + 360
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

        try:
            self.lib     = SudokuLib()
            self._tabela = self.lib.criar()
        except (FileNotFoundError, MemoryError) as e:
            messagebox.showerror("Erro", str(e))
            self.root.destroy()
            return

        self._carregado       = False
        self._carregando      = False
        self._total_registros = 0
        self._progress_state  = None
        self._ratio_carga     = None  # itens_skip / itens_ord do benchmark

        self._criar_widgets()
        self.root.protocol("WM_DELETE_WINDOW", self._on_fechar)

    # ── Construção da interface ────────────────────────────────────────

    def _criar_widgets(self):
        # Toolbar
        toolbar = tk.Frame(self.root, bg=BG_DARK, pady=8)
        toolbar.pack(fill=tk.X)
        for texto, cmd in [
            (" Carregar CSV ", self._on_carregar_csv),
            (" Buscar ",       self._on_buscar),
            (" Inserir ",      self._on_inserir),
            (" Remover ",      self._on_remover),
            (" Informações ",  self._on_informacoes),
            (" Limpar ",       self._on_limpar),
        ]:
            self._criar_botao(toolbar, texto, cmd).pack(side=tk.LEFT, padx=4)

        # Campo puzzle
        ef = tk.Frame(self.root, bg=BG_DARK)
        ef.pack(fill=tk.X, padx=PADDING + 5, pady=(8, 0))
        tk.Label(ef, text="Puzzle (cole os 81 dígitos):",
                 fg=FG_TEXT, bg=BG_DARK, font=("Helvetica", 9)).pack(anchor=tk.W)

        row1 = tk.Frame(ef, bg=BG_DARK)
        row1.pack(fill=tk.X, pady=(3, 0))

        self.puzzle_entry = tk.Entry(row1, font=("Courier", 9),
                                     bg=BG_PANEL, fg=FG_PUZZLE,
                                     insertbackground=FG_SOLUTION,
                                     relief=tk.FLAT, bd=3)
        self.puzzle_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=4)
        self.puzzle_entry.bind("<KeyRelease>", self._on_entry_puzzle_change)

        self._criar_botao(row1, " Colar ",  self._on_colar_puzzle).pack(side=tk.LEFT, padx=5)
        self._criar_botao(row1, "→ Grade", self._on_aplicar_puzzle).pack(side=tk.LEFT)

        self.puzzle_count = tk.Label(row1, text="0/81", fg=FG_EMPTY,
                                     bg=BG_DARK, font=("Helvetica", 8), width=6)
        self.puzzle_count.pack(side=tk.LEFT, padx=5)

        # Grades
        gf = tk.Frame(self.root, bg=BG_DARK)
        gf.pack(expand=True, pady=5)

        self.puzzle_grid = SudokuGrid(gf, titulo="Puzzle", readonly=False)
        self.puzzle_grid.pack(side=tk.LEFT, padx=5)
        self.puzzle_grid.set_on_change(self._on_grid_puzzle_change)

        self.solucao_grid = SudokuGrid(gf, titulo="Solução", readonly=True)
        self.solucao_grid.pack(side=tk.LEFT, padx=5)

        # Campo solução
        sf = tk.Frame(self.root, bg=BG_DARK)
        sf.pack(fill=tk.X, padx=PADDING + 5, pady=(0, 5))
        tk.Label(sf, text="Solução (busca / inserção manual):",
                 fg=FG_SOLUTION, bg=BG_DARK, font=("Helvetica", 9)).pack(anchor=tk.W)

        row3 = tk.Frame(sf, bg=BG_DARK)
        row3.pack(fill=tk.X, pady=(3, 0))
        self.solucao_entry = tk.Entry(row3, font=("Courier", 9),
                                      bg=BG_PANEL, fg=FG_SOLUTION,
                                      insertbackground=FG_SOLUTION,
                                      relief=tk.FLAT, bd=3)
        self.solucao_entry.pack(fill=tk.X, expand=True, ipady=4)

        # Painel de tempo
        tf = tk.Frame(self.root, bg=BG_DARK)
        tf.pack(fill=tk.X, padx=PADDING + 5, pady=(6, 2))
        tk.Label(tf, text="Tempo da última operação:",
                 fg=FG_TEXT, bg=BG_DARK, font=("Helvetica", 9)).pack(anchor=tk.W)

        tempo_row = tk.Frame(tf, bg=BG_DARK)
        tempo_row.pack(fill=tk.X, pady=(4, 0))

        self.tempo_salto_label = tk.Label(
            tempo_row, text="Lista c/ Saltos: —",
            fg=FG_SOLUTION, bg=BG_PANEL,
            font=("Courier", 11, "bold"), padx=12, pady=6)
        self.tempo_salto_label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))

        self.tempo_ord_label = tk.Label(
            tempo_row, text="Lista Ordenada:  —",
            fg=FG_TITLE, bg=BG_PANEL,
            font=("Courier", 11, "bold"), padx=12, pady=6)
        self.tempo_ord_label.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Barra de status
        status_frame = tk.Frame(self.root, bg=BG_DARK, pady=8)
        status_frame.pack(fill=tk.X, side=tk.BOTTOM)

        self.status_label = tk.Label(status_frame, text="Pronto.",
                                     fg=FG_TEXT, bg=BG_DARK,
                                     font=("Helvetica", 10, "bold"), anchor=tk.W)
        self.status_label.pack(side=tk.LEFT, padx=10, pady=4)

        self.progress_label = tk.Label(status_frame, text="",
                                       fg=FG_SOLUTION, bg=BG_DARK,
                                       font=("Helvetica", 10, "bold"))
        self.progress_label.pack(side=tk.RIGHT, padx=(0, 10))

        self.progress = ttk.Progressbar(status_frame, mode="indeterminate", length=220)
        self.progress.pack(side=tk.RIGHT, padx=5)
        self.progress.stop()

    def _criar_botao(self, parent, texto, comando):
        btn = tk.Button(parent, text=texto, command=comando,
                        bg=BTN_BG, fg=BTN_FG,
                        activebackground=BTN_ACTIVE, activeforeground=BTN_FG,
                        font=("Helvetica", 10, "bold"),
                        relief=tk.FLAT, bd=0, padx=12, pady=6, cursor="hand2")
        btn.bind("<Enter>", lambda e: btn.configure(bg=BTN_ACTIVE))
        btn.bind("<Leave>", lambda e: btn.configure(bg=BTN_BG))
        return btn

    # ── Helpers ───────────────────────────────────────────────────────

    def _status(self, msg: str, cor: str = FG_TEXT):
        self.status_label.configure(text=msg, fg=cor)
        self.root.update_idletasks()

    def _mostrar_tempo(self, t_salto: float):
        def fmt(t):
            if t < 0.001:
                return f"{t * 1e6:.1f} µs"
            elif t < 1:
                return f"{t * 1e3:.3f} ms"
            else:
                return f"{t:.3f} s"
        self.tempo_salto_label.configure(text=f"Lista c/ Saltos: {fmt(t_salto)}")
        if self._ratio_carga:
            est = t_salto * self._ratio_carga
            self.tempo_ord_label.configure(text=f"Lista Ordenada:  ~{fmt(est)} (est.)")
        else:
            self.tempo_ord_label.configure(text="Lista Ordenada:  —")

    def _mostrar_solucao(self, solucao: str):
        self.solucao_grid.set_solution(solucao)
        self.solucao_entry.delete(0, tk.END)
        self.solucao_entry.insert(0, solucao)

    # ── Progresso ─────────────────────────────────────────────────────

    def _progresso_iniciar(self):
        self.progress_label.configure(text="CARREGANDO CSV...",
                                      fg="#ff4444", font=("Helvetica", 13, "bold"))
        self.progress.configure(mode="indeterminate")
        self.progress.start(8)
        self.root.update_idletasks()

    def _progresso_atualizar(self, inseridos: int):
        self.progress_label.configure(text=f"{inseridos:,} registros inseridos",
                                      fg=FG_SOLUTION)
        self.status_label.configure(text=f"Inseridos: {inseridos:,}", fg=FG_SOLUTION)
        self.root.update_idletasks()

    def _progresso_parar(self, msg: str = ""):
        self.progress.stop()
        self.progress_label.configure(text=msg, fg=FG_SOLUTION)
        self.root.update_idletasks()

    # ── Ações ─────────────────────────────────────────────────────────

    def _on_entry_puzzle_change(self, event=None):
        texto = self.puzzle_entry.get().replace(" ", "").replace("\n", "")
        self.puzzle_count.configure(
            text=f"{len(texto)}/81",
            fg=FG_SOLUTION if len(texto) == 81 else FG_EMPTY)

    def _on_grid_puzzle_change(self):
        texto = self.puzzle_grid.get_puzzle().replace("-", "0")
        self.puzzle_entry.delete(0, tk.END)
        self.puzzle_entry.insert(0, texto)
        self.puzzle_count.configure(text="81/81", fg=FG_SOLUTION)

    def _on_colar_puzzle(self):
        try:
            texto = "".join(c for c in self.root.clipboard_get().strip()
                            if c in "0123456789")[:81]
            self.puzzle_entry.delete(0, tk.END)
            self.puzzle_entry.insert(0, texto)
            self._on_entry_puzzle_change()
        except tk.TclError:
            self._status("Clipboard vazio ou inacessível.", FG_TITLE)

    def _on_aplicar_puzzle(self):
        texto = "".join(c for c in self.puzzle_entry.get()
                        if c in "0123456789")
        texto = texto.ljust(81, "0")[:81]
        self.puzzle_entry.delete(0, tk.END)
        self.puzzle_entry.insert(0, texto)
        self.puzzle_grid.set_puzzle(texto)
        self._on_entry_puzzle_change()

    def _on_carregar_csv(self):
        if self._carregando:
            messagebox.showinfo("Aguarde", "Carregamento já em andamento.")
            return

        kaggle_dir = os.path.expanduser(
            "~/.cache/kagglehub/datasets/rohanrao/sudoku/versions/1/")
        initial = kaggle_dir if os.path.exists(kaggle_dir) else os.path.expanduser("~")

        caminho = filedialog.askopenfilename(
            title="Selecionar arquivo CSV",
            filetypes=[("CSV files", "*.csv"), ("Todos", "*.*")],
            initialdir=initial)
        if not caminho:
            return

        if self._carregado:
            if not messagebox.askyesno("Recarregar",
                    "Já existe uma tabela carregada. Deseja descartar e recarregar?"):
                return
            self.lib.destruir(self._tabela)
            self._tabela = self.lib.criar()
            self._carregado = False

        self._carregando     = True
        self._total_registros = 0
        self._progress_state  = None
        self._progresso_iniciar()
        self._status("Carregando CSV...", FG_SOLUTION)

        threading.Thread(target=self._thread_carregar_csv,
                         args=(caminho,), daemon=True).start()
        self.root.after(100, self._poll_carregamento)

    def _thread_carregar_csv(self, caminho: str):
        inseridos = ignorados = duplicatas = erros = total = 0
        amostra = []   # guarda até 10k itens para o benchmark
        MAX_AMOSTRA = 10_000

        try:
            t0_skip = time.perf_counter()
            with open(caminho, "r", encoding="utf-8") as f:
                reader = csv.reader(f)
                next(reader, None)
                for linha in reader:
                    total += 1
                    if len(linha) < 2:
                        ignorados += 1; continue
                    puzzle  = linha[0].strip()
                    solucao = linha[1].strip()
                    if len(puzzle) != 81 or len(solucao) != 81:
                        ignorados += 1; continue

                    ret = self.lib.inserir_csv(self._tabela, puzzle, solucao)
                    if ret == 0:
                        inseridos += 1
                        if len(amostra) < MAX_AMOSTRA:
                            amostra.append((puzzle, solucao))
                    elif ret == -1:
                        duplicatas += 1
                    else:
                        erros += 1

                    if total % 50_000 == 0:
                        self._progress_state = {
                            "total": total, "inseridos": inseridos,
                            "duplicatas": duplicatas, "erros": erros,
                            "fase": "skip", "done": False
                        }
            t_skip = time.perf_counter() - t0_skip

        except Exception as e:
            self._progress_state = {"error": str(e), "done": True}
            return

        # ── Benchmark lista ordenada pelo mesmo tempo da skip list ──
        self._progress_state = {
            "total": total, "inseridos": inseridos, "fase": "benchmark", "done": False
        }
        count_ord, _ = self.lib.benchmark_ordenada(self._tabela, amostra, t_skip)

        # Regra de 3: se skip fez inseridos itens em t_skip,
        # ordenada fez count_ord itens em t_skip →
        # ordenada levaria inseridos*t_skip/count_ord para fazer tudo
        t_ord_est = (inseridos * t_skip / count_ord) if count_ord > 0 else None
        ratio     = (inseridos / count_ord)           if count_ord > 0 else None

        self._progress_state = {
            "total": total, "inseridos": inseridos,
            "duplicatas": duplicatas, "erros": erros,
            "t_skip": t_skip, "t_ord_est": t_ord_est,
            "count_ord": count_ord, "ratio": ratio,
            "fase": "done", "done": True
        }

    def _poll_carregamento(self):
        state = self._progress_state
        if state is None:
            self.root.after(100, self._poll_carregamento); return

        if state.get("error"):
            self._progresso_parar("Erro")
            self._carregando = False
            messagebox.showerror("Erro", f"Falha ao carregar CSV:\n{state['error']}")
            self._status("Erro no carregamento.", FG_TITLE)
            return

        if state["total"] > 0:
            self._progresso_atualizar(state["inseridos"])

        if state.get("fase") == "benchmark":
            self._status("Calculando estimativa da lista ordenada...", FG_SOLUTION)
            self.root.after(100, self._poll_carregamento); return

        if state["done"]:
            self._progresso_parar("")
            self._carregando      = False
            self._carregado       = True
            self._total_registros = state["inseridos"]
            self._ratio_carga     = state.get("ratio")

            def fmt(t):
                return f"{t/60:.1f} min" if t >= 60 else f"{t:.2f}s"

            t_skip  = state.get("t_skip", 0)
            t_ord   = state.get("t_ord_est")
            c_ord   = state.get("count_ord", 0)
            n       = state["inseridos"]

            self.tempo_salto_label.configure(
                text=f"Lista c/ Saltos: {fmt(t_skip)} ({n:,} itens)")
            if t_ord:
                self.tempo_ord_label.configure(
                    text=f"Lista Ordenada:  ~{fmt(t_ord)} p/ {n:,} itens "
                         f"(base: {c_ord:,} em {fmt(t_skip)})")
            self._status(f"OK! {n:,} registros carregados em {fmt(t_skip)}", FG_SOLUTION)
        else:
            self.root.after(100, self._poll_carregamento)

    def _on_buscar(self):
        if not self._carregado:
            messagebox.showinfo("Aviso", "Carregue um CSV primeiro."); return

        texto = "".join(c for c in self.puzzle_entry.get() if c in "0123456789")
        if len(texto) != 81:
            texto = self.puzzle_grid.get_puzzle().replace("-", "0")
        if len(texto) != 81 or texto == "0" * 81:
            self._status("Cole ou digite um puzzle de 81 dígitos.", FG_TITLE); return

        self.puzzle_grid.set_puzzle(texto)
        status, solucao, t_s = self.lib.buscar(self._tabela, texto)
        self._mostrar_tempo(t_s)

        if status == self.lib.FOUND:
            self._mostrar_solucao(solucao)
            self._status("Solução encontrada!", FG_SOLUTION)
        else:
            self.solucao_grid.clear()
            self.solucao_entry.delete(0, tk.END)
            self._status("Puzzle NÃO encontrado na tabela!", FG_TITLE)
            messagebox.showwarning("Não encontrado",
                                   "Este puzzle NÃO foi encontrado na tabela de busca.")

    def _on_inserir(self):
        if not self._carregado:
            messagebox.showinfo("Aviso", "Carregue um CSV primeiro."); return

        texto_p = "".join(c for c in self.puzzle_entry.get() if c in "0123456789")
        if len(texto_p) != 81:
            texto_p = self.puzzle_grid.get_puzzle().replace("-", "0")

        texto_s = "".join(c for c in self.solucao_entry.get() if c in "0123456789")

        if len(texto_p) != 81:
            self._status("Preencha o puzzle (81 dígitos).", FG_TITLE); return

        if len(texto_s) != 81:
            if not messagebox.askyesno("Confirmar",
                    "O campo de solução não tem 81 dígitos. Inserir mesmo assim?"):
                return
            texto_s = texto_s.ljust(81, "0")

        ret_s, t_s = self.lib.inserir(self._tabela, texto_p, texto_s)
        self._mostrar_tempo(t_s)

        if ret_s == 0:
            self.puzzle_grid.set_puzzle(texto_p)
            self._status("Par (puzzle, solução) inserido!", FG_SOLUTION)
        elif ret_s == -1:
            self._status("Puzzle já existe na tabela.", FG_TITLE)
        else:
            self._status("Erro ao inserir (memória?).", FG_TITLE)

    def _on_remover(self):
        if not self._carregado:
            messagebox.showinfo("Aviso", "Carregue um CSV primeiro."); return

        texto = "".join(c for c in self.puzzle_entry.get() if c in "0123456789")
        if len(texto) != 81:
            texto = self.puzzle_grid.get_puzzle().replace("-", "0")
        if len(texto) != 81 or texto == "0" * 81:
            self._status("Cole ou digite o puzzle a remover.", FG_TITLE); return

        ret_s, t_s = self.lib.remover(self._tabela, texto)
        self._mostrar_tempo(t_s)

        if ret_s == 0:
            self.solucao_grid.clear()
            self.solucao_entry.delete(0, tk.END)
            self._status("Puzzle removido!", FG_SOLUTION)
        else:
            self._status("Puzzle não encontrado.", FG_TITLE)

    def _on_informacoes(self):
        if not self._carregado:
            messagebox.showinfo("Aviso", "Carregue um CSV primeiro."); return

        popup = tk.Toplevel(self.root, bg=BG_DARK)
        popup.title("Informações")
        popup.resizable(False, False)
        pw, ph = 420, 220
        popup.geometry(f"{pw}x{ph}+{(popup.winfo_screenwidth()-pw)//2}"
                       f"+{(popup.winfo_screenheight()-ph)//2}")

        tk.Label(popup, text="Informações do Sistema",
                 font=("Helvetica", 14, "bold"),
                 fg=FG_TITLE, bg=BG_DARK).pack(pady=10)

        info = (
            f"Registros carregados:  {self._total_registros:,}\n\n"
            f"Estruturas ativas:\n"
            f"  • Lista com Saltos  (Skip List)\n"
            f"  • Lista Ordenada    (Encadeada)\n\n"
            f"Os tempos são exibidos após cada operação."
        )
        tk.Label(popup, text=info, fg=FG_TEXT, bg=BG_DARK,
                 font=("Courier", 11), justify=tk.LEFT).pack(padx=20)
        self._criar_botao(popup, " Fechar ", popup.destroy).pack(pady=10)

    def _on_limpar(self):
        self.puzzle_grid.clear()
        self.solucao_grid.clear()
        self.puzzle_entry.delete(0, tk.END)
        self.solucao_entry.delete(0, tk.END)
        self.puzzle_count.configure(text="0/81", fg=FG_EMPTY)
        self.tempo_salto_label.configure(text="Lista c/ Saltos: —")
        self.tempo_ord_label.configure(text="Lista Ordenada:  —")
        self._status("Pronto.")

    def _on_fechar(self):
        if self._tabela:
            self.lib.destruir(self._tabela)
        self.root.destroy()

    def executar(self):
        self.root.mainloop()


def main():
    app = SudokuApp()
    app.executar()


if __name__ == "__main__":
    main()
