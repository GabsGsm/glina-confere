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
