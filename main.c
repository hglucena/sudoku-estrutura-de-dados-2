#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <math.h>
#include <ctype.h>
#include "lista_com_saltos.h"
#include "lista_ordenada.h"

/* ─── macros de cor ANSI ─────────────────────────────────────────────── */
#define COR_RESET   "\033[0m"
#define COR_BOLD    "\033[1m"
#define COR_DIM     "\033[2m"
#define COR_RED     "\033[1;31m"
#define COR_GREEN   "\033[1;32m"
#define COR_YELLOW  "\033[1;33m"
#define COR_BLUE    "\033[1;34m"
#define COR_MAGENTA "\033[1;35m"
#define COR_CYAN    "\033[1;36m"
#define COR_WHITE   "\033[1;37m"
#define COR_GRAY    "\033[2;37m"

/* ─── constantes ─────────────────────────────────────────────────────── */
#define SUDOKU_SIZE  81
#define MAX_LEVEL    20

/* ======================================================================
 *  UTILITÁRIOS
 * ====================================================================== */

static void ln(void) { printf("\n"); }

static void limpar(void) { system("clear 2>/dev/null || cls"); }

static void pausar(void) {
    printf(COR_GRAY "\n  [Enter para continuar]..." COR_RESET);
    char lixo[16];
    fgets(lixo, sizeof(lixo), stdin);
}

static const char *fmt_tempo(double s) {
    static char buf[32];
    if      (s < 0.000001) snprintf(buf, sizeof(buf), "%.1f ns", s * 1e9);
    else if (s < 0.001)    snprintf(buf, sizeof(buf), "%.1f μs", s * 1e6);
    else if (s < 1.0)      snprintf(buf, sizeof(buf), "%.3f ms", s * 1e3);
    else if (s < 60.0)     snprintf(buf, sizeof(buf), "%.3f s",  s);
    else                   snprintf(buf, sizeof(buf), "%.1f min", s / 60.0);
    return buf;
}

static double razao_ordenada(int n) {
    if (n < 2) return 1.0;
    return (n + 1.0) / (2.0 * log2(n));
}

/* ======================================================================
 *  VALIDAÇÃO
 * ====================================================================== */

static int validar(const char *s) {
    if (!s || strlen(s) != SUDOKU_SIZE) return 0;
    for (int i = 0; i < SUDOKU_SIZE; i++)
        if (s[i] < '0' || s[i] > '9') return 0;
    return 1;
}

static int ler_81(const char *rotulo, char *buf, const char *padrao) {
    char entrada[256];
    while (1) {
        if (padrao) printf(COR_GRAY "  Puzzle atual: %s\n" COR_RESET, padrao);
        printf(COR_CYAN "  %s (Enter = usa atual, 0 = cancelar): " COR_RESET, rotulo);
        fflush(stdout);
        if (!fgets(entrada, sizeof(entrada), stdin)) { buf[0] = 0; return 0; }
        entrada[strcspn(entrada, "\n")] = 0;

        if (strcmp(entrada, "0") == 0) { buf[0] = 0; return 0; }
        if (strlen(entrada) == 0 && padrao) { strcpy(buf, padrao); return 1; }

        char limpa[256]; int j = 0;
        for (int i = 0; entrada[i]; i++)
            if (entrada[i] >= '0' && entrada[i] <= '9') limpa[j++] = entrada[i];
        limpa[j] = 0;
        if (strlen(limpa) != SUDOKU_SIZE) {
            printf(COR_RED "\n  ✗ 81 dígitos necessários (%d informados).\n" COR_RESET,
                   (int)strlen(limpa));
            continue;
        }
        strcpy(buf, limpa);
        return 1;
    }
}

/* ======================================================================
 *  EXIBIÇÃO DO TABULEIRO
 * ====================================================================== */

static void grade_linha(const char *grid, int r, const char *cor_num, char *out, int tam) {
    int off = snprintf(out, tam, COR_GRAY "  |" COR_RESET);
    for (int c = 0; c < 9; c++) {
        char ch = grid[r * 9 + c];
        if (ch == '0' || ch == '-' || ch == '.')
            off += snprintf(out + off, tam - off, COR_GRAY " ." COR_RESET);
        else
            off += snprintf(out + off, tam - off, " %s%c" COR_RESET, cor_num, ch);
        if ((c + 1) % 3 == 0)
            off += snprintf(out + off, tam - off, COR_GRAY " |" COR_RESET);
    }
}

