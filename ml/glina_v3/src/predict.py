"""Inferência local; nunca acessa URLs nem comprova autenticidade."""
from pathlib import Path
import joblib
from features import url_features
ROOT=Path(__file__).resolve().parents[1]
MODELS={k:joblib.load(ROOT/'models'/f'{k}.joblib') for k in ('mensagens','urls')}
def predict(text=None,url=None):
    results={}
    for task,value in [('mensagens',text),('urls',url)]:
        if value is None: continue
        if not isinstance(value,str) or not value.strip() or len(value)>10000: raise ValueError('Entrada inválida')
        bundle=MODELS[task]; model=bundle['estimator']; x=[value] if task=='mensagens' else [url_features(value)]
        score=float(model.predict_proba(x)[0,1]) if hasattr(model,'predict_proba') else float(model.decision_function(x)[0])
        results[task]={'score_modelo':score,'limiar':bundle['threshold'],'alerta':bool(score>=bundle['threshold']),'interpretacao':'Indícios detectados; requer revisão' if score>=bundle['threshold'] else 'Resultado inconclusivo; ausência de alerta não comprova segurança'}
    if 'urls' in results:
        results['urls']['interpretacao']='Sinal estrutural experimental; não determina fraude nem autenticidade.'
        results['urls']['uso']='AUXILIAR_NAO_DECISORIO'
    return {'versao_modelo':'0.3.0','modelo_mensagens':'v2_hybrid','experimental':True,'analises':results,'autenticidade':'NAO_VERIFICADA','orientacao':'Confirme por canal oficial independente; não forneça credenciais.'}
if __name__=='__main__':
    import json
    print(json.dumps(predict('Seu extrato está disponível no aplicativo oficial.','https://glina.example/consulta'),ensure_ascii=False,indent=2))
