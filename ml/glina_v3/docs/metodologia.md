# Metodologia v0.2.0
Cenários originais em português inspirados no CERT.br, BCB, CVM e FTC. Todos os domínios são fictícios .example. A classe 1 significa suspeita dentro do cenário simulado; não prova fraude. Não usamos dados reais, identificadores pessoais, nem acessamos URLs. Textos de algumas classes descrevem solicitações em terceira pessoa, uma limitação de representatividade.

## Treinamento
Remoção de duplicatas por texto/rótulo; partições por família de cenário e domínio. Os dados antigos são preservados. Cinco modelos textuais: regressão logística, Naive Bayes, LinearSVC, regressão logística com caracteres e modelo híbrido com TF-IDF e sinais linguísticos. Três modelos de URL: regressão logística, Random Forest, HistGradientBoosting. Sinais textuais são calculados a partir do texto, não rótulos. Seleção e limiar por acurácia balanceada na validação, com F1 como desempate. O modelo textual escolhido foi híbrido; URL, regressão logística. Pontuações não são probabilidades de fraude real.

## Avaliação
O teste original e ampliado foram examinados durante desenvolvimento. Após iteração, congelamos os modelos e escrevemos uma auditoria de 40 mensagens e 12 contextos de URL, sem reajuste posterior. Não é teste externo independente da autoria. Nos casos de URL, o mesmo endereço pode ter contextos distintos intencionalmente; a auditoria demonstra a impossibilidade de inferir contexto de uma string isolada. Métricas por linha, não intervalos de confiança; variações de mesma família são correlacionadas. Consulte JSONs de erros, previsões e comparação.

## Uso responsável
Não declare segurança ou fraude comprovada. Triagem textual requer confirmação humana, particularmente em falsos negativos. A URL fornece apenas sinais estruturais. Valide assinatura, validade e revogação do registro em camada separada. Não armazene mensagens privadas em logs. Nenhum controle OWASP foi certificado ou testado nesta entrega de ML.
