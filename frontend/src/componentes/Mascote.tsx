import { type Humor, MASCOTE } from '../config'

interface Props {
  fala?: string
  tamanho?: 'grande' | 'pequeno'
  humor?: Humor
}

export default function Mascote({ fala, tamanho = 'grande', humor = 'neutro' }: Props) {
  return (
    <div className={`mascote mascote-${tamanho}`}>
      {fala && (
        <p className="balao" role="note">
          {fala}
        </p>
      )}
      <img src={MASCOTE.imagens[humor]} alt={MASCOTE.descricoes[humor]} width={154} height={200} />
    </div>
  )
}
