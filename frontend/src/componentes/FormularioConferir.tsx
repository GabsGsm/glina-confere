import { ChevronDown, Link2, LoaderCircle, MessageSquareText, Search } from 'lucide-react'
import { type FormEvent, useState } from 'react'
import { EXEMPLOS } from '../config'

interface Props {
  carregando: boolean
  aoConferir: (texto: string, link: string) => void
}

export default function FormularioConferir({ carregando, aoConferir }: Props) {
  const [texto, setTexto] = useState('')
  const [link, setLink] = useState('')
  const vazio = !texto.trim() && !link.trim()

  function enviar(evento: FormEvent) {
    evento.preventDefault()
    if (!vazio) aoConferir(texto.trim(), link.trim())
  }

  return (
    <form className="cartao formulario" onSubmit={enviar}>
      <label htmlFor="campo-texto" className="rotulo">
        <MessageSquareText aria-hidden size={20} />
        Mensagem que você recebeu
      </label>
      <textarea
        id="campo-texto"
        value={texto}
        onChange={(e) => setTexto(e.target.value)}
        placeholder="Cole aqui a mensagem do WhatsApp, SMS ou e-mail…"
        rows={5}
        maxLength={10000}
      />

      <label htmlFor="campo-link" className="rotulo">
        <Link2 aria-hidden size={20} />
        Link, telefone ou e-mail <span className="opcional">(opcional)</span>
      </label>
      <input
        id="campo-link"
        value={link}
        onChange={(e) => setLink(e.target.value)}
        placeholder="Ex.: glina.example/extrato"
        maxLength={2000}
        autoComplete="off"
        inputMode="url"
      />

      <button type="submit" className="botao-principal" disabled={vazio || carregando}>
        {carregando ? <LoaderCircle aria-hidden size={22} className="girando" /> : <Search aria-hidden size={22} />}
        {carregando ? 'Conferindo…' : 'Conferir agora'}
      </button>

      <p className="aviso-privacidade">Não guardamos o que você cola. Nunca cole senhas ou códigos recebidos por SMS.</p>

      <details className="ajuda">
        <summary>
          Como copiar a mensagem? <ChevronDown aria-hidden size={18} />
        </summary>
        <ul>
          <li><strong>WhatsApp:</strong> toque e segure a mensagem, escolha Copiar e cole no campo acima.</li>
          <li><strong>SMS:</strong> toque e segure o texto até aparecer Copiar.</li>
          <li><strong>E-mail:</strong> selecione o texto e o endereço de quem enviou e copie.</li>
          <li><strong>Link:</strong> não abra. Toque e segure sobre ele e escolha Copiar link.</li>
        </ul>
      </details>

      <div className="exemplos">
        <span>Exemplos para testar:</span>
        {EXEMPLOS.map((exemplo) => (
          <button
            key={exemplo.nome}
            type="button"
            className="botao-exemplo"
            onClick={() => {
              setTexto(exemplo.texto)
              setLink(exemplo.link)
            }}
          >
            {exemplo.nome}
          </button>
        ))}
      </div>
    </form>
  )
}
