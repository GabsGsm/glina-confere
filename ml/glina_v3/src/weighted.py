from pathlib import Path
import json,joblib,numpy as np,pandas as pd
from sklearn.pipeline import make_pipeline,FeatureUnion
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import FunctionTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC
from sklearn.metrics import confusion_matrix,accuracy_score,precision_score,recall_score,f1_score,roc_auc_score,average_precision_score
from features import text_signals
R=Path(__file__).resolve().parents[1]; d=pd.read_csv(R/'datasets/mensagens.csv'); tr=d[d.split=='train']; va=d[d.split=='validation']; te=d[d.split=='test']; x=tr.text.to_numpy(); y=tr.label.to_numpy()
new=tr.scenario_id.str.startswith(('paired_','composition_')).to_numpy(); counts=tr.groupby('scenario_id').text.transform('size').to_numpy(); weights=np.where(new,20/counts,1.)
def metrics(y,s,t):
 p=s>=t; tn,fp,fn,tp=confusion_matrix(y,p,labels=[0,1]).ravel(); return dict(n=len(y),accuracy=accuracy_score(y,p),precision=precision_score(y,p,zero_division=0),recall=recall_score(y,p,zero_division=0),f1=f1_score(y,p,zero_division=0),false_positive_rate=float(fp/(fp+tn)),roc_auc=roc_auc_score(y,s),pr_auc=average_precision_score(y,s),tn=int(tn),fp=int(fp),fn=int(fn),tp=int(tp))
def scores(m,x): return m.predict_proba(x)[:,1] if hasattr(m,'predict_proba') else m.decision_function(x)
# Candidates and thresholds selected on historical validation, never on test.
models={
 'weighted_hybrid':make_pipeline(FeatureUnion([('word',TfidfVectorizer(ngram_range=(1,2),sublinear_tf=True)),('signals',FunctionTransformer(text_signals,validate=False))]),LogisticRegression(max_iter=1000,random_state=42)),
 'weighted_word':make_pipeline(TfidfVectorizer(ngram_range=(1,2),sublinear_tf=True),LogisticRegression(max_iter=1000,random_state=42)),
 'weighted_char':make_pipeline(TfidfVectorizer(analyzer='char',ngram_range=(3,5),min_df=2,sublinear_tf=True),LogisticRegression(max_iter=1000,random_state=42)),
 'weighted_nb':make_pipeline(TfidfVectorizer(ngram_range=(1,2)),MultinomialNB()),
 'weighted_svm':make_pipeline(TfidfVectorizer(ngram_range=(1,2),sublinear_tf=True),LinearSVC(random_state=42))}
rows=[]; bundles={}
for name,m in models.items():
 m.fit(x,y,**{m.steps[-1][0]+'__sample_weight':weights}); s=scores(m,va.text); t=float(max(np.unique(s),key=lambda z:( (recall_score(va.label,s>=z)+recall_score(va.label,s>=z,pos_label=0))/2, f1_score(va.label,s>=z))))
 v=metrics(va.label,s,t); rows.append(dict(model=name,split='validation',threshold=t,**v)); bundles[name]={'estimator':m,'threshold':t}
best=max(rows,key=lambda a:((a['recall']+1-a['false_positive_rate'])/2,a['roc_auc']))['model']; b=bundles[best]; joblib.dump(b,R/'models/mensagens.joblib'); r=metrics(te.label,scores(b['estimator'],te.text),b['threshold']); rows.append(dict(model=best,split='test',threshold=b['threshold'],**r))
old=joblib.load(R/'history/models/mensagens.joblib'); v2=metrics(te.label,scores(old['estimator'],te.text),old['threshold']); rows.append(dict(model='v2',split='test',threshold=old['threshold'],**v2)); pd.DataFrame(rows).to_csv(R/'results/weighted.csv',index=False); (R/'results/weighted.json').write_text(json.dumps(rows,indent=2)); print(best,r,v2)
# Store predictions for selected candidate; release decision handled separately.
sc=scores(b['estimator'],te.text); out=te.copy(); out['score']=sc; out['prediction']=(sc>=b['threshold']).astype(int); out['correct']=out.label==out.prediction; out.to_json(R/'results/predicoes_mensagens_ponderado.json',orient='records',force_ascii=False,indent=2)
