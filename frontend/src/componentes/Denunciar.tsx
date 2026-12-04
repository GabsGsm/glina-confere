import { CircleCheck, Flag, LoaderCircle } from 'lucide-react'
import { type FormEvent, useState } from 'react'
import { denunciar, ErroApi } from '../api/cliente'
import type { CanalRecebido, CanalVerificado, EntradaDenuncia, Nivel } from '../api/tipos'

const CANAIS: { valor: CanalRecebido; texto: string }[] = [
  { valor: 'whatsapp', texto: 'WhatsApp' },
  { valor: 'sms', texto: 'SMS' },
  { valor: 'email', texto: 'E-mail' },
  { valor: 'ligacao', texto: 'Ligação ou áudio' },
  { valor: 'rede_social', texto: 'Rede social' },
  { valor: 'site', texto: 'Site ou anúncio' },
  { valor: 'outro', texto: 'Outro' },
]

interface Props {
  nivel: Nivel
  canais: Pick<CanalVerificado, 'tipo' | 'valor'>[]
  texto: string
  transacao?: EntradaDenuncia['transacao']
}

export default function Denunciar({ nivel, canais, texto, transacao }: Props) {
  const [aberto, setAberto] = useState(nivel === 'perigo')
  const [canal, setCanal] = useState<CanalRecebido>('whatsapp')
  const [autorizaTexto, setAutorizaTexto] = useState(false)
  const [enviando, setEnviando] = useState(false)
  const [erro, setErro] = useState<string | null>(null)
  const [protocolo, setProtocolo] = useState<string | null>(null)

  async function enviar(evento: FormEvent) {
    evento.preventDefault()
    setEnviando(true)
    setErro(null)
    try {
      const resposta = await denunciar({
        canal_recebido: canal,
        nivel,
        contatos: canais.map((c) => ({ tipo: c.tipo, valor: c.valor })),
        autoriza_texto: autorizaTexto,
        // O servidor guarda só os trechos suspeitos; o texto completo, só com a autorização abaixo.
        texto: texto || null,
        transacao,
      })
      setProtocolo(resposta.protocolo)
    } catch (e) {
      setErro(e instanceof ErroApi ? e.message : 'Não foi possível enviar agora.')
    } finally {
      setEnviando(false)
    }
  }

  if (protocolo) {
    return (
      <section className="denunciar enviada" aria-live="polite">
        <CircleCheck aria-hidden size={26} />
        <div>
          <p className="denunciar-titulo">Denúncia registrada. Obrigado!</p>
          <p>
            Protocolo <strong className="protocolo-numero">{protocolo}</strong>. Guarde esse número: a equipe da Glina
            vai analisar e, se for golpe, avisar os outros investidores.
          </p>
        </div>
      </section>
    )
  }

  if (!aberto) {
    return (
      <button type="button" className="botao-secundario" onClick={() => setAberto(true)}>
        <Flag aria-hidden size={20} /> Denunciar à Glina
      </button>
    )
  }

  const semContatos = canais.length === 0
  return (
    <form className="denunciar" onSubmit={enviar}>
      <p className="denunciar-titulo">
        <Flag aria-hidden size={20} /> Denunciar à Glina
      </p>
      <p className="nota">Sua denúncia ajuda a avisar outros investidores. Não pedimos seus dados pessoais.</p>
      <label htmlFor="canal-recebido" className="rotulo">
        Onde você recebeu?
      </label>
      <select id="canal-recebido" value={canal} onChange={(e) => setCanal(e.target.value as CanalRecebido)}>
        {CANAIS.map((c) => (
          <option key={c.valor} value={c.valor}>
            {c.texto}
          </option>
        ))}
      </select>
      {transacao ? (
        <p className="nota">Os endereços e o que a transação faz vão junto como evidência para a equipe.</p>
      ) : (
        texto && (
          <>
            <p className="nota">
              Os trechos suspeitos da mensagem (com link, pedido de senha, pressa ou dinheiro) vão junto como evidência para a
              equipe.
            </p>
            <label className="consentimento">
              <input type="checkbox" checked={autorizaTexto} onChange={(e) => setAutorizaTexto(e.target.checked)} />
              <span>
                Autorizo enviar também o texto completo. <span className="nota">Opcional; apague antes qualquer dado seu.</span>
              </span>
            </label>
          </>
        )
      )}
      {erro && <p className="erro-inline">{erro}</p>}
      <button type="submit" className="botao-principal" disabled={enviando || (semContatos && !texto)}>
        {enviando ? <LoaderCircle aria-hidden size={20} className="girando" /> : <Flag aria-hidden size={20} />}
        {enviando ? 'Enviando…' : 'Enviar denúncia'}
      </button>
    </form>
  )
}
