import { useEffect, useRef, useState } from 'react'
import Navegacao, { type AbaPainel, type Pagina } from './componentes/Navegacao'
import AntesDeAssinar from './paginas/AntesDeAssinar'
import Avisos from './paginas/Avisos'
import CanaisOficiais from './paginas/CanaisOficiais'
import Inicio from './paginas/Inicio'
import Painel from './paginas/Painel'
import Sobre from './paginas/Sobre'

// Navegação por hash (#/canais, #/avisos/3, #/painel/golpes): funciona como site estático na Vercel.
type Rota =
  | { pagina: Exclude<Pagina, 'avisos'> }
  | { pagina: 'avisos'; id: number | null }
  | { pagina: 'painel'; aba: AbaPainel }

const ABAS: AbaPainel[] = ['denuncias', 'golpes', 'canais', 'avisos', 'equipe']

function rotaDoHash(): Rota {
  const [primeiro = '', segundo = ''] = window.location.hash.replace(/^#\/?/, '').split('/')
  if (primeiro === 'canais' || primeiro === 'sobre' || primeiro === 'assinar') return { pagina: primeiro }
  if (primeiro === 'avisos') return { pagina: 'avisos', id: /^\d+$/.test(segundo) ? Number(segundo) : null }
  if (primeiro === 'painel') {
    return { pagina: 'painel', aba: (ABAS as string[]).includes(segundo) ? (segundo as AbaPainel) : 'denuncias' }
  }
  return { pagina: 'inicio' }
}

export default function App() {
  const [rota, setRota] = useState<Rota>(rotaDoHash)
  const principal = useRef<HTMLElement>(null)

  useEffect(() => {
    const aoMudar = () => {
      setRota(rotaDoHash())
      window.scrollTo({ top: 0 })
    }
    window.addEventListener('hashchange', aoMudar)
    return () => window.removeEventListener('hashchange', aoMudar)
  }, [])

  const noPainel = rota.pagina === 'painel'
  return (
    <div className="layout">
      <button type="button" className="pular" onClick={() => principal.current?.focus()}>
        Ir para o conteúdo
      </button>
      <Navegacao painel={noPainel} atual={rota.pagina === 'painel' ? rota.aba : rota.pagina} />
      <main ref={principal} tabIndex={-1} className="principal">
        {rota.pagina === 'inicio' && <Inicio />}
        {rota.pagina === 'canais' && <CanaisOficiais />}
        {rota.pagina === 'assinar' && <AntesDeAssinar />}
        {rota.pagina === 'avisos' && <Avisos id={rota.id} />}
        {rota.pagina === 'sobre' && <Sobre />}
        {rota.pagina === 'painel' && <Painel aba={rota.aba} />}
      </main>
    </div>
  )
}
