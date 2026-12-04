import { ChevronDown, FileSignature, LoaderCircle, ShieldAlert, ShieldCheck, TriangleAlert } from 'lucide-react'
import { type FormEvent, useEffect, useRef, useState } from 'react'
import { conferirTransacao, ErroApi } from '../api/cliente'
import type { Nivel, RespostaTransacao, RiscoTransacao } from '../api/tipos'
import { ChipEstado } from '../componentes/Chip'
import Denunciar from '../componentes/Denunciar'
import Mascote from '../componentes/Mascote'
import { EXEMPLOS_TRANSACAO, HUMOR_DO_NIVEL } from '../config'

const VISUAL: Record<RiscoTransacao, { faixa: string; Icone: typeof ShieldAlert; nome: string; nivel: Nivel }> = {
  perigo: { faixa: 'faixa-perigo', Icone: ShieldAlert, nome: 'Perigo', nivel: 'perigo' },
  atencao: { faixa: 'faixa-atencao', Icone: TriangleAlert, nome: 'Atenção', nivel: 'atencao' },
  baixo: { faixa: 'faixa-reconhecido', Icone: ShieldCheck, nome: 'Risco baixo', nivel: 'reconhecido' },
}

interface Pedido {
  contrato: string
  dados: string
  valor_eth: string | null
}

