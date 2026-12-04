import { useEffect, useRef, useState } from 'react'
import Navegacao, { type Pagina } from './componentes/Navegacao'
import CanaisOficiais from './paginas/CanaisOficiais'
import Inicio from './paginas/Inicio'
import Sobre from './paginas/Sobre'

// Navegação por hash (#/canais, #/sobre): funciona como site estático na Vercel, sem configurar rotas.
function paginaDoHash(): Pagina {
  const rota = window.location.hash.replace(/^#\/?/, '')
  return rota === 'canais' || rota === 'sobre' ? rota : 'inicio'
}

export default function App() {
  const [pagina, setPagina] = useState<Pagina>(paginaDoHash)
  const principal = useRef<HTMLElement>(null)

  useEffect(() => {
    const aoMudar = () => {
      setPagina(paginaDoHash())
      window.scrollTo({ top: 0 })
    }
    window.addEventListener('hashchange', aoMudar)
    return () => window.removeEventListener('hashchange', aoMudar)
  }, [])

  return (
    <div className="layout">
      <button type="button" className="pular" onClick={() => principal.current?.focus()}>
        Ir para o conteúdo
      </button>
      <Navegacao atual={pagina} />
      <main ref={principal} tabIndex={-1} className="principal">
        {pagina === 'inicio' && <Inicio />}
        {pagina === 'canais' && <CanaisOficiais />}
        {pagina === 'sobre' && <Sobre />}
      </main>
    </div>
  )
}
