# Relatório de segurança do Glina Confere

Revisão das defesas da **aplicação do próprio time**, feita em 04/12/2026 sobre a `main` (commit `d520288`) mais a correção descrita na seção 2. Todos os testes foram feitos numa cópia local, com dados fictícios; nenhum sistema da Glina ou de terceiros foi testado.

O laboratório vulnerável fornecido pela organização ficou fora do escopo desta entrega. Este relatório cobre as defesas de base que o enunciado pede (limite de requisições, validação de entrada, segredos fora do código, senhas e sessões bem tratadas, registro de tentativas suspeitas com alerta) aplicadas ao próprio verificador, que também é um sistema que precisa se proteger.

## 1. Resumo

| Defesa | Situação | Prova automatizada |
|---|---|---|
| Limite de requisições (anti-sobrecarga) | Ativo: 30 consultas por minuto por IP, resposta 429 com `Retry-After` | `test_limite_de_requisicoes_devolve_429`, `test_host_malformado_nao_escapa_do_limite`, teste de carga (seção 4) |
| Registro de tentativas suspeitas com alerta | Ativo: eventos sem IP nem conteúdo; alertas no painel | `test_excesso_de_consultas_vira_um_evento_sem_inundar_o_banco`, `test_senha_errada_da_401_e_vira_evento` |
| Validação de entrada | Ativa em todas as rotas (tipos, tamanhos, formatos) | `test_denuncia_invalida_da_422`, `test_entrada_invalida_da_422_com_mensagem` e outros |
| Injeção de SQL | Consultas parametrizadas em todo o código | Revisão de código (seção 3.4) e testes em SQLite e Postgres |
| Scripts injetados na página (XSS) | Texto sempre exibido como texto; CSP restritiva | Revisão de código (seção 3.5) |
| Segredos fora do código | Senhas, chaves e banco só em variáveis de ambiente; chave privada fora do repositório | Varredura do repositório (seção 3.6) |
| Senhas | Hash scrypt com sal; mínimo de 12 caracteres | `test_senha_fica_so_como_hash` |
| Sessões | Token assinado (HMAC-SHA256), expira em 8 h; usuário relido a cada requisição | `test_token_expira_e_nao_aceita_outro_segredo`, `test_analista_nao_gerencia_usuarios_e_desativado_perde_acesso_na_hora` |
| Controle de acesso | Papéis administrador e analista; painel não consegue tornar nada oficial | `test_painel_nao_acrescenta_canal_oficial`, `test_nao_remove_o_ultimo_admin_e_nao_repete_login` |
| Integridade da lista oficial | Assinatura Ed25519, validade, versão mínima (anti-rollback), revogação | `test_registro.py` (inclui os 6 casos do Nathannael) |
| Integridade dos modelos de IA | SHA-256 de cada modelo conferido antes de carregar | `ModeloAlterado` em `ml/servico.py` |
| Privacidade | Conferências não são guardadas; logs só com metadados | `test_log_da_denuncia_nao_guarda_conteudo` |

São **165 testes automáticos**, que rodam no GitHub Actions a cada envio, em SQLite e num Postgres 16 real.

## 2. Falha encontrada nesta revisão (e corrigida)

**Um cabeçalho `Host` malformado fazia a consulta escapar do limite de requisições.**

- **Reprodução local:** com limite de 3 por minuto, cinco `POST /api/verificar` normais recebem `200, 200, 200, 429, 429`. Os mesmos cinco pedidos com o cabeçalho `Host: glina.example/x` recebiam `200` em todos.
- **Causa:** o middleware decidia se aplicava o limite olhando `request.url.path`. O Starlette remonta esse caminho a partir do cabeçalho `Host`, então um `Host` com barra mudava o caminho para `/x/api/verificar`, que não começa com `/api/`. O roteamento, porém, usa o caminho real e atendia o pedido normalmente. É o mesmo problema descrito nos alertas PYSEC-2026-161 e PYSEC-2026-248 do Starlette.
- **Impacto:** quem conhecesse o truque poderia consultar sem limite, o que abre caminho para sobrecarga e para tentar senhas do painel sem freio. Não testamos em produção (só a cópia local). A borda da Vercel provavelmente rejeita um `Host` assim, mas a correção não depende disso.
- **Correção:** o middleware passou a usar `request.scope["path"]`, o mesmo caminho do roteamento (`backend/glina_confere/api/seguranca.py`).
- **Teste de regressão:** `test_host_malformado_nao_escapa_do_limite`, que agora recebe `200, 200, 200, 429, 429`.

## 3. Defesas, uma a uma

### 3.1 Limite de requisições

- Balde de fichas por IP, em memória, para todo `POST`/`PATCH` em `/api/` e `/ml/` (inclusive o login do painel). Padrão: 30 por minuto (`GLINA_LIMITE_POR_MINUTO`).
- Excedeu: `429` com `Retry-After`, sem processar nada.
- O IP só é lido de `X-Forwarded-For` na Vercel, atrás do proxy dela. Fora dela o cabeçalho é ignorado, porque o próprio cliente poderia forjá-lo.
- **Limite conhecido:** o contador é por instância. Na Vercel cada instância tem o seu, então isto é uma camada, não uma barreira global (veja a seção 5).

