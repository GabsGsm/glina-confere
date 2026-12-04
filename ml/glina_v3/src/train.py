from pathlib import Path
import json, random, sys, time
import numpy as np
import pandas as pd
import joblib
from sklearn.pipeline import make_pipeline, FeatureUnion
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.preprocessing import StandardScaler, FunctionTransformer
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix, average_precision_score, roc_auc_score
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from features import url_features, text_signals
ROOT=Path(__file__).resolve().parents[1]
rng=random.Random(42)
def save_json(path,obj): path.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
messages=pd.read_csv(ROOT/"datasets/mensagens.csv")
urls=pd.read_csv(ROOT/"datasets/urls.csv")
metrics=[]; errors=[]; outputs={}
for name,df,col,models in [('mensagens',messages,'text',{'logistic':make_pipeline(TfidfVectorizer(ngram_range=(1,2),sublinear_tf=True),LogisticRegression(max_iter=1000,random_state=42)),'naive_bayes':make_pipeline(TfidfVectorizer(ngram_range=(1,2)),MultinomialNB()),'hybrid':make_pipeline(FeatureUnion([('word',TfidfVectorizer(ngram_range=(1,2),sublinear_tf=True)),('signals',FunctionTransformer(text_signals,validate=False))]),LogisticRegression(max_iter=1000,random_state=42)),'char_logistic':make_pipeline(TfidfVectorizer(analyzer='char',ngram_range=(3,5),min_df=2,sublinear_tf=True),LogisticRegression(max_iter=1000,random_state=42)),'svm':make_pipeline(TfidfVectorizer(ngram_range=(1,2),sublinear_tf=True),LinearSVC(random_state=42))}),('urls',urls,'url',{'logistic':make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000,random_state=42)),'random_forest':RandomForestClassifier(n_estimators=100,max_depth=6,random_state=42,n_jobs=2),'gradient_boosting':HistGradientBoostingClassifier(max_iter=100,max_depth=4,random_state=42)})]:
 x=df[col].tolist() if name=='mensagens' else np.array([url_features(u) for u in df[col]])
 if name=='mensagens': x=np.array(x)
 y=df.label.to_numpy(); tr=df.split.eq('train').to_numpy(); va=df.split.eq('validation').to_numpy(); te=df.split.eq('test').to_numpy()
 def scores(model,mask):
  return model.predict_proba(x[mask])[:,1] if hasattr(model,"predict_proba") else model.decision_function(x[mask])
 def threshold(model):
  sc=scores(model,va); candidates=np.unique(sc); return float(max(candidates,key=lambda t:((recall_score(y[va],sc>=t,zero_division=0)+recall_score(y[va],sc>=t,pos_label=0,zero_division=0))/2,f1_score(y[va],sc>=t,zero_division=0))))
 def evaluate(model,mask):
  score=scores(model,mask); pred=(score>=threshold(model)).astype(int); tn,fp,fn,tp=confusion_matrix(y[mask],pred,labels=[0,1]).ravel(); return dict(accuracy=accuracy_score(y[mask],pred),precision=precision_score(y[mask],pred,zero_division=0),recall=recall_score(y[mask],pred,zero_division=0),f1=f1_score(y[mask],pred,zero_division=0),pr_auc=average_precision_score(y[mask],score),roc_auc=roc_auc_score(y[mask],score),false_positive_rate=float(fp/(fp+tn)),tn=int(tn),fp=int(fp),fn=int(fn),tp=int(tp),n=int(mask.sum()))
 for key,model in models.items():
  model.fit(x[tr],y[tr]); metrics.append(dict(task=name,model=key,split='validation',**evaluate(model,va)))
 best=max((m for m in metrics if m['task']==name and m['split']=='validation'),key=lambda m:((m['recall']+1-m['false_positive_rate'])/2,m['f1']))['model']; model=models[best]
 # Holdout only after model selection; no refit on held-out cases.
 result=evaluate(model,te); metrics.append(dict(task=name,model=best,split='test',**result)); joblib.dump({"estimator":model,"threshold":threshold(model)},ROOT/'models'/f'{name}.joblib')
 pred=(scores(model,te)>=threshold(model)).astype(int); test=df.loc[te].copy(); test['prediction']=pred; test['correct']=test.label.eq(test.prediction); save_json(ROOT/'results'/f'predicoes_{name}.json',test.to_dict('records')); errors.extend(test.loc[~test.correct].assign(task=name).to_dict('records'))
 outputs[name]={'model':best,'threshold':threshold(model),'test':result,'counts':df.groupby('split').size().to_dict(),'scenario_counts':df.groupby('split').scenario_id.nunique().to_dict()}
 fig,ax=plt.subplots(figsize=(5,4)); mat=np.array([[result['tn'],result['fp']],[result['fn'],result['tp']]]); ax.imshow(mat,cmap='Blues'); ax.set_xticks([0,1],['Legítima','Suspeita']); ax.set_yticks([0,1],['Legítima','Suspeita']); ax.set_xlabel('Previsto'); ax.set_ylabel('Rótulo sintético'); ax.set_title(f'{name} — teste por cenário');
 for i in range(2):
  for j in range(2): ax.text(j,i,str(mat[i,j]),ha='center',va='center',color='white' if mat[i,j]>mat.max()/2 else 'black')
 fig.tight_layout(); fig.savefig(ROOT/'results'/f'confusao_{name}.png',dpi=150); plt.close(fig)
pd.DataFrame(metrics).to_csv(ROOT/'results'/'metricas.csv',index=False); save_json(ROOT/'results'/'metricas.json',metrics); save_json(ROOT/'results'/'resumo.json',outputs); pd.DataFrame(errors).to_csv(ROOT/'results'/'erros.csv',index=False)
print(json.dumps(outputs,indent=2))
