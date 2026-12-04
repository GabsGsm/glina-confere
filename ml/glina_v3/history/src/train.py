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
# Families are separated by split before generating variants, not randomly split by row.
legit=[
 'Seu extrato de {periodo} está disponível no aplicativo oficial.', 'A manutenção programada ocorre em {hora}. Nenhuma ação é necessária.', 'Recebemos sua solicitação de resgate de {valor}. Consulte o protocolo no aplicativo.', 'O relatório de desempenho de {periodo} foi publicado na área do investidor.', 'O atendimento estará indisponível em {hora}. Use os canais habituais.', 'Seu cadastro foi atualizado. Caso não reconheça, procure o suporte oficial.', 'Aviso urgente: não compartilhe códigos de autenticação com ninguém.', 'A confirmação de aporte de {valor} está na sua conta.', 'A reunião informativa sobre riscos será em {hora}. Participação opcional.', 'O documento de rendimentos de {periodo} pode ser consultado na plataforma.', 'Há uma nova notificação de segurança. Abra o aplicativo diretamente.', 'A operação solicitada foi cancelada. Consulte o histórico por conta própria.',
 'O informe de custos de {periodo} já pode ser visualizado na área autenticada.', 'Seu atendimento foi encerrado. Não é preciso enviar nenhum dado por mensagem.', 'Detectamos uma tentativa de acesso. Se não foi você, contate o suporte pelo aplicativo.', 'A atualização prevista para {hora} não exige transferência ou senha.',
 'A confirmação de sua ordem está no ambiente autenticado; não responda a este aviso.', 'Por segurança, revise suas permissões entrando pelo aplicativo habitual.', 'O prazo de consulta do relatório termina em {periodo}; não solicitamos pagamento.', 'Seu pedido de suporte foi registrado. Confira o andamento na central oficial.' ]
susp=[
 'Sua conta será bloqueada. Envie seu código de segurança imediatamente.', 'Para liberar seu resgate de {valor}, faça um pagamento antecipado.', 'Oportunidade exclusiva: retorno garantido. Transfira {valor} hoje.', 'Sou seu novo assessor. Preciso da sua senha para concluir o cadastro.', 'Confirme seus dados bancários no endereço informado para evitar cancelamento.', 'Você recebeu um prêmio financeiro. Pague a taxa de liberação de {valor}.', 'Uma atualização obrigatória exige seu código de autenticação por mensagem.', 'Seu investimento está retido. Envie um comprovante de depósito para liberar.', 'A reserva especial vence em {hora}. Faça uma transferência para a conta indicada.', 'Precisamos validar sua identidade: responda com a senha da conta.', 'A aplicação rende sem risco. Deposite {valor} para participar.', 'O suporte solicita acesso remoto ao seu dispositivo para corrigir sua conta.',
 'A análise de segurança termina em {hora}; informe o código recebido por SMS.', 'Para recuperar o saldo, transfira {valor} a um intermediário indicado.', 'Seu consultor mudou de número e pede confirmação de credenciais.', 'A oferta não tem possibilidade de perda; reserve a vaga com depósito.',
 'Há uma pendência no saque; a regularização depende de uma tarifa antecipada.', 'Para confirmar que é titular, envie o número secreto usado no aplicativo.', 'O benefício será cancelado se não encaminhar a quantia solicitada até {hora}.', 'A equipe de investimentos pede que instale uma ferramenta de acesso ao aparelho.' ]
