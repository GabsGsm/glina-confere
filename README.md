# Glina Confere

> Antes de confiar, confere.

Protótipo do HackLab Glina (Desafio 10). O investidor cola uma mensagem, um link, um telefone, um e-mail ou uma carteira. O sistema:

1. extrai os contatos que estão no texto (nenhum link é aberto);
2. confere cada um numa **lista oficial assinada digitalmente** (Ed25519, com versão, validade e revogação);
3. roda os **modelos do Nathannael** (V2 principal, V3 segunda opinião, modelo de links auxiliar);
4. devolve o resultado em português simples, com os próximos passos;
5. deixa a pessoa **denunciar** o contato, e a equipe acompanha tudo num **painel** com alertas de incidente.

Regra central: **o veredito sobre o canal vem só do registro assinado.** Os modelos apontam indícios, mas nunca dizem que algo é oficial ou seguro.

Equipe: Gabriel (backend e integração), Nathannael (dados e modelos), Vitoria (design).

## Estrutura

```
glina-confere/
├── backend/
│   ├── glina_confere/
│   │   ├── main.py              # app FastAPI (local e Vercel)
│   │   ├── config.py            # variáveis de ambiente
│   │   ├── api/
│   │   │   ├── rotas.py         # /api/saude, /api/registro, /api/verificar, /api/conferir
│   │   │   ├── denuncias.py     # POST /api/denuncias
│   │   │   ├── painel.py        # /api/painel/*: login, fila, resumo e alertas
│   │   │   ├── resumo.py        # junta registro + modelos e escreve as mensagens
│   │   │   └── seguranca.py     # limite de requisições, cabeçalhos, log sem dados pessoais
│   │   ├── armazenamento/
│   │   │   ├── banco.py         # SQLite local ou Postgres (Neon), mesmo SQL
│   │   │   └── repositorio.py   # denúncias e eventos de segurança
│   │   ├── registro/
│   │   │   ├── assinatura.py    # Ed25519: assinar e abrir o envelope
│   │   │   ├── verificador.py   # 4 estados, validade, versão mínima, imitações
│   │   │   ├── normalizacao.py  # link, telefone (E.164), e-mail, carteira
│   │   │   └── extracao.py      # acha contatos dentro do texto
│   │   └── ml/
│   │       ├── servico.py       # chama o pacote do Nathannael sem alterar nada
│   │       └── hashes_modelos.json
│   ├── dados/
│   │   ├── canais.json          # lista editável (fonte)
│   │   ├── registro_assinado.json  # lista assinada que o servidor lê
│   │   └── chave_publica.pem
│   ├── scripts/                 # gerar_chaves, assinar_registro, atualizar_hashes
│   └── tests/                   # pytest; os de banco rodam no SQLite e no Postgres
├── frontend/                    # React + Vite + TypeScript
│   └── src/
│       ├── paginas/             # Inicio, CanaisOficiais, Sobre, Painel
│       ├── componentes/         # Formulário, Resultado, Mascote, Navegação…
│       ├── api/                 # cliente HTTP e tipos
│       ├── estilos/tokens.css   # cores e fonte da Vitoria
│       └── config.ts            # nome, mascote, equipe, exemplos de teste
├── ml/glina_v3/                 # pacote do Nathannael, copiado sem alterações
├── docs/                        # checklist do desafio e roteiro de 30 minutos
├── segredos/                    # chave privada (fora do git, nunca vai para a Vercel)
├── .env.exemplo                 # modelo das variáveis de ambiente
├── pyproject.toml               # dependências Python + configuração da Vercel
└── vercel.json
```

## Rodar no computador

Precisa de Python 3.12 (3.13 também funciona) e Node 22.

**Backend** (na raiz do projeto):

```bash
python -m venv .venv
# Windows (CMD):  .venv\Scripts\activate.bat
# Linux/macOS:    source .venv/bin/activate
pip install -e ".[dev]"
copy .env.exemplo .env            # Windows (CMD). Linux/macOS: cp .env.exemplo .env
uvicorn backend.glina_confere.main:app --reload
```