static void exibir_dois(const char *p, const char *s) {
    #define GAP "     "

    printf("\n");
    printf("  " COR_MAGENTA "PUZZLE" COR_RESET GAP
               COR_MAGENTA "SOLUCAO" COR_RESET "\n\n");
    printf("  " COR_GRAY "+-------+-------+-------+" COR_RESET GAP
               COR_GRAY "+-------+-------+-------+" COR_RESET "\n");

    for (int r = 0; r < 9; r++) {
        char lp[256], ls[256];
        grade_linha(p, r, COR_WHITE, lp, sizeof(lp));

        if (s && validar(s))
            grade_linha(s, r, COR_GREEN, ls, sizeof(ls));
        else
            snprintf(ls, sizeof(ls), COR_GRAY "  | . | . | . | . | . | . | . | . | . |" COR_RESET);

        printf("  %s" GAP "%s\n", lp, ls);

        if (r % 3 == 2 && r < 8) {
            printf("  " COR_GRAY "+-------+-------+-------+" COR_RESET GAP
                       COR_GRAY "+-------+-------+-------+" COR_RESET "\n");
        }
    }

    printf("  " COR_GRAY "+-------+-------+-------+" COR_RESET GAP
               COR_GRAY "+-------+-------+-------+" COR_RESET "\n");

    #undef GAP
}

/* ======================================================================
 *  CARREGAR CSV
 * ====================================================================== */

static long carregar_csv(tSalto *salto, tOrdenada *ord, double *out_razao) {
    char caminho[1024];
    ln();
    printf(COR_CYAN "  Caminho do arquivo CSV: " COR_RESET);
    fflush(stdout);
    if (!fgets(caminho, sizeof(caminho), stdin)) return 0;
    caminho[strcspn(caminho, "\n")] = 0;
    if (strlen(caminho) == 0 || strcmp(caminho, "0") == 0) return 0;

    FILE *f = fopen(caminho, "r");
    if (!f) {
        printf(COR_RED "\n  ✗ Arquivo não encontrado.\n" COR_RESET);
        pausar();
        return 0;
    }

    ln();
    printf(COR_YELLOW "  ═══ CARREGANDO CSV ═══\n" COR_RESET);
    printf(COR_GRAY "  %s\n\n" COR_RESET, caminho);

    char linha[512], puzzle[SUDOKU_SIZE + 1], sol[SUDOKU_SIZE + 1];
    long lidas = 0, inseridas = 0, dups = 0, ign = 0, errs = 0;

    clock_t t0 = clock();
    fgets(linha, sizeof(linha), f); /* cabeçalho */

    while (fgets(linha, sizeof(linha), f)) {
        lidas++;
        linha[strcspn(linha, "\r\n")] = 0;
        char *v = strchr(linha, ',');

        /* extrai caracteres do puzzle */
        if (v) {
            char *src = linha; int j = 0;
            while (*src != ',') {
                if (*src >= '0' && *src <= '9') puzzle[j++] = *src;
                src++;
            }
            puzzle[j] = 0; j = 0; src = v + 1;
            while (*src) {
                if (*src >= '0' && *src <= '9') sol[j++] = *src;
                src++;
            }
            sol[j] = 0;
        } else {
            /* sem vírgula: usa um dos formatos simplificados */
            int j = 0;
            for (int i = 0; linha[i]; i++) if (linha[i] >= '0' && linha[i] <= '9') {
                if (j < 81) puzzle[j++] = linha[i];
            }
            puzzle[j > 81 ? 81 : j] = 0;
            sol[0] = 0; /* sem solução */
        }

        if (strlen(puzzle) != SUDOKU_SIZE) { ign++; continue; }

        /* insere na skip list */
        int r = InsereSalto(salto, puzzle, sol[0] ? sol : "000000000000000000000000000000000000000000000000000000000000000000000000000000000");
        if (r == 0) inseridas++;
        else if (r == -1) dups++;
        else errs++;

        if (lidas % 50000 == 0) {
            printf("\r  → lidas: %ld | inseridas: %ld | duplicatas: %ld",
                   lidas, inseridas, dups);
            fflush(stdout);
        }
    }
    fclose(f);
    clock_t t1 = clock();
    double t_skip = ((double)(t1 - t0)) / CLOCKS_PER_SEC;

    *out_razao = razao_ordenada((int)inseridas);

    printf("\r  → lidas: %ld | inseridas: %ld | duplicatas: %ld | ignoradas: %ld\n\n",
           lidas, inseridas, dups, ign);
    printf(COR_GREEN "  ═══ CARREGAMENTO CONCLUÍDO ═══\n" COR_RESET);
    printf("\n");
    printf("    " COR_WHITE "Puzzles carregados:" COR_RESET "   " COR_GREEN "%ld" COR_RESET "\n", inseridas);
    printf("    " COR_WHITE "Tempo (Skip List):" COR_RESET "    " COR_CYAN "%s" COR_RESET "\n", fmt_tempo(t_skip));
    printf("    " COR_WHITE "Tempo (Ord. est.):" COR_RESET "    " COR_YELLOW "~%s" COR_RESET "\n",
           fmt_tempo(t_skip * (*out_razao)));
    printf("    " COR_WHITE "Razão teórica:" COR_RESET "       " COR_GREEN "%.1fx" COR_RESET "\n", *out_razao);
    ln();
    pausar();
    return inseridas;
}

