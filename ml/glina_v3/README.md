# GLINA SHIELD AI — pacote final 0.3.0

Protótipo experimental de triagem de mensagens e URLs, não comprova fraude nem autenticidade. Dados exclusivamente sintéticos; 10.000 registros (7.560 mensagens e 2.440 URLs). 4.397 novas mensagens são variações de famílias contrastantes, não 4.397 observações independentes. Os conjuntos históricos de validação e teste permanecem iguais. Não houve teste cego novo nem coleta de dados reais nesta versão.

## Integração
Instale `requirements.txt` e execute `python src/predict.py`. A função `predict(text=None,url=None)` utiliza o modelo textual híbrido V2 como padrão, por seu melhor equilíbrio no benchmark histórico. O candidato V3 ponderado está em `models/mensagens_v3_ponderado.joblib`. O modelo de URLs permanece auxiliar, sem verificação de autenticidade. O registro assinado, laboratório, frontend e integração HTTP não estão implementados.

## Experimentos
- `src/expand.py`: gera a ampliação a partir dos CSV históricos.
- `src/train.py`: retreina 8 modelos; resultados iniciais arquivados com prefixo `v3_sem_ponderacao_`.
- `src/weighted.py`: 5 candidatos textuais ponderados, seleção por validação; resultados `weighted.json/csv`.
- `src/final_audit.py`: reavalia os 40 textos e 12 URLs da auditoria histórica V2, já conhecidos; não constitui teste independente novo.
- `src/release.py`: restaura V2 como padrão, preserva candidato ponderado e resultados. Para reproduzir, execute os quatro scripts anteriores em ordem e então release.py, preferencialmente em uma cópia limpa do pacote.
- `results/release.json`: decisão final e métricas comparáveis. `results/resumo.json` e `metricas.json` representam o modelo padrão V2, não o treinamento de 10 mil registros. `history/` conserva versões anteriores.

A ampliação simples reduziu o F1 textual para 59,62%. A ponderação recuperou F1 para 77,01% (V2: 77,44%), recall 89,33% (V2: 76,67%) e FPR 31,68% (V2: 15,84%). A auditoria histórica de 40 mensagens do candidato V3 teve F1 81,63%, recall 100%, FPR 45%. Não alegamos ganho geral. O modelo V2 foi mantido por decisão de engenharia baseada em comparação histórica exploratória, não como resultado de uma seleção cega.

Fontes conceituais em docs/referencias.json, herdadas da V2; nenhuma nova base externa foi incorporada. Os rótulos simulam intenções, não autenticidade real. Não acesse URLs nem utilize dados pessoais.
