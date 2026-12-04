// Ajustes de marca num lugar só. As poses da Lina ficam em public/mascote/.
export const NOME_APP = 'Glina Confere'
export const SLOGAN = 'Antes de confiar, confere.'
export type Humor = 'neutro' | 'alegre' | 'duvida' | 'alerta'

export const MASCOTE = {
  nome: 'Lina',
  imagens: {
    neutro: '/mascote/neutro.webp',
    alegre: '/mascote/alegre.webp',
    duvida: '/mascote/duvida.webp',
    alerta: '/mascote/alerta.webp',
  } satisfies Record<Humor, string>,
  descricoes: {
    neutro: 'Lina, a massinha verde de óculos da Glina, sorrindo',
    alegre: 'Lina, a massinha verde de óculos, acenando feliz',
    duvida: 'Lina, a massinha verde de óculos, pensativa e em dúvida',
    alerta: 'Lina, a massinha verde de óculos, com as mãos para cima e um sinal de alerta',
  } satisfies Record<Humor, string>,
}

/** Pose da Lina para cada resultado: alerta no perigo e na atenção, dúvida no inconclusivo, alegre no seguro. */
export const HUMOR_DO_NIVEL: Record<string, Humor> = {
  perigo: 'alerta',
  atencao: 'alerta',
  inconclusivo: 'duvida',
  reconhecido: 'alegre',
  baixo: 'alegre',
}
export const EQUIPE = ['Gabriel', 'Nathannael', 'Vitoria']

// Exemplos sintéticos para demonstração (domínios .example, números fictícios).
export const EXEMPLOS = [
  {
    nome: 'Golpe com link parecido',
    texto:
      'URGENTE: sua conta Glina será bloqueada hoje. Para evitar, acesse glina-suporte.example/login e confirme sua senha e o código que chegou por SMS.',
    link: '',
  },
  {
    nome: 'Mensagem oficial',
    texto: 'Seu informe de rendimentos de 2026 está disponível na área do investidor. A Glina nunca pede senha por mensagem.',
    link: 'https://investidor.glina.example/informe',
  },
  {
    nome: 'WhatsApp desativado',
    texto: 'Oi! Aqui é do atendimento Glina. Chama no nosso WhatsApp (11) 99000-2000 para liberar seu resgate.',
    link: '',
  },
  {
    nome: 'Promessa de retorno',
    texto: 'Oportunidade exclusiva: retorno garantido de 8% ao mês, sem risco. Transfira hoje para garantir sua vaga.',
    link: '',
  },
]

// Transações fictícias para a página "Antes de assinar" (tokens e endereços de teste).
const USDT_TESTE = '0x4a5e8f2b9c1d3e6f7a8b9c0d1e2f3a4b5c6d7e8f'
export const EXEMPLOS_TRANSACAO = [
  {
    nome: 'Pagamento à custódia oficial',
    contrato: USDT_TESTE,
    dados:
      '0xa9059cbb0000000000000000000000007a3b9c1d2e4f5a6b7c8d9e0f1a2b3c4d5e6f70810000000000000000000000000000000000000000000000000000000005f5e100',
    valor: '',
  },
  {
    nome: 'Permissão ilimitada',
    contrato: USDT_TESTE,
    dados:
      '0x095ea7b30000000000000000000000009f3a6c2e8b1d4f7a0c5e9b3d6f2a8c1e4b7d0f95ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff',
    valor: '',
  },
  {
    nome: 'Carteira imitando a oficial',
    contrato: USDT_TESTE,
    dados:
      '0xa9059cbb0000000000000000000000007a3b51e09c4d8f2a6b1e7c3d9f0a5b8e2c4d7081000000000000000000000000000000000000000000000000000000001dcd6500',
    valor: '',
  },
  {
    nome: 'Acesso a todas as cotas (NFT)',
    contrato: '0x2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d',
    dados:
      '0xa22cb4650000000000000000000000009f3a6c2e8b1d4f7a0c5e9b3d6f2a8c1e4b7d0f950000000000000000000000000000000000000000000000000000000000000001',
    valor: '',
  },
  {
    nome: 'Contrato desconhecido',
    contrato: '0xd15c0de5e1f2a3b4c5d6e7f8091a2b3c4d5e6f70',
    dados:
      '0x095ea7b30000000000000000000000009f3a6c2e8b1d4f7a0c5e9b3d6f2a8c1e4b7d0f95000000000000000000000000000000000000000000000002b5e3af16b1880000',
    valor: '',
  },
]