Sem `DATABASE_URL` no `.env`, as denúncias vão para um SQLite em `backend/var/glina.db`.

- API: http://127.0.0.1:8000/api/saude
- Swagger: http://127.0.0.1:8000/docs
- API original do Nathannael: http://127.0.0.1:8000/ml/docs

**Frontend** (em outro terminal):

```bash
cd frontend
npm install
npm run dev
```

Abra http://localhost:5173. O Vite repassa `/api` para o backend na porta 8000.

Para testar como vai ficar em produção, rode `npm run build` dentro de `frontend/`. Depois, o próprio uvicorn serve a tela em http://127.0.0.1:8000.

**Testes:**

```bash
pytest -q                 # backend (os testes de Postgres são pulados)
cd frontend && npm run build   # checa tipos e compila
```

Para rodar os testes de banco também num Postgres (o CI faz isso sozinho):

```bash
# Linux/macOS
GLINA_TESTE_POSTGRES_URL=postgresql://postgres:senha@localhost:5432/postgres pytest -q
```

Use um banco descartável: os testes apagam as tabelas `denuncias` e `eventos`.

## Lista oficial assinada

O servidor só confia na chave pública `backend/dados/chave_publica.pem`. A chave privada fica em `segredos/` e não vai para o git.

O repositório já vem com uma lista assinada **válida até 18/12/2026**. Se ela vencer, ou se você clonar em outra máquina e precisar reassinar:

```bash
python -m backend.scripts.gerar_chaves --forcar   # cria um par novo (só se não tiver a chave privada)
python -m backend.scripts.assinar_registro --dias 14
```

Para mudar os canais, edite `backend/dados/canais.json`. **Aumente o campo `versao`** e assine de novo.

**Cenários para a demonstração** (gravam em `backend/var/` e não tocam na lista oficial):

```bash
python -m backend.scripts.assinar_registro --cenario adulterado     # alguém editou a lista sem a chave
python -m backend.scripts.assinar_registro --cenario vencido
python -m backend.scripts.assinar_registro --cenario versao_antiga  # imprime o GLINA_VERSAO_MINIMA a usar
# Linux/macOS:
GLINA_REGISTRO=backend/var/cenario_adulterado.json uvicorn backend.glina_confere.main:app
# Windows (CMD):
set GLINA_REGISTRO=backend\var\cenario_adulterado.json && uvicorn backend.glina_confere.main:app
```

Nos três casos, a tela mostra "Não foi possível confirmar" em vez de um selo.

## Denúncias e painel da equipe

- No resultado, o botão **Denunciar à Glina** envia a mensagem e o canal onde ela chegou. O servidor refaz a análise e guarda como **evidência** só os trechos suspeitos (frases com contato, pressa, pedido de dados, dinheiro ou pedido de clique), o resultado que a pessoa viu e as pontuações dos modelos. O texto completo só é guardado se a pessoa autorizar (cortado em 2.000 caracteres). A pessoa recebe um protocolo `GC-XXXX-XXXX`.
- O nível e o estado de cada contato guardados são os calculados no servidor, não o que o navegador mandou.
- A equipe entra em **#/painel** (link discreto na página Sobre). Cada pessoa tem usuário e senha (hash scrypt no banco). **Primeiro acesso:** usuário `admin` com a senha `GLINA_PAINEL_SENHA`; isso cria o primeiro administrador, que cadastra o resto da equipe na aba Equipe. O login vale 8 horas, e desativar alguém corta o acesso na hora.
- O painel tem menu próprio:
  - **Denúncias:** alertas de incidente, contadores, fila com status, responsável e nota; o botão **Evidências** abre os trechos, o motivo do alerta, os contatos e o **histórico** (quem mudou o quê e quando). A Lina mostra o que fazer em cada etapa do roteiro.
  - **Golpes:** denúncias agrupadas por contato denunciado. O agrupamento é calculado na hora: uma denúncia com dois contatos falsos aparece nos dois grupos.
  - **Canais:** revogação de emergência de um canal da lista assinada, com motivo e responsável. Vale em segundos para quem conferir. O painel só consegue **desativar**; acrescentar canal continua exigindo assinar a lista com a chave privada, que não fica no servidor.
  - **Avisos:** publica avisos aos investidores, que aparecem na página pública **#/avisos**.
  - **Equipe** (só administradores): cadastrar, desativar, trocar papel e senha.
