import type { EstadoCanal } from '../api/tipos'

const ESTADOS: Record<EstadoCanal, { texto: string; classe: string }> = {
  RECONHECIDO: { texto: 'Reconhecido', classe: 'chip-reconhecido' },
  NAO_RECONHECIDO: { texto: 'Não reconhecido', classe: 'chip-atencao' },
  REVOGADO: { texto: 'Desativado', classe: 'chip-perigo' },
  INCONCLUSIVO: { texto: 'Não confirmado', classe: 'chip-inconclusivo' },
}

export function ChipEstado({ estado }: { estado: EstadoCanal }) {
  const { texto, classe } = ESTADOS[estado]
  return <span className={`chip ${classe}`}>{texto}</span>
}

export function ChipAlerta({ alerta }: { alerta: boolean }) {
  return <span className={`chip ${alerta ? 'chip-alerta' : 'chip-ok'}`}>{alerta ? 'Alerta' : 'Sem alerta'}</span>
}
