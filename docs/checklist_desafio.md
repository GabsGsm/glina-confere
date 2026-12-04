# Checklist do Desafio 10: parte de validação

Atualizado em 04/12/2026. Escopo combinado pelo time: focar na validação (frente A). O laboratório de segurança fica fora desta entrega.

| Item do enunciado | Nível | Situação | Onde está |
|---|---|---|---|
| Serviço que recebe link, código ou carteira e responde "oficial" ou "não reconhecido" contra registro assinado | Médio | **Feito** (link, telefone, e-mail e carteira; código de mensagem ainda não) | `POST /api/verificar`, `POST /api/conferir` |
| Assinatura, versão, validade e revogação; registro inválido não vira selo | Guia | **Feito**, com testes | `registro/verificador.py`, `tests/test_registro.py` |
| Os 6 casos de `casos_verificacao.json` | Guia | **Feito**: os testes leem o arquivo do Nathannael | `test_casos_de_verificacao_do_pacote` |
| O cache não guarda informação desatualizada | Guia | **Feito**: recarrega quando o arquivo muda e confere a validade a cada consulta | `test_cache_nao_mantem_lista_desatualizada` |
| Heurísticas contra phishing | Difícil | **Feito**: modelos V2, V3 e de links, mais a detecção de imitação (letra trocada, alfabeto cirílico, subdomínio enganoso, carteira "envenenada") | `ml/`, `_parecidos()` |
| Resumo em português, tom que chama atenção sem assustar | Desejável | **Feito**: fala da mascote e próximos passos | `api/resumo.py` |
| Defesas de base do verificador | Médio | **Feito**: limite de requisições, validação de entrada, cabeçalhos, log sem dados pessoais | `api/seguranca.py` |
| Protocolo do investidor ("isto é oficial?") | Fácil | **Feito na tela** | página Canais oficiais |
| Demonstração com casos legítimos e maliciosos, acertos, erros e falsos positivos | Médio | **Parcial**: há métricas dos modelos (V2 com 15,84% de falsos positivos) e botões de exemplo na tela. Falta uma tabela única de demo | – |
| 5 mensagens falsas classificadas | Fácil | **Pendente**: escolher 5 de `datasets/mensagens.json` e rodar em `/api/conferir` | – |
| Roteiro de 30 minutos | Fácil | **Rascunho** em `ml/glina_v3/docs/seguranca_e_incidentes.md` | – |
| Código de mensagem (`GL-XXXX`) | Sugestão do time | **Pendente** | – |
| Botão "denunciar" e painel de ocorrências | P1 | **Pendente** | – |
| Hash da lista publicado na rede de teste (Sepolia) | Difícil | **Pendente** (opcional) | – |
| Laboratório com 3 falhas corrigidas | Médio | **Fora do escopo** combinado | – |

## Pontos para a apresentação

- Mostrar um erro honesto. A V2 marca "Contato: financeiro@glina.example" como suspeito: é um falso positivo, e o enunciado pede que erros apareçam.
- Mostrar a assinatura funcionando: subir o servidor com o cenário `adulterado` e ver o resultado virar "não foi possível confirmar".
- Explicar que "não reconhecido" não prova golpe: só diz que o contato não está na lista.
