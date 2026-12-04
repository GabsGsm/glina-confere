# Glina Confere

> Antes de confiar, confere.

Protótipo do HackLab Glina (Desafio 10). O investidor cola uma mensagem, um link, um telefone, um e-mail ou uma carteira. O sistema:

1. extrai os contatos que estão no texto (nenhum link é aberto);
2. confere cada um numa **lista oficial assinada digitalmente** (Ed25519, com versão, validade e revogação);
3. roda os **modelos do Nathannael** (V2 principal, V3 segunda opinião, modelo de links auxiliar);
4. devolve o resultado em português simples, com os próximos passos.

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
│   │   │   ├── resumo.py        # junta registro + modelos e escreve as mensagens
│   │   │   └── seguranca.py     # limite de requisições, cabeçalhos, log sem dados pessoais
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
│   └── tests/                   # 62 testes (pytest)
├── frontend/                    # React + Vite + TypeScript
│   └── src/
│       ├── paginas/             # Inicio, CanaisOficiais, Sobre
│       ├── componentes/         # Formulário, Resultado, Mascote, Navegação…
│       ├── api/                 # cliente HTTP e tipos
│       ├── estilos/tokens.css   # cores e fonte da Vitoria
│       └── config.ts            # nome, mascote, equipe, exemplos de teste
├── ml/glina_v3/                 # pacote do Nathannael, copiado sem alterações
├── segredos/                    # chave privada (fora do git, nunca vai para a Vercel)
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
uvicorn backend.glina_confere.main:app --reload
```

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
pytest -q                 # backend
cd frontend && npm run build   # checa tipos e compila
```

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

## Deploy na Vercel

1. Suba o repositório no GitHub e importe na Vercel. Ela detecta o FastAPI pelo `pyproject.toml` (`[tool.vercel] entrypoint`).
2. O `vercel.json` compila o frontend (`buildCommand`) e tira do pacote os dados de treino, os notebooks e os testes.
3. Em **Settings → Environment Variables**, crie:
   - `GLINA_VERSAO_MINIMA` = versão atual da lista (hoje `1`). Isso impede que alguém faça o servidor voltar a uma lista antiga.
   - `GLINA_LIMITE_POR_MINUTO` (opcional, padrão `30`).
4. **Antes de apresentar:** confira a validade da lista. Se for vencer, reassine, faça commit e deixe a Vercel publicar de novo.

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

## Próximos passos

Veja [docs/checklist_desafio.md](docs/checklist_desafio.md).
