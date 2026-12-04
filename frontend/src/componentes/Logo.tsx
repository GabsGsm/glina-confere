import { NOME_APP } from '../config'

// Marca em texto (glina + confere) até a Vitoria enviar o logo em SVG.
export default function Logo({ claro }: { claro: boolean }) {
  return (
    <a href="#/" className={`logo ${claro ? 'logo-claro' : ''}`} aria-label={`${NOME_APP}, página inicial`}>
      <span className="logo-glina">glina</span>
      <span className="logo-confere">confere</span>
    </a>
  )
}
