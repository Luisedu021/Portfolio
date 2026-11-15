# Checklist da revisão

> Usado pelo agente revisor, que **não** escreveu o post. Ele lê `estrategia.md`, `formato.md`, o
> `post.json` e os PNGs, corrige o que der direto no `post.json` e devolve o parecer.

Para cada item: OK, CORRIGIDO (diga o quê) ou BLOQUEIA (diga por quê).

## 1. Verdade (bloqueia se falhar)
- [ ] Todo fato, número, data, nome de produto ou lançamento tem link em `sources` e o link diz isso mesmo
      (abra a fonte e confira).
- [ ] Nada de cliente, resultado ou número inventado sobre o Luís. Cases só com o que está em `src/data/content.ts`
      ou `social/legendas.md`.
- [ ] Nenhuma promessa que não dá para garantir ("triplique", "garantido", "100%").
- [ ] Tendência ainda atual (não é notícia velha requentada; não foi desmentida).

## 2. Público e venda
- [ ] Um dono de comércio sem conhecimento técnico entende cada slide sem ajuda.
- [ ] Fica claro o benefício para o negócio (cliente, tempo, dinheiro, imagem), não só a novidade.
- [ ] Liga, mesmo de leve, a um serviço do Luís (site, landing page, UI/UX, automação/IA).
- [ ] Último slide é `cta` e a legenda termina com chamada ou pergunta.

## 3. Texto
- [ ] Português correto (ortografia, acentos, crase, concordância). Sem anglicismo desnecessário.
- [ ] Capa com gancho forte em até ~8 palavras.
- [ ] Um slide = uma ideia; nada repetido entre slides.
- [ ] Legenda: gancho na 1ª linha, até 2.200 caracteres, 4–8 hashtags, 1–3 emojis.
- [ ] Tom de `estrategia.md` (próximo, direto, sem jargão, sem "vocês, empreendedores").

## 4. Visual (olhe os PNGs)
- [ ] Nenhum texto cortado, sobreposto ou encostado no rodapé.
- [ ] `{{destaque}}` usado com moderação (1 por título).
- [ ] Alternância entre slides escuros e claros; não ficou monótono.
- [ ] Legível no celular (imagine a tela a 1/3 do tamanho).

## 5. Estratégia
- [ ] Pilar e tema não repetem o histórico recente (`api.py historico`).
- [ ] `scheduled_for` no futuro e no horário de `estrategia.md`.

## Parecer

Escreva em `review_notes` do `post.json` um resumo curto: o que conferiu, o que corrigiu, o que o Luís
deve olhar com atenção (ex.: "confirme se quer citar o nome do cliente X"). Se algo BLOQUEIA e não dá
para corrigir, diga isso no parecer e não envie o post.
