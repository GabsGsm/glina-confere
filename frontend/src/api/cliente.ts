import type {
  Aviso,
  AvisoResumido,
  CanalVerificado,
  GrupoGolpe,
  Papel,
  RespostaCanaisPainel,
  Revogacao,
  TipoCanal,
  Usuario,
  Denuncia,
  EntradaDenuncia,
  RespostaConferir,
  RespostaDenuncia,
  RespostaRegistro,
  RespostaTransacao,
  ResumoPainel,
  StatusDenuncia,
} from './tipos'

export class ErroApi extends Error {}
/** Sessão do painel vencida ou inválida: a tela volta para o login. */
export class ErroSessao extends ErroApi {}

async function chamar<T>(caminho: string, opcoes?: RequestInit): Promise<T> {
  let resposta: Response
  try {
    resposta = await fetch(caminho, {
      ...opcoes,
      headers: { 'Content-Type': 'application/json', ...opcoes?.headers },
    })
  } catch {
    throw new ErroApi('Não conseguimos falar com o servidor. Confira sua internet e tente de novo.')
  }
  if (resposta.ok) return resposta.json() as Promise<T>

  if (resposta.status === 429) {
    const espera = resposta.headers.get('Retry-After') ?? 'alguns'
    throw new ErroApi(`Muitas consultas seguidas. Aguarde ${espera} segundos e tente de novo.`)
  }
  const corpo = await resposta.json().catch(() => null)
  const detalhe = typeof corpo?.detail === 'string' ? corpo.detail : null
  if (resposta.status === 401) throw new ErroSessao(detalhe ?? 'Sessão expirada. Entre de novo.')
  if (resposta.status === 422) throw new ErroApi(detalhe ?? 'Confira o que foi preenchido e tente de novo.')
  if ((resposta.status === 403 || resposta.status === 404 || resposta.status === 409 || resposta.status === 503) && detalhe)
    throw new ErroApi(detalhe)
  throw new ErroApi('Algo deu errado do nosso lado. Tente de novo em instantes.')
}

export function conferir(texto: string, link: string) {
  return chamar<RespostaConferir>('/api/conferir', {
    method: 'POST',
    body: JSON.stringify({ texto: texto || null, link: link || null }),
  })
}

export function verificar(valor: string) {
  return chamar<CanalVerificado>('/api/verificar', {
    method: 'POST',
    body: JSON.stringify({ valor }),
  })
}

export function buscarRegistro() {
  return chamar<RespostaRegistro>('/api/registro')
}

export function denunciar(entrada: EntradaDenuncia) {
  return chamar<RespostaDenuncia>('/api/denuncias', { method: 'POST', body: JSON.stringify(entrada) })
}

// ---------- Painel da equipe ----------
const autorizacao = (token: string) => ({ Authorization: `Bearer ${token}` })

export function entrarPainel(login: string, senha: string) {
  return chamar<{ token: string; expira_em_segundos: number; usuario: Usuario }>('/api/painel/entrar', {
    method: 'POST',
    body: JSON.stringify({ login: login || 'admin', senha }),
  })
}

export function quemSouEu(token: string) {
  return chamar<Usuario>('/api/painel/eu', { headers: autorizacao(token) })
}

export function detalharDenuncia(token: string, id: number) {
  return chamar<Denuncia>(`/api/painel/denuncias/${id}`, { headers: autorizacao(token) })
}

export function listarGolpes(token: string) {
  return chamar<{ golpes: GrupoGolpe[]; gerado_em: string }>('/api/painel/golpes', { headers: autorizacao(token) })
}

export function canaisPainel(token: string) {
  return chamar<RespostaCanaisPainel>('/api/painel/canais', { headers: autorizacao(token) })
}

export function revogarCanal(token: string, tipo: TipoCanal, valor: string, motivo: string) {
  return chamar<Revogacao>('/api/painel/canais/revogar', {
    method: 'POST',
    headers: autorizacao(token),
    body: JSON.stringify({ tipo, valor, motivo }),
  })
}

export function desfazerRevogacao(token: string, id: number) {
  return chamar<Revogacao>(`/api/painel/revogacoes/${id}/desfazer`, { method: 'POST', headers: autorizacao(token) })
}

export function avisosPainel(token: string) {
  return chamar<{ avisos: Aviso[] }>('/api/painel/avisos', { headers: autorizacao(token) })
}

export function criarAviso(token: string, campos: { titulo: string; corpo: string; publicado: boolean }) {
  return chamar<Aviso>('/api/painel/avisos', { method: 'POST', headers: autorizacao(token), body: JSON.stringify(campos) })
}

export function editarAviso(token: string, id: number, campos: { titulo?: string; corpo?: string; publicado?: boolean }) {
  return chamar<Aviso>(`/api/painel/avisos/${id}`, { method: 'PATCH', headers: autorizacao(token), body: JSON.stringify(campos) })
}

export function listarUsuarios(token: string) {
  return chamar<{ usuarios: Usuario[] }>('/api/painel/usuarios', { headers: autorizacao(token) })
}

export function criarUsuario(token: string, campos: { login: string; nome: string; senha: string; papel: Papel }) {
  return chamar<Usuario>('/api/painel/usuarios', { method: 'POST', headers: autorizacao(token), body: JSON.stringify(campos) })
}

export function editarUsuario(
  token: string,
  id: number,
  campos: { nome?: string; papel?: Papel; ativo?: boolean; senha?: string },
) {
  return chamar<Usuario>(`/api/painel/usuarios/${id}`, { method: 'PATCH', headers: autorizacao(token), body: JSON.stringify(campos) })
}

// ---------- Avisos públicos ----------
export function listarAvisos() {
  return chamar<{ avisos: AvisoResumido[] }>('/api/avisos')
}

export function lerAviso(id: number) {
  return chamar<Omit<Aviso, 'publicado'>>(`/api/avisos/${id}`)
}

export function resumoPainel(token: string) {
  return chamar<ResumoPainel>('/api/painel/resumo', { headers: autorizacao(token) })
}

export function listarDenuncias(token: string, status?: StatusDenuncia) {
  const filtro = status ? `?status=${status}` : ''
  return chamar<{ denuncias: Denuncia[] }>(`/api/painel/denuncias${filtro}`, { headers: autorizacao(token) })
}

export function atualizarDenuncia(
  token: string,
  id: number,
  campos: { status?: StatusDenuncia; responsavel?: string; nota?: string },
) {
  return chamar<Denuncia>(`/api/painel/denuncias/${id}`, {
    method: 'PATCH',
    headers: autorizacao(token),
    body: JSON.stringify(campos),
  })
}

// ---------- Antes de assinar ----------
export function conferirTransacao(contrato: string, dados: string, valorEth: string) {
  return chamar<RespostaTransacao>('/api/transacao', {
    method: 'POST',
    body: JSON.stringify({ contrato, dados, valor_eth: valorEth || null }),
  })
}
