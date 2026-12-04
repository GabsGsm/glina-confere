import { NOME_APP } from '../config'

// Logo da Vitoria (docs/marca/logo-glina-confere-original.svg), exportado em WebP leve para a web.
export default function Logo(_props: { claro?: boolean }) {
  return (
    <a href="#/" className="logo" aria-label={`${NOME_APP}, página inicial`}>
      <img src="/logo-glina-confere.webp" alt={NOME_APP} width={640} height={320} />
    </a>
  )
}