### 3.2 Registro de tentativas suspeitas e alerta de incidente

- Tabela `eventos` com `limite_excedido`, `login_falhou` e `lista_invalida`. **Não guarda IP nem conteúdo**, só o tipo e a hora.
- Para um ataque não virar uma enxurrada de escritas no banco, cada evento é gravado no máximo uma vez a cada 30 segundos por origem. No teste de carga, 1.967 bloqueios viraram **1** registro.
- Alertas no painel: 20 ou mais bloqueios em 10 minutos ("Volume anormal de consultas"), 5 ou mais senhas erradas em 10 minutos ("Tentativas de acesso ao painel"), lista oficial inválida, golpe em circulação (3 denúncias do mesmo contato em 1 hora) e canal oficial possivelmente comprometido.
- Log de auditoria (`glina.auditoria`) em JSON, só com metadados: nunca texto da mensagem, links, e-mails, telefones, senhas ou tokens.

### 3.3 Validação de entrada

- Todas as rotas recebem modelos Pydantic com tipo, tamanho máximo e valores permitidos (`Literal`). Exemplos: mensagem até 10.000 caracteres, status só entre os quatro existentes, papel só "admin" ou "analista".
- Contatos passam por normalização própria: domínio com IDN/punycode, telefone em E.164, carteira com 40 dígitos hexadecimais. O que não for válido é descartado ou devolve `422` com mensagem em português.
- O decodificador de transações recusa dados que não sejam hexadecimais, parâmetros incompletos e endereços com lixo nos 12 primeiros bytes.
- **O servidor não confia no navegador:** o nível de risco e o estado de cada contato da denúncia são recalculados no servidor (`test_nivel_enviado_pelo_navegador_nao_vale`).

### 3.4 Injeção de SQL

- Todas as consultas usam parâmetros (`?` no SQLite, `%s` no Postgres). Nenhum valor vindo do usuário é concatenado no SQL.
- Os únicos trechos montados com `f-string` (`repositorio.py`, linhas dos `UPDATE`) juntam **nomes de coluna fixos do código**, nunca entrada do usuário.

### 3.5 Scripts injetados na página (XSS) e cabeçalhos

- O frontend React exibe texto como texto. Não há `dangerouslySetInnerHTML`, `innerHTML` nem `eval` no código.
- Os avisos publicados pela equipe são texto puro, quebrado em parágrafos, sem HTML.
- Cabeçalhos em todas as respostas:
  - `Content-Security-Policy` só com `'self'` (sem scripts de fora) e `frame-ancestors 'none'`;
  - `X-Frame-Options: DENY`;
  - `X-Content-Type-Options: nosniff`;
  - `Referrer-Policy: no-referrer`;
  - `Cache-Control: no-store` nas rotas da API.
- Em produção, a documentação automática da API (`/docs`) e a API original dos modelos (`/ml`) ficam desligadas.

### 3.6 Segredos fora do código

- Banco (`DATABASE_URL`), senha do primeiro acesso (`GLINA_PAINEL_SENHA`) e segredo das sessões (`GLINA_PAINEL_SEGREDO`) existem só nas variáveis de ambiente da Vercel.
- A chave **privada** que assina a lista oficial nunca vai para o repositório nem para o servidor. O `.gitignore` bloqueia `segredos/`, `*.pem` (exceto a chave pública), `.env` e `.env.*`.
- Varredura do repositório por chaves privadas e strings de conexão com senha: só aparecem exemplos fictícios (`.env.exemplo`, README) e o banco descartável do CI (`postgres:postgres@localhost`).

### 3.7 Senhas

- Cada pessoa da equipe tem usuário próprio. A senha é guardada só como hash **scrypt** (N=2^14, r=8, p=1, sal aleatório de 16 bytes) e conferida em tempo constante.
- Mínimo de 12 caracteres.
- Para não revelar quais usuários existem, o login com usuário inexistente também calcula um hash e responde a mesma mensagem: "Usuário ou senha incorretos".
- A senha do primeiro acesso só funciona enquanto não houver nenhum usuário cadastrado.

### 3.8 Sessões e controle de acesso

- O login devolve um token assinado com HMAC-SHA256, que expira em 8 horas e fica só na aba do navegador (`sessionStorage`).
- A cada requisição o usuário é relido do banco: desativar alguém corta o acesso na hora.
- Papéis: o **analista** atende denúncias, revoga canais e publica avisos. O **administrador** também cadastra pessoas e desfaz revogações. Não é possível remover o último administrador ativo.
- **Regra de confiança:** o painel só consegue **desativar** um canal da lista assinada, nunca acrescentar. Quem invadir o painel consegue no máximo derrubar um canal (e isso gera rastro), mas nunca fazer um site falso parecer oficial.
- Toda mudança numa denúncia fica no histórico, com quem fez e quando.