function Resultado({
  r,
  pedido,
  tituloRef,
}: {
  r: RespostaTransacao
  pedido: Pedido
  tituloRef: React.RefObject<HTMLHeadingElement | null>
}) {
  const visual = VISUAL[r.risco]
  const suspeitos = r.enderecos.filter((e) => e.papel !== 'contrato' && e.estado !== 'RECONHECIDO')
  // Para a denúncia: os endereços que não são oficiais e um resumo legível como evidência.
  const textoDenuncia = `Transação para assinar (${r.funcao}): ${r.resumo} ${r.motivos.join(' ')} Contrato: ${r.contrato.endereco}.`

  return (
    <article className="cartao resultado" aria-labelledby="titulo-transacao">
      <p className="sobretitulo">O que esta transação faz</p>
      <div className={`faixa ${visual.faixa}`}>
        <visual.Icone aria-hidden size={36} className="faixa-icone" />
        <div>
          <h2 id="titulo-transacao" ref={tituloRef} tabIndex={-1}>
            {r.titulo}
          </h2>
          <p className="transacao-resumo">{r.resumo}</p>
        </div>
      </div>

      <Mascote fala={r.fala_mascote} tamanho="pequeno" humor={HUMOR_DO_NIVEL[r.risco]} />

      {r.motivos.length > 0 && (
        <section className="bloco">
          <h3>Por quê</h3>
          <ul className="motivos">
            {r.motivos.map((m) => (
              <li key={m}>{m}</li>
            ))}
          </ul>
        </section>
      )}

      <details className="passos" open>
        <summary>
          O que fazer agora? <ChevronDown aria-hidden size={20} />
        </summary>
        <ol>
          {r.proximos_passos.map((p) => (
            <li key={p}>{p}</li>
          ))}
        </ol>
      </details>

      {r.simulacao && (
        <section className="bloco">
          <h3>Simulação: antes e depois de assinar</h3>
          <table className="simulacao">
            <thead>
              <tr>
                <th scope="col"> </th>
                <th scope="col">Antes</th>
                <th scope="col">Depois</th>
              </tr>
            </thead>
            <tbody>
              {r.simulacao.linhas.map((l) => (
                <tr key={l.item}>
                  <th scope="row">{l.item}</th>
                  <td>{l.antes}</td>
                  <td className="simulacao-depois">{l.depois}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="nota">
            Com um saldo fictício de 1.000 {r.simulacao.unidade}. {r.simulacao.observacao}
          </p>
        </section>
      )}

      {r.risco !== 'baixo' && (
        <Denunciar
          key={r.resumo}
          nivel={visual.nivel}
          canais={suspeitos.map((e) => ({ tipo: 'carteira' as const, valor: e.valor }))}
          texto={textoDenuncia}
          transacao={pedido}
        />
      )}

      <section className="bloco">
        <h3>Endereços envolvidos</h3>
        <ul className="canais">
          {r.enderecos.map((e) => (
            <li key={`${e.papel}-${e.valor}`} className="canal">
              <div className="canal-topo">
                <span className="canal-tipo">{e.papel_texto}</span>
                <ChipEstado estado={e.estado} />
              </div>
              <p className="canal-valor endereco">{e.valor}</p>
              {e.papel === 'contrato' && r.contrato.token && (
                <p className="canal-rotulo">Token de teste: {r.contrato.token.simbolo}</p>
              )}
              {e.rotulo && e.estado === 'RECONHECIDO' && <p className="canal-rotulo">{e.rotulo}</p>}
              {e.parecido_com.length > 0 && (
                <p className="canal-parecido">
                  Imita a carteira oficial: <strong>{e.parecido_com.join(', ')}</strong>
                </p>
              )}
            </li>
          ))}
        </ul>
      </section>

      <details className="tecnico">
        <summary>
          Detalhes técnicos <ChevronDown aria-hidden size={18} />
        </summary>
        <dl>
          <dt>Função</dt>
          <dd>{r.assinatura}</dd>
          {r.parametros.map((p) => (
            <div key={p.nome}>
              <dt>{p.nome}</dt>
              <dd className="endereco">
                {p.legivel}
                {p.legivel !== p.valor && p.tipo === 'uint256' && <span className="nota"> (valor bruto {p.valor})</span>}
              </dd>
            </div>
          ))}
          {r.valor_eth !== '0' && (
            <>
              <dt>ETH enviado</dt>
              <dd>{r.valor_eth}</dd>
            </>
          )}
        </dl>
      </details>

      <p className="rodape-resultado">{r.aviso}</p>
    </article>
  )
}

export default function AntesDeAssinar() {
  const [contrato, setContrato] = useState('')
  const [dados, setDados] = useState('')
  const [valor, setValor] = useState('')
  const [carregando, setCarregando] = useState(false)
  const [erro, setErro] = useState<string | null>(null)
  const [resultado, setResultado] = useState<RespostaTransacao | null>(null)
  const [pedido, setPedido] = useState<Pedido | null>(null)
  const titulo = useRef<HTMLHeadingElement>(null)

  useEffect(() => {
    if (resultado) titulo.current?.focus()
  }, [resultado])

  async function enviar(evento: FormEvent) {
    evento.preventDefault()
    setCarregando(true)
    setErro(null)
    try {
      setResultado(await conferirTransacao(contrato.trim(), dados.trim(), valor.trim()))
      setPedido({ contrato: contrato.trim(), dados: dados.trim(), valor_eth: valor.trim() || null })
    } catch (e) {
      setResultado(null)
      setErro(e instanceof ErroApi ? e.message : 'Algo deu errado. Tente de novo.')
    } finally {
      setCarregando(false)
    }
  }

  return (
    <div className="pagina-inicio">
      <section className="heroi">
        <div>
          <p className="slogan">Antes de assinar, confere.</p>
          <h1>O que você vai autorizar?</h1>
          <p className="heroi-texto">
            A carteira pediu sua assinatura? Antes de confirmar, cole aqui o contrato e os dados da transação. A gente traduz
            para o português o que vai sair da sua carteira, para quem, e se o endereço é oficial.
          </p>
        </div>
        <Mascote fala="Me mostra o que a carteira pediu pra você assinar." />
      </section>

      <div className="colunas">
        <form className="cartao formulario" onSubmit={enviar}>
          <label htmlFor="campo-contrato" className="rotulo">
            <FileSignature aria-hidden size={20} /> Contrato (campo &quot;para&quot; ou &quot;to&quot;)
          </label>
          <input
            id="campo-contrato"
            value={contrato}
            onChange={(e) => setContrato(e.target.value)}
            placeholder="0x…"
            spellCheck={false}
            autoCapitalize="none"
            className="endereco"
          />
          <label htmlFor="campo-dados" className="rotulo">
            Dados da transação (campo &quot;data&quot;, começa com 0x)
          </label>
          <textarea
            id="campo-dados"
            value={dados}
            onChange={(e) => setDados(e.target.value)}
            rows={5}
            placeholder="0xa9059cbb…"
            spellCheck={false}
            className="endereco"
          />
          <label htmlFor="campo-valor" className="rotulo">
            Valor em ETH <span className="opcional">(opcional)</span>
          </label>
          <input id="campo-valor" value={valor} onChange={(e) => setValor(e.target.value)} inputMode="decimal" placeholder="0" />
          <button type="submit" className="botao-principal" disabled={!contrato.trim() || carregando}>
            {carregando ? <LoaderCircle aria-hidden size={22} className="girando" /> : <FileSignature aria-hidden size={22} />}
            {carregando ? 'Lendo…' : 'Ver o que vou assinar'}
          </button>
          <p className="aviso-privacidade">
            Nunca cole aqui sua frase de recuperação ou chave privada. Ninguém da Glina vai pedir isso.
          </p>
          <div className="exemplos">
            <span>Exemplos para testar:</span>
            {EXEMPLOS_TRANSACAO.map((ex) => (
              <button
                key={ex.nome}
                type="button"
                className="botao-exemplo"
                onClick={() => {
                  setContrato(ex.contrato)
                  setDados(ex.dados)
                  setValor(ex.valor)
                }}
              >
                {ex.nome}
              </button>
            ))}
          </div>
        </form>

        <div aria-live="polite" className="coluna-resultado">
          {erro && (
            <p className="cartao erro" role="alert">
              {erro}
            </p>
          )}
          {resultado && pedido && <Resultado r={resultado} pedido={pedido} tituloRef={titulo} />}
          {!resultado && !erro && (
            <div className="cartao vazio">
              <p>A tradução aparece aqui.</p>
              <p className="nota">
                Dica: a Glina nunca pede assinatura por mensagem. Comece qualquer operação pelo app, nunca por um link recebido.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
