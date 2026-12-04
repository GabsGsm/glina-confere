import { House, Info, ShieldCheck } from 'lucide-react'
import Logo from './Logo'

export type Pagina = 'inicio' | 'canais' | 'sobre'

const ITENS: { pagina: Pagina; rotulo: string; Icone: typeof House }[] = [
  { pagina: 'inicio', rotulo: 'Início', Icone: House },
  { pagina: 'canais', rotulo: 'Canais oficiais', Icone: ShieldCheck },
  { pagina: 'sobre', rotulo: 'Sobre', Icone: Info },
]

export default function Navegacao({ atual }: { atual: Pagina }) {
  return (
    <>
      {/* Celular: marca no topo e abas fixas embaixo. Computador: barra lateral. */}
      <header className="topo-celular">
        <Logo claro={false} />
      </header>
      <nav className="navegacao" aria-label="Seções">
        <div className="navegacao-logo">
          <Logo claro />
        </div>
        <ul>
          {ITENS.map(({ pagina, rotulo, Icone }) => (
            <li key={pagina}>
              <a
                href={`#/${pagina === 'inicio' ? '' : pagina}`}
                className={atual === pagina ? 'ativo' : undefined}
                aria-current={atual === pagina ? 'page' : undefined}
              >
                <Icone aria-hidden size={22} />
                <span>{rotulo}</span>
              </a>
            </li>
          ))}
        </ul>
      </nav>
    </>
  )
}
