import type {
  CanalVerificado,
  Denuncia,
  EntradaDenuncia,
  RespostaConferir,
  RespostaDenuncia,
  RespostaRegistro,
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
  if (resposta.status === 503 && detalhe) throw new ErroApi(detalhe)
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

export function entrarPainel(senha: string) {
  return chamar<{ token: string; expira_em_segundos: number }>('/api/painel/entrar', {
    method: 'POST',
    body: JSON.stringify({ senha }),
  })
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