- Os gatilhos de alerta estão em [docs/roteiro_30_minutos.md](docs/roteiro_30_minutos.md).
- Eventos de segurança (bloqueio por excesso, senha errada, lista inválida) vão para a tabela `eventos`, sem IP e sem conteúdo. Cada evento é gravado no máximo uma vez a cada 30 segundos por origem, para um ataque não virar uma enxurrada de escritas no banco.
- As tabelas e colunas novas são criadas sozinhas no primeiro uso, inclusive no banco que já existe no Neon.

## Antes de assinar (decodificador de transações)

- Página **#/assinar**: a pessoa cola o contrato ("para") e os dados da transação ("data", 0x…) que a carteira pediu para assinar.
- O servidor (`backend/glina_confere/api/transacao.py`) lê a função (`transfer`, `approve`, `increaseAllowance`, `transferFrom`, `setApprovalForAll`, `safeTransferFrom`) e os parâmetros, e confere cada endereço na **mesma lista assinada** dos canais, apontando carteira imitando a oficial (mesmo começo e mesmo fim).
- Resposta em português com risco **baixo, atenção ou perigo** e os motivos: autorização ilimitada, permissão para endereço fora da lista, acesso a toda a coleção NFT, contrato ou função desconhecidos, destino imitando a carteira oficial.
- **Simulação** com saldo fictício (1.000 tokens ou 3 itens): saldo e permissões antes e depois de assinar.
- Se não for risco baixo, a pessoa pode **denunciar**. O servidor decodifica de novo a transação, e os endereços suspeitos entram no painel (Golpes, alertas e roteiro de 30 minutos).
- Tokens e endereços são de teste (`TOKENS` no módulo). Nada é enviado a nenhuma rede. Testes em `backend/tests/test_transacao.py`.

## Segurança

O [relatório de segurança](docs/relatorio_seguranca.md) descreve cada defesa (limite de requisições, validação de entrada, segredos fora do código, senhas com scrypt, sessões que expiram, alertas de tentativas suspeitas), a falha encontrada e corrigida na revisão, os riscos que continuam e o teste de carga local (`backend/scripts/teste_carga.py`).

## Deploy na Vercel

1. Suba o repositório no GitHub e importe na Vercel. Ela detecta o FastAPI pelo `pyproject.toml` (`[tool.vercel] entrypoint`).
2. O `vercel.json` compila o frontend (`buildCommand`) e tira do pacote os dados de treino, os notebooks e os testes.
3. Em **Settings → Environment Variables**, crie (marque as sensíveis com o cadeado):

   | Variável | Para quê |
   |---|---|
   | `GLINA_VERSAO_MINIMA` | Versão atual da lista (hoje `1`). Impede voltar a uma lista antiga |
   | `DATABASE_URL` | String do Neon **com `-pooler`**. Sem ela, denúncias e painel ficam desligados |
   | `GLINA_PAINEL_SENHA` | Senha do primeiro acesso (usuário `admin`), com 12 ou mais caracteres |
   | `GLINA_PAINEL_SEGREDO` | Valor aleatório que assina o login do painel |
   | `GLINA_LIMITE_POR_MINUTO` | Opcional, padrão `30` |

   As tabelas são criadas sozinhas no primeiro acesso.
