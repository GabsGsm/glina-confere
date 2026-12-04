import { ArrowLeft, LoaderCircle, Megaphone } from 'lucide-react'
import { useEffect, useState } from 'react'
import { ErroApi, lerAviso, listarAvisos } from '../api/cliente'
import type { Aviso, AvisoResumido } from '../api/tipos'
import Mascote from '../componentes/Mascote'

const data = (iso: string) => new Date(iso).toLocaleDateString('pt-BR', { day: '2-digit', month: 'long', year: 'numeric' })

/** Texto simples em parágrafos (linha em branco separa). Nada de HTML: o aviso é só texto. */
export function Paragrafos({ texto }: { texto: string }) {
  return (
    <>
      {texto.split(/\n\s*\n/).map((paragrafo, i) => (
        <p key={i} className="aviso-paragrafo">
          {paragrafo.trim()}
        </p>
      ))}
    </>
  )
}

function AvisoCompleto({ id }: { id: number }) {
  const [aviso, setAviso] = useState<Omit<Aviso, 'publicado'> | null>(null)
  const [erro, setErro] = useState<string | null>(null)

  useEffect(() => {
    lerAviso(id)
      .then(setAviso)
      .catch((e) => setErro(e instanceof ErroApi ? e.message : 'Não foi possível abrir o aviso.'))
  }, [id])

  return (
    <article className="pagina-avisos">
      <a href="#/avisos" className="link-voltar">
        <ArrowLeft aria-hidden size={18} /> Todos os avisos
      </a>
      {erro && <p className="cartao erro">{erro}</p>}
      {!aviso && !erro && <LoaderCircle aria-label="Carregando" className="girando" />}
      {aviso && (
        <div className="cartao aviso-completo">
          <p className="nota">
            {data(aviso.criado_em)} · {aviso.autor}
          </p>
          <h1>{aviso.titulo}</h1>
          <Paragrafos texto={aviso.corpo} />
        </div>
      )}
    </article>
  )
}

export default function Avisos({ id }: { id: number | null }) {
  const [avisos, setAvisos] = useState<AvisoResumido[] | null>(null)
  const [erro, setErro] = useState<string | null>(null)

  useEffect(() => {
    if (id !== null) return
    listarAvisos()
      .then((r) => setAvisos(r.avisos))
      .catch((e) => setErro(e instanceof ErroApi ? e.message : 'Não foi possível carregar os avisos.'))
  }, [id])

  if (id !== null) return <AvisoCompleto id={id} />

  return (
    <section className="pagina-avisos">
      <h1>Avisos da Glina</h1>
      <p className="heroi-texto">
        Golpes em circulação e mudanças nos canais oficiais, publicados pela equipe da Glina. Se um aviso citar um link ou
        número, não use: confira sempre na aba Canais oficiais.
      </p>
      {erro && <p className="cartao erro">{erro}</p>}
      {avisos === null && !erro && <LoaderCircle aria-label="Carregando" className="girando" />}
      {avisos?.length === 0 && <Mascote tamanho="pequeno" humor="alegre" fala="Nenhum aviso por enquanto. Boa notícia!" />}
      <ul className="lista-avisos">
        {avisos?.map((a) => (
          <li key={a.id}>
            <a href={`#/avisos/${a.id}`} className="cartao aviso-item">
              <Megaphone aria-hidden size={24} />
              <span>
                <span className="nota">{data(a.criado_em)}</span>
                <strong className="aviso-titulo">{a.titulo}</strong>
                <span className="aviso-resumo">
                  {a.resumo}
                  {a.resumo.length >= 220 ? '…' : ''}
                </span>
              </span>
            </a>
          </li>
        ))}
      </ul>
    </section>
  )
}
