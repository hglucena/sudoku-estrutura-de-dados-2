#ifndef _Lista_com_Saltos_H
#define _Lista_com_Saltos_H

typedef struct lista_salto *tSalto;
typedef struct no *tNo;
//BuscaOrdenada
//RemoçãoOrdenada
//Criar
//CalcularNível
//InserçãoOrdenada

extern tSalto CriarSalto(int nivel_max);
extern int RemoveSalto(tSalto *salto, char *exemplo);
extern int InsereSalto(tSalto *salto, char* exemplo, char *resposta);
extern char* BuscaOrdenadaSalto(tSalto salto, char *exemplo);

#endif

