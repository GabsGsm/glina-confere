from pathlib import Path
import pandas as pd
R=Path(__file__).resolve().parents[1]
old=pd.read_csv(R/'history/mensagens.csv'); urls=pd.read_csv(R/'history/urls.csv')
# Contrastive examples: same vocabulary, different communicative intent.
pairs=[('código de confirmação','jamais compartilhe {x} por mensagem','pedido de {x} fora do aplicativo'),('senha','não envie {x} a atendentes','solicitação de {x} por suposto representante'),('taxa antecipada','não pague {x} para liberar saldo','exigência de {x} para liberar saldo'),('acesso remoto','recuse pedidos de {x} por terceiros','pedido de {x} por contato não solicitado'),('retorno garantido','desconfie de promessa de {x}','oferta promete {x} sem risco'),('Pix','confira o comprovante de {x} na conta','pedido de {x} para suposta conta de segurança'),('dados bancários','consulte {x} na área autenticada','exigência de envio de {x} ao interlocutor'),('resgate','acompanhe seu {x} pelo aplicativo','liberação de {x} condicionada a depósito'),('cadastro','atualize seu {x} no aplicativo habitual','atualização de {x} condicionada a envio de credenciais'),('estorno','consulte o protocolo de {x}','cobrança prévia para realizar {x}'),('investimento','leia os riscos do {x}','promessa de lucro certo no {x}'),('bloqueio','em caso de {x} procure o canal oficial','ameaça de {x} associada a pedido de senha'),('documentos pessoais','não envie {x} a desconhecidos','contato desconhecido exige {x}'),('compartilhamento de tela','recuse {x} solicitado por estranhos','suposto suporte exige {x}'),('novo assessor','confirme a identidade do {x} por canal independente','contato se apresenta como {x} e solicita dados secretos'),('depósito adicional','não é necessário {x} para cancelar operação','devolução condicionada a {x}'),('notificação de segurança','consulte a {x} no aplicativo','suposta {x} exige instalação de software remoto'),('informe de rendimentos','consulte o {x} sem cobrança adicional','cobrança para liberar o {x}')]
normal=['O relatório de {x} está disponível na conta','A confirmação de {x} consta no histórico','O atendimento referente a {x} foi encerrado','A reunião sobre {x} inclui discussão de riscos','A documentação de {x} está em análise','O prazo referente a {x} foi atualizado no aplicativo','Não é necessário informar credenciais para consultar {x}','Se receber pedido de pagamento relacionado a {x}, confirme pelo canal habitual']
susp=['Contato não reconhecido condiciona {x} ao envio de credenciais','Suposto representante exige depósito prévio para resolver {x}','Proposta promete ganho certo relacionado a {x} sem informar riscos','Interlocutor pede acesso ao aparelho para supostamente verificar {x}','Cobrança não prevista apresentada como condição de {x}','Atendimento não solicitado exige código secreto para concluir {x}','Pedido de pagamento a terceiro para solucionar {x}','Oferta condiciona {x} a transferência imediata']
objects=['resgate','aporte','cadastro','contestação','cancelamento','transferência','investimento','saldo','reembolso','pagamento','extrato','ordem financeira','restituição','atualização de conta','liberação de recursos','revisão cadastral','benefício','limite','documentação','atendimento']
lead=['','Olá, ','Aviso: ','Comunicado: ','Atenção: ','Registro: ','Informação: ','Mensagem: ']; end=['.','!','. Confira com atenção.','. Protocolo de demonstração.']
rows=[]
for i,(x,a,b) in enumerate(pairs):
 for k,t in enumerate([a,b]):
  for l in lead:
   for e in end:
    rows.append(dict(text=l+t.format(x=x)+e,label=k,split='train',scenario_id=f'paired_{i}',channel='chat',synthetic=True))
for k,ts in enumerate([normal,susp]):
 for i,t in enumerate(ts):
  for x in objects:
   for l in lead:
    for e in end:
     rows.append(dict(text=l+t.format(x=x)+e,label=k,split='train',scenario_id=f'composition_{k}_{i}',channel='chat',synthetic=True))
new=pd.DataFrame(rows).drop_duplicates('text'); new=new[~new.text.isin(old.text)].sample(frac=1,random_state=42); n=10000-len(old)-len(urls)
new=pd.concat([new[new.label==k].head(n//2+(k==0 and n%2)) for k in [0,1]])
df=pd.concat([old,new],ignore_index=True); df.to_csv(R/'datasets/mensagens.csv',index=False); (R/'datasets/mensagens.json').write_text(df.to_json(orient='records',force_ascii=False,indent=2)); print(len(df),len(urls),len(df)+len(urls))