/* ======================================================================
 *  BUSCAR
 * ====================================================================== */

static void buscar(tSalto salto, char **puzzle_atual, char **solucao_atual, double razao) {
    char puzzle[SUDOKU_SIZE + 1];
    const char *padrao = (*puzzle_atual && strlen(*puzzle_atual) == SUDOKU_SIZE) ? *puzzle_atual : NULL;
    if (!ler_81("Puzzle para buscar (81 dígitos)", puzzle, padrao))
        return;

    free(*puzzle_atual);
    *puzzle_atual = strdup(puzzle);

    clock_t t0 = clock();
    char *res = BuscaOrdenadaSalto(salto, *puzzle_atual);
    clock_t t1 = clock();
    double tempo = ((double)(t1 - t0)) / CLOCKS_PER_SEC;

    ln();
    if (res && strcmp(res, "erro") != 0) {
        free(*solucao_atual);
        *solucao_atual = strdup(res);
        exibir_dois(*puzzle_atual, *solucao_atual);
        printf(COR_GREEN "\n  ✓ Solução encontrada!\n" COR_RESET);
    } else {
        free(*solucao_atual); *solucao_atual = NULL;
        exibir_dois(*puzzle_atual, NULL);
        printf(COR_YELLOW "\n  ⚠ Puzzle NÃO encontrado na tabela.\n" COR_RESET);
    }

    printf("    " COR_WHITE "Lista c/ Saltos:" COR_RESET "  " COR_CYAN "%s" COR_RESET, fmt_tempo(tempo));
    if (razao > 0)
        printf("     " COR_WHITE "Lista Ordenada:" COR_RESET "   " COR_YELLOW "~%s (est.)" COR_RESET, fmt_tempo(tempo * razao));
    ln();
    pausar();
}

/* ======================================================================
 *  INSERIR
 * ====================================================================== */

static void inserir(tSalto *salto, char **puzzle_atual, char **solucao_atual, double razao) {
    char puzzle[SUDOKU_SIZE + 1];
    if (!ler_81("Puzzle (81 dígitos)", puzzle, NULL)) return;

    char entrada[256];
    printf(COR_CYAN "  Solução (81 dígitos, Enter = zeros): " COR_RESET);
    fflush(stdout);
    if (!fgets(entrada, sizeof(entrada), stdin)) return;
    entrada[strcspn(entrada, "\n")] = 0;

    char sol[SUDOKU_SIZE + 1] = {0}; int j = 0;
    for (int i = 0; entrada[i]; i++) if (entrada[i] >= '0' && entrada[i] <= '9') sol[j++] = entrada[i];
    while (j < SUDOKU_SIZE) sol[j++] = '0';

    clock_t t0 = clock();
    int ret = InsereSalto(salto, puzzle, sol);
    clock_t t1 = clock();
    double tempo = ((double)(t1 - t0)) / CLOCKS_PER_SEC;

    ln();
    if (ret == 0) {
        free(*puzzle_atual); *puzzle_atual = strdup(puzzle);
        free(*solucao_atual); *solucao_atual = strdup(sol);
        int tem_sol = 0;
        for (int i = 0; i < SUDOKU_SIZE; i++) if (sol[i] != '0') { tem_sol = 1; break; }
        exibir_dois(puzzle, tem_sol ? sol : NULL);
        printf(COR_GREEN "  ✓ Inserido!\n" COR_RESET);
    } else if (ret == -1) {
        printf(COR_YELLOW "  ⚠ Puzzle já existe.\n" COR_RESET);
    } else {
        printf(COR_RED "  ✗ Erro de memória.\n" COR_RESET);
    }

    printf("    " COR_WHITE "Lista c/ Saltos:" COR_RESET "  " COR_CYAN "%s" COR_RESET, fmt_tempo(tempo));
    if (razao > 0)
        printf("     " COR_WHITE "Lista Ordenada:" COR_RESET "   " COR_YELLOW "~%s (est.)" COR_RESET, fmt_tempo(tempo * razao));
    ln();
    pausar();
}

