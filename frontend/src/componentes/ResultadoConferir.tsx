import { ChevronDown, CircleHelp, Link2, Mail, Phone, ShieldAlert, ShieldCheck, TriangleAlert, Wallet } from 'lucide-react'
import { forwardRef } from 'react'
import type { CanalVerificado, Indicios, Nivel, RespostaConferir, TipoCanal } from '../api/tipos'
import { ChipAlerta, ChipEstado } from './Chip'
import Denunciar from './Denunciar'
import { HUMOR_DO_NIVEL } from '../config'
import Mascote from './Mascote'

const ICONE_NIVEL: Record<Nivel, typeof ShieldAlert> = {
  perigo: ShieldAlert,
  atencao: TriangleAlert,
  inconclusivo: CircleHelp,
  reconhecido: ShieldCheck,
}

const TIPO: Record<TipoCanal, { nome: string; Icone: typeof Link2 }> = {
  dominio: { nome: 'Link', Icone: Link2 },
  telefone: { nome: 'Telefone', Icone: Phone },
  email: { nome: 'E-mail', Icone: Mail },
  carteira: { nome: 'Carteira', Icone: Wallet },
}

function dataCurta(iso?: string | null) {
  if (!iso) return ''
  // Datas sem hora (AAAA-MM-DD) são formatadas direto, sem passar por fuso horário.
  const soData = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso)
  if (soData) return `${soData[3]}/${soData[2]}/${soData[1]}`
  const data = new Date(iso)
  return Number.isNaN(data.getTime()) ? iso : data.toLocaleDateString('pt-BR')
}

function CartaoCanal({ canal }: { canal: CanalVerificado }) {
  const { nome, Icone } = TIPO[canal.tipo]
  return (
    <li className="canal">
      <div className="canal-topo">
        <Icone aria-hidden size={20} />
        <span className="canal-tipo">{nome}</span>
        <ChipEstado estado={canal.estado} />
      </div>
      {/* Texto vindo da mensagem é sempre exibido como texto, nunca como HTML. */}
      <p className="canal-valor">{canal.original}</p>
      {canal.rotulo && canal.estado === 'RECONHECIDO' && <p className="canal-rotulo">{canal.rotulo}</p>}
      <p className="canal-explicacao">{canal.explicacao}</p>
      {canal.parecido_com.length > 0 && (
        <p className="canal-parecido">
          Parecido com o oficial: <strong>{canal.parecido_com.join(', ')}</strong>
        </p>
      )}
      {canal.revogado_em && <p className="canal-explicacao">Desativado em {dataCurta(canal.revogado_em)}.</p>}
      {canal.avisos_texto.length > 0 && (
        <ul className="canal-avisos">
          {canal.avisos_texto.map((aviso) => (
            <li key={aviso}>{aviso}</li>
          ))}
        </ul>
      )}
    </li>
  )
}

function ListaIndicios({ indicios }: { indicios: Indicios }) {
  const linhas = [
    { nome: 'Análise principal', item: indicios.analise_principal },
    { nome: 'Segunda opinião', item: indicios.segunda_opiniao },
    { nome: 'Análise do link (sinal auxiliar)', item: indicios.analise_link },
  ].filter((linha) => linha.item)

  return (
    <section className="bloco">
      <h3>Análises da mensagem</h3>
      <ul className="indicios">
        {linhas.map(({ nome, item }) => (
          <li key={nome}>
            <span>{nome}</span>
            <ChipAlerta alerta={item!.alerta} />
          </li>
        ))}
      </ul>
      {indicios.discordancia && <p className="nota">As duas análises de texto discordaram: trate como inconclusivo.</p>}
    </section>
  )
}

const ResultadoConferir = forwardRef<HTMLHeadingElement, { resultado: RespostaConferir; texto: string }>(function ResultadoConferir(
  { resultado, texto },
  tituloRef,
) {
  const { resumo, canais, indicios, registro } = resultado
  const Icone = ICONE_NIVEL[resumo.nivel]

  return (
    <article className="cartao resultado" aria-labelledby="titulo-resultado">
      <p className="sobretitulo">Resultado da conferência</p>
      <div className={`faixa faixa-${resumo.nivel}`}>
        <Icone aria-hidden size={36} className="faixa-icone" />
        <div>
          <h2 id="titulo-resultado" ref={tituloRef} tabIndex={-1}>
            {resumo.titulo}
          </h2>
          <p>{resumo.mensagem}</p>
        </div>
      </div>

      <Mascote fala={resumo.fala_mascote} tamanho="pequeno" humor={HUMOR_DO_NIVEL[resumo.nivel]} />

      <details className="passos" open={resumo.nivel !== 'reconhecido'}>
        <summary>
          O que fazer agora? <ChevronDown aria-hidden size={20} />
        </summary>
        <ol>
          {resumo.proximos_passos.map((passo) => (
            <li key={passo}>{passo}</li>
          ))}
        </ol>
      </details>

      <Denunciar key={JSON.stringify(canais) + texto} nivel={resumo.nivel} canais={canais} texto={texto} />

      {canais.length > 0 && (
        <section className="bloco">
          <h3>Contatos encontrados na mensagem</h3>
          <ul className="canais">
            {canais.map((canal) => (
              <CartaoCanal key={`${canal.tipo}-${canal.valor}`} canal={canal} />
            ))}
          </ul>
        </section>
      )}

      {indicios && <ListaIndicios indicios={indicios} />}

      <details className="tecnico">
        <summary>
          Detalhes técnicos <ChevronDown aria-hidden size={18} />
        </summary>
        <dl>
          <dt>Lista oficial</dt>
          <dd>
            {registro.valido
              ? `versão ${registro.versao}, válida até ${dataCurta(registro.valido_ate)}`
              : `indisponível (${registro.motivo})`}
          </dd>
          {indicios?.analise_principal && (
            <>
              <dt>Análise principal (V2)</dt>
              <dd>
                pontuação {indicios.analise_principal.score.toFixed(3)} · limiar {indicios.analise_principal.limiar.toFixed(3)}
              </dd>
            </>
          )}
          {indicios?.segunda_opiniao && (
            <>
              <dt>Segunda opinião (V3)</dt>
              <dd>
                pontuação {indicios.segunda_opiniao.score.toFixed(3)} · limiar {indicios.segunda_opiniao.limiar.toFixed(3)}
              </dd>
            </>
          )}
          {indicios?.analise_link && (
            <>
              <dt>Análise do link</dt>
              <dd>
                pontuação {indicios.analise_link.score.toFixed(3)} · limiar {indicios.analise_link.limiar.toFixed(3)}
              </dd>
            </>
          )}
          {indicios && (
            <>
              <dt>Modelos</dt>
              <dd>versão {indicios.versao_modelo}. {indicios.observacao}</dd>
            </>
          )}
        </dl>
      </details>

      <p className="rodape-resultado">
        Protótipo com dados fictícios. Um alerta não prova golpe, e a ausência de alerta não prova segurança.
      </p>
    </article>
  )
})

export default ResultadoConferir