4. **Antes de apresentar:** confira a validade da lista. Se for vencer, reassine, faça commit e deixe a Vercel publicar de novo.

**Região:** o `vercel.json` roda as funções em São Paulo (`gru1`), perto de um banco Neon na região `aws-sa-east-1`. Se o Neon foi criado em Ohio (`aws-us-east-2`), troque para `cle1` (Cleveland).

Diferenças em relação ao uso local:

- O Swagger e a API `/ml` ficam desligados.
- O limite de requisições é contado por instância. Para um limite global, use as regras do Firewall da Vercel.

> Esta configuração segue a documentação atual da Vercel para FastAPI, mas **ainda não foi publicada de verdade**. No primeiro deploy, acompanhe o log de build. Para ver o tamanho de cada parte do pacote, use a variável `VERCEL_ANALYZE_BUILD_OUTPUT=1`.

## API

| Rota | Entrada | Saída |
|---|---|---|
| `GET /api/saude` | – | estado da lista oficial |
| `GET /api/registro` | – | versão, validade e canais (ativos e desativados) |
| `POST /api/verificar` | `{"valor": "glina.example"}` | um contato: estado, motivo, parecido_com, avisos |
| `POST /api/conferir` | `{"texto": "...", "link": "..."}` | `resumo` (nivel, titulo, mensagem, fala_mascote, proximos_passos), `canais`, `indicios`, `registro` |
| `POST /api/denuncias` | `{"canal_recebido": "whatsapp", "nivel": "perigo", "contatos": [{"tipo": "dominio", "valor": "..."}], "autoriza_texto": false, "texto": null}` | `protocolo`, `criada_em`, `mensagem` |
| `POST /api/painel/entrar` | `{"senha": "..."}` | `token` (enviar como `Authorization: Bearer ...`) |
| `GET /api/painel/resumo` | token | contagem por status, mais denunciados, alertas, eventos recentes |
| `GET /api/painel/denuncias?status=nova` | token | lista de denúncias |
| `PATCH /api/painel/denuncias/{id}` | `{"status": "em_analise", "responsavel": "...", "nota": "..."}` | denúncia atualizada |

Estados de um canal: `RECONHECIDO`, `NAO_RECONHECIDO`, `REVOGADO` e `INCONCLUSIVO`, os mesmos de `ml/glina_v3/datasets/casos_verificacao.json`.

Níveis do resumo:

- `perigo`: canal desativado, imitação de canal oficial ou alerta da análise principal.
- `atencao`: análises discordam, canal não reconhecido ou link com estrutura de risco.
- `inconclusivo`: lista indisponível, ou nada para conferir.
- `reconhecido`: todos os contatos estão na lista e não há alerta.

## Segurança já aplicada

- A assinatura Ed25519 cobre os bytes exatos da lista. Lista adulterada, vencida, de outra chave ou de versão antiga vira INCONCLUSIVO.
- Antes de carregar, o servidor confere o SHA-256 de cada modelo `.joblib`. Arquivos joblib executam código ao serem abertos; se um modelo for trocado, o servidor não sobe.
- Limite de requisições, com resposta 429 e `Retry-After`.
- Tamanho máximo nas entradas: texto até 10.000 caracteres, link até 2.000.
- Cabeçalhos de segurança: CSP, nosniff, bloqueio de iframe e `no-store` na API.
- O log de auditoria registra só tipo, estado e nível. Nunca registra o texto, o link, o e-mail ou o telefone.
- Nenhum link recebido é aberto pelo servidor, o que evita SSRF.
- O frontend nunca renderiza conteúdo recebido como HTML.
- O texto da denúncia só é guardado com consentimento explícito (LGPD), e o painel exige login com token assinado (HMAC) que expira em 8 horas.
- Com o banco fora do ar, a conferência continua funcionando; só a denúncia responde "tente de novo".

## Próximos passos

Veja [docs/checklist_desafio.md](docs/checklist_desafio.md).
