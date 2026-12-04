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
