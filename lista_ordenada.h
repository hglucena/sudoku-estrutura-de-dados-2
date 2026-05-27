#ifndef _Lista_Ordenada_H
#define _Lista_Ordenada_H

typedef struct ordenada *tOrdenada;

extern void CriaOrdenada(tOrdenada *lista);
extern char* BuscaOrdenada(tOrdenada lista, char *exemplo);
extern int InsereOrdenada(tOrdenada *lista, char *exemplo, char *resposta);
extern int RemoveOrdenado(tOrdenada *lista, char *exemplo);

#endif