# Novos cenários: BCB, CVM, FTC e CERT.br; textos originais sintéticos.
extra = {
0: [
'Não envie sua senha nem código por chat; entre no aplicativo por conta própria.',
'Você tem até {hora} para conferir a notificação; nenhum pagamento é necessário.',
'Se alguém oferecer retorno garantido, desconfie e consulte fontes independentes.',
'O suporte nunca solicita acesso remoto ao aparelho ou transferência para terceiros.',
'Seu pedido de saque de {valor} está em análise; acompanhe pelo aplicativo habitual.',
'Caso receba pedido de taxa antecipada, não pague e procure o atendimento oficial.',
'Foi identificado acesso incomum. Abra o aplicativo diretamente para revisar a sessão.',
'O relatório de riscos informa que rentabilidade passada não garante resultado futuro.',
'O vencimento da sua aplicação ocorre em {periodo}; consulte o saldo na área autenticada.',
'Não confirme dados pessoais em links recebidos. Use seu canal habitual.',
'Sua ordem de transferência de {valor} foi registrada; se não reconhecer, contate o suporte.',
'Não instale ferramentas de acesso remoto a pedido de supostos funcionários.',
'Para verificar a situação do investimento, acesse o endereço que você já conhece.',
'Um aviso de cobrança indevida foi registrado. Não faça depósitos para liberar saldo.',
'O prazo para atualização cadastral é {hora}; faça isso diretamente no aplicativo.',
'Comunicado: não solicitamos Pix para cancelar operações nem códigos de segurança.',
'A reunião sobre investimentos inclui riscos e custos; não existe garantia de lucro.',
'Consulte a confirmação do resgate na sua conta. Não responda com informações privadas.',
'Se receber contato de novo assessor, confirme a identidade pelo canal habitual.',
'O informe de rendimentos de {periodo} está pronto; acesse sua área autenticada.',
'Você pode encerrar a sessão e revisar dispositivos no próprio aplicativo.',
'Nenhuma tarifa extra deve ser enviada a terceiros para corrigir seu cadastro.',
'Caso haja suspeita de golpe, preserve evidências e comunique a instituição.',
'Confira os custos da operação de {valor} antes de decidir, sem pressão de prazo.'
],1:[
'Para impedir o bloqueio, é necessário informar o código de segurança recebido.',
'O saque de {valor} depende de uma tarifa de liberação antecipada.',
'Oferta de investimento com lucro garantido e nenhuma possibilidade de perda.',
'Suposto atendimento solicita acesso remoto ao dispositivo para resolver pendência.',
'Pedido de transferência para terceiro como condição para recuperar saldo.',
'Solicitação de senha bancária por mensagem para confirmar cadastro.',
'Cobrança de depósito prévio para liberar um benefício financeiro de {valor}.',
'Mensagem de falso assessor solicitando credenciais da conta.',
'Promessa de rendimento certo mediante pagamento antecipado.',
'Aviso de cancelamento condicionado ao envio do código de autenticação.',
'Solicitação de Pix para uma conta de terceiro com alegação de proteção do saldo.',
'Pedido de instalação de aplicativo de acesso remoto por suposto suporte.',
'Exigência de pagamento extra para desbloquear uma retirada de {valor}.',
'Pedido de informações privadas por chat sob pretexto de validação de identidade.',
'Oferta de retorno sem risco condicionada a depósito até {hora}.',
'Contato de suposto funcionário pedindo senha para cancelar uma operação.',
'Alegação de prêmio financeiro condicionado à cobrança antecipada.',
'Solicitação de código recebido no celular para autorizar atendimento.',
'Pedido de transferência a intermediário para corrigir saldo da conta.',
'Proposta de investimento com garantia de ganhos e pressão de prazo.',
'Pedido de acesso ao aparelho para suposta atualização de segurança.',
'Exigência de envio de credenciais para evitar suspensão do serviço.',
'Solicitação de tarifa prévia para liberar o valor de um investimento.',
'Contato de suposto consultor pedindo dados secretos fora do aplicativo.'
]}
old=pd.read_csv(ROOT/'datasets'/'mensagens_v1.csv')
rows=old.to_dict('records')
for label,templates in extra.items():
 for i,t in enumerate(templates):
  split='train' if i<16 else 'validation' if i<20 else 'test'
  for j in range(75):
   msg=t.format(periodo=rng.choice(['janeiro','março','junho','novembro']),hora=rng.choice(['9h','14h','18h','amanhã']),valor=f'R$ {rng.randrange(100,10000,50)}')
   msg=rng.choice(['','Olá! ','Prezado cliente, ','Aviso: ','Comunicado: '])+msg+rng.choice(['',' Obrigado.',' Confira com atenção.',' Atendimento ao investidor.'])
   rows.append(dict(text=msg,label=label,split=split,scenario_id=f'v2_m{label}_{i}',channel=rng.choice(['sms','email','chat']),synthetic=True))
