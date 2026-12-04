# Roteiro de resposta em 30 minutos

Quando o painel mostrar um alerta de incidente, ou uma denúncia grave chegar, a equipe segue este roteiro. Na simulação da apresentação, nenhuma mensagem real é enviada.

| Minuto | Ação | Responsável no cenário | Onde o sistema ajuda |
|---|---|---|---|
| 0 a 5 | Abrir o incidente a partir da denúncia e registrar o horário | Plantão de segurança | Alerta no painel; protocolo `GC-XXXX-XXXX`; status "Em análise" |
| 5 a 10 | Preservar evidências: print, link, número. Não clicar nem responder ao golpista | Segurança | Contatos já normalizados na denúncia; texto guardado se a pessoa autorizou |
| 10 a 15 | Classificar: canal falso imitando a Glina, canal oficial invadido ou vazamento | Segurança e jurídico | Estado de cada contato (`NAO_RECONHECIDO`, `RECONHECIDO`...) e "imita glina.example" |
| 15 a 20 | Se um canal oficial foi comprometido: revogar na lista e publicar nova versão assinada | Engenharia | `backend/dados/canais.json` → `status: revogado`, aumentar `versao`, `assinar_registro`, commit; atualizar `GLINA_VERSAO_MINIMA` |
| 20 a 25 | Avisar investidores pelos canais oficiais restantes | Comunicação | A página Canais oficiais passa a mostrar o canal como "Desativado" |
| 25 a 30 | Pedir derrubada à plataforma ou ao registrador; orientar quem caiu | Atendimento e jurídico | Nota interna e status "Resolvida" na denúncia |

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
- Registro de quem fez cada mudança: o painel usa uma senha única da equipe.
