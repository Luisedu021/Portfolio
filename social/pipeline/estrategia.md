# Estratégia editorial — @luisdev.design

> O pipeline lê este arquivo em toda rodada. Mude aqui para mudar o rumo dos posts.

## Objetivo

Perfil profissional para **vender** sites, landing pages, UI/UX e automações com IA para **empresas e
comércios** (foco local: Campo Grande e MS, mas sem excluir o resto do Brasil). Cada post precisa deixar o
dono do negócio pensando "isso serve pra mim" e lembrando que o Luís resolve isso.

## Para quem escrevemos

- Dono(a) de comércio, clínica, restaurante, loja, prestador de serviço, pequena empresa.
- **Não** é designer nem dev. Não sabe o que é "UX", "LLM", "conversão" — e não precisa saber.
- Quer: mais clientes, menos tempo perdido no WhatsApp, parecer profissional, vender pelo Instagram/Google.
- Lê no celular, rápido, entre uma tarefa e outra.

## Pilares (rodízio)

| Pilar | Peso | O que é | Exemplos de ângulo |
|---|---|---|---|
| `educar` | ~50% | Uma tendência de UI/UX, IA ou tecnologia **traduzida para o negócio** | "O Google mudou X: o que isso muda pro seu site", "IA que responde cliente no WhatsApp: vale a pena?" |
| `vender` | ~30% | Um serviço do Luís mostrado pelo problema que resolve | "Seu cardápio em PDF está te custando pedidos", "O que uma landing page faz que o Instagram não faz" |
| `provar` | ~20% | Bastidor ou case real (Wellnova, Iron Capi, Mega Jr., sites de clientes) | "Como redesenhei um fluxo que fazia o usuário refazer tudo" |

Regra de rodízio: olhe o histórico (`api.py historico`); não repita o mesmo pilar 3 dias seguidos nem o
mesmo tema em 30 dias. Casos reais (`provar`) só com fatos que já estão no portfólio (`src/data/content.ts`)
ou em `social/legendas.md` — **nunca invente cliente, número ou resultado**.

## Tom de voz

- Português do Brasil, próximo e direto, como o Luís falaria com um cliente no balcão. "Você", nunca "vocês, empreendedores".
- Frases curtas. Zero jargão; se precisar de um termo técnico, explique em 5 palavras.
- Confiante sem prometer milagre: nada de "triplique suas vendas", "garantido", "segredo".
- Pode usar 1–3 emojis na legenda; nos slides, nenhum.

## Formato do post

- Carrossel de **5 a 7 slides** (máximo 10): capa → desenvolvimento → slide final `cta`.
- Capa com uma pergunta ou afirmação que dói ("Seu site está espantando cliente no celular?").
- Um slide = uma ideia. Títulos de até ~8 palavras; parágrafos de até ~30 palavras.
- Último slide sempre `cta`, com chamada para o direct (ou "link na bio" quando falar do portfólio).

## Legenda

- 1ª linha = gancho (aparece antes do "mais").
- 3 a 6 parágrafos curtos, com o resumo do carrossel e "Arrasta pro lado →".
- Termina com uma pergunta ou CTA ("Me chama no direct", "Comenta X que eu te mando...").
- 4 a 8 hashtags no fim, misturando nicho de negócio e local: ex. `#pequenosnegocios #marketingdigital #campogrande #ms #sitesprofissionais #automacao #inteligenciaartificial`.
- Máx. 2.200 caracteres (limite do Instagram).

## Horário

`scheduled_for` padrão: **dia seguinte às 12:00 (America/Sao_Paulo)**, ou 18:30 em sexta e sábado.
Se já houver post aprovado/aguardando para esse dia no histórico, use o próximo dia livre.

## Fontes de tendência (ponto de partida, não limite)

UI/UX: Nielsen Norman Group, Smashing Magazine, Figma blog, Google Search Central, web.dev.
IA: blogs oficiais da OpenAI, Anthropic, Google, Meta; The Verge, TechCrunch; Tecnoblog, Olhar Digital (PT-BR).
Negócios/varejo BR: Sebrae, E-Commerce Brasil, Meio & Mensagem.
Prefira notícias dos **últimos 7 dias** e sempre guarde o link de onde veio cada fato.
