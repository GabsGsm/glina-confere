import { ErroApi, ErroSessao } from '../../api/cliente'
import type { StatusDenuncia, Usuario } from '../../api/tipos'
import { type Humor, MASCOTE } from '../../config'
import type { ReactNode } from 'react'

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
export const DICAS: Record<StatusDenuncia, ReactNode> = {
  nova: <><strong>Temos um novo caso!</strong><p>Chegou uma nova denúncia para investigar. Para começar, altere o status para <strong>Em análise</strong> e clique em <strong>Salvar</strong>.</p><p>Pronto! Seu nome será registrado automaticamente como responsável pelo caso, e o horário de início ficará salvo no histórico.</p></>,
  em_analise: <><strong>Vamos investigar esse caso!</strong><p>Antes de tomar uma decisão, precisamos conferir algumas pistas. Siga estes passos:</p><ol><li><strong>Preserve as evidências</strong><br />Clique em <strong>Evidências</strong> para consultar e guardar as informações da denúncia. Não clique no link suspeito.</li><li><strong>Identifique o tipo de ocorrência</strong><br />Observe o remetente e o canal utilizado. A mensagem pode indicar:<ul><li><strong>Canal falso:</strong> alguém está se passando pela GLINA.</li><li><strong>Canal oficial invadido:</strong> um canal legítimo pode estar sendo utilizado indevidamente.</li><li><strong>Possível golpe:</strong> a mensagem tenta enganar o usuário ou obter seus dados.</li></ul></li><li><strong>Registre sua análise</strong><br />Selecione o status adequado e deixe uma nota explicando o que encontrou. Isso ajuda toda a equipe a entender a decisão.</li></ol><p><strong>Uma dica do Glina</strong></p><p>Se identificar que um canal oficial foi comprometido, acesse a aba <strong>Canais</strong> para realizar sua revogação. Se ainda houver dúvidas, mantenha o caso em análise.</p></>,
  resolvida: <><strong>Estamos quase fechando o caso!</strong><p>Antes de encerrar esta denúncia, confira se as medidas necessárias foram tomadas:</p><ol><li><strong>Avise os investidores</strong><br />O comunicado sobre o ocorrido já foi publicado na aba <strong>Avisos</strong>?</li><li><strong>Solicite a remoção</strong><br />Se houver conteúdo ou perfil fraudulento, a plataforma responsável já foi acionada para removê-lo?</li><li><strong>Registre as providências</strong><br />Escreva na <strong>Nota interna</strong> quais ações foram realizadas e, se houver, o retorno recebido.</li></ol><p>Assim, deixamos tudo documentado para que a equipe saiba o que aconteceu e o que foi feito.</p></>,
  descartada: <><strong>Toda investigação deixa pistas!</strong><p>Conte por que você tomou essa decisão. Assim, quem consultar o caso depois poderá entender os motivos do descarte e acompanhar o histórico da análise.</p></>,
}

// Pose da Lina em cada etapa: alerta na denúncia nova, dúvida na análise, alegre quando resolve.
export const HUMOR_STATUS: Record<StatusDenuncia, Humor> = {
  nova: 'alerta',
  em_analise: 'duvida',
  resolvida: 'alegre',
  descartada: 'neutro',
}

export function DicaLina({ texto, humor = 'neutro' }: { texto: ReactNode; humor?: Humor }) {
  return (
    <div className="dica-lina" role="note">
      <img src={MASCOTE.imagens[humor]} alt="" width={44} height={56} />
      <div className="dica-lina-conteudo">{texto}</div>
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
