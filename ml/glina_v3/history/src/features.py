from urllib.parse import urlsplit
import re
from difflib import SequenceMatcher
OFFICIAL = ['glina.example','investidor.glina.example','suporte.glina.example']
def url_features(url):
    try:
        p=urlsplit(url if '://' in url else 'https://'+url); host=(p.hostname or '').lower().rstrip('.')
        if not host: raise ValueError('host ausente')
        return [len(host),len(p.path),len(p.query),host.count('-'),host.count('.'),sum(c.isdigit() for c in host),int(p.scheme=='https'),int('@' in p.netloc),max(SequenceMatcher(None,host,x).ratio() for x in OFFICIAL),int('glina' in host),int(host in OFFICIAL)]
    except ValueError: raise ValueError('URL inválida')

def text_signals(texts):
    import numpy as np
    import unicodedata
    rows=[]
    for text in texts:
        t=''.join(c for c in unicodedata.normalize('NFD',text.lower()) if unicodedata.category(c)!='Mn')
        patterns=[r'\b(nao|nunca|nenhum|nenhuma|sem necessidade)\b',r'\b(desconfie|preserve|revise|riscos|opcional|habitual|diretamente|por conta propria)\b',r'\b(senha|credenciais|codigo|secreto|privad[oa]s?)\b',r'\b(transferencia|transfira|pix|deposito|pagamento|tarifa|taxa)\b',r'\b(antecipad[oa]|previa|condicionad[oa]|depende|exigencia|exige)\b',r'\b(garantid[oa]|garantia|sem risco|sem possibilidade|nenhuma possibilidade)\b',r'\b(solicita|solicitacao|pedido|pedindo|pede|envie|informe|encaminhe|preciso|precisa)\b',r'\b(remoto|intermediario|terceiro|terceiros)\b',r'\b(extrato|relatorio|informe de rendimentos|historico|protocolo)\b',r'\b(suposto|falso|falsa|pretexto|alegacao)\b',r'\b(aplicativo|area autenticada|canal oficial)\b']
        flags=[float(bool(re.search(p,t))) for p in patterns]
        protective=bool(re.search(r'\b(nao (envie|compartilhe|confirme|instale|pague|faca|responda|solicitamos)|nunca solicita|nenhum pagamento|desconfie|sem pressao)\b',t))
        rows.append(flags+[float(protective),float(flags[6] and not protective),float(flags[2] and not protective)])
    return np.asarray(rows)