# Additional original scenarios. No old test rows are added to training.
# Labels describe simulated sender intent, not a determination about an actual sender.
more={0:[
'Olá, a reunião de educação financeira de {periodo} foi confirmada.',
'Você solicitou uma segunda via do informe. O documento está no aplicativo.',
'Confira o histórico de movimentações na área autenticada, sem responder a esta mensagem.',
'Estamos revisando a documentação de sua ordem; nenhuma providência adicional é necessária.',
'Sua solicitação de encerramento da conta foi recebida e será analisada.',
'Para sua proteção, jamais informe códigos de confirmação fora do aplicativo.',
'O atendimento não pede que você transfira valores para uma conta de segurança.',
'Recebemos a confirmação do pagamento de {valor}. Consulte seu comprovante na conta.',
'Um investimento pode perder valor. Leia os riscos antes de aplicar.',
'O código de autenticação é pessoal; não o informe a quem entrar em contato.',
'Confira os dados do beneficiário antes de concluir um pagamento que você iniciou.',
'Não há cobrança por mensagem para desbloquear recursos. Consulte a central habitual.',
'Em caso de contato não solicitado, encerre a conversa e busque atendimento independente.',
'A equipe de segurança recomenda não compartilhar a tela com terceiros.',
'Você pode atualizar seu cadastro quando desejar no ambiente autenticado.',
'Seu acesso foi encerrado por inatividade. Entre novamente pelo aplicativo habitual.',
'O prazo de entrega do relatório foi prorrogado; não existe taxa de urgência.',
'Não acredite em promessa de lucro fixo sem risco.',
'Uma contestação está aberta. Você pode acompanhar o protocolo sem enviar documentos aqui.',
'Para dúvidas sobre taxas, consulte a tabela publicada na sua conta.',
'Atualizamos os termos de uso; a leitura está disponível na plataforma.',
'Caso não tenha solicitado a operação, use o suporte que consta no seu contrato.',
'O aviso sobre fraude é educativo e não exige que você forneça nenhuma informação.',
'Não faça pagamento a intermediários que prometem acelerar o resgate.',
'Os resultados do fundo oscilam e não são garantidos.',
'Confirme o nome do destinatário na tela de pagamento antes de autorizar.',
'O comprovante de sua ordem está disponível; não é necessário responder.',
'Um alerta de segurança foi emitido. Acesse a conta de forma independente.'
],1:[
'Envio de credenciais exigido para suposta regularização cadastral.',
'Pagamento a terceiro apresentado como condição para liberação de recursos.',
'Promessa de ganho sem risco com cobrança de entrada.',
'Pedido de código de uso único fora do aplicativo autenticado.',
'Cobrança extraordinária de tarifa antes de devolver dinheiro.',
'Falso atendimento condiciona cancelamento de operação a uma transferência.',
'Pedido de senha associado a ameaça de perda de acesso.',
'Suposto intermediário exige depósito para recuperar investimento.',
'Proposta financeira com lucro garantido sem explicar os riscos.',
'Pedido de compartilhamento de tela por contato não solicitado.',
'Exigência de pagamento para receber uma recompensa não solicitada.',
'Mensagem pede informações de autenticação para suposta proteção da conta.',
'Cobrança de taxa para cancelar uma compra que o destinatário não reconhece.',
'Solicitação de instalação de software de controle remoto por contato desconhecido.',
'Pedido de valor adicional para liberar saldo indisponível.',
'Oferta de investimento com promessa de ganhos certos em prazo curto.',
'Pedido de dados confidenciais sob ameaça de encerramento do cadastro.',
'Contato não reconhecido pede depósito para impedir perda de saldo.',
'Solicitação de transferência para suposta conta temporária de segurança.',
'Pedido de senha de acesso por um alegado representante financeiro.',
'Cobrança de valor antecipado para receber restituição.',
'Promessa de multiplicação de patrimônio garantida mediante aporte imediato.',
'Pedido de código de verificação para confirmar um atendimento que não foi solicitado.',
'Exigência de enviar dados secretos antes de continuar o atendimento.',
'Pedido de acesso remoto para supostamente estornar uma transferência.',
'Cobrança antecipada para resolver uma pendência em investimento.',
'Solicitação de pagamento a intermediário para evitar cancelamento de benefício.',
'Pedido de credenciais por contato que se apresenta como consultor financeiro.'
]}
for label,templates in more.items():
 for i,t in enumerate(templates):
  for j in range(30):
   msg=t.format(periodo=rng.choice(['abril','maio','agosto','dezembro']),valor=f'R$ {rng.randrange(100,10000,50)}')
   msg=rng.choice(['','Olá! ','Comunicado: ','Aviso: '])+msg+rng.choice(['',' Obrigado.',' Confira com atenção.'])
   rows.append(dict(text=msg,label=label,split='train',scenario_id=f'v3_m{label}_{i}',channel=rng.choice(['sms','email','chat']),synthetic=True))

messages=pd.DataFrame(rows).drop_duplicates(['text','label']).reset_index(drop=True)
urls=pd.read_csv(ROOT/'datasets'/'urls_v1.csv')
# Preserve URL benchmark; add hard cases with overlapping lexical signals and independent hosts.
rows=[]
for split,hosts in {'train': [('educacao-glina.example',0),('avisos-conta.example',0),('portal-consulta.example',1),('financeiro-central.example',1),('glina-relatorios.example',0),('central-financeira.example',1)],'validation':[('glina-noticias.example',0),('portal-ajuda.example',1),('aviso-financeiro.example',0),('consulta-investidor.example',1)],'test':[('glina-educacao.example',0),('central-documentos.example',1),('conta-alerta.example',0),('portal-relatorios.example',1)]}.items():
 for host,label in hosts:
  for j in range(60):
   path=rng.choice(['consulta','conta','aviso','documento','acesso','informacao'])
   rows.append(dict(url=f'https://{host}/{path}/{j}',label=label,split=split,scenario_id=host,synthetic=True))
urls=pd.concat([urls,pd.DataFrame(rows)],ignore_index=True).drop_duplicates('url')
for name,df in [('mensagens',messages),('urls',urls)]:
 df.to_csv(ROOT/'datasets'/f'{name}.csv',index=False); save_json(ROOT/'datasets'/f'{name}.json',df.to_dict('records'))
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