/* ======================================================================
 *  REMOVER
 * ====================================================================== */

static void remover(tSalto *salto, char **puzzle_atual, char **solucao_atual, double razao) {
    char puzzle[SUDOKU_SIZE + 1];
    const char *padrao = (*puzzle_atual && strlen(*puzzle_atual) == SUDOKU_SIZE) ? *puzzle_atual : NULL;
    if (!ler_81("Puzzle para remover (81 dígitos)", puzzle, padrao))
        return;

    free(*puzzle_atual);
    *puzzle_atual = strdup(puzzle);

    clock_t t0 = clock();
    int ret = RemoveSalto(salto, *puzzle_atual);
    clock_t t1 = clock();
    double tempo = ((double)(t1 - t0)) / CLOCKS_PER_SEC;

    ln();
    if (ret == 0) {
        free(*solucao_atual); *solucao_atual = NULL;
        printf(COR_GREEN "  ✓ Removido!\n" COR_RESET);
    } else {
        printf(COR_YELLOW "  ⚠ Não encontrado.\n" COR_RESET);
    }

    printf("    " COR_WHITE "Lista c/ Saltos:" COR_RESET "  " COR_CYAN "%s" COR_RESET, fmt_tempo(tempo));
    if (razao > 0)
        printf("     " COR_WHITE "Lista Ordenada:" COR_RESET "   " COR_YELLOW "~%s (est.)" COR_RESET, fmt_tempo(tempo * razao));
    ln();
    pausar();
}

/* ======================================================================
 *  INFORMAÇÕES
 * ====================================================================== */

static void informacoes(long total, double razao) {
    ln();
    printf(COR_CYAN "  ═══ INFORMAÇÕES DO SISTEMA ═══\n\n" COR_RESET);
    printf("    " COR_WHITE "Registros na Skip List:" COR_RESET "  " COR_GREEN "%ld" COR_RESET "\n\n", total);
    printf("    " COR_WHITE "Estruturas em C:\n" COR_RESET);
    printf("      " COR_CYAN "• Lista com Saltos" COR_RESET "  (Skip List)  – busca O(log n)\n");
    printf("      " COR_YELLOW "• Lista Ordenada" COR_RESET "   (Encadeada)  – busca O(n)\n\n");
    printf("    " COR_WHITE "Complexidade de inserção (n itens):\n" COR_RESET);
    printf("      " COR_CYAN "Skip List:" COR_RESET "   n × log₂(n)\n");
    printf("      " COR_YELLOW "Ordenada:" COR_RESET "    n(n+1)/2\n\n");
    printf(COR_GRAY "    Lista Ordenada mantida para estimativa teórica.\n" COR_RESET);
    ln();
    if (razao > 0)
        printf("    " COR_GREEN "Razão teórica: %.1fx (skip list é %.0f× mais rápida)\n" COR_RESET,
               razao, razao);
    ln();
    pausar();
}

/* ======================================================================
 *  CABEÇALHO E MENU
 * ====================================================================== */

static void cabecalho(void) {
    ln();
    printf(COR_CYAN  "  ╔══════════════════════════════════════════════════════╗\n" COR_RESET);
    printf(COR_CYAN  "  ║" COR_MAGENTA "   SUDOKU – Lista com Saltos  vs  Lista Ordenada    " COR_CYAN "║\n" COR_RESET);
    printf(COR_CYAN  "  ║" COR_GRAY   "         Estrutura de Dados II – Terminal Edition       " COR_CYAN "║\n" COR_RESET);
    printf(COR_CYAN  "  ╚══════════════════════════════════════════════════════╝\n" COR_RESET);
    ln();
}

