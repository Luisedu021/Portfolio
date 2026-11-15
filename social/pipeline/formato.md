# Formato do `post.json`

Cada post fica em `social/fila/<AAAA-MM-DD>-<slug>/post.json`. O `render.sh` gera os `slide-NN.png`
com o `template.html` e o `api.py enviar` manda tudo para a fila de aprovação do painel.
Exemplo completo: `social/pipeline/exemplo/post.json`.

```jsonc
{
  "title": "Seu site perde cliente no celular",   // nome interno no painel
  "pillar": "educar",                              // educar | provar | vender
  "topic": "Experiência mobile em comércio local", // tema/tendência
  "scheduled_for": "2026-11-16T12:00:00-03:00",    // ISO 8601 com fuso; null = assim que aprovar
  "post_id": 12,                                   // só ao REFAZER um post com ajuste pedido
  "sources": ["https://..."],                      // links de onde vieram os fatos
  "review_notes": "O que a revisão conferiu/mudou",
  "slides": [ ... ],                               // 1 a 10 (ideal 5–7)
  "caption": "Legenda completa com hashtags"
}
```

## Marcação nos textos dos slides

- `{{trecho}}` → segundo tom (azul claro no escuro, azul no claro). Use 1 por título, no fim da frase.
- `**trecho**` → negrito (em parágrafos).
- `\n` → quebra de linha.

## Tipos de slide

Todo slide aceita `"tema": "dark" | "light"` para trocar o fundo (cada tipo já tem um padrão).
Alterne escuro e claro ao longo do carrossel.

| tipo | padrão | campos | uso |
|---|---|---|---|
| `capa` | dark | `chip`, `titulo`, `texto` | 1º slide: gancho grande |
| `texto` | light | `chip`, `titulo`, `paragrafos` (lista de até 3) | explicar uma ideia |
| `lista` | dark | `chip`, `titulo`, `itens` [{`titulo`, `texto`}] (até 4) | passos, sinais, dicas |
| `numero` | dark | `chip`, `valor` ("73%"), `titulo`, `texto`, `fonte` | um dado forte — **só com fonte real** |
| `comparacao` | light | `chip`, `titulo`, `antes`, `depois`, `antes_rotulo`, `depois_rotulo` | antes/depois, errado/certo |
| `cta` | light | `chip`, `titulo`, `texto`, `botao` | último slide, sempre |

## Limites de texto (o render.sh recusa texto que estoura o slide)

- `capa.titulo`: até ~8 palavras · `texto`: até ~20 palavras
- `titulo` dos outros: até ~8 palavras
- `paragrafos`: até 3, cada um com até ~30 palavras
- `itens`: até 4, `titulo` até 4 palavras, `texto` até ~12 palavras
- `comparacao.antes`/`depois`: até ~15 palavras cada
