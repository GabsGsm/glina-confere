import { Bell, ChevronDown, LoaderCircle, LogOut, RefreshCw, ShieldAlert, ShieldCheck } from 'lucide-react'
import { type FormEvent, useCallback, useEffect, useState } from 'react'
import { atualizarDenuncia, entrarPainel, ErroApi, ErroSessao, listarDenuncias, resumoPainel } from '../api/cliente'
import type { Denuncia, ResumoPainel, StatusDenuncia } from '../api/tipos'
import { ChipEstado } from '../componentes/Chip'

const CHAVE_TOKEN = 'glina_painel_token'

const STATUS: { valor: StatusDenuncia; texto: string }[] = [
  { valor: 'nova', texto: 'Nova' },
  { valor: 'em_analise', texto: 'Em análise' },
  { valor: 'resolvida', texto: 'Resolvida' },
  { valor: 'descartada', texto: 'Descartada' },
]

const CANAL: Record<string, string> = {
  whatsapp: 'WhatsApp', sms: 'SMS', email: 'E-mail', ligacao: 'Ligação/áudio',
  rede_social: 'Rede social', site: 'Site/anúncio', outro: 'Outro',
}

// Roteiro de resposta (docs/roteiro_30_minutos.md), mostrado como lembrete para quem atende.
const ROTEIRO = [
  ['0 a 5 min', 'Abrir o incidente a partir da denúncia e registrar o horário.'],
  ['5 a 10 min', 'Preservar evidências: print, link, número. Não clicar nem responder ao golpista.'],
  ['10 a 15 min', 'Classificar: canal falso imitando a Glina, canal oficial invadido ou vazamento.'],
  ['15 a 20 min', 'Se um canal oficial foi comprometido: revogar na lista e publicar nova versão assinada.'],
  ['20 a 25 min', 'Avisar investidores pelos canais oficiais restantes.'],
  ['25 a 30 min', 'Pedir derrubada à plataforma ou ao registrador e orientar quem caiu.'],
]

function lerToken() {
  try {
    return sessionStorage.getItem(CHAVE_TOKEN)
  } catch {
    return null
  }
}

function gravarToken(token: string | null) {
  try {
    if (token) sessionStorage.setItem(CHAVE_TOKEN, token)
    else sessionStorage.removeItem(CHAVE_TOKEN)
  } catch {
    // navegador sem sessionStorage: a sessão dura só enquanto a página estiver aberta
  }
}

const dataHora = (iso: string) => new Date(iso).toLocaleString('pt-BR', { dateStyle: 'short', timeStyle: 'short' })

function Login({ aoEntrar }: { aoEntrar: (token: string) => void }) {
  const [senha, setSenha] = useState('')
  const [erro, setErro] = useState<string | null>(null)
  const [carregando, setCarregando] = useState(false)

  async function enviar(evento: FormEvent) {
    evento.preventDefault()
    setCarregando(true)
    setErro(null)
    try {
      aoEntrar((await entrarPainel(senha)).token)
    } catch (e) {
      setErro(e instanceof ErroApi ? e.message : 'Não foi possível entrar.')
    } finally {
      setCarregando(false)
    }
  }

  return (
    <form className="cartao login" onSubmit={enviar}>
      <h1>Área da equipe</h1>
      <p className="nota">Acesso restrito à equipe da Glina que atende denúncias.</p>
      <label htmlFor="senha-painel" className="rotulo">
        Senha da equipe
      </label>
      <input id="senha-painel" type="password" value={senha} onChange={(e) => setSenha(e.target.value)} autoComplete="current-password" />
      {erro && <p className="erro-inline">{erro}</p>}
      <button type="submit" className="botao-principal" disabled={!senha || carregando}>
        {carregando ? <LoaderCircle aria-hidden size={20} className="girando" /> : 'Entrar'}
      </button>
    </form>
  )
}

