from pathlib import Path
import json, shutil
R=Path(__file__).resolve().parents[1]
# Preserve V3 candidates; deploy V2 due to better overall historical balance.
shutil.copy2(R/'models/mensagens.joblib',R/'models/mensagens_v3_ponderado.joblib')
shutil.copy2(R/'history/models/mensagens.joblib',R/'models/mensagens.joblib')
for name in ['confusao_mensagens.png','confusao_urls.png','predicoes_mensagens.json','predicoes_urls.json','resumo.json','metricas.csv','metricas.json','erros.csv']:
 if (R/'results'/name).exists(): shutil.move(R/'results'/name,R/'results'/('v3_sem_ponderacao_'+name))
 shutil.copy2(R/'history/results'/name,R/'results'/name)
for name in ['auditoria_final.json','auditoria_final.csv']:
 shutil.move(R/'results'/name,R/'results'/('v3_ponderado_'+name)); shutil.copy2(R/'history/results'/name,R/'results'/name)
summary={'versao_pacote':'0.3.0','modelo_padrao':'V2 hybrid logistic','modelo_alternativo':'V3 weighted naive bayes','dataset_total':10000,'mensagens':7560,'urls':2440,'novos_registros':4397,'experimental':True,'motivo':'V2 tem melhor F1 e menor taxa de falsos positivos no benchmark historico; V3 aumenta recall. Nenhuma validacao externa real.','benchmark_historico':json.loads((R/'results/weighted.json').read_text())[-2:]}
(R/'results/release.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
