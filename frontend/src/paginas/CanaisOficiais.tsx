import { Ban, Link2, LoaderCircle, Mail, Phone, Search, ShieldCheck, Wallet } from 'lucide-react'
import { type FormEvent, useEffect, useState } from 'react'
import { buscarRegistro, ErroApi, verificar } from '../api/cliente'
import type { CanalOficial, CanalVerificado, RespostaRegistro, TipoCanal } from '../api/tipos'
import { ChipEstado } from '../componentes/Chip'

const GRUPOS: { tipo: TipoCanal; titulo: string; Icone: typeof Link2 }[] = [
  { tipo: 'dominio', titulo: 'Sites', Icone: Link2 },
  { tipo: 'telefone', titulo: 'Telefones e WhatsApp', Icone: Phone },
  { tipo: 'email', titulo: 'E-mails', Icone: Mail },
  { tipo: 'carteira', titulo: 'Carteiras', Icone: Wallet },
]

function formatar(canal: CanalOficial) {
  if (canal.tipo !== 'telefone') return canal.valor
  const d = canal.valor.replace(/\D/g, '').replace(/^55/, '')
  return d.length === 11 ? `(${d.slice(0, 2)}) ${d.slice(2, 7)}-${d.slice(7)}` : `(${d.slice(0, 2)}) ${d.slice(2, 6)}-${d.slice(6)}`
}

function VerificarUmContato() {
  const [valor, setValor] = useState('')
  const [carregando, setCarregando] = useState(false)
  const [resposta, setResposta] = useState<CanalVerificado | null>(null)
  const [erro, setErro] = useState<string | null>(null)

  async function enviar(evento: FormEvent) {
    evento.preventDefault()
    if (!valor.trim()) return
    setCarregando(true)
    setErro(null)
    try {
      setResposta(await verificar(valor.trim()))
    } catch (e) {
      setResposta(null)
      setErro(e instanceof ErroApi ? e.message : 'Algo deu errado.')
    } finally {
      setCarregando(false)
    }
  }

  return (
    <form className="cartao verificar-um" onSubmit={enviar}>
      <label htmlFor="campo-contato" className="rotulo">
        <Search aria-hidden size={20} />
        Isto é oficial? Confira um contato
      </label>
      <div className="linha-campo">
        <input
          id="campo-contato"
          value={valor}
          onChange={(e) => setValor(e.target.value)}
          placeholder="Link, telefone, e-mail ou carteira"
          maxLength={500}
          autoComplete="off"
        />
        <button type="submit" className="botao-principal" disabled={!valor.trim() || carregando}>
          {carregando ? <LoaderCircle aria-hidden size={20} className="girando" /> : 'Conferir'}
        </button>
      </div>
      <div aria-live="polite">
        {erro && <p className="erro-inline">{erro}</p>}
        {resposta && (
          <div className="resposta-um">
            <ChipEstado estado={resposta.estado} />
            <p>
              <strong>{resposta.original}</strong>: {resposta.explicacao}
              {resposta.parecido_com.length > 0 && ` Parecido com ${resposta.parecido_com.join(', ')}.`}
            </p>
          </div>
        )}
      </div>
    </form>
  )
}

export default function CanaisOficiais() {
  const [registro, setRegistro] = useState<RespostaRegistro | null>(null)
  const [erro, setErro] = useState<string | null>(null)

  useEffect(() => {
    buscarRegistro()
      .then(setRegistro)
      .catch((e) => setErro(e instanceof ErroApi ? e.message : 'Não foi possível carregar a lista.'))
  }, [])

  const ativos = registro?.canais.filter((c) => c.status === 'ativo') ?? []
  const revogados = registro?.canais.filter((c) => c.status === 'revogado') ?? []

  return (
    <div className="pagina-canais">
      <h1>Canais oficiais</h1>
      <p className="heroi-texto">
        Esta é a lista oficial da Glina, assinada digitalmente. Se um contato não está aqui, confirme antes de agir.
      </p>

      <VerificarUmContato />

      <section className="cartao protocolo">
        <h2>
          <ShieldCheck aria-hidden size={24} /> Como a Glina fala com você
        </h2>
        <ul>
          <li>A Glina nunca pede senha, código recebido por SMS ou PIX por mensagem, ligação ou áudio.</li>
          <li>Entre sempre pelo app ou digitando o endereço. Nunca confira algo usando um link que veio na própria mensagem.</li>
          <li>A Glina não cobra decisão imediata. Pressa e ameaça de bloqueio são sinais de golpe.</li>
          <li>Na dúvida, use esta página ou ligue para um número desta lista.</li>
        </ul>
      </section>

      {erro && <p className="cartao erro">{erro}</p>}
      {registro && !registro.valido && (
        <p className="cartao erro" role="alert">
          Não foi possível confirmar a lista oficial agora. {registro.explicacao}
        </p>
      )}

      {registro?.valido && (
        <>
          <p className="selo-registro">
            Lista versão {registro.versao}, válida até {new Date(registro.valido_ate!).toLocaleDateString('pt-BR')}.
          </p>
          <div className="grupos">
            {GRUPOS.map(({ tipo, titulo, Icone }) => {
              const doGrupo = ativos.filter((c) => c.tipo === tipo)
              if (doGrupo.length === 0) return null
              return (
                <section key={tipo} className="cartao grupo">
                  <h2>
                    <Icone aria-hidden size={22} /> {titulo}
                  </h2>
                  <ul>
                    {doGrupo.map((canal) => (
                      <li key={canal.valor}>
                        <span className="grupo-valor">{formatar(canal)}</span>
                        <span className="grupo-rotulo">{canal.rotulo}</span>
                      </li>
                    ))}
                  </ul>
                </section>
              )
            })}
          </div>
          {revogados.length > 0 && (
            <section className="cartao grupo grupo-revogado">
              <h2>
                <Ban aria-hidden size={22} /> Desativados: não use
              </h2>
              <ul>
                {revogados.map((canal) => (
                  <li key={canal.valor}>
                    <span className="grupo-valor">{formatar(canal)}</span>
                    <span className="grupo-rotulo">
                      {canal.rotulo}
                      {canal.revogado_em && `, desativado em ${new Date(canal.revogado_em).toLocaleDateString('pt-BR', { timeZone: 'UTC' })}`}
                    </span>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </>
      )}
    </div>
  )
}