### 3.9 Integridade da lista oficial e dos modelos

- **Lista oficial:** assinatura Ed25519 conferida sobre os bytes exatos, com validade, versão mínima contra volta de versão antiga e revogação de canais. Se a assinatura falhar, a lista vencer ou chegar uma versão antiga, o site responde "não foi possível confirmar" e **nunca mostra selo**.
- **Modelos de IA:** antes de carregar os arquivos `joblib` (que podem executar código), o servidor confere o SHA-256 de cada um contra `hashes_modelos.json`. Se algum foi trocado, o modelo não sobe.

## 4. Teste de carga (negação de serviço) na cópia local

Script: `backend/scripts/teste_carga.py`. Ele só aceita endereço local, a não ser com `--permitir-remoto`. Durante cada teste, um monitor consulta `/api/saude` a cada 100 ms para ver se o serviço continua respondendo.

- **Ambiente:** 1 processo uvicorn (o equivalente a uma instância da Vercel), 2 vCPUs Intel Xeon 2,1 GHz, 7 GB de RAM, banco SQLite.
- **Pedidos:** "Abuso" usa `POST /api/conferir` com a mensagem de golpe (passa pelos modelos de IA). "Capacidade" mistura 70% de conferência de contato com 30% de conferência de mensagem com IA.

| Cenário | Pedidos | Simultâneos | Resultado | Erros 5xx | `/api/saude` durante a carga |
|---|---|---|---|---|---|
| **Abuso:** uma origem com o limite padrão (30/min) | 2.000 em 7,7 s | 100 | 33 atendidos, **1.967 bloqueados com 429** | 0 | 45 de 45 responderam; p95 88 ms |
| **Capacidade:** uso legítimo, limite alto | 1.000 em 2,1 s (482/s) | 20 | 1.000 atendidos; p50 26 ms, p95 119 ms | 0 | 18 de 18; p95 21 ms |
| **Capacidade sustentada** | 5.000 em 14,7 s (339/s) | 50 | 5.000 atendidos; p50 104 ms, p95 423 ms | 0 | 111 de 111; p95 31 ms |

**Leitura:**

- Sob abuso de uma origem, o limite segurou o ataque: só a cota (30, mais o que reabasteceu em 7,7 s) foi processada.
- O serviço continuou de pé, sem nenhum erro 5xx, e o painel recebeu **um** evento de bloqueio, não 1.967.
- Uma única instância atende de 340 a 480 consultas por segundo com zero erro. O processo ficou em cerca de 185 MB de memória.
- **O que não dá para simular localmente:** um ataque distribuído (muitos IPs) e o escalonamento automático da Vercel. Por isso a recomendação da seção 5 é uma regra de limite global no Firewall da Vercel.

Para repetir:

```bash
uvicorn backend.glina_confere.main:app --port 8000
python -m backend.scripts.teste_carga --cenario abuso
GLINA_LIMITE_POR_MINUTO=1000000 uvicorn backend.glina_confere.main:app --port 8000
python -m backend.scripts.teste_carga --cenario capacidade --total 5000 --concorrencia 50
```

## 5. Riscos que continuam e próximos passos

| Risco | Gravidade | O que fazer |
|---|---|---|
| Starlette 0.50.0 tem alertas públicos (`pip-audit`): PYSEC-2026-161 e 248 (URL remontada a partir de Host e caminho), 249 (limites de formulário urlencoded), 2280 (`HTTPEndpoint`) e 2281 (`StaticFiles` no Windows) | Média | O que nos afetava (161/248) foi neutralizado pela correção da seção 2. Não usamos formulários, `HTTPEndpoint` nem Windows. Ainda assim, atualizar FastAPI e Starlette para Starlette ≥ 1.3.1 assim que houver versão compatível, rodando os testes |
| Limite de requisições por instância, em memória | Média | Criar uma regra de rate limit global no Firewall da Vercel cobrindo `/api/` |
| Token de sessão não é revogável um a um antes de expirar (sair do painel limpa só o navegador) | Baixa | Já mitigado: expira em 8 h, desativar o usuário corta na hora e trocar `GLINA_PAINEL_SEGREDO` derruba todas as sessões. Próximo passo: lista de tokens revogados ou sessões no banco |
| Painel sem segundo fator (2FA) | Média | 2FA no painel e nas contas da Vercel, GitHub e Neon |
| CSP permite estilos inline (`style-src 'unsafe-inline'`) | Baixa | Scripts continuam bloqueados. Remover quando os estilos inline forem eliminados |
| Guarda da chave privada da lista oficial | Alta, se vazar | Definir quem guarda (gerenciador de senhas ou cofre) e quem reassina. A lista atual vale até 18/12/2026 |
| Dependências do frontend | Baixa | `npm audit --omit=dev`: 0 vulnerabilidades em 04/12/2026 |

Ferramentas usadas nesta revisão: `pytest` (165 testes), `pip-audit`, `npm audit`, busca por segredos no repositório e o script de carga acima.
