# Checklist do Desafio 10: parte de validação

Atualizado em 04/12/2026. Escopo combinado pelo time: focar na validação. O laboratório de segurança fica fora desta entrega.

Legenda: **Real** = funciona e tem teste · **Real (protótipo)** = funciona, mas a operação ainda é de protótipo · **Simulado** = dados fictícios por exigência do desafio · **Falta** = não existe.

## Funcionalidades

| Item | Situação | Prova |
|---|---|---|
| Lista oficial assinada (Ed25519): validade, versão mínima, revogação | Real | `test_registro.py`, incluindo os 6 casos do Nathannael |
| Conferência de link, telefone, e-mail e carteira; extração do texto | Real | `test_normalizacao.py` |
| Detecção de imitação (letra trocada, alfabeto cirílico, subdomínio, marca no remetente, carteira envenenada) | Real | `test_imitacoes_apontam_o_canal_oficial_parecido` |
| Modelos V2, V3 e de link | Real (dados de treino simulados) | `test_api.py`; integridade por hash |
| Tela de conferência e página Canais oficiais | Real | Prints sem erro de console |
| Denúncia do investidor com protocolo e consentimento para o texto | Real | `test_denuncias_painel.py` |
| Painel da equipe: fila, status, responsável, nota | Real | `test_equipe_atualiza_a_denuncia` |
| Alertas de incidente no painel | Real | `test_tres_denuncias...`, `test_canal_oficial...`, `test_lista_oficial_vencida...` |
| Eventos de segurança (bloqueios, login errado, lista inválida) sem dados pessoais | Real | `test_excesso_de_consultas...`, `test_senha_errada...` |
| Banco SQLite (local) e Postgres (produção) | Real | 29 testes rodam nos dois; CI usa Postgres 16 |
| Roteiro de 30 minutos | Real (documento + painel) | `docs/roteiro_30_minutos.md` |
| CI no GitHub | Real | A execução #1 passou; esta branch adiciona o Postgres |

## Operação ainda de protótipo

| Item | Como está | Para ficar real |
|---|---|---|
| Deploy na Vercel | Configurado, primeiro deploy em andamento | Conferir o log e testar os exemplos na URL |
| Banco Neon | Código pronto e testado em Postgres 16 | Criar no Neon e cadastrar `DATABASE_URL` |
| Chave privada da lista | Fora do git, sem dono definido | Definir quem guarda e onde |
| Renovação da lista (vence 18/12) | Manual | GitHub Action agendada com a chave em secret |
| Limite de requisições | Por instância | Regra de rate limit no Firewall da Vercel |
| Acesso ao painel | Uma senha da equipe | Login individual (ex.: Neon Auth) para saber quem mudou o quê |
| Aviso de incidente | Só dentro do painel | E-mail ou Slack quando um alerta crítico surgir |

## Simulado de propósito

- Canais da lista (`glina.example`, telefones, e-mails e carteira fictícios): o desafio exige dados sintéticos.
- Base de treino dos modelos: sintética. As métricas valem para o cenário, não para golpes reais.

## Falta

| Item | Nível | Precisa de banco? |
|---|---|---|
| 5 mensagens falsas classificadas | Fácil | Não |
| Tabela da demo (acertos, erros, falsos positivos) | Médio | Não |
| Código de mensagem `GL-XXXX` (lista assinada de comunicados) | Sugestão | Não |
| Teste cego dos modelos com mensagens novas | Qualidade | Não |
| Hash da lista publicado na Sepolia | Difícil, opcional | Não |
| Laboratório com 3 falhas | Médio | Fora do escopo |