static void menu(void) {
    printf(COR_YELLOW "  ══════════  MENU  ══════════\n\n" COR_RESET);
    printf("    " COR_CYAN "[1]" COR_RESET "  Carregar CSV\n");
    printf("    " COR_CYAN "[2]" COR_RESET "  Buscar puzzle\n");
    printf("    " COR_CYAN "[3]" COR_RESET "  Inserir puzzle + solução\n");
    printf("    " COR_CYAN "[4]" COR_RESET "  Remover puzzle\n");
    printf("    " COR_CYAN "[5]" COR_RESET "  Informações\n");
    printf("    " COR_CYAN "[6]" COR_RESET "  Limpar tela\n");
    printf("    " COR_RED   "[0]" COR_RESET "  Sair\n\n");
    printf(COR_GRAY "  Opção: " COR_RESET);
}

/* ======================================================================
 *  MAIN
 * ====================================================================== */

int main(int argc, char **argv) {
    tSalto    salto    = CriarSalto(MAX_LEVEL);
    tOrdenada ordenada;
    CriaOrdenada(&ordenada);

    int    carregado  = 0;
    long   total      = 0;
    double razao       = 0.0;
    char  *puzzle_atu = NULL;
    char  *sol_atu    = NULL;

    if (argc > 1) {
        FILE *f = fopen(argv[1], "r");
        if (f) {
            char linha[512], pz[82], sl[82];
            fgets(linha, sizeof(linha), f);
            clock_t t0 = clock();
            while (fgets(linha, sizeof(linha), f)) {
                linha[strcspn(linha, "\r\n")] = 0;
                char *v = strchr(linha, ',');
                int j = 0;
                if (v) {
                    char *src = linha; j = 0;
                    while (*src != ',') { if (*src >= '0' && *src <= '9') pz[j++] = *src; src++; }
                    pz[j] = 0; j = 0; src = v + 1;
                    while (*src) { if (*src >= '0' && *src <= '9') sl[j++] = *src; src++; }
                    sl[j] = 0;
                } else { pz[0] = 0; continue; }
                if (strlen(pz) == 81 && InsereSalto(&salto, pz, sl[0] ? sl : "000000000000000000000000000000000000000000000000000000000000000000000000000000000") == 0)
                    total++;
            }
            fclose(f);
            clock_t t1 = clock();
            double t = ((double)(t1 - t0)) / CLOCKS_PER_SEC;
            razao = razao_ordenada((int)total);
            carregado = 1;
            printf(COR_GREEN "  ✓ %ld registros em %s (razão: %.1fx)\n" COR_RESET, total, fmt_tempo(t), razao);
            printf(COR_CYAN "  Enter para abrir o menu..." COR_RESET);
            { char lixo[16]; fgets(lixo, sizeof(lixo), stdin); }
        }
    }

    while (1) {
        limpar();
        cabecalho();

        if (carregado) {
            printf(COR_GREEN "  Tabela: %ld registros" COR_RESET, total);
            if (puzzle_atu) printf(COR_GRAY "  |  Puzzle: %s" COR_RESET, puzzle_atu);
            ln();
        } else {
            printf(COR_GRAY "  Nenhuma tabela. Use [1] para carregar CSV.\n" COR_RESET);
        }
        ln(); menu();

        char op[16];
        if (!fgets(op, sizeof(op), stdin)) break;
        op[strcspn(op, "\n")] = 0;

        if      (strcmp(op, "1") == 0) { long r = carregar_csv(&salto, &ordenada, &razao); if (r > 0) { carregado = 1; total = r; } }
        else if (strcmp(op, "2") == 0) { if (!carregado) { printf(COR_RED "\n  ✗ Carregue um CSV primeiro.\n" COR_RESET); pausar(); } else buscar(salto, &puzzle_atu, &sol_atu, razao); }
        else if (strcmp(op, "3") == 0) { if (!carregado) { printf(COR_RED "\n  ✗ Carregue um CSV primeiro.\n" COR_RESET); pausar(); } else inserir(&salto, &puzzle_atu, &sol_atu, razao); }
        else if (strcmp(op, "4") == 0) { if (!carregado) { printf(COR_RED "\n  ✗ Carregue um CSV primeiro.\n" COR_RESET); pausar(); } else remover(&salto, &puzzle_atu, &sol_atu, razao); }
        else if (strcmp(op, "5") == 0) informacoes(total, razao);
        else if (strcmp(op, "6") == 0) { limpar(); continue; }
        else if (strcmp(op, "0") == 0) { printf(COR_GRAY "\n  Até logo!\n" COR_RESET); break; }
        else { printf(COR_RED "\n  Opção inválida!\n" COR_RESET); pausar(); }
    }

    free(puzzle_atu);
    free(sol_atu);
    return 0;
}
