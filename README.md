# Sudoku — Lista com Saltos vs Lista Ordenada

Trabalho de Estruturas de Dados 2 (UFPB).  
Comparação de desempenho entre **Lista com Saltos (Skip List)** e **Lista Ordenada Encadeada** para busca, inserção e remoção de puzzles Sudoku.

---

## Estrutura do projeto

```
lista_saltos/
├── lista_com_saltos.h / .c   # Skip List em C
├── lista_ordenada.h / .c     # Lista ordenada encadeada em C
├── sudoku_lib.py             # Wrapper Python (ctypes) para as duas estruturas
├── gui.py                    # Interface gráfica (tkinter)
└── .gitignore
```

---

## Como funciona

### Estruturas de dados

| Estrutura | Inserção | Busca | Remoção |
|---|---|---|---|
| Lista com Saltos | O(log n) | O(log n) | O(log n) |
| Lista Ordenada | O(n) | O(n) | O(n) |

- **Lista com Saltos** é usada para todas as operações reais da aplicação.
- **Lista Ordenada** não é carregada com os 9M registros — inserir tudo nela levaria dias (O(n²) no total). O tempo estimado é calculado pela fórmula teórica de complexidade:

```
razão = (N + 1) / (2 × log₂(N))
t_estimado = t_skip × razão
```

Para N = 9.000.000, a lista ordenada é ~195.000× mais lenta que a skip list na inserção.

### Dataset

- Dataset: [Sudoku — Rohan Rao (Kaggle)](https://www.kaggle.com/datasets/rohanrao/sudoku)
- ~9 milhões de pares `puzzle / solução`, cada um com 81 dígitos.
- Carregado via `kagglehub`.

---

## Dependências

```bash
sudo apt install python3-tk
pip install kagglehub
```

---

## Como rodar

```bash
python3 gui.py
```

O programa compila automaticamente a biblioteca C ao iniciar.

---

## Interface

1. **Carregar CSV** — abre o seletor na pasta do cache do Kaggle e insere todos os puzzles na skip list. Ao final exibe o tempo real da skip list e a estimativa teórica para a lista ordenada.
2. **Buscar** — pesquisa um puzzle de 81 dígitos e exibe a solução na grade 9×9.
3. **Inserir** — insere um novo par puzzle + solução (digitar nos campos de texto).
4. **Remover** — remove o puzzle informado no campo de puzzle.
5. **Limpar** — limpa os campos e as grades.

Após cada operação, o painel de tempo exibe:
- `Lista c/ Saltos` — tempo real medido
- `Lista Ordenada` — estimativa baseada na complexidade teórica O(n) vs O(log n)

---

## Autores

- Heitor Gabriel
- Victoria Estrela
