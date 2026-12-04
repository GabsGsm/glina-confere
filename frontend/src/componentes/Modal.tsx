import { X } from 'lucide-react'
import { type ReactNode, useEffect, useRef } from 'react'

interface Props {
  titulo: string
  aberto: boolean
  aoFechar: () => void
  children: ReactNode
  largo?: boolean
}

/** Janela sobre a página usando <dialog>: Esc fecha, foco fica preso dentro, leitor de tela entende. */
export default function Modal({ titulo, aberto, aoFechar, children, largo = false }: Props) {
  const ref = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    const dialogo = ref.current
    if (!dialogo) return
    if (aberto && !dialogo.open) dialogo.showModal()
    if (!aberto && dialogo.open) dialogo.close()
  }, [aberto])

  return (
    <dialog
      ref={ref}
      className={largo ? 'modal modal-largo' : 'modal'}
      onClose={aoFechar}
      onClick={(e) => {
        if (e.target === ref.current) aoFechar() // clique fora do conteúdo
      }}
      aria-label={titulo}
    >
      {aberto && (
        <div className="modal-conteudo">
          <div className="modal-topo">
            <h2>{titulo}</h2>
            <button type="button" className="botao-icone" onClick={aoFechar} aria-label="Fechar">
              <X aria-hidden size={22} />
            </button>
          </div>
          {children}
        </div>
      )}
    </dialog>
  )
}
