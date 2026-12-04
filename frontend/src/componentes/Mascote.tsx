import { MASCOTE } from '../config'

interface Props {
  fala?: string
  tamanho?: 'grande' | 'pequeno'
}

export default function Mascote({ fala, tamanho = 'grande' }: Props) {
  return (
    <div className={`mascote mascote-${tamanho}`}>
      {fala && (
        <p className="balao" role="note">
          {fala}
        </p>
      )}
      <img src={MASCOTE.imagem} alt={MASCOTE.descricao} width={154} height={180} />
    </div>
  )
}
