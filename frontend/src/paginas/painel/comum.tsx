import { ErroApi, ErroSessao } from '../../api/cliente'
import type { StatusDenuncia, Usuario } from '../../api/tipos'
import { type Humor, MASCOTE } from '../../config'

export interface Sessao {
  token: string
  usuario: Usuario
  /** Trata o erro de uma chamada: sessão vencida volta ao login; o resto vira mensagem. */
  falha: (e: unknown, padrao: string) => string | null
}

export function criarFalha(sair: (mensagem?: string) => void) {
  return (e: unknown, padrao: string) => {
    if (e instanceof ErroSessao) {
      sair(e.message)
      return null
    }
    return e instanceof ErroApi ? e.message : padrao
  }
}

export const STATUS: { valor: StatusDenuncia; texto: string }[] = [
  { valor: 'nova', texto: 'Nova' },
  { valor: 'em_analise', texto: 'Em análise' },
  { valor: 'resolvida', texto: 'Resolvida' },
  { valor: 'descartada', texto: 'Descartada' },
]
export const TEXTO_STATUS = Object.fromEntries(STATUS.map((s) => [s.valor, s.texto])) as Record<StatusDenuncia, string>

export const CANAL: Record<string, string> = {
  whatsapp: 'WhatsApp', sms: 'SMS', email: 'E-mail', ligacao: 'Ligação/áudio',
  rede_social: 'Rede social', site: 'Site/anúncio', outro: 'Outro',
}

export const NIVEL: Record<string, string> = {
  perigo: 'Perigo', atencao: 'Atenção', inconclusivo: 'Inconclusivo', reconhecido: 'Reconhecido',
}

export const TIPO: Record<string, string> = { dominio: 'Site', telefone: 'Telefone', email: 'E-mail', carteira: 'Carteira/contrato' }

export const SINAL: Record<string, string> = {
  contato: 'contato da mensagem',
  pressa: 'pressa',
  'pede dados': 'pede dados',
  dinheiro: 'dinheiro',
  'pede clique ou instalação': 'pede clique ou instalação',
  transação: 'transação para assinar',
}

export const dataHora = (iso: string) => new Date(iso).toLocaleString('pt-BR', { dateStyle: 'short', timeStyle: 'short' })

// O que fazer em cada etapa, seguindo o roteiro de 30 minutos (docs/roteiro_30_minutos.md).
export const DICAS: Record<StatusDenuncia, string> = {
  nova:
    'Denúncia nova! Abra o incidente mudando para "Em análise": seu nome entra como responsável e o horário fica no histórico sozinho.',
  em_analise:
    'Preserve as evidências (botão Evidências) e não clique em nenhum link. Classifique: canal falso imitando a Glina, canal oficial invadido ou vazamento. Canal oficial invadido? Revogue na aba Canais.',
  resolvida:
    'Antes de fechar de vez: o aviso aos investidores saiu na aba Avisos? A derrubada foi pedida à plataforma? Registre na nota o que foi feito.',
  descartada: 'Deixe na nota por que foi descartada, para quem olhar depois entender a decisão.',
}

// Pose da Lina em cada etapa: alerta na denúncia nova, dúvida na análise, alegre quando resolve.
export const HUMOR_STATUS: Record<StatusDenuncia, Humor> = {
  nova: 'alerta',
  em_analise: 'duvida',
  resolvida: 'alegre',
  descartada: 'neutro',
}

export function DicaLina({ texto, humor = 'neutro' }: { texto: string; humor?: Humor }) {
  return (
    <div className="dica-lina" role="note">
      <img src={MASCOTE.imagens[humor]} alt="" width={44} height={56} />
      <p>{texto}</p>
    </div>
  )
}

export const ROTEIRO = [
  ['0 a 5 min', 'Abrir o incidente a partir da denúncia (status "Em análise"). O horário fica registrado.'],
  ['5 a 10 min', 'Preservar evidências: abrir "Evidências" e copiar. Não clicar nem responder ao golpista.'],
  ['10 a 15 min', 'Classificar: canal falso imitando a Glina, canal oficial invadido ou vazamento.'],
  ['15 a 20 min', 'Se um canal oficial foi comprometido: revogar na aba Canais.'],
  ['20 a 25 min', 'Avisar investidores: publicar na aba Avisos.'],
  ['25 a 30 min', 'Pedir derrubada e orientar quem caiu: trocar a senha e, se assinou uma permissão, revogá-la (a página "Antes de assinar" mostra como). Status "Resolvida".'],
]
