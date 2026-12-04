import { Bell, ChevronDown, Copy, FileSearch, LoaderCircle, RefreshCw, ShieldAlert, ShieldCheck } from 'lucide-react'
import { type FormEvent, useCallback, useEffect, useState } from 'react'
import { atualizarDenuncia, detalharDenuncia, listarDenuncias, resumoPainel } from '../../api/cliente'
import type { Denuncia, ResumoPainel, StatusDenuncia } from '../../api/tipos'
import { ChipEstado } from '../../componentes/Chip'
import Modal from '../../componentes/Modal'
import {
  CANAL,
  DICAS,
  DicaLina,
  NIVEL,
  ROTEIRO,
  SINAL,
  STATUS,
  TEXTO_STATUS,
  TIPO,
  HUMOR_STATUS,
  dataHora,
  type Sessao,
} from './comum'

const pontuacao = (valor: number) => valor.toLocaleString('pt-BR', { maximumFractionDigits: 2 })

/** Texto simples das evidências, para colar num chamado ou num e-mail para a plataforma. */
function textoEvidencias(d: Denuncia) {
  const linhas = [
    `Denúncia ${d.protocolo} · ${dataHora(d.criada_em)} · recebida por ${CANAL[d.canal_recebido] ?? d.canal_recebido}`,
    `Resultado: ${NIVEL[d.nivel] ?? d.nivel}${d.evidencias?.resultado ? ` · ${d.evidencias.resultado.titulo}` : ''}`,
    ...d.contatos.map((c) => `Contato: ${c.valor} (${c.estado}${c.parecido_com.length ? `, imita ${c.parecido_com.join(', ')}` : ''})`),
    '',
    ...(d.evidencias?.trechos ?? []).flatMap((t) => [`"${t.texto}"`, '---']),
  ]
  if (d.texto) linhas.push('Texto completo (autorizado):', d.texto)
  return linhas.join('\n')
}

