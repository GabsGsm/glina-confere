"""Confere identificadores contra o registro assinado de canais oficiais.

Estados possíveis (os mesmos de ml/glina_v3/datasets/casos_verificacao.json):

- RECONHECIDO: assinatura válida, registro vigente e canal ativo.
- NAO_RECONHECIDO: registro válido, mas o canal não consta nele. Não prova golpe.
- REVOGADO: o canal já foi oficial e foi desativado.
- INCONCLUSIVO: não dá para confirmar (assinatura inválida, registro vencido,
  versão antiga ou registro indisponível). Nunca vira selo de segurança.
"""
from __future__ import annotations

import json
import threading
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from difflib import SequenceMatcher
from enum import Enum
from pathlib import Path
from typing import Any, Callable

from .assinatura import AssinaturaInvalida, EnvelopeInvalido, abrir, carregar_publica
from .normalizacao import TIPOS, Identificador, normalizar

LIMIAR_PARECIDO = 0.75


class Estado(str, Enum):
    RECONHECIDO = "RECONHECIDO"
    NAO_RECONHECIDO = "NAO_RECONHECIDO"
    REVOGADO = "REVOGADO"
    INCONCLUSIVO = "INCONCLUSIVO"


class RegistroIndisponivel(Exception):
    def __init__(self, motivo: str, detalhe: str = ""):
        super().__init__(detalhe or motivo)
        self.motivo = motivo


@dataclass(frozen=True)
class Canal:
    tipo: str
    valor: str
    rotulo: str
    status: str  # "ativo" ou "revogado"
    revogado_em: str | None = None


@dataclass(frozen=True)
class Registro:
    emissor: str
    versao: int
    emitido_em: datetime
    valido_ate: datetime
    canais: tuple[Canal, ...]

    def ativos(self, tipo: str) -> list[Canal]:
        return [c for c in self.canais if c.tipo == tipo and c.status == "ativo"]

    def resumo(self) -> dict[str, Any]:
        return {
            "emissor": self.emissor,
            "versao": self.versao,
            "emitido_em": _iso(self.emitido_em),
            "valido_ate": _iso(self.valido_ate),
        }


@dataclass
class Resultado:
    tipo: str
    valor: str
    original: str
    estado: Estado
    motivo: str
    rotulo: str | None = None
    revogado_em: str | None = None
    parecido_com: list[str] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)
    registro: dict[str, Any] | None = None

    def para_json(self) -> dict[str, Any]:
        dados = asdict(self)
        dados["estado"] = self.estado.value
        return dados


# Letras de outros alfabetos que se confundem com letras latinas (subconjunto do Unicode TR39).
CONFUNDIVEIS = str.maketrans({
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "у": "y", "х": "x", "і": "i", "ј": "j",
    "ԁ": "d", "һ": "h", "ӏ": "l", "ѕ": "s", "ԛ": "q", "ԝ": "w", "ɡ": "g", "ı": "i", "ℓ": "l",
    "α": "a", "ο": "o", "ν": "v", "ρ": "p", "τ": "t", "κ": "k", "ε": "e", "ι": "i",
    "0": "o", "1": "l",
})


def esqueleto_ascii(host: str) -> str:
    """Forma 'como se lê' do domínio: decodifica punycode e troca letras confundíveis."""
    try:
        legivel = host.encode("ascii").decode("idna") if "xn--" in host else host
    except UnicodeError:
        legivel = host
    return legivel.lower().translate(CONFUNDIVEIS)


def _iso(momento: datetime) -> str:
    return momento.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _data(texto: Any, campo: str) -> datetime:
    if not isinstance(texto, str):
        raise ValueError(f"Campo {campo} ausente")
    momento = datetime.fromisoformat(texto.replace("Z", "+00:00"))
    if momento.tzinfo is None:
        raise ValueError(f"Campo {campo} sem fuso horário")
    return momento


