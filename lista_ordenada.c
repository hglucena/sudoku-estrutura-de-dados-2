#include <stdlib.h>
#include <stdio.h>
#include "lista_ordenada.h"
#include <string.h>

struct ordenada{
    char chave[82];
    char resposta[82];
    struct ordenada *prox;
};

void CriaOrdenada(tOrdenada *lista){
    *lista = NULL;
}

int InsereOrdenada(tOrdenada *lista, char *exemplo, char *resposta){
    tOrdenada novo = (struct ordenada*)malloc(sizeof(struct ordenada));
    if(!(novo)){
        return -1;
    }
    strcpy(novo->chave,exemplo);
    strcpy(novo->resposta, resposta);

    if((*lista) == NULL){ // lista vazia, insere direto
       novo->prox = NULL;
       (*lista) = novo;
    }else{
        tOrdenada copia = (*lista);
        tOrdenada pai = NULL;
        // percorre até achar onde encaixar mantendo a ordem
        while(copia != NULL){
            if(strcmp(copia->chave,exemplo) <0){
                pai = copia;
                copia = copia->prox;
            }
            else if(strcmp(copia->chave,exemplo) > 0){
                break;
            }else{
                free(novo);
                return -2; // duplicata
            }
        }
        // pai == NULL significa que o novo vai antes do primeiro nó
        if(pai == NULL){
            novo->prox = copia;
            (*lista) = novo;
        }else{
            novo->prox = copia;
            pai->prox = novo;
        }
    }
    return 0;

}

char *BuscaOrdenada(tOrdenada lista, char *exemplo){
    if(lista == NULL){
        return "erro";
    }

    while(lista != NULL){
        if(strcmp(lista->chave,exemplo)<0) {
            lista = lista->prox;
        }else if(strcmp(lista->chave,exemplo) >0){
            // lista é ordenada, se passou do ponto já não vai achar
            return "erro";
        }else{
            return lista->resposta;
        }
    }
    return "erro";
}

int RemoveOrdenado(tOrdenada *lista, char *exemplo){
    if((*lista) == NULL){
        return -1;
    }else if((*lista)->prox == NULL){
        // lista com um único elemento
        if(strcmp((*lista)->chave,exemplo)== 0){
            free(*lista);
            *lista = NULL;
            return 0;
        }else{
            return -1;
        }
    }else{
        tOrdenada copia = *lista;
        tOrdenada pai = NULL;
        while(copia != NULL){
            if(strcmp(copia->chave,exemplo) < 0){
                pai = copia;
                copia = copia->prox;
            }else if(strcmp(copia->chave,exemplo)==0){
                if(pai == NULL){ // removendo o primeiro da lista
                    pai = copia->prox;
                    free(copia);
                    *lista = pai;
                }else{
                    pai->prox = copia->prox;
                    free(copia);
                }
                return 0;
            }else{
                return -1;
            }
        }

        return -2;


    }

}