export function ConteudoEvidencias({ denuncia: d }: { denuncia: Denuncia }) {
  const [copiado, setCopiado] = useState(false)
  const evid = d.evidencias
  const analises = evid?.analises

  async function copiar() {
    try {
      await navigator.clipboard.writeText(textoEvidencias(d))
      setCopiado(true)
      setTimeout(() => setCopiado(false), 2500)
    } catch {
      setCopiado(false)
    }
  }

  return (
    <div className="evidencias">
      <DicaLina texto={DICAS[d.status]} humor={HUMOR_STATUS[d.status]} />

      <div className="evid-bloco">
        <p className="nota">
          {d.protocolo} · {dataHora(d.criada_em)} · {CANAL[d.canal_recebido] ?? d.canal_recebido} · status {TEXTO_STATUS[d.status]}
        </p>
        <p className="evid-resultado">
          <span className={`chip chip-nivel-${d.nivel}`}>{NIVEL[d.nivel] ?? d.nivel}</span>{' '}
          <strong>{evid?.resultado?.titulo ?? 'Sem análise de texto'}</strong>
        </p>
        {evid?.resultado && <p>{evid.resultado.mensagem}</p>}
      </div>

      {evid?.transacao && (
        <div className="evid-bloco">
          <h3>Transação denunciada (página Antes de assinar)</h3>
          <p>
            <strong>{evid.transacao.resumo}</strong>
          </p>
          <p className="nota endereco">
            {evid.transacao.assinatura} · contrato {evid.transacao.contrato}
          </p>
        </div>
      )}

      <div className="evid-bloco">
        <h3>Por que foi marcada</h3>
        {evid && evid.sinais.length > 0 ? (
          <p className="evid-sinais">
            {evid.sinais.map((s) => (
              <span key={s} className="chip chip-sinal">
                {SINAL[s] ?? s}
              </span>
            ))}
          </p>
        ) : (
          <p className="nota">Nenhum sinal de texto encontrado: a suspeita veio dos contatos ou de quem denunciou.</p>
        )}
        {analises && (
          <ul className="evid-analises">
            {analises.analise_principal && (
              <li>
                Análise principal: <strong>{analises.analise_principal.alerta ? 'alerta' : 'sem alerta'}</strong> (pontuação{' '}
                {pontuacao(analises.analise_principal.score)}, corte {pontuacao(analises.analise_principal.limiar)})
              </li>
            )}
            {analises.segunda_opiniao && (
              <li>
                Segunda opinião: <strong>{analises.segunda_opiniao.alerta ? 'alerta' : 'sem alerta'}</strong> (pontuação{' '}
                {pontuacao(analises.segunda_opiniao.score)}, corte {pontuacao(analises.segunda_opiniao.limiar)})
              </li>
            )}
            {analises.discordancia && <li>As duas análises discordaram.</li>}
          </ul>
        )}
      </div>

      {d.contatos.length > 0 && (
        <div className="evid-bloco">
          <h3>Contatos encontrados</h3>
          <ul className="denuncia-contatos">
            {d.contatos.map((c) => (
              <li key={`${c.tipo}-${c.valor}`}>
                <span className="nota">{TIPO[c.tipo] ?? c.tipo}:</span> <span className="grupo-valor">{c.valor}</span>{' '}
                <ChipEstado estado={c.estado} />
                {c.parecido_com.length > 0 && <span className="nota"> imita {c.parecido_com.join(', ')}</span>}
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="evid-bloco">
        <h3>Trechos suspeitos</h3>
        {evid && evid.trechos.length > 0 ? (
          <ol className="trechos">
            {evid.trechos.map((t, i) => (
              <li key={i}>
                <blockquote className="denuncia-texto">{t.texto}</blockquote>
                {t.sinais.length > 0 && <p className="nota">Sinais: {t.sinais.map((s) => SINAL[s] ?? s).join(', ')}</p>}
              </li>
            ))}
          </ol>
        ) : (
          <p className="nota">Esta denúncia foi feita antes das evidências existirem ou não trouxe texto.</p>
        )}
      </div>

      {d.texto && (
        <details className="evid-bloco">
          <summary>
            Texto completo (a pessoa autorizou) <ChevronDown aria-hidden size={16} />
          </summary>
          <blockquote className="denuncia-texto">{d.texto}</blockquote>
        </details>
      )}

      <div className="evid-bloco">
        <h3>Histórico</h3>
        <ol className="historico">
          {d.historico.map((h, i) => (
            <li key={i}>
              <span className="nota">{dataHora(h.quando)}</span>{' '}
              {h.acao === 'criada' ? (
                'Denúncia recebida'
              ) : (
                <>
                  <strong>{h.usuario ?? 'Alguém'}</strong>
                  {h.status && <> mudou para {TEXTO_STATUS[h.status]}</>}
                  {h.responsavel && <>{h.status ? ',' : ''} responsável {h.responsavel}</>}
                  {h.nota && <>{h.status || h.responsavel ? ',' : ''} editou a nota</>}
                </>
              )}
            </li>
          ))}
          {d.historico.length === 0 && <li className="nota">Sem histórico (denúncia anterior a esta versão).</li>}
        </ol>
      </div>

      <button type="button" className="botao-secundario" onClick={() => void copiar()}>
        <Copy aria-hidden size={18} /> {copiado ? 'Copiado!' : 'Copiar evidências'}
      </button>
    </div>
  )
}

/** Abre a denúncia pelo id (usado também na aba Golpes). */
export function ModalDenuncia({ sessao, id, aoFechar }: { sessao: Sessao; id: number | null; aoFechar: () => void }) {
  const [denuncia, setDenuncia] = useState<Denuncia | null>(null)
  const [erro, setErro] = useState<string | null>(null)

  useEffect(() => {
    setDenuncia(null)
    setErro(null)
    if (id === null) return
    detalharDenuncia(sessao.token, id)
      .then(setDenuncia)
      .catch((e) => setErro(sessao.falha(e, 'Não foi possível abrir a denúncia.')))
  }, [id, sessao])

  return (
    <Modal titulo={denuncia ? `Evidências · ${denuncia.protocolo}` : 'Evidências'} aberto={id !== null} aoFechar={aoFechar} largo>
      {erro && <p className="cartao erro">{erro}</p>}
      {!denuncia && !erro && <LoaderCircle aria-label="Carregando" className="girando" />}
      {denuncia && <ConteudoEvidencias denuncia={denuncia} />}
    </Modal>
  )
}

function CartaoDenuncia({
  denuncia,
  aoSalvar,
  aoAbrir,
}: {
  denuncia: Denuncia
  aoSalvar: (campos: { status: StatusDenuncia; responsavel: string; nota: string }) => Promise<void>
  aoAbrir: () => void
}) {
  const [status, setStatus] = useState(denuncia.status)
  const [responsavel, setResponsavel] = useState(denuncia.responsavel ?? '')
  const [nota, setNota] = useState(denuncia.nota ?? '')
  const [salvando, setSalvando] = useState(false)
  const mudou = status !== denuncia.status || responsavel !== (denuncia.responsavel ?? '') || nota !== (denuncia.nota ?? '')
  const primeiroTrecho = denuncia.evidencias?.trechos[0]?.texto ?? denuncia.texto

  async function salvar(evento: FormEvent) {
    evento.preventDefault()
    setSalvando(true)
    try {
      await aoSalvar({ status, responsavel, nota })
    } finally {
      setSalvando(false)
    }
  }

  return (
    <li className="cartao denuncia">
      <div className="denuncia-topo">
        <strong className="protocolo-numero">{denuncia.protocolo}</strong>
        <span className="nota">
          {dataHora(denuncia.criada_em)} · {CANAL[denuncia.canal_recebido] ?? denuncia.canal_recebido}
        </span>
        <span className={`chip chip-nivel-${denuncia.nivel}`}>{NIVEL[denuncia.nivel] ?? denuncia.nivel}</span>
        <button type="button" className="botao-secundario botao-evidencias" onClick={aoAbrir}>
          <FileSearch aria-hidden size={18} /> Evidências
        </button>
      </div>
      {denuncia.evidencias?.resultado && <p className="denuncia-motivo">{denuncia.evidencias.resultado.titulo}</p>}
      {denuncia.contatos.length > 0 && (
        <ul className="denuncia-contatos">
          {denuncia.contatos.map((c) => (
            <li key={`${c.tipo}-${c.valor}`}>
              <span className="grupo-valor">{c.valor}</span> <ChipEstado estado={c.estado} />
              {c.parecido_com.length > 0 && <span className="nota"> imita {c.parecido_com.join(', ')}</span>}
            </li>
          ))}
        </ul>
      )}
      {primeiroTrecho && <blockquote className="denuncia-texto denuncia-previa">{primeiroTrecho}</blockquote>}
      <DicaLina texto={DICAS[status]} humor={HUMOR_STATUS[status]} />
      <form className="denuncia-acoes" onSubmit={salvar}>
        <label>
          <span className="rotulo-pequeno">Status</span>
          <select value={status} onChange={(e) => setStatus(e.target.value as StatusDenuncia)}>
            {STATUS.map((s) => (
              <option key={s.valor} value={s.valor}>
                {s.texto}
              </option>
            ))}
          </select>
        </label>
        <label>
          <span className="rotulo-pequeno">Responsável</span>
          <input value={responsavel} onChange={(e) => setResponsavel(e.target.value)} maxLength={80} placeholder="Você, ao abrir" />
        </label>
        <label className="denuncia-nota">
          <span className="rotulo-pequeno">Nota interna</span>
          <input value={nota} onChange={(e) => setNota(e.target.value)} maxLength={1000} />
        </label>
        <button type="submit" className="botao-principal" disabled={!mudou || salvando}>
          {salvando ? <LoaderCircle aria-hidden size={18} className="girando" /> : 'Salvar'}
        </button>
      </form>
      {denuncia.historico.length > 1 && (
        <p className="nota">
          Última mudança: {denuncia.historico[denuncia.historico.length - 1].usuario ?? 'alguém'} em{' '}
          {dataHora(denuncia.historico[denuncia.historico.length - 1].quando)}
        </p>
      )}
    </li>
  )
}

export default function Denuncias({ sessao }: { sessao: Sessao }) {
  const [resumo, setResumo] = useState<ResumoPainel | null>(null)
  const [denuncias, setDenuncias] = useState<Denuncia[]>([])
  const [filtro, setFiltro] = useState<StatusDenuncia | ''>('')
  const [erro, setErro] = useState<string | null>(null)
  const [carregando, setCarregando] = useState(false)
  const [aberta, setAberta] = useState<number | null>(null)

  const carregar = useCallback(async () => {
    setCarregando(true)
    try {
      const [novoResumo, lista] = await Promise.all([
        resumoPainel(sessao.token),
        listarDenuncias(sessao.token, filtro || undefined),
      ])
      setResumo(novoResumo)
      setDenuncias(lista.denuncias)
      setErro(null)
    } catch (e) {
      setErro(sessao.falha(e, 'Não foi possível carregar o painel.'))
    } finally {
      setCarregando(false)
    }
  }, [sessao, filtro])

  useEffect(() => {
    void carregar()
  }, [carregar])

  async function salvar(id: number, campos: { status: StatusDenuncia; responsavel: string; nota: string }) {
    try {
      await atualizarDenuncia(sessao.token, id, campos)
      await carregar()
    } catch (e) {
      setErro(sessao.falha(e, 'Não foi possível salvar.'))
    }
  }

  return (
    <>
      <div className="painel-topo">
        <h1>Denúncias</h1>
        <button type="button" className="botao-secundario" onClick={() => void carregar()} disabled={carregando}>
          <RefreshCw aria-hidden size={18} className={carregando ? 'girando' : undefined} /> Atualizar
        </button>
      </div>

      {erro && <p className="cartao erro">{erro}</p>}

      {resumo && (
        <>
          <section aria-label="Alertas de incidente" className="alertas">
            {resumo.alertas.length === 0 ? (
              <p className="cartao alerta-vazio">
                <ShieldCheck aria-hidden size={22} /> Nenhum alerta de incidente agora.
              </p>
            ) : (
              resumo.alertas.map((alerta) => (
                <div key={alerta.titulo + alerta.mensagem} className={`cartao alerta alerta-${alerta.nivel}`} role="alert">
                  <ShieldAlert aria-hidden size={28} />
                  <div>
                    <p className="alerta-titulo">{alerta.titulo}</p>
                    <p>{alerta.mensagem}</p>
                    <p className="alerta-acao">
                      <Bell aria-hidden size={16} /> {alerta.acao}
                    </p>
                    <p className="alerta-links">
                      <a href="#/painel/golpes">Ver golpes agrupados</a> · <a href="#/painel/canais">Canais</a> ·{' '}
                      <a href="#/painel/avisos">Publicar aviso</a>
                    </p>
                  </div>
                </div>
              ))
            )}
          </section>

          <section className="contadores" aria-label="Resumo">
            {STATUS.map((s) => (
              <button
                type="button"
                key={s.valor}
                className={`cartao contador${filtro === s.valor ? ' contador-ativo' : ''}`}
                onClick={() => setFiltro(filtro === s.valor ? '' : s.valor)}
                aria-pressed={filtro === s.valor}
              >
                <span className="contador-numero">{resumo.por_status[s.valor]}</span>
                <span>{s.texto}</span>
              </button>
            ))}
            <div className="cartao contador">
              <span className="contador-numero">{resumo.denuncias_24h}</span>
              <span>Últimas 24 h</span>
            </div>
          </section>
        </>
      )}

      <section>
        <div className="painel-topo">
          <h2>Fila</h2>
          <label className="filtro">
            <span className="rotulo-pequeno">Mostrar</span>
            <select value={filtro} onChange={(e) => setFiltro(e.target.value as StatusDenuncia | '')}>
              <option value="">Todas</option>
              {STATUS.map((s) => (
                <option key={s.valor} value={s.valor}>
                  {s.texto}
                </option>
              ))}
            </select>
          </label>
        </div>
        {denuncias.length === 0 ? (
          <p className="cartao vazio">Nenhuma denúncia {filtro ? 'com esse status' : 'ainda'}.</p>
        ) : (
          <ul className="lista-denuncias">
            {denuncias.map((d) => (
              <CartaoDenuncia
                key={`${d.id}-${d.atualizada_em}`}
                denuncia={d}
                aoSalvar={(campos) => salvar(d.id, campos)}
                aoAbrir={() => setAberta(d.id)}
              />
            ))}
          </ul>
        )}
      </section>

      <details className="cartao tecnico">
        <summary>
          Roteiro de resposta em 30 minutos <ChevronDown aria-hidden size={18} />
        </summary>
        <ol className="roteiro">
          {ROTEIRO.map(([tempo, acao]) => (
            <li key={tempo}>
              <strong>{tempo}:</strong> {acao}
            </li>
          ))}
        </ol>
      </details>

      {resumo && resumo.eventos_recentes.length > 0 && (
        <details className="cartao tecnico">
          <summary>
            Eventos de segurança (24 h) <ChevronDown aria-hidden size={18} />
          </summary>
          <ul className="eventos">
            {resumo.eventos_recentes.map((e, i) => (
              <li key={`${e.criado_em}-${i}`}>
                {dataHora(e.criado_em)} · <strong>{e.tipo}</strong>
                {e.detalhe && ` · ${e.detalhe}`}
              </li>
            ))}
          </ul>
        </details>
      )}

      <ModalDenuncia sessao={sessao} id={aberta} aoFechar={() => setAberta(null)} />
    </>
  )
}
