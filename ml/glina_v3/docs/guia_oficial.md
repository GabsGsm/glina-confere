# 10 · Não caia no golpe nem deixe invadir

Materiais de apoio: roteiros, testes e referências sugeridos. As entregas exigidas continuam na aba Enunciado. Ferramentas são opcionais; use dados sintéticos, respeite as licenças das fontes e registre as versões consultadas.

Conectar a orientação ao investidor a evidências técnicas de defesa, cobrindo golpes e vulnerabilidades da aplicação.

## Por onde começar

- Desenhe dois percursos: a pessoa que recebeu uma mensagem suspeita e o time que precisa conter o incidente. Defina o que o verificador consegue concluir e onde precisa admitir incerteza.

- Crie um registro de canais oficiais do cenário com assinatura, versão, validade e revogação. Estar nessa lista prova correspondência com o registro, não que qualquer mensagem ou investimento seja seguro.

- Use somente uma cópia local isolada do laboratório autorizado. Se não houver pacote fornecido pela organização, documente uma aplicação de treino escolhida como substituta; não investigue sistemas da Glina ou terceiros.

- Para cada falha, descreva reprodução local, impacto, causa, correção e teste de regressão. Priorize evidências de que o comportamento foi corrigido, além do resultado de um scanner.

## Dados e materiais para preparar

- Prepare URLs com domínio .example, mensagens sintéticas e carteiras de teste. Misture canal reconhecido, canal desconhecido, domínio parecido, registro vencido e tentativa de urgência artificial.

- Monte casos de transação fictícia com contrato, função, parâmetros, permissões antes/depois e explicação esperada. Destaque autorização de gasto excessiva e contrato não reconhecido.

- Crie uma matriz de ameaças do laboratório: acesso indevido a outro perfil, entrada não validada, sessão expirada e segredo exposto no código de treino. Use contas e segredos descartáveis exclusivos da cópia local.

- Escreva um roteiro de 30 minutos com responsável, canal de aviso, preservação de evidência, revogação do registro afetado e orientação ao investidor. Não envie mensagens reais durante a simulação.

## “Não reconhecido” não significa “golpe comprovado”

Um link parecido com o oficial, mas ausente do registro assinado, recebe “Não reconhecido neste registro; confirme pelo canal oficial”. Um link registrado pode ser mostrado como reconhecido, junto da versão e validade da lista. Se a assinatura falhar ou a lista estiver vencida, a solução informa que não consegue confirmar, em vez de emitir um selo de segurança.

## Como testar

- Meça acertos e falsos positivos separadamente em mensagens legítimas e suspeitas. Mostre exemplos de erro e a consequência para o usuário.

- Teste assinatura inválida, registro antigo e revogação. Confirme que cache não mantém indefinidamente uma informação desatualizada.

- Execute o teste local de cada vulnerabilidade antes e depois da correção. Registre os resultados e a versão do código examinada.

- Teste sessão, permissões e limites de requisição com carga controlada no laboratório. Proteção por limite de requisições é uma camada, não uma promessa de impedir qualquer ataque de indisponibilidade.

## Referências comentadas

- [CERT.br · Cartilha e fascículos](https://cartilha.cert.br/fasciculos/) — Português. Consulte os fascículos de golpes e autenticação para redigir alertas e orientações compreensíveis ao investidor.

- [OWASP · Juice Shop](https://owasp.org/projects/juice-shop) — Inglês. Aplicação deliberadamente vulnerável para treinamento. Pode apoiar uma cópia local do laboratório; use apenas ambiente próprio e delimitado, com dados de teste.

- [OWASP · ASVS](https://asvs.owasp.org/) — Inglês. Escolha controles verificáveis relacionados às falhas do laboratório e transforme-os em evidências antes/depois. Não declare certificação a partir de uma demonstração parcial.

- [OWASP · Logs de aplicação](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html) — Inglês. Consulte quais eventos registrar e quais dados excluir. Planeje evidências de auditoria sem gravar senhas, tokens de sessão ou documentos pessoais nos logs.

## Termos para aprofundar

- CERT.br phishing golpes canais oficiais

- OWASP ASVS autenticação controle de acesso

- registro assinado revogação decodificação de transações


Pesquisa e revisão: 28/10/2026. Referências externas podem mudar.
