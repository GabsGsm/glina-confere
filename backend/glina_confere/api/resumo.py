"""Junta o resultado do registro com o dos modelos e escreve a resposta em português.

Regra central: o veredito sobre o canal vem só do registro assinado. Os modelos
acrescentam indícios, mas nunca transformam algo em "oficial" nem em "seguro".
"""
from __future__ import annotations

from typing import Any

from ..registro.verificador import Estado, Resultado

MOTIVOS = {
    "canal_no_registro": "Consta no registro oficial assinado.",
    "canal_ausente": "Não consta no registro oficial. Isso não prova golpe, mas pede confirmação.",
    "parecido_com_oficial": "Parece um canal oficial, mas não consta no registro.",
    "canal_revogado": "Já foi um canal oficial e foi desativado.",
    "email_nao_listado": (
        "O domínio é oficial, mas este endereço não está na lista de contatos. "
        "O remetente de um e-mail pode ser falsificado."
    ),
    "assinatura_invalida": "A lista oficial não passou na conferência de assinatura.",
    "registro_vencido": "A lista oficial está vencida e precisa ser renovada.",
    "registro_futuro": "A lista oficial tem data de emissão inválida.",
    "versao_antiga": "Recebemos uma versão antiga da lista oficial.",
    "registro_indisponivel": "A lista oficial não está disponível agora.",
    "registro_malformado": "A lista oficial está com formato inválido.",
    "chave_publica_indisponivel": "A chave de conferência não está disponível.",
}

AVISOS = {
    "caracteres_estrangeiros": "O endereço usa letras de outro alfabeto que imitam letras comuns.",
    "usa_arroba_para_disfarcar": "O link usa @ para esconder o endereço verdadeiro.",
    "sem_https": "O link não usa conexão segura (https).",
    "link_encurtado": "Link encurtado: não dá para saber para onde ele leva.",
    "endereco_numerico": "O link usa números no lugar de um nome de site.",
    "telefone_estrangeiro": "O número é de outro país.",
}

PASSOS = {
    "perigo": [
        "Não clique no link e não responda à mensagem.",
        "Não informe senha, código recebido por SMS ou dados do cartão.",
        "Fale com a Glina pelo app ou pelo número que você já tem salvo.",
        "Se já clicou, pagou ou passou dados: troque sua senha e avise a Glina.",
    ],
    "atencao": [
        "Não use os contatos que vieram na mensagem.",
        "Confira na aba Canais oficiais e entre em contato por lá.",
        "Desconfie de pressa: a Glina não cobra decisão imediata.",
    ],
    "inconclusivo": [
        "Não tome nenhuma decisão financeira por esta mensagem.",
        "Entre no app ou no site digitando o endereço você mesmo.",
        "Se possível, confira de novo daqui a alguns minutos.",
    ],
    "reconhecido": [
        "Mesmo em canal oficial, a Glina nunca pede senha, código ou PIX por mensagem.",
        "Na dúvida, abra o app em vez de clicar no link.",
    ],
}

FALAS = {
    "perigo": "Opa! Essa eu não seguiria. Vamos conferir antes?",
    "atencao": "Hmm, aqui eu ficaria com o pé atrás.",
    "inconclusivo": "Não consegui confirmar. Melhor checar pelo canal oficial.",
    "reconhecido": "Esse canal eu reconheço! Mesmo assim, nada de senha por mensagem.",
}


def _data_br(iso: str) -> str:
    """'2026-10-01' ou '2026-10-01T12:00:00Z' -> '01/10/2026'."""
    ano, mes, dia = iso[:10].split("-") if len(iso) >= 10 and iso[4] == "-" else ("", "", "")
    return f"{dia}/{mes}/{ano}" if ano else iso


def _lista(valores: list[str]) -> str:
    return ", ".join(valores[:-1]) + " e " + valores[-1] if len(valores) > 1 else valores[0]


