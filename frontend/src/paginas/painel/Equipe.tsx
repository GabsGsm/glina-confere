import { KeyRound, LoaderCircle, UserPlus } from 'lucide-react'
import { type FormEvent, useCallback, useEffect, useState } from 'react'
import { criarUsuario, editarUsuario, listarUsuarios } from '../../api/cliente'
import type { Papel, Usuario } from '../../api/tipos'
import { DicaLina, dataHora, type Sessao } from './comum'

const PAPEL: Record<Papel, string> = { admin: 'Administrador', analista: 'Analista' }

function NovaSenha({ aoSalvar }: { aoSalvar: (senha: string) => Promise<void> }) {
  const [aberto, setAberto] = useState(false)
  const [senha, setSenha] = useState('')
  if (!aberto)
    return (
      <button type="button" className="botao-secundario" onClick={() => setAberto(true)}>
        <KeyRound aria-hidden size={16} /> Nova senha
      </button>
    )
  return (
    <form
      className="nova-senha"
      onSubmit={async (e) => {
        e.preventDefault()
        await aoSalvar(senha)
        setSenha('')
        setAberto(false)
      }}
    >
      <input type="password" value={senha} onChange={(e) => setSenha(e.target.value)} placeholder="12+ caracteres" autoComplete="new-password" />
      <button type="submit" className="botao-secundario" disabled={senha.length < 12}>
        Salvar
      </button>
    </form>
  )
}

export default function Equipe({ sessao }: { sessao: Sessao }) {
  const [usuarios, setUsuarios] = useState<Usuario[]>([])
  const [erro, setErro] = useState<string | null>(null)
  const [ok, setOk] = useState<string | null>(null)
  const [nome, setNome] = useState('')
  const [login, setLogin] = useState('')
  const [senha, setSenha] = useState('')
  const [papel, setPapel] = useState<Papel>('analista')
  const [salvando, setSalvando] = useState(false)
  const admin = sessao.usuario.papel === 'admin'

  const carregar = useCallback(async () => {
    if (!admin) return
    try {
      setUsuarios((await listarUsuarios(sessao.token)).usuarios)
    } catch (e) {
      setErro(sessao.falha(e, 'Não foi possível carregar a equipe.'))
    }
  }, [sessao, admin])

  useEffect(() => {
    void carregar()
  }, [carregar])

  async function mudar(u: Usuario, campos: { papel?: Papel; ativo?: boolean; senha?: string }, mensagem: string) {
    setErro(null)
    setOk(null)
    try {
      await editarUsuario(sessao.token, u.id, campos)
      setOk(mensagem)
      await carregar()
    } catch (e) {
      setErro(sessao.falha(e, 'Não foi possível alterar o usuário.'))
    }
  }

  async function criar(evento: FormEvent) {
    evento.preventDefault()
    setSalvando(true)
    setErro(null)
    setOk(null)
    try {
      const novo = await criarUsuario(sessao.token, { nome: nome.trim(), login: login.trim().toLowerCase(), senha, papel })
      setOk(`${novo.nome} pode entrar com o usuário "${novo.login}". Passe a senha por mensagem privada.`)
      setNome('')
      setLogin('')
      setSenha('')
      setPapel('analista')
      await carregar()
    } catch (e) {
      setErro(sessao.falha(e, 'Não foi possível criar o usuário.'))
    } finally {
      setSalvando(false)
    }
  }

  if (!admin) {
    return (
      <>
        <h1>Equipe</h1>
        <DicaLina humor="duvida" texto={`Você entrou como ${sessao.usuario.nome} (analista). Só administradores cadastram pessoas; peça a um deles se precisar trocar sua senha.`} />
      </>
    )
  }

  return (
    <>
      <h1>Equipe</h1>
      <DicaLina texto="Cada pessoa com seu usuário: assim o histórico das denúncias mostra quem fez o quê. Para tirar o acesso de alguém, desative (o histórico continua)." />

      <form className="cartao formulario" onSubmit={criar}>
        <h2>Cadastrar pessoa</h2>
        <div className="grade-campos">
          <label>
            <span className="rotulo">Nome</span>
            <input value={nome} onChange={(e) => setNome(e.target.value)} maxLength={80} placeholder="Nome e sobrenome" />
          </label>
          <label>
            <span className="rotulo">Usuário</span>
            <input value={login} onChange={(e) => setLogin(e.target.value)} maxLength={40} placeholder="nome.sobrenome" autoCapitalize="none" />
          </label>
          <label>
            <span className="rotulo">Senha inicial</span>
            <input type="password" value={senha} onChange={(e) => setSenha(e.target.value)} placeholder="12+ caracteres" autoComplete="new-password" />
          </label>
          <label>
            <span className="rotulo">Papel</span>
            <select value={papel} onChange={(e) => setPapel(e.target.value as Papel)}>
              <option value="analista">Analista: atende denúncias, revoga, publica avisos</option>
              <option value="admin">Administrador: também cuida da equipe</option>
            </select>
          </label>
        </div>
        {erro && <p className="erro-inline">{erro}</p>}
        {ok && <p className="ok-inline">{ok}</p>}
        <button type="submit" className="botao-principal" disabled={nome.trim().length < 2 || login.trim().length < 3 || senha.length < 12 || salvando}>
          {salvando ? <LoaderCircle aria-hidden size={18} className="girando" /> : <UserPlus aria-hidden size={18} />} Cadastrar
        </button>
      </form>

      <ul className="lista-denuncias">
        {usuarios.map((u) => (
          <li key={u.id} className={`cartao usuario${u.ativo ? '' : ' usuario-inativo'}`}>
            <div className="denuncia-topo">
              <strong>{u.nome}</strong>
              <span className="nota">@{u.login}</span>
              <span className={`chip ${u.papel === 'admin' ? 'chip-reconhecido' : 'chip-inconclusivo'}`}>{PAPEL[u.papel]}</span>
              {!u.ativo && <span className="chip chip-alerta">Desativado</span>}
              {u.id === sessao.usuario.id && <span className="nota">(você)</span>}
            </div>
            <p className="nota">Desde {dataHora(u.criado_em)}</p>
            <div className="painel-botoes">
              <button
                type="button"
                className="botao-secundario"
                onClick={() => void mudar(u, { papel: u.papel === 'admin' ? 'analista' : 'admin' }, `Papel de ${u.nome} alterado.`)}
              >
                Tornar {u.papel === 'admin' ? 'analista' : 'administrador'}
              </button>
              <button
                type="button"
                className="botao-secundario"
                onClick={() => void mudar(u, { ativo: !u.ativo }, u.ativo ? `${u.nome} desativado.` : `${u.nome} reativado.`)}
              >
                {u.ativo ? 'Desativar' : 'Reativar'}
              </button>
              <NovaSenha aoSalvar={(nova) => mudar(u, { senha: nova }, `Senha de ${u.nome} trocada.`)} />
            </div>
          </li>
        ))}
      </ul>
    </>
  )
}
