import { RefreshCw } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { listarGolpes } from '../../api/cliente'
import type { GrupoGolpe } from '../../api/tipos'
import { ChipEstado } from '../../componentes/Chip'
import { ModalDenuncia } from './Denuncias'
import { CANAL, DicaLina, NIVEL, TEXTO_STATUS, TIPO, dataHora, type Sessao } from './comum'

export default function Golpes({ sessao }: { sessao: Sessao }) {
  const [golpes, setGolpes] = useState<GrupoGolpe[]>([])
  const [erro, setErro] = useState<string | null>(null)
  const [carregando, setCarregando] = useState(false)
  const [aberta, setAberta] = useState<number | null>(null)
  const [busca, setBusca] = useState('')

  const carregar = useCallback(async () => {
    setCarregando(true)
    try {
      setGolpes((await listarGolpes(sessao.token)).golpes)
      setErro(null)
    } catch (e) {
      setErro(sessao.falha(e, 'Não foi possível carregar os golpes.'))
    } finally {
      setCarregando(false)
    }
  }, [sessao])

  useEffect(() => {
    void carregar()
  }, [carregar])

  const termo = busca.trim().toLowerCase()
  const visiveis = termo ? golpes.filter((g) => g.valor.toLowerCase().includes(termo)) : golpes

  return (
    <>
      <div className="painel-topo">
        <h1>Golpes agrupados</h1>
        <button type="button" className="botao-secundario" onClick={() => void carregar()} disabled={carregando}>
          <RefreshCw aria-hidden size={18} className={carregando ? 'girando' : undefined} /> Atualizar
        </button>
      </div>
      <DicaLina texto="Aqui cada link, telefone, e-mail ou carteira denunciado vira um grupo. Uma denúncia com dois contatos falsos aparece nos dois grupos, e o campo &quot;Aparece junto com&quot; mostra a ligação entre eles." />

      <label className="filtro">
        <span className="rotulo-pequeno">Procurar</span>
        <input value={busca} onChange={(e) => setBusca(e.target.value)} placeholder="Link, telefone, e-mail ou carteira" />
      </label>

      {erro && <p className="cartao erro">{erro}</p>}
      {visiveis.length === 0 && !carregando && <p className="cartao vazio">Nenhum contato denunciado {termo ? 'com esse termo' : 'ainda'}.</p>}

      <ul className="lista-denuncias">
        {visiveis.map((g) => (
          <li key={`${g.tipo}-${g.valor}`} className={`cartao golpe${g.ultima_hora >= 3 ? ' golpe-quente' : ''}`}>
            <div className="denuncia-topo">
              <span className="nota">{TIPO[g.tipo] ?? g.tipo}</span>
              <strong className="grupo-valor">{g.valor}</strong>
              {g.estado && <ChipEstado estado={g.estado} />}
              {g.parecido_com.length > 0 && <span className="nota">imita {g.parecido_com.join(', ')}</span>}
            </div>
            <dl className="golpe-numeros">
              <div>
                <dt>Denúncias</dt>
                <dd>{g.total}</dd>
              </div>
              <div>
                <dt>Na última hora</dt>
                <dd>{g.ultima_hora}</dd>
              </div>
              <div>
                <dt>Em aberto</dt>
                <dd>{g.abertas}</dd>
              </div>
              <div>
                <dt>Primeira / última</dt>
                <dd className="golpe-datas">
                  {dataHora(g.primeira)} / {dataHora(g.ultima)}
                </dd>
              </div>
            </dl>
            <p className="nota">
              Recebido por:{' '}
              {Object.entries(g.canais_recebido)
                .map(([canal, n]) => `${CANAL[canal] ?? canal} (${n})`)
                .join(', ')}
            </p>
            {g.junto_com.length > 0 && (
              <p className="nota">
                Aparece junto com: <span className="grupo-valor">{g.junto_com.join(', ')}</span>
              </p>
            )}
            <details>
              <summary className="rotulo-pequeno">
                {g.denuncias.length === 1 ? 'Ver a denúncia' : `Ver as ${g.denuncias.length} denúncias`}
              </summary>
              <ul className="golpe-denuncias">
                {g.denuncias.map((d) => (
                  <li key={d.id}>
                    <button type="button" className="link-botao" onClick={() => setAberta(d.id)}>
                      {d.protocolo}
                    </button>{' '}
                    <span className="nota">
                      {dataHora(d.criada_em)} · {CANAL[d.canal_recebido] ?? d.canal_recebido} · {NIVEL[d.nivel] ?? d.nivel} ·{' '}
                      {TEXTO_STATUS[d.status]}
                    </span>
                  </li>
                ))}
              </ul>
            </details>
          </li>
        ))}
      </ul>

      <ModalDenuncia sessao={sessao} id={aberta} aoFechar={() => setAberta(null)} />
    </>
  )
}
