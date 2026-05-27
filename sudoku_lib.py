import ctypes
import os
import time
import itertools


class SudokuLib:
    OK       = 0
    DUPLICATE = -1
    FOUND    = 0
    NOTFOUND = 1

    def __init__(self):
        base = os.path.dirname(os.path.abspath(__file__))
        so   = os.path.join(base, "lista_saltos.so")

        if os.system(
            f"gcc -shared -fPIC -o {so} "
            f"{base}/lista_com_saltos.c {base}/lista_ordenada.c"
        ) != 0:
            raise FileNotFoundError("Falha ao compilar lista_saltos.so")

        L = ctypes.CDLL(so)

        L.CriarSalto.argtypes         = [ctypes.c_int]
        L.CriarSalto.restype          = ctypes.c_void_p

        L.InsereSalto.argtypes        = [ctypes.POINTER(ctypes.c_void_p),
                                         ctypes.c_char_p, ctypes.c_char_p]
        L.InsereSalto.restype         = ctypes.c_int

        L.BuscaOrdenadaSalto.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        L.BuscaOrdenadaSalto.restype  = ctypes.c_char_p

        L.RemoveSalto.argtypes        = [ctypes.POINTER(ctypes.c_void_p),
                                         ctypes.c_char_p]
        L.RemoveSalto.restype         = ctypes.c_int

        # Lista ordenada — só usada no benchmark de comparação
        L.CriaOrdenada.argtypes       = [ctypes.POINTER(ctypes.c_void_p)]
        L.CriaOrdenada.restype        = None

        L.InsereOrdenada.argtypes     = [ctypes.POINTER(ctypes.c_void_p),
                                         ctypes.c_char_p, ctypes.c_char_p]
        L.InsereOrdenada.restype      = ctypes.c_int

        self._lib = L

    def criar(self, nivel_max=20):
        """Cria skip list e lista ordenada (vazia, para benchmark)."""
        salto    = ctypes.c_void_p(self._lib.CriarSalto(nivel_max))
        ordenada = ctypes.c_void_p(None)
        self._lib.CriaOrdenada(ctypes.byref(ordenada))
        return (salto, ordenada)

    def destruir(self, tabela):
        pass

    # ─── Operações da skip list ──────────────────────────────────────

    def inserir_csv(self, tabela, puzzle, solucao):
        """Insere na skip list (sem medir tempo — para carregamento em massa)."""
        salto, _ = tabela
        return self._lib.InsereSalto(
            ctypes.byref(salto), puzzle.encode(), solucao.encode())

    def inserir(self, tabela, puzzle, solucao):
        """Insere na skip list medindo tempo. Retorna (ret, tempo)."""
        salto, _ = tabela
        t0  = time.perf_counter()
        ret = self._lib.InsereSalto(
            ctypes.byref(salto), puzzle.encode(), solucao.encode())
        return ret, time.perf_counter() - t0

    def buscar(self, tabela, puzzle):
        """Busca na skip list. Retorna (status, solucao, tempo)."""
        salto, _ = tabela
        enc = puzzle.encode()
        t0  = time.perf_counter()
        res = self._lib.BuscaOrdenadaSalto(salto, enc)
        t   = time.perf_counter() - t0
        if res and res != b"erro":
            return self.FOUND, res.decode(), t
        return self.NOTFOUND, None, t

    def remover(self, tabela, puzzle):
        """Remove da skip list. Retorna (ret, tempo)."""
        salto, _ = tabela
        t0  = time.perf_counter()
        ret = self._lib.RemoveSalto(ctypes.byref(salto), puzzle.encode())
        return ret, time.perf_counter() - t0

    # ─── Benchmark da lista ordenada (regra de 3) ───────────────────

    def benchmark_ordenada(self, tabela, amostra, duracao_seg):
        """
        Insere itens da amostra na lista ordenada por até `duracao_seg` segundos.
        Retorna (itens_inseridos, tempo_real).
        Mesma lógica do main.py: roda pelo mesmo tempo da skip list.
        """
        _, ordenada = tabela
        count = 0
        t0    = time.perf_counter()
        for puzzle, solucao in itertools.cycle(amostra):
            if time.perf_counter() - t0 >= duracao_seg:
                break
            ret = self._lib.InsereOrdenada(
                ctypes.byref(ordenada), puzzle.encode(), solucao.encode())
            if ret == 0:
                count += 1
        return count, time.perf_counter() - t0