def interpretar(dados: dict[str, Any]) -> Registro:
    """Valida a estrutura do registro já autenticado. Qualquer erro vira EnvelopeInvalido."""
    try:
        canais = []
        for item in dados["canais"]:
            tipo = item["tipo"]
            if tipo not in TIPOS:
                raise ValueError(f"Tipo de canal desconhecido: {tipo}")
            status = item.get("status", "ativo")
            if status not in ("ativo", "revogado"):
                raise ValueError(f"Status inválido: {status}")
            valor = normalizar(item["valor"], tipo).valor
            canais.append(Canal(tipo, valor, item.get("rotulo", ""), status, item.get("revogado_em")))
        versao = dados["versao"]
        if not isinstance(versao, int) or versao < 1:
            raise ValueError("Versão inválida")
        return Registro(
            emissor=str(dados.get("emissor", "")),
            versao=versao,
            emitido_em=_data(dados.get("emitido_em"), "emitido_em"),
            valido_ate=_data(dados.get("valido_ate"), "valido_ate"),
            canais=tuple(canais),
        )
    except (KeyError, TypeError, ValueError) as erro:
        raise EnvelopeInvalido(f"Registro malformado: {erro}") from erro


class FonteRegistro:
    """Lê o envelope do disco e confere a assinatura.

    O conteúdo verificado fica em cache até o arquivo mudar (data de modificação e tamanho).
    A validade é conferida a cada consulta pelo Verificador, nunca guardada em cache.
    """

    def __init__(self, caminho: Path, chave_publica: Path):
        self.caminho = Path(caminho)
        self.chave_publica = Path(chave_publica)
        self._cache: tuple[tuple[float, int], Registro] | None = None
        self._trava = threading.Lock()

    def carregar(self) -> Registro:
        try:
            info = self.caminho.stat()
        except FileNotFoundError as erro:
            raise RegistroIndisponivel("registro_indisponivel", str(erro)) from erro
        assinatura_arquivo = (info.st_mtime, info.st_size)
        with self._trava:
            if self._cache and self._cache[0] == assinatura_arquivo:
                return self._cache[1]
            try:
                publica = carregar_publica(self.chave_publica.read_bytes())
            except (OSError, ValueError) as erro:
                raise RegistroIndisponivel("chave_publica_indisponivel", str(erro)) from erro
            try:
                envelope = json.loads(self.caminho.read_text(encoding="utf-8"))
                registro = interpretar(abrir(envelope, publica))
            except AssinaturaInvalida as erro:
                self._cache = None
                raise RegistroIndisponivel("assinatura_invalida", str(erro)) from erro
            except (EnvelopeInvalido, json.JSONDecodeError, OSError) as erro:
                self._cache = None
                raise RegistroIndisponivel("registro_malformado", str(erro)) from erro
            self._cache = (assinatura_arquivo, registro)
            return registro


