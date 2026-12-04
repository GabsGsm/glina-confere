import type { CanalVerificado, RespostaConferir, RespostaRegistro } from './tipos'

export class ErroApi extends Error {}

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
  if (resposta.status === 429) {
    const espera = resposta.headers.get('Retry-After') ?? 'alguns'
    throw new ErroApi(`Muitas consultas seguidas. Aguarde ${espera} segundos e tente de novo.`)
  }
  if (resposta.status === 422) {
    const corpo = await resposta.json().catch(() => null)
    const detalhe = typeof corpo?.detail === 'string' ? corpo.detail : 'Confira o que foi colado e tente de novo.'
    throw new ErroApi(detalhe)
  }
  if (!resposta.ok) {
    throw new ErroApi('Algo deu errado do nosso lado. Tente de novo em instantes.')
  }
  return resposta.json() as Promise<T>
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
