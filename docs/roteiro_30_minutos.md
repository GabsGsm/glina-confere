# Roteiro de resposta em 30 minutos

Quando o painel mostrar um alerta de incidente, ou uma denúncia grave chegar, a equipe segue este roteiro. Na simulação da apresentação, nenhuma mensagem real é enviada.

| Minuto | Ação | Responsável no cenário | Onde o sistema ajuda |
|---|---|---|---|
| 0 a 5 | Abrir o incidente a partir da denúncia | Plantão de segurança | Alerta no painel; status "Em análise" registra quem abriu e a hora no histórico |
| 5 a 10 | Preservar evidências. Não clicar nem responder ao golpista | Segurança | Botão **Evidências**: trechos suspeitos, motivo do alerta, contatos; "Copiar evidências" |
| 10 a 15 | Classificar: canal falso imitando a Glina, canal oficial invadido ou vazamento | Segurança e jurídico | Estado de cada contato e "imita glina.example"; aba **Golpes** mostra quantas vezes o contato apareceu e com quais outros |
| 15 a 20 | Se um canal oficial foi comprometido: revogar | Plantão (na hora) e engenharia (depois) | Aba **Canais**: revogação de emergência com motivo, vale em segundos. Depois, a engenharia publica a nova versão assinada (`canais.json` → `status: revogado`, aumentar `versao`, `assinar_registro`, atualizar `GLINA_VERSAO_MINIMA`) |
| 20 a 25 | Avisar investidores | Comunicação | Aba **Avisos** publica na página pública #/avisos; Canais oficiais já mostra o canal como "Desativado" |
| 25 a 30 | Pedir derrubada à plataforma ou ao registrador; orientar quem caiu: trocar a senha e, se assinou uma permissão, revogá-la (approve com valor 0) | Atendimento e jurídico | Página **Antes de assinar** mostra o que a transação autorizou; nota interna e status "Resolvida"; histórico guarda quem fechou |

Denúncias feitas na página **Antes de assinar** entram na mesma fila: os endereços suspeitos da transação viram contatos do tipo carteira e contam para os alertas.

## Gatilhos de alerta no painel

| Alerta | Gatilho | Nível |
|---|---|---|
| Canal oficial possivelmente comprometido | 3 ou mais denúncias de um contato que **está** na lista oficial, em 60 minutos | crítico |
| Golpe em circulação | 3 ou mais denúncias do mesmo contato fora da lista, em 60 minutos | alto |
| Lista oficial indisponível | Assinatura inválida, lista vencida ou versão antiga | crítico |
| Volume anormal de consultas | 20 ou mais bloqueios por excesso de consultas em 10 minutos | alto |
| Tentativas de acesso ao painel | 5 ou mais senhas erradas em 10 minutos | alto |

Os números ficam em `backend/glina_confere/api/painel.py`.

## O que ainda não existe

- Aviso automático fora do painel (e-mail ou Slack). Hoje alguém precisa estar com o painel aberto.
- Revogação de emergência só desativa canal; acrescentar canal novo exige assinar a lista fora do servidor (de propósito).
