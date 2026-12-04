import { ChartColumn, Lock, Search, ShieldCheck, Users } from 'lucide-react'
import { EQUIPE } from '../config'

const PASSOS = [
  {
    Icone: Search,
    titulo: 'Encontra os contatos',
    texto: 'Tiramos da mensagem os links, telefones, e-mails e carteiras. Nenhum link é aberto.',
  },
  {
    Icone: ShieldCheck,
    titulo: 'Confere na lista assinada',
    texto: 'Comparamos cada contato com a lista oficial, protegida por assinatura digital, com versão e validade.',
  },
  {
    Icone: ChartColumn,
    titulo: 'Procura sinais de golpe',
    texto: 'Modelos treinados com mensagens fictícias apontam pressa, pedido de senha, cobrança antecipada e promessas.',
  },
  {
    Icone: Lock,
    titulo: 'Explica o que fazer',
    texto: 'Você recebe o resultado em linguagem simples e os próximos passos. Não guardamos o que você colou.',
  },
]

export default function Sobre() {
  return (
    <div className="pagina-sobre">
      <h1>Como funciona</h1>
      <ol className="passos-sobre">
        {PASSOS.map(({ Icone, titulo, texto }) => (
          <li key={titulo} className="cartao">
            <Icone aria-hidden size={28} />
            <h2>{titulo}</h2>
            <p>{texto}</p>
          </li>
        ))}
      </ol>

      <section className="cartao">
        <h2>Limites honestos</h2>
        <ul>
          <li>Só o registro assinado confirma um canal. Os modelos apenas apontam indícios.</li>
          <li>"Não reconhecido" não quer dizer golpe comprovado: quer dizer que vale confirmar.</li>
          <li>Se a lista oficial estiver vencida ou com assinatura inválida, avisamos que não dá para confirmar.</li>
          <li>Protótipo do HackLab Glina (Desafio 10) com dados fictícios e domínios .example.</li>
        </ul>
      </section>

      <section className="cartao">
        <h2>
          <Users aria-hidden size={24} /> Equipe
        </h2>
        <p>{EQUIPE.join(', ')}.</p>
        <p>
          <a href="#/painel" className="link-discreto">
            Área da equipe (painel de denúncias)
          </a>
        </p>
      </section>
    </div>
  )
}