function CartaoDenuncia({ denuncia, aoSalvar }: { denuncia: Denuncia; aoSalvar: (campos: Partial<Denuncia>) => Promise<void> }) {
  const [status, setStatus] = useState(denuncia.status)
  const [responsavel, setResponsavel] = useState(denuncia.responsavel ?? '')
  const [nota, setNota] = useState(denuncia.nota ?? '')
  const [salvando, setSalvando] = useState(false)
  const mudou = status !== denuncia.status || responsavel !== (denuncia.responsavel ?? '') || nota !== (denuncia.nota ?? '')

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
        <span className={`chip chip-nivel-${denuncia.nivel}`}>{denuncia.nivel}</span>
      </div>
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
      {denuncia.texto && <blockquote className="denuncia-texto">{denuncia.texto}</blockquote>}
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
          <input value={responsavel} onChange={(e) => setResponsavel(e.target.value)} maxLength={80} />
        </label>
        <label className="denuncia-nota">
          <span className="rotulo-pequeno">Nota interna</span>
          <input value={nota} onChange={(e) => setNota(e.target.value)} maxLength={1000} />
        </label>
        <button type="submit" className="botao-principal" disabled={!mudou || salvando}>
          {salvando ? <LoaderCircle aria-hidden size={18} className="girando" /> : 'Salvar'}
        </button>
      </form>
    </li>
  )
}

export default function Painel() {
  const [token, setToken] = useState<string | null>(lerToken)
  const [resumo, setResumo] = useState<ResumoPainel | null>(null)
  const [denuncias, setDenuncias] = useState<Denuncia[]>([])
  const [filtro, setFiltro] = useState<StatusDenuncia | ''>('')
  const [erro, setErro] = useState<string | null>(null)
  const [carregando, setCarregando] = useState(false)

  const sair = useCallback((mensagem?: string) => {
    gravarToken(null)
    setToken(null)
    setResumo(null)
    setErro(mensagem ?? null)
  }, [])

  const carregar = useCallback(async () => {
    if (!token) return
    setCarregando(true)
    try {
      const [novoResumo, lista] = await Promise.all([resumoPainel(token), listarDenuncias(token, filtro || undefined)])
      setResumo(novoResumo)
      setDenuncias(lista.denuncias)
      setErro(null)
    } catch (e) {
      if (e instanceof ErroSessao) sair(e.message)
      else setErro(e instanceof ErroApi ? e.message : 'Não foi possível carregar o painel.')
    } finally {
      setCarregando(false)
    }
  }, [token, filtro, sair])

  useEffect(() => {
    void carregar()
  }, [carregar])

  if (!token) {
    return (
      <div className="pagina-painel">
        {erro && <p className="cartao erro">{erro}</p>}
        <Login
          aoEntrar={(novo) => {
            gravarToken(novo)
            setToken(novo)
          }}
        />
      </div>
    )
  }

  async function salvar(id: number, campos: Partial<Denuncia>) {
    try {
      await atualizarDenuncia(token!, id, {
        status: campos.status,
        responsavel: campos.responsavel ?? undefined,
        nota: campos.nota ?? undefined,
      })
      await carregar()
    } catch (e) {
      if (e instanceof ErroSessao) sair(e.message)
      else setErro(e instanceof ErroApi ? e.message : 'Não foi possível salvar.')
    }
  }

  return (
    <div className="pagina-painel">
      <div className="painel-topo">
        <h1>Painel da equipe</h1>
        <div className="painel-botoes">
          <button type="button" className="botao-secundario" onClick={() => void carregar()} disabled={carregando}>
            <RefreshCw aria-hidden size={18} className={carregando ? 'girando' : undefined} /> Atualizar
          </button>
          <button type="button" className="botao-secundario" onClick={() => sair()}>
            <LogOut aria-hidden size={18} /> Sair
          </button>
        </div>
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
                  </div>
                </div>
              ))
            )}
          </section>

          <section className="contadores" aria-label="Resumo">
            {STATUS.map((s) => (
              <div key={s.valor} className="cartao contador">
                <span className="contador-numero">{resumo.por_status[s.valor]}</span>
                <span>{s.texto}</span>
              </div>
            ))}
            <div className="cartao contador">
              <span className="contador-numero">{resumo.denuncias_24h}</span>
              <span>Últimas 24 h</span>
            </div>
          </section>

          {resumo.mais_denunciados_24h.length > 0 && (
            <section className="cartao">
              <h2>Mais denunciados nas últimas 24 h</h2>
              <ol className="mais-denunciados">
                {resumo.mais_denunciados_24h.map((c) => (
                  <li key={`${c.tipo}-${c.valor}`}>
                    <span className="grupo-valor">{c.valor}</span>
                    {c.estado && <ChipEstado estado={c.estado} />}
                    <span className="nota">{c.total} denúncia(s)</span>
                  </li>
                ))}
              </ol>
            </section>
          )}
        </>
      )}

      <section>
        <div className="painel-topo">
          <h2>Denúncias</h2>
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
              <CartaoDenuncia key={`${d.id}-${d.atualizada_em}`} denuncia={d} aoSalvar={(campos) => salvar(d.id, campos)} />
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
    </div>
  )
}
