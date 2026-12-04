import { LoaderCircle, RefreshCw, ShieldOff, Undo2 } from 'lucide-react'
import { type FormEvent, useCallback, useEffect, useState } from 'react'
import { canaisPainel, desfazerRevogacao, revogarCanal } from '../../api/cliente'
import type { CanalPainel, RespostaCanaisPainel } from '../../api/tipos'
import Modal from '../../componentes/Modal'
import { DicaLina, TIPO, dataHora, type Sessao } from './comum'

function situacao(c: CanalPainel) {
  if (c.status === 'revogado') return { texto: 'Revogado na lista assinada', classe: 'chip-alerta' }
  if (c.revogacao_painel) return { texto: 'Revogado pelo painel', classe: 'chip-alerta' }
  return { texto: 'Ativo', classe: 'chip-ok' }
}

export default function Canais({ sessao }: { sessao: Sessao }) {
  const [dados, setDados] = useState<RespostaCanaisPainel | null>(null)
  const [erro, setErro] = useState<string | null>(null)
  const [carregando, setCarregando] = useState(false)
  const [alvo, setAlvo] = useState<CanalPainel | null>(null)
  const [motivo, setMotivo] = useState('')
  const [enviando, setEnviando] = useState(false)
  const admin = sessao.usuario.papel === 'admin'

  const carregar = useCallback(async () => {
    setCarregando(true)
    try {
      setDados(await canaisPainel(sessao.token))
      setErro(null)
    } catch (e) {
      setErro(sessao.falha(e, 'Não foi possível carregar os canais.'))
    } finally {
      setCarregando(false)
    }
  }, [sessao])

  useEffect(() => {
    void carregar()
  }, [carregar])

  async function revogar(evento: FormEvent) {
    evento.preventDefault()
    if (!alvo) return
    setEnviando(true)
    try {
      await revogarCanal(sessao.token, alvo.tipo, alvo.valor, motivo.trim())
      setAlvo(null)
      setMotivo('')
      await carregar()
    } catch (e) {
      setErro(sessao.falha(e, 'Não foi possível revogar.'))
      setAlvo(null)
    } finally {
      setEnviando(false)
    }
  }

  async function desfazer(id: number) {
    try {
      await desfazerRevogacao(sessao.token, id)
      await carregar()
    } catch (e) {
      setErro(sessao.falha(e, 'Não foi possível desfazer.'))
    }
  }

  return (
    <>
      <div className="painel-topo">
        <h1>Canais oficiais</h1>
        <button type="button" className="botao-secundario" onClick={() => void carregar()} disabled={carregando}>
          <RefreshCw aria-hidden size={18} className={carregando ? 'girando' : undefined} /> Atualizar
        </button>
      </div>
      <DicaLina humor="alerta" texto="Canal oficial invadido? Revogue aqui: em segundos o site passa a mostrar &quot;Este canal foi desativado&quot; para quem conferir. Depois, publique um aviso e peça a nova versão da lista assinada." />
      <p className="nota">
        Por segurança, o painel só consegue <strong>desativar</strong> canais da lista assinada. Acrescentar um canal novo exige
        assinar a lista com a chave privada, que não fica no servidor: assim, quem invadir o painel não consegue fazer um site
        falso parecer oficial.
        {dados && ` Lista em uso: versão ${dados.registro.versao}, válida até ${dados.registro.valido_ate ? dataHora(dados.registro.valido_ate) : '?'}.`}
      </p>

      {erro && <p className="cartao erro">{erro}</p>}
      {!dados && !erro && <LoaderCircle aria-label="Carregando" className="girando" />}

      {dados && (
        <ul className="lista-denuncias">
          {dados.canais.map((c) => {
            const s = situacao(c)
            return (
              <li key={`${c.tipo}-${c.valor}`} className="cartao canal-painel">
                <div className="denuncia-topo">
                  <span className="nota">{TIPO[c.tipo] ?? c.tipo}</span>
                  <strong className="grupo-valor">{c.valor}</strong>
                  <span className={`chip ${s.classe}`}>{s.texto}</span>
                </div>
                <p className="nota">{c.rotulo}</p>
                {c.revogacao_painel && (
                  <p className="canal-revogacao">
                    Revogado por <strong>{c.revogacao_painel.responsavel}</strong> em {dataHora(c.revogacao_painel.criada_em)}:{' '}
                    {c.revogacao_painel.motivo}
                  </p>
                )}
                {c.status === 'ativo' && !c.revogacao_painel && (
                  <button type="button" className="botao-secundario botao-perigo" onClick={() => setAlvo(c)}>
                    <ShieldOff aria-hidden size={18} /> Revogar
                  </button>
                )}
                {c.revogacao_painel && admin && (
                  <button type="button" className="botao-secundario" onClick={() => void desfazer(c.revogacao_painel!.id)}>
                    <Undo2 aria-hidden size={18} /> Desfazer revogação
                  </button>
                )}
              </li>
            )
          })}
        </ul>
      )}

      {dados && dados.historico.length > 0 && (
        <details className="cartao tecnico">
          <summary>Histórico de revogações pelo painel</summary>
          <ul className="eventos">
            {dados.historico.map((r) => (
              <li key={r.id}>
                {dataHora(r.criada_em)} · <strong>{r.valor}</strong> revogado por {r.responsavel} ({r.motivo})
                {r.desfeita_em && ` · desfeito por ${r.desfeita_por} em ${dataHora(r.desfeita_em)}`}
              </li>
            ))}
          </ul>
        </details>
      )}

      <Modal titulo="Revogar canal oficial" aberto={alvo !== null} aoFechar={() => setAlvo(null)}>
        {alvo && (
          <form className="formulario" onSubmit={revogar}>
            <p>
              Revogar <strong className="grupo-valor">{alvo.valor}</strong> ({alvo.rotulo})? Quem conferir esse contato passa a ver
              &quot;Este canal foi desativado&quot;.
            </p>
            <p className="nota">Responsável: {sessao.usuario.nome} (registrado automaticamente)</p>
            <label htmlFor="motivo-revogacao" className="rotulo">
              Motivo
            </label>
            <textarea
              id="motivo-revogacao"
              value={motivo}
              onChange={(e) => setMotivo(e.target.value)}
              rows={3}
              maxLength={500}
              placeholder="Ex.: WhatsApp oficial invadido, 3 denúncias na última hora (GC-…)"
            />
            <button type="submit" className="botao-principal botao-perigo-cheio" disabled={motivo.trim().length < 3 || enviando}>
              {enviando ? <LoaderCircle aria-hidden size={18} className="girando" /> : <ShieldOff aria-hidden size={18} />} Revogar agora
            </button>
          </form>
        )}
      </Modal>
    </>
  )
}
