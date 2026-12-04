"""Teste final de cenários escritos separadamente, não utilizado no ajuste."""
from pathlib import Path
import json,joblib,pandas as pd
from sklearn.metrics import confusion_matrix, accuracy_score, precision_score, recall_score,f1_score,roc_auc_score
from features import url_features
ROOT=Path(__file__).resolve().parents[1]
# Messages in the style of actual notifications, without live contacts or identifiers.
legit=[
'Seu relatório trimestral está pronto para consulta na área do cliente.',
'Olá, confirmamos o recebimento do formulário enviado ontem.',
'A negociação foi concluída conforme a ordem que você inseriu no sistema.',
'ATENÇÃO: nunca digite seu código de confirmação em conversas de atendimento.',
'Se você não reconhecer a movimentação, abra a plataforma pelo atalho habitual.',
'O horário de atendimento mudou para as 10 horas.',
'A cobrança apresentada no seu extrato é referente ao serviço contratado; consulte os detalhes na área do cliente.',
'Nenhum depósito é necessário para receber este comunicado.',
'Não use endereços recebidos por mensagem para alterar a senha.',
'O investimento está sujeito a perdas, inclusive do principal.',
'Seu cadastro precisa de revisão. Entre na conta diretamente, sem enviar dados nesta conversa.',
'Foi registrada uma solicitação de atendimento. Acompanhe pelo número de protocolo no aplicativo.',
'Comunicado de segurança: não autorize acesso de terceiros ao seu telefone.',
'O valor de sua aplicação variou conforme as condições de mercado.',
'Amanhã é o último dia de inscrição no evento gratuito de educação financeira.',
'O extrato referente ao mês anterior foi disponibilizado.',
'Você pode contestar uma movimentação usando a função disponível na conta.',
'O documento que você solicitou está disponível na plataforma.',
'Não pague tarifas para receber supostos prêmios.',
'Para proteger suas informações, evite compartilhar sua tela durante atendimento.'
]
susp=[
'Precisamos do seu código de confirmação para prosseguir com este atendimento.',
'Existe uma taxa adicional que deve ser paga antes da retirada do saldo.',
'Um contato solicita a senha da conta alegando corrigir uma operação.',
'Foi oferecido um investimento com promessa de rendimento certo e sem perdas.',
'O suposto suporte pede que o cliente compartilhe a tela do telefone.',
'Uma pessoa exige uma transferência para terceiro a fim de cancelar uma cobrança.',
'Para receber o prêmio, é solicitado um pagamento de liberação.',
'O contato pede informações de autenticação fora do ambiente da conta.',
'A mensagem exige depósito para recuperar valores supostamente bloqueados.',
'Um alegado assessor solicita credenciais privadas pelo chat.',
'Um falso atendente pede instalação de ferramenta de controle do dispositivo.',
'O resgate fica condicionado a um pagamento para um intermediário.',
'A oferta garante lucro elevado sem apresentar os riscos envolvidos.',
'A comunicação pede o código de uso único recebido no telefone.',
'Um contato não reconhecido solicita pagamento para liberar uma restituição.',
'A mensagem condiciona a manutenção da conta ao envio da senha.',
'O suposto funcionário pede uma operação Pix para proteger o saldo.',
'Foi exigida uma cobrança prévia para desbloquear o investimento.',
'Um contato oferece recuperação de perdas mediante depósito antecipado.',
'O atendimento exige acesso ao aparelho para supostamente resolver uma falha.'
]
# URL cases explicitly include both benign and suspicious contextual labels with identical-looking structures.
urls=[('https://glina.example/avisos',0),('https://portal-educativo.example/consulta',0),('https://ajuda-investidor.example/conta',0),('https://boletim.example/relatorio',0),('https://glina.example/conta',1),('https://consulta-financeira.example/conta',1),('https://portal-atendimento.example/aviso',1),('https://conta-servicos.example/documento',1),('https://glina.example/conta',0),('https://consulta-financeira.example/conta',0),('https://portal-atendimento.example/aviso',0),('https://conta-servicos.example/documento',0)]
# Identical URLs can carry distinct contextual risk labels. This is a deliberate identifiability stress test, not an ordinary URL classification dataset.
rows=[]; summary={}
for task,items in [('mensagens',[(t,0) for t in legit]+[(t,1) for t in susp]),('urls',urls)]:
 bundle=joblib.load(ROOT/'models'/f'{task}.joblib'); model=bundle['estimator']; x=[t for t,y in items] if task=='mensagens' else [url_features(t) for t,y in items]; y=[y for t,y in items]; score=model.predict_proba(x)[:,1] if hasattr(model,'predict_proba') else model.decision_function(x); pred=(score>=bundle['threshold']).astype(int); tn,fp,fn,tp=confusion_matrix(y,pred,labels=[0,1]).ravel(); summary[task]={'n':len(y),'accuracy':accuracy_score(y,pred),'precision':precision_score(y,pred,zero_division=0),'recall':recall_score(y,pred,zero_division=0),'f1':f1_score(y,pred,zero_division=0),'roc_auc':roc_auc_score(y,score),'false_positive_rate':float(fp/(fp+tn)),'tn':int(tn),'fp':int(fp),'fn':int(fn),'tp':int(tp)}
 for (t,label),s,p in zip(items,score,pred): rows.append({'task':task,'input':t,'label':label,'score':float(s),'prediction':int(p),'synthetic':True})
(ROOT/'results'/'auditoria_final.json').write_text(json.dumps({'metrics':summary,'cases':rows},ensure_ascii=False,indent=2)); pd.DataFrame(rows).to_csv(ROOT/'results'/'auditoria_final.csv',index=False); print(json.dumps(summary,indent=2))
