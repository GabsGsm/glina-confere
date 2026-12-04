import { ArrowLeft, FileSignature, House, Inbox, Info, Layers, Megaphone, ShieldCheck, Users } from 'lucide-react'
import Logo from './Logo'

export type Pagina = 'inicio' | 'canais' | 'assinar' | 'avisos' | 'sobre'
export type AbaPainel = 'denuncias' | 'golpes' | 'canais' | 'avisos' | 'equipe'

type Item = { chave: string; href: string; rotulo: string; curto?: string; Icone: typeof House }

const SITE: Item[] = [
  { chave: 'inicio', href: '#/', rotulo: 'Início', Icone: House },
  { chave: 'canais', href: '#/canais', rotulo: 'Canais oficiais', curto: 'Canais', Icone: ShieldCheck },
  { chave: 'assinar', href: '#/assinar', rotulo: 'Antes de assinar', curto: 'Assinar', Icone: FileSignature },
  { chave: 'avisos', href: '#/avisos', rotulo: 'Avisos', Icone: Megaphone },
  { chave: 'sobre', href: '#/sobre', rotulo: 'Sobre', Icone: Info },
]

const PAINEL: Item[] = [
  { chave: 'denuncias', href: '#/painel', rotulo: 'Denúncias', Icone: Inbox },
  { chave: 'golpes', href: '#/painel/golpes', rotulo: 'Golpes', Icone: Layers },
  { chave: 'canais', href: '#/painel/canais', rotulo: 'Canais', Icone: ShieldCheck },
  { chave: 'avisos', href: '#/painel/avisos', rotulo: 'Avisos', Icone: Megaphone },
  { chave: 'equipe', href: '#/painel/equipe', rotulo: 'Equipe', Icone: Users },
  { chave: 'site', href: '#/', rotulo: 'Site', Icone: ArrowLeft },
]

interface Props {
  atual: string
  painel?: boolean
}

export default function Navegacao({ atual, painel = false }: Props) {
  const itens = painel ? PAINEL : SITE
  return (
    <>
      {/* Celular: marca no topo e abas fixas embaixo. Computador: barra lateral. */}
      <header className="topo-celular">
        <Logo claro={false} />
        {painel && <span className="selo-painel">Painel da equipe</span>}
      </header>
      <nav className={painel ? 'navegacao navegacao-painel' : 'navegacao'} aria-label={painel ? 'Painel da equipe' : 'Seções'}>
        <div className="navegacao-logo">
          <Logo claro />
          {painel && <span className="selo-painel">Painel da equipe</span>}
        </div>
        <ul>
          {itens.map(({ chave, href, rotulo, curto, Icone }) => (
            <li key={chave} className={chave === 'site' ? 'item-voltar' : undefined}>
              <a href={href} className={atual === chave ? 'ativo' : undefined} aria-current={atual === chave ? 'page' : undefined}>
                <Icone aria-hidden size={22} />
                {curto ? (
                  <>
                    <span className="rotulo-longo">{rotulo}</span>
                    <span className="rotulo-curto">{curto}</span>
                  </>
                ) : (
                  <span>{chave === 'site' ? 'Voltar ao site' : rotulo}</span>
                )}
              </a>
            </li>
          ))}
        </ul>
      </nav>
    </>
  )
}