class Verificador:
    def __init__(
        self,
        fonte: FonteRegistro,
        versao_minima: int = 0,
        relogio: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ):
        self.fonte = fonte
        self.relogio = relogio
        # Maior versão já vista nesta instância; começa na mínima configurada.
        self._versao_aceita = versao_minima
        self._trava = threading.Lock()
        # Revogações de emergência feitas pelo painel (guardadas no banco). Só podem DESATIVAR um
        # canal da lista assinada, nunca acrescentar: quem invadir o painel não consegue fazer um
        # canal falso parecer oficial. Devolve {(tipo, valor): {"criada_em": ..., ...}}.
        self.revogacoes_extras: Callable[[], dict[tuple[str, str], dict[str, Any]]] | None = None

    def registro_vigente(self) -> Registro:
        """Devolve o registro se ele puder ser usado agora; senão, RegistroIndisponivel."""
        registro = self.fonte.carregar()
        agora = self.relogio()
        if agora > registro.valido_ate:
            raise RegistroIndisponivel("registro_vencido")
        if agora < registro.emitido_em:
            raise RegistroIndisponivel("registro_futuro")
        with self._trava:
            if registro.versao < self._versao_aceita:
                raise RegistroIndisponivel("versao_antiga")
            self._versao_aceita = registro.versao
        return registro

    def estado(self) -> dict[str, Any]:
        try:
            registro = self.registro_vigente()
        except RegistroIndisponivel as erro:
            return {"valido": False, "motivo": erro.motivo}
        return {"valido": True, "motivo": "ok", **registro.resumo()}

    def verificar(self, ident: Identificador) -> Resultado:
        base = dict(tipo=ident.tipo, valor=ident.valor, original=ident.original, avisos=list(ident.avisos))
        try:
            registro = self.registro_vigente()
        except RegistroIndisponivel as erro:
            return Resultado(estado=Estado.INCONCLUSIVO, motivo=erro.motivo, **base)

        canal = self._procurar(registro, ident)
        resumo = registro.resumo()
        if canal and canal.status == "revogado":
            return Resultado(
                estado=Estado.REVOGADO, motivo="canal_revogado", rotulo=canal.rotulo,
                revogado_em=canal.revogado_em, registro=resumo, **base,
            )
        extra = self._revogacao_extra(ident) if canal else None
        if extra is not None:
            return Resultado(
                estado=Estado.REVOGADO, motivo="canal_revogado", rotulo=canal.rotulo,
                revogado_em=extra.get("criada_em"), registro=resumo, **base,
            )
        if canal:
            return Resultado(
                estado=Estado.RECONHECIDO, motivo="canal_no_registro", rotulo=canal.rotulo,
                registro=resumo, **base,
            )
        resultado = Resultado(estado=Estado.NAO_RECONHECIDO, motivo="canal_ausente", registro=resumo, **base)
        if ident.tipo == "email" and ident.valor.rpartition("@")[2] in self._dominios_oficiais(registro):
            # Domínio oficial, mas o endereço não está na lista. Remetente de e-mail pode ser forjado.
            resultado.motivo = "email_nao_listado"
            return resultado
        resultado.parecido_com = self._parecidos(registro, ident)
        if resultado.parecido_com:
            resultado.motivo = "parecido_com_oficial"
        return resultado

    def _revogacao_extra(self, ident: Identificador) -> dict[str, Any] | None:
        if self.revogacoes_extras is None:
            return None
        return self.revogacoes_extras().get((ident.tipo, ident.valor))

    @staticmethod
    def _procurar(registro: Registro, ident: Identificador) -> Canal | None:
        for canal in registro.canais:
            if canal.tipo == ident.tipo and canal.valor == ident.valor:
                return canal
        return None

    @staticmethod
    def _dominios_oficiais(registro: Registro) -> list[str]:
        oficiais = [c.valor for c in registro.ativos("dominio")]
        oficiais += [c.valor.rpartition("@")[2] for c in registro.ativos("email")]
        return sorted(set(oficiais))

    @classmethod
    def _parecidos(cls, registro: Registro, ident: Identificador) -> list[str]:
        """Detecta imitações: domínio quase igual, letras de outro alfabeto,
        marca no nome do remetente ou carteira com início e fim iguais."""
        if ident.tipo == "carteira":
            return [
                c.valor for c in registro.ativos("carteira")
                if c.valor[:6] == ident.valor[:6] and c.valor[-4:] == ident.valor[-4:]
            ]
        if ident.tipo not in ("dominio", "email"):
            return []
        usuario, _, host = ident.valor.rpartition("@")
        oficiais = cls._dominios_oficiais(registro)
        if host in oficiais:
            return []  # domínio oficial; e-mail fora da lista é tratado em verificar()
        # Marcas: primeiro rótulo dos domínios raiz (ex.: "glina" de glina.example).
        marcas = {d.split(".")[0] for d in oficiais if d.count(".") == 1}
        esqueleto = esqueleto_ascii(host)
        pontuados: list[tuple[float, str]] = []
        for oficial in oficiais:
            if esqueleto == oficial:
                pontuados.append((2.0, oficial))  # mesma aparência com letras trocadas
                continue
            semelhanca = SequenceMatcher(None, esqueleto, oficial).ratio()
            if semelhanca >= LIMIAR_PARECIDO:
                pontuados.append((1.0 + semelhanca, oficial))
            elif oficial.count(".") == 1 and any(m in esqueleto or m in usuario for m in marcas):
                pontuados.append((semelhanca, oficial))  # marca no domínio ou no nome do remetente
        # Mostra só o canal oficial mais parecido, para a mensagem ficar clara.
        return [max(pontuados)[1]] if pontuados else []
