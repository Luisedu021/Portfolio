# Rodada diária do pipeline de posts

> Instruções para o Claude, executadas pela tarefa agendada (todo dia às 7h) ou na mão com
> "rode o social/pipeline/PIPELINE.md". Diretório de trabalho: raiz do repositório Portfolio_Pessoal.
> Rode sem perguntar nada: a aprovação humana acontece depois, no painel.

## 0. Preparar
1. Leia `social/pipeline/estrategia.md`, `social/pipeline/formato.md` e `social/pipeline/revisao.md`.
2. `python social/pipeline/api.py historico` → o que já foi feito (temas, pilares, datas agendadas).
3. `python social/pipeline/api.py ajustes` → posts em que o Luís pediu ajuste.
   Se algum comando falhar com erro de conexão, tente de novo uma vez (o servidor pode estar acordando).

## 1. Ajustes primeiro
Para **cada** post com ajuste pedido: ache a pasta dele em `social/fila/` (o `enviado.json` tem o `id`).
Se não achar, crie uma pasta nova a partir da legenda e do título que a API devolveu.
Aplique o `feedback` no `post.json`, ponha `"post_id": <id>`, rode as etapas 4 a 6 e envie.
O pedido do Luís manda mais que a estratégia.

## 2. Tendências
Se já houver post aguardando/aprovado para os próximos 2 dias no histórico, pule para o fim (não acumule fila).
Senão, pesquise na web (WebSearch, modo standard; extended só se vier fraco) notícias dos **últimos 7 dias** sobre:
- UI/UX e web (design, sites, Google/busca, acessibilidade, celular);
- IA aplicada a negócios (atendimento, WhatsApp, vendas, ferramentas novas);
- tecnologia que afeta pequeno comércio no Brasil (Pix, Instagram/Meta, Google Meu Negócio, e-commerce).
Liste 5 a 8 candidatos com: título, link, data, e "por que um dono de comércio liga pra isso".

## 3. Pauta
Escolha **1** tema seguindo o rodízio de pilares de `estrategia.md` e o histórico (sem repetir tema em 30 dias).
Defina: pilar, ângulo para o negócio, gancho da capa, sequência de 5–7 slides e o horário (`scheduled_for`).

## 4. Criação
1. Crie `social/fila/<AAAA-MM-DD do scheduled_for>-<slug>/post.json` no formato de `formato.md`.
2. `bash social/pipeline/render.sh <pasta>`.
   - Saída "TEXTO ESTOURANDO nos slides: N": encurte o texto desses slides e rode de novo.
   - Saída "ERRO no post.json": corrija o campo indicado.

## 5. Revisão (agente separado)
Chame um subagente (Agent, tipo general-purpose) com este pedido, trocando <pasta>:
> Você é o revisor de posts do Instagram do Luís. Leia social/pipeline/revisao.md, estrategia.md e formato.md.
> Revise <pasta>/post.json e veja os PNGs <pasta>/slide-*.png. Abra as fontes para checar os fatos.
> Corrija direto no post.json o que puder, rode `bash social/pipeline/render.sh <pasta>` se mudou texto de
> slide, e escreva o parecer em review_notes. Responda com: APROVADO, APROVADO COM CORREÇÕES ou BLOQUEADO + motivo.

Se voltar BLOQUEADO: corrija e peça nova revisão (no máximo 2 rodadas). Se continuar bloqueado, escolha
outro tema (volte à etapa 3) ou encerre o dia sem enviar.

## 6. Enviar para aprovação
`python social/pipeline/api.py enviar <pasta>` → o post entra no painel como "Aguardando aprovação" e o Luís
recebe um e-mail. A publicação acontece sozinha no horário, depois que ele aprovar.

## 7. Fim
Responda com um resumo de 3 linhas: o que foi enviado (título, pilar, horário), ajustes refeitos, e qualquer
problema. Não faça commit.
