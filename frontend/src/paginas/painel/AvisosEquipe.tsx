import { ExternalLink, LoaderCircle, Pencil } from 'lucide-react'
import { type FormEvent, useCallback, useEffect, useState } from 'react'
import { avisosPainel, criarAviso, editarAviso } from '../../api/cliente'
import type { Aviso } from '../../api/tipos'
import { DicaLina, dataHora, type Sessao } from './comum'

export default function AvisosEquipe({ sessao }: { sessao: Sessao }) {
  const [avisos, setAvisos] = useState<Aviso[]>([])
  const [erro, setErro] = useState<string | null>(null)
  const [editando, setEditando] = useState<Aviso | null>(null)
  const [titulo, setTitulo] = useState('')
  const [corpo, setCorpo] = useState('')
  const [publicar, setPublicar] = useState(true)
  const [salvando, setSalvando] = useState(false)

  const carregar = useCallback(async () => {
    try {
      setAvisos((await avisosPainel(sessao.token)).avisos)
      setErro(null)
    } catch (e) {
      setErro(sessao.falha(e, 'Não foi possível carregar os avisos.'))
    }
  }, [sessao])

  useEffect(() => {
    void carregar()
  }, [carregar])

  function limpar() {
    setEditando(null)
    setTitulo('')
    setCorpo('')
    setPublicar(true)
  }

  function editar(aviso: Aviso) {
    setEditando(aviso)
    setTitulo(aviso.titulo)
    setCorpo(aviso.corpo)
    setPublicar(aviso.publicado)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  async function salvar(evento: FormEvent) {
    evento.preventDefault()
    setSalvando(true)
    try {
      const campos = { titulo: titulo.trim(), corpo: corpo.trim(), publicado: publicar }
      if (editando) await editarAviso(sessao.token, editando.id, campos)
      else await criarAviso(sessao.token, campos)
      limpar()
      await carregar()
    } catch (e) {
      setErro(sessao.falha(e, 'Não foi possível salvar o aviso.'))
    } finally {
      setSalvando(false)
    }
  }

  async function alternar(aviso: Aviso) {
    try {
      await editarAviso(sessao.token, aviso.id, { publicado: !aviso.publicado })
      await carregar()
    } catch (e) {
      setErro(sessao.falha(e, 'Não foi possível mudar o aviso.'))
    }
  }

  return (
    <>
      <div className="painel-topo">
        <h1>Avisos aos investidores</h1>
        <a className="botao-secundario" href="#/avisos" target="_blank" rel="noreferrer">
          <ExternalLink aria-hidden size={18} /> Ver página pública
        </a>
      </div>
      <DicaLina texto="Escreva como se fosse para a sua avó: o que está acontecendo, o que NÃO fazer e onde conferir. Nunca coloque o link do golpista clicável, só o endereço escrito." />

      <form className="cartao formulario" onSubmit={salvar}>
        <h2>{editando ? 'Editar aviso' : 'Novo aviso'}</h2>
        <label htmlFor="aviso-titulo" className="rotulo">
          Título
        </label>
        <input id="aviso-titulo" value={titulo} onChange={(e) => setTitulo(e.target.value)} maxLength={120} placeholder="Golpe com link parecido com o da Glina" />
        <label htmlFor="aviso-corpo" className="rotulo">
          Texto <span className="opcional">(deixe uma linha em branco entre parágrafos)</span>
        </label>
        <textarea id="aviso-corpo" value={corpo} onChange={(e) => setCorpo(e.target.value)} rows={7} maxLength={5000} />
        <label className="consentimento">
          <input type="checkbox" checked={publicar} onChange={(e) => setPublicar(e.target.checked)} />
          <span>Publicar no site agora (desmarcado fica como rascunho)</span>
        </label>
        {erro && <p className="erro-inline">{erro}</p>}
        <div className="painel-botoes">
          <button type="submit" className="botao-principal" disabled={titulo.trim().length < 3 || corpo.trim().length < 3 || salvando}>
            {salvando ? <LoaderCircle aria-hidden size={18} className="girando" /> : editando ? 'Salvar alterações' : 'Criar aviso'}
          </button>
          {editando && (
            <button type="button" className="botao-secundario" onClick={limpar}>
              Cancelar
            </button>
          )}
        </div>
      </form>

      <ul className="lista-denuncias">
        {avisos.map((a) => (
          <li key={a.id} className="cartao">
            <div className="denuncia-topo">
              <strong>{a.titulo}</strong>
              <span className={`chip ${a.publicado ? 'chip-ok' : 'chip-inconclusivo'}`}>{a.publicado ? 'Publicado' : 'Rascunho'}</span>
            </div>
            <p className="nota">
              {dataHora(a.criado_em)} · {a.autor}
              {a.atualizado_em !== a.criado_em && ` · editado em ${dataHora(a.atualizado_em)}`}
            </p>
            <p className="aviso-resumo">{a.corpo.slice(0, 240)}{a.corpo.length > 240 ? '…' : ''}</p>
            <div className="painel-botoes">
              <button type="button" className="botao-secundario" onClick={() => editar(a)}>
                <Pencil aria-hidden size={16} /> Editar
              </button>
              <button type="button" className="botao-secundario" onClick={() => void alternar(a)}>
                {a.publicado ? 'Tirar do ar' : 'Publicar'}
              </button>
            </div>
          </li>
        ))}
        {avisos.length === 0 && <p className="cartao vazio">Nenhum aviso ainda.</p>}
      </ul>
    </>
  )
}