def montar(canais: list[Resultado], ml: dict[str, Any] | None, tem_texto: bool) -> dict[str, Any]:
    analises = (ml or {}).get("analises", {})
    v2 = analises.get("mensagens", {}).get("alerta", False)
    v3 = analises.get("mensagens_v3", {}).get("alerta", False)
    link_alerta = analises.get("urls", {}).get("alerta", False)
    discordancia = bool((ml or {}).get("discordancia_modelos"))

    por_estado = {e: [c for c in canais if c.estado == e] for e in Estado}
    revogados = por_estado[Estado.REVOGADO]
    reconhecidos = por_estado[Estado.RECONHECIDO]
    nao_reconhecidos = por_estado[Estado.NAO_RECONHECIDO]
    inconclusivos = por_estado[Estado.INCONCLUSIVO]
    imitacoes = [c for c in nao_reconhecidos if c.parecido_com]
    dominio_reconhecido = any(c.tipo == "dominio" for c in reconhecidos)

    if revogados:
        c = revogados[0]
        quando = f" em {_data_br(c.revogado_em)}" if c.revogado_em else ""
        nivel, titulo = "perigo", "Este canal foi desativado"
        mensagem = f"{c.original} já foi um canal oficial, mas foi desativado{quando}. Não use."
    elif imitacoes:
        c = imitacoes[0]
        nivel, titulo = "perigo", "Endereço imitando um canal oficial"
        mensagem = f"{c.original} se parece com {_lista(c.parecido_com)}, mas não está no registro oficial."
    elif v2:
        nivel, titulo = "perigo", "Foram identificados indícios suspeitos"
        mensagem = "A mensagem tem sinais comuns em golpes. Confirme por um canal oficial antes de agir."
        if reconhecidos:
            mensagem = (
                "O canal consta no registro, mas a mensagem tem sinais comuns em golpes. "
                "A Glina nunca pede senha, código ou pagamento por mensagem."
            )
    elif discordancia or v3:
        nivel, titulo = "atencao", "Análise inconclusiva"
        mensagem = "As análises não concordaram entre si. Recomendamos confirmar por um canal oficial."
    elif nao_reconhecidos:
        nivel, titulo = "atencao", "Canal não reconhecido"
        mensagem = f"{_lista([c.original for c in nao_reconhecidos])} não consta no registro oficial. Isso não prova golpe, mas confirme antes de agir."
    elif link_alerta and not dominio_reconhecido:
        nivel, titulo = "atencao", "O link tem características de risco"
        mensagem = "A estrutura do endereço lembra links usados em golpes. É um sinal auxiliar, não uma prova."
    elif inconclusivos:
        nivel, titulo = "inconclusivo", "Não foi possível confirmar o canal agora"
        mensagem = MOTIVOS.get(inconclusivos[0].motivo, "Não foi possível conferir a lista oficial.")
    elif reconhecidos:
        nivel, titulo = "reconhecido", "Canal reconhecido no registro oficial"
        c = reconhecidos[0]
        validade = _data_br((c.registro or {}).get("valido_ate", ""))
        mensagem = f"{c.original} consta no registro oficial (versão {(c.registro or {}).get('versao')}, válido até {validade})."
    else:
        nivel, titulo = "inconclusivo", "Poucos indícios detectados"
        mensagem = (
            "Não encontramos sinais fortes de golpe, mas a autenticidade não foi confirmada. "
            "A mensagem não trouxe link, telefone ou e-mail para conferir no registro."
            if tem_texto else
            "Não encontramos sinais fortes de golpe, mas a autenticidade não foi confirmada."
        )

    return {
        "nivel": nivel,
        "titulo": titulo,
        "mensagem": mensagem,
        "fala_mascote": FALAS[nivel],
        "proximos_passos": PASSOS[nivel],
    }


def explicar_canal(resultado: Resultado) -> dict[str, Any]:
    dados = resultado.para_json()
    dados["explicacao"] = MOTIVOS.get(resultado.motivo, "")
    dados["avisos_texto"] = [AVISOS[a] for a in resultado.avisos if a in AVISOS]
    return dados


def indicios(ml: dict[str, Any] | None) -> dict[str, Any] | None:
    """Reorganiza a saída do pacote de ML com nomes para a interface, sem perder os valores."""
    if not ml:
        return None
    analises = ml.get("analises", {})

    def item(chave: str) -> dict[str, Any] | None:
        dados = analises.get(chave)
        if not dados:
            return None
        return {"alerta": dados["alerta"], "score": dados["score_modelo"], "limiar": dados["limiar"]}

    return {
        "analise_principal": item("mensagens"),
        "segunda_opiniao": item("mensagens_v3"),
        "analise_link": item("urls"),
        "discordancia": ml.get("discordancia_modelos"),
        "versao_modelo": ml.get("versao_modelo"),
        "observacao": "Pontuações são saídas estatísticas, não probabilidades de fraude.",
    }
