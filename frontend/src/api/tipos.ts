// Tipos que espelham as respostas do backend (backend/glina_confere/api/rotas.py).

export type Nivel = 'perigo' | 'atencao' | 'inconclusivo' | 'reconhecido'
export type EstadoCanal = 'RECONHECIDO' | 'NAO_RECONHECIDO' | 'REVOGADO' | 'INCONCLUSIVO'
export type TipoCanal = 'dominio' | 'telefone' | 'email' | 'carteira'

export interface ResumoRegistro {
  valido: boolean
  motivo: string
  emissor?: string
  versao?: number
  emitido_em?: string
  valido_ate?: string
}

export interface CanalVerificado {
  tipo: TipoCanal
  valor: string
  original: string
  estado: EstadoCanal
  motivo: string
  rotulo: string | null
  revogado_em: string | null
  parecido_com: string[]
  avisos: string[]
  avisos_texto: string[]
  explicacao: string
  registro: ResumoRegistro | null
}

export interface ItemIndicio {
  alerta: boolean
  score: number
  limiar: number
}

export interface Indicios {
  analise_principal: ItemIndicio | null
  segunda_opiniao: ItemIndicio | null
  analise_link: ItemIndicio | null
  discordancia: boolean | null
  versao_modelo: string | null
  observacao: string
}

export interface RespostaConferir {
  resumo: {
    nivel: Nivel
    titulo: string
    mensagem: string
    fala_mascote: string
    proximos_passos: string[]
  }
  canais: CanalVerificado[]
  indicios: Indicios | null
  registro: ResumoRegistro
  experimental: boolean
}

export interface CanalOficial {
  tipo: TipoCanal
  valor: string
  rotulo: string
  status: 'ativo' | 'revogado'
  revogado_em: string | null
}

export interface RespostaRegistro extends ResumoRegistro {
  explicacao?: string
  canais: CanalOficial[]
}

// ---------- Denúncias e painel ----------
export type CanalRecebido = 'whatsapp' | 'sms' | 'email' | 'ligacao' | 'rede_social' | 'site' | 'outro'
export type StatusDenuncia = 'nova' | 'em_analise' | 'resolvida' | 'descartada'

export interface EntradaDenuncia {
  canal_recebido: CanalRecebido
  nivel: Nivel
  contatos: { tipo: TipoCanal; valor: string }[]
  autoriza_texto: boolean
  texto: string | null
  transacao?: { contrato: string; dados: string; valor_eth: string | null }
}

export interface RespostaDenuncia {
  protocolo: string
  criada_em: string
  mensagem: string
}

export interface ContatoDenunciado {
  tipo: TipoCanal
  valor: string
  estado: EstadoCanal
  parecido_com: string[]
}

export interface Trecho {
  texto: string
  sinais: string[]
}

export interface Evidencias {
  trechos: Trecho[]
  sinais: string[]
  resultado: { nivel: Nivel; titulo: string; mensagem: string } | null
  transacao?: { funcao: string; assinatura: string; risco: string; resumo: string; motivos: string[]; contrato: string }
  analises: {
    analise_principal: ItemIndicio | null
    segunda_opiniao: ItemIndicio | null
    analise_link: ItemIndicio | null
    discordancia: boolean | null
  } | null
}

export interface EntradaHistorico {
  quando: string
  usuario: string | null
  acao: 'criada' | 'atualizada'
  status?: StatusDenuncia
  responsavel?: string
  nota?: boolean
}

export interface Denuncia {
  id: number
  protocolo: string
  criada_em: string
  atualizada_em: string
  canal_recebido: CanalRecebido
  nivel: Nivel
  contatos: ContatoDenunciado[]
  texto: string | null
  status: StatusDenuncia
  responsavel: string | null
  nota: string | null
  evidencias: Evidencias | null
  historico: EntradaHistorico[]
}

export type Papel = 'admin' | 'analista'

export interface Usuario {
  id: number
  login: string
  nome: string
  papel: Papel
  ativo: boolean
  criado_em: string
}

export interface DenunciaResumida {
  id: number
  protocolo: string
  criada_em: string
  status: StatusDenuncia
  canal_recebido: CanalRecebido
  nivel: Nivel
}

export interface GrupoGolpe {
  tipo: TipoCanal
  valor: string
  estado: EstadoCanal | null
  parecido_com: string[]
  total: number
  ultima_hora: number
  primeira: string
  ultima: string
  abertas: number
  canais_recebido: Record<string, number>
  junto_com: string[]
  denuncias: DenunciaResumida[]
}

export interface Revogacao {
  id: number
  tipo: TipoCanal
  valor: string
  motivo: string
  responsavel: string
  criada_em: string
  ativa: number | boolean
  desfeita_em: string | null
  desfeita_por: string | null
}

export interface CanalPainel extends CanalOficial {
  revogacao_painel: Revogacao | null
}

export interface RespostaCanaisPainel {
  registro: ResumoRegistro
  canais: CanalPainel[]
  historico: Revogacao[]
}

export interface Aviso {
  id: number
  titulo: string
  corpo: string
  autor: string
  publicado: boolean
  criado_em: string
  atualizado_em: string
}

export interface AvisoResumido {
  id: number
  titulo: string
  autor: string
  criado_em: string
  atualizado_em: string
  resumo: string
}

export interface AlertaIncidente {
  nivel: 'critico' | 'alto'
  titulo: string
  mensagem: string
  acao: string
}

export interface ResumoPainel {
  gerado_em: string
  por_status: Record<StatusDenuncia, number>
  denuncias_24h: number
  mais_denunciados_24h: { tipo: TipoCanal; valor: string; total: number; estado: EstadoCanal | null }[]
  alertas: AlertaIncidente[]
  eventos_recentes: { criado_em: string; tipo: string; detalhe: string | null }[]
  registro: ResumoRegistro
}

// ---------- Antes de assinar (decodificador de transações) ----------
export type RiscoTransacao = 'baixo' | 'atencao' | 'perigo'

export interface EnderecoTransacao {
  papel: 'contrato' | 'destino' | 'autorizado' | 'origem'
  papel_texto: string
  valor: string
  estado: EstadoCanal
  rotulo: string | null
  parecido_com: string[]
}

export interface RespostaTransacao {
  risco: RiscoTransacao
  titulo: string
  resumo: string
  motivos: string[]
  fala_mascote: string
  proximos_passos: string[]
  funcao: string
  assinatura: string
  contrato: { endereco: string; token: { simbolo: string; decimais: number; padrao: string } | null }
  parametros: { nome: string; tipo: string; valor: string; legivel: string }[]
  enderecos: EnderecoTransacao[]
  valor_eth: string
  simulacao: {
    unidade: string
    linhas: { item: string; antes: string; depois: string }[]
    observacao: string
    saldo_ficticio: boolean
  } | null
  aviso: string
}
