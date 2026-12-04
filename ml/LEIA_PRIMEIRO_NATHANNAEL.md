# GLINA SHIELD AI — pacote completo

Três classificadores separados em `modelos_separados/`; projeto, bases, histórico, notebooks e API em `glina_v3/`.

## Integração local
Entre em `glina_v3/`, instale `python -m pip install -r requirements-api.txt` e execute `python -m uvicorn app:app --host 127.0.0.1 --port 8000`. Abra http://127.0.0.1:8000/docs. POST /analyze recebe text e/ou url. Exemplo real em results/exemplo_api_tres_modelos.json.

V2 é principal, V3 é segunda opinião, URLs é sinal auxiliar. Discordância não constitui decisão validada. Nenhuma análise comprova autenticidade. API local testada com TestClient; autenticação, registro assinado, interface e laboratório pendentes. Dados sintéticos. Não carregar arquivos joblib de origem desconhecida.
