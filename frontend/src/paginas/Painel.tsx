import { LoaderCircle, LogOut } from 'lucide-react'
import { type FormEvent, useCallback, useEffect, useMemo, useState } from 'react'
import { entrarPainel, ErroApi, quemSouEu } from '../api/cliente'
import type { Usuario } from '../api/tipos'
import type { AbaPainel } from '../componentes/Navegacao'
import AvisosEquipe from './painel/AvisosEquipe'
import Canais from './painel/Canais'
import Denuncias from './painel/Denuncias'
import Equipe from './painel/Equipe'
import Golpes from './painel/Golpes'
import { DicaLina, criarFalha, type Sessao } from './painel/comum'

const CHAVE_TOKEN = 'glina_painel_token'

function lerToken() {
  try {
    return sessionStorage.getItem(CHAVE_TOKEN)
  } catch {
    return null
  }
}

function gravarToken(token: string | null) {
  try {
    if (token) sessionStorage.setItem(CHAVE_TOKEN, token)
    else sessionStorage.removeItem(CHAVE_TOKEN)
  } catch {
    // navegador sem sessionStorage: a sessão dura só enquanto a página estiver aberta
  }
}

function Login({ aoEntrar }: { aoEntrar: (token: string, usuario: Usuario) => void }) {
  const [login, setLogin] = useState('')
  const [senha, setSenha] = useState('')
  const [erro, setErro] = useState<string | null>(null)
  const [carregando, setCarregando] = useState(false)

  async function enviar(evento: FormEvent) {
    evento.preventDefault()
    setCarregando(true)
    setErro(null)
    try {
      const resposta = await entrarPainel(login.trim(), senha)
      aoEntrar(resposta.token, resposta.usuario)
    } catch (e) {
      setErro(e instanceof ErroApi ? e.message : 'Não foi possível entrar.')
    } finally {
      setCarregando(false)
    }
  }

  return (
    <form className="cartao login" onSubmit={enviar}>
      <h1>Área da equipe</h1>
      <p className="nota">Acesso restrito à equipe da Glina que atende denúncias.</p>
      <label htmlFor="login-painel" className="rotulo">
        Usuário
      </label>
      <input
        id="login-painel"
        value={login}
        onChange={(e) => setLogin(e.target.value)}
        autoComplete="username"
        autoCapitalize="none"
        placeholder="admin no primeiro acesso"
      />
      <label htmlFor="senha-painel" className="rotulo">
        Senha
      </label>
      <input id="senha-painel" type="password" value={senha} onChange={(e) => setSenha(e.target.value)} autoComplete="current-password" />
      {erro && <p className="erro-inline">{erro}</p>}
      <button type="submit" className="botao-principal" disabled={!senha || carregando}>
        {carregando ? <LoaderCircle aria-hidden size={20} className="girando" /> : 'Entrar'}
      </button>
      <p className="nota">
        Primeiro acesso: usuário <strong>admin</strong> com a senha da equipe. Depois, cadastre cada pessoa na aba Equipe.
      </p>
    </form>
  )
}

export default function Painel({ aba }: { aba: AbaPainel }) {
  const [token, setToken] = useState<string | null>(lerToken)
  const [usuario, setUsuario] = useState<Usuario | null>(null)
  const [aviso, setAviso] = useState<string | null>(null)

  const sair = useCallback((mensagem?: string) => {
    gravarToken(null)
    setToken(null)
    setUsuario(null)
    setAviso(mensagem ?? null)
  }, [])

  // Sessão guardada de antes: confere se ainda vale e quem é.
  useEffect(() => {
    if (!token || usuario) return
    quemSouEu(token)
      .then(setUsuario)
      .catch(() => sair('Sua sessão terminou. Entre de novo.'))
  }, [token, usuario, sair])

  const sessao = useMemo<Sessao | null>(
    () => (token && usuario ? { token, usuario, falha: criarFalha(sair) } : null),
    [token, usuario, sair],
  )

  if (!token) {
    return (
      <div className="pagina-painel">
        {aviso && <p className="cartao erro">{aviso}</p>}
        <Login
          aoEntrar={(novo, quem) => {
            gravarToken(novo)
            setToken(novo)
            setUsuario(quem)
            setAviso(null)
          }}
        />
      </div>
    )
  }

  if (!sessao) return <LoaderCircle aria-label="Carregando" className="girando" />

  return (
    <div className="pagina-painel">
      <div className="painel-usuario">
        <span>
          Olá, <strong>{sessao.usuario.nome}</strong> <span className="nota">({sessao.usuario.papel === 'admin' ? 'administrador' : 'analista'})</span>
        </span>
        <button type="button" className="botao-secundario" onClick={() => sair()}>
          <LogOut aria-hidden size={18} /> Sair
        </button>
      </div>
      {sessao.usuario.login === 'admin' && aba === 'denuncias' && (
        <DicaLina texto="Você está no usuário inicial (admin). Cadastre cada pessoa da equipe na aba Equipe para o histórico mostrar quem fez o quê." />
      )}
      {aba === 'denuncias' && <Denuncias sessao={sessao} />}
      {aba === 'golpes' && <Golpes sessao={sessao} />}
      {aba === 'canais' && <Canais sessao={sessao} />}
      {aba === 'avisos' && <AvisosEquipe sessao={sessao} />}
      {aba === 'equipe' && <Equipe sessao={sessao} />}
    </div>
  )
}
