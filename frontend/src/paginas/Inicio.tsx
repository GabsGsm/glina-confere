import { useEffect, useRef, useState } from 'react'
import { conferir, ErroApi } from '../api/cliente'
import type { RespostaConferir } from '../api/tipos'
import FormularioConferir from '../componentes/FormularioConferir'
import Mascote from '../componentes/Mascote'
import ResultadoConferir from '../componentes/ResultadoConferir'
import { SLOGAN } from '../config'

export default function Inicio() {
  const [carregando, setCarregando] = useState(false)
  const [erro, setErro] = useState<string | null>(null)
  const [resultado, setResultado] = useState<RespostaConferir | null>(null)
  const [textoConferido, setTextoConferido] = useState('')
  const tituloResultado = useRef<HTMLHeadingElement>(null)

  // Leva o foco (e a leitura de tela) para o resultado assim que ele chega.
  useEffect(() => {
    if (resultado) tituloResultado.current?.focus()
  }, [resultado])

  async function aoConferir(texto: string, link: string) {
    setCarregando(true)
    setErro(null)
    try {
      setResultado(await conferir(texto, link))
      setTextoConferido(texto)
    } catch (e) {
      setResultado(null)
      setErro(e instanceof ErroApi ? e.message : 'Algo deu errado. Tente de novo.')
    } finally {
      setCarregando(false)
    }
  }

  return (
    <div className="pagina-inicio">
      <section className="heroi">
        <div>
          <p className="slogan">{SLOGAN}</p>
          <h1>Antes de clicar, confere!</h1>
          <p className="heroi-texto">
            Recebeu uma mensagem, link ou contato em nome da Glina? Cole aqui. A gente confere na lista oficial
            assinada e procura sinais comuns de golpe.
          </p>
        </div>
        <Mascote humor="alegre" fala="Oi! Me mostra o que chegou pra você." />
      </section>

      <div className="colunas">
        <FormularioConferir carregando={carregando} aoConferir={aoConferir} />
        <div aria-live="polite" className="coluna-resultado">
          {erro && (
            <p className="cartao erro" role="alert">
              {erro}
            </p>
          )}
          {resultado && <ResultadoConferir ref={tituloResultado} resultado={resultado} texto={textoConferido} />}
          {!resultado && !erro && (
            <div className="cartao vazio">
              <p>O resultado aparece aqui.</p>
              <p className="nota">Dica: entre sempre pelo endereço que você já tem salvo, nunca por um link recebido.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
