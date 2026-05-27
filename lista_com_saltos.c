#include <stdlib.h>
#include <stdio.h>
#include "lista_com_saltos.h"
#include <time.h>
#include <limits.h>
#include <string.h>

struct no{
    char chave[82];
    struct no **prox;  // vetor de ponteiros, um por nível do nó
    char resposta[82];
};

struct lista_salto{
    int nivel;      // maior nível ocupado atualmente
    int nivel_max;
    struct no *cabeca;
};

tSalto CriarSalto(int nivel_max){

    // sentinela fica no final da lista — chave 'z'*81 garante que todo strcmp resulta menor
    tNo sentinela = (struct no*)malloc(sizeof(struct no));
    sentinela->prox = (struct no**)malloc(sizeof(struct no*)*(nivel_max+1));

    for(int i = 0; i < 81; i++){
        sentinela->chave[i] = 'z';
    }
    sentinela->chave[81] = '\0';

    tSalto inicio = (tSalto)malloc(sizeof(struct lista_salto));
    inicio->nivel_max = nivel_max;
    inicio->nivel = 0;

    // cabeça não guarda dado, só serve de ponto de entrada em cada nível
    inicio->cabeca = (struct no*)malloc(sizeof(struct no));
    inicio->cabeca->prox = (struct no**)malloc(sizeof(struct no*)*(nivel_max+1));

    for(int i = nivel_max; i>=0; i--){
        inicio->cabeca->prox[i] = sentinela;
    }
    return inicio;
}

int CalculaNivel(int max_nivel) {
    int nivel = 0;

    // joga moeda: cara sobe um andar, coroa para
    while ((rand() % 2 == 1) && (nivel < max_nivel)) {
        nivel++;
    }

    return nivel;
}

int InsereSalto(tSalto *salto, char *valor, char *resposta){
    // aux guarda o último nó visitado em cada nível — são os "pais" que vão apontar pro novo
    tNo aux[((*salto)->nivel_max)+1];
    int i = (*salto)->nivel;
    tNo p = (*salto)->cabeca;
    while(i >= 0){
        while(strcmp(p->prox[i]->chave,valor) < 0){
            p = p->prox[i];
        }
        aux[i] = p;
        i--;
    }
    p = p->prox[0];
    if(strcmp(p->chave,valor) == 0){
        return -1; // duplicata
    }
    int nivel_nv = CalculaNivel((*salto)->nivel_max);
    tNo novo = (struct no*)malloc(sizeof(struct no));
    strcpy(novo->chave,valor);
    strcpy(novo->resposta, resposta);
    novo->prox = (struct no**)malloc(sizeof(struct no*)*(nivel_nv+1));

    // se o novo nó é o mais alto até agora, os níveis extras saem da cabeça
    if(nivel_nv > (*salto)->nivel){
        int diferenca = nivel_nv - (*salto)->nivel;
        int i = nivel_nv;
        while(diferenca > 0){
            novo->prox[i] = (*salto)->cabeca->prox[i];
            aux[i] = (*salto)->cabeca;
            i--;
            diferenca--;
        }
        (*salto)->nivel = nivel_nv;
    }

    // encadeia o novo nó em cada nível que ele ocupa
    for(i = 0; i <= nivel_nv;i++){
        novo->prox[i] = aux[i]->prox[i];
        aux[i]->prox[i] = novo;
    }
    return 0;

}

char* BuscaOrdenadaSalto(tSalto salto, char* exemplo){
    int i = salto->nivel;
    tNo p = salto->cabeca;
    // desce nível por nível, avançando enquanto a chave do próximo ainda é menor
    while(i >= 0){
        while(strcmp(p->prox[i]->chave,exemplo) < 0){
            p = p->prox[i];
        }
        i--;
    }
    p = p->prox[0];
    if(strcmp(p->chave,exemplo) == 0){
        return p->resposta;
    }else{
        return "erro";
    }
}

int RemoveSalto(tSalto *salto,char *exemplo){
    tNo aux[(*salto)->nivel_max+1];
    int i = (*salto)->nivel;
    tNo p = (*salto)->cabeca;
    while(i >= 0){
        while(strcmp(p->prox[i]->chave,exemplo) < 0){
            p = p->prox[i];
        }
        aux[i] = p;
        i--;
    }
    if(strcmp(exemplo,p->prox[0]->chave) !=0){
        return -1; // não achou
    }
    tNo alvo = p->prox[0];

    // reconecta os ponteiros de cada nível que passava pelo nó removido
    for(int j = (*salto)->nivel; j >= 0; j--){
        if(aux[j]->prox[j] == alvo){
            aux[j]->prox[j] = alvo->prox[j];
        }
    }
    free(alvo->prox);
    free(alvo);
    return 0;
}
