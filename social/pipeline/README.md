# Pipeline de posts do Instagram

```
 07h · tarefa agendada do Claude (no seu PC)                      painel Django (Render)             GitHub Actions (de hora em hora)
 ┌────────────────────────────────────────────────────────┐     ┌──────────────────────────┐       ┌──────────────────────────────┐
 │ tendências → pauta → criação → render → revisão (2º     │ ──► │ Aguardando aprovação      │       │ POST /api/social/publish/    │
 │ agente) → api.py enviar                                 │     │  você: Aprovar / Pedir    │ ────► │ publica o aprovado cujo      │
 │ (e refaz os posts com "ajuste pedido")                  │ ◄── │  ajuste / Descartar       │       │ horário chegou (API do IG)   │
 └────────────────────────────────────────────────────────┘     └──────────────────────────┘       └──────────────────────────────┘
```

| Arquivo | Para quê |
|---|---|
| `PIPELINE.md` | Roteiro da rodada diária (o que a tarefa agendada executa) |
| `estrategia.md` | Público, pilares, tom, horários: **edite aqui para mudar o rumo dos posts** |
| `formato.md` | Campos do `post.json` e tipos de slide |
| `revisao.md` | Checklist do agente revisor |
| `template.html` + `render.sh` | Gera os PNGs 1080×1350 na identidade visual (estilo de `social/posts-v2.html`) |
| `api.py` | Histórico, pedidos de ajuste e envio para o painel |
| `exemplo/` | Post de exemplo: `bash social/pipeline/render.sh social/pipeline/exemplo` |

Os posts gerados ficam em `social/fila/` (fora do git). No servidor, o app é `backend/social/`.

## Como você usa no dia a dia

1. Chega um e-mail "Post para aprovar".
2. Abra o painel → **Instagram → Posts do Instagram** → o post.
3. Veja os slides, edite a legenda ou o horário se quiser e clique:
   - **Aprovar**: vai ao ar no horário de "publicar em" (vazio = na próxima hora cheia);
   - **Pedir ajuste**: escreva o que mudar; o pipeline refaz na próxima rodada e te manda de novo;
   - **Publicar agora**: publica na hora;
   - **Descartar**.
4. Publicado, o post mostra o link do Instagram. Se der erro, o status vira "Erro ao publicar" com o motivo
   (aprove de novo para tentar outra vez).

## Configuração (uma vez só)

### 1. Instagram profissional + token da API
1. No app do Instagram: **Configurações → Tipo de conta e ferramentas → Mudar para conta profissional**
   (Empresa ou Criador de conteúdo).
2. Em [developers.facebook.com](https://developers.facebook.com/apps): **Criar app** → caso de uso
   **"Gerenciar mensagens e conteúdo no Instagram"** → tipo **Empresa**.
3. No painel do app: **Instagram → Configuração da API com login do Instagram**.
   - Em **Funções do app → Funções**, adicione sua conta como **Testador do Instagram** e aceite o convite
     no app do Instagram (Configurações → Apps e sites → Convites de testador).
   - Em **Gerar tokens de acesso**, adicione a conta e gere o token. Ele já é de longa duração (60 dias) e
     precisa das permissões `instagram_business_basic` e `instagram_business_content_publish`.
   - Com o app em modo de desenvolvimento, ele publica na sua própria conta sem precisar de análise da Meta.
4. Guarde o token: ele vai no Render como `INSTAGRAM_ACCESS_TOKEN`. Depois da 1ª publicação ele passa a ser
   renovado sozinho e fica no banco (painel → Instagram → Conta do Instagram).

### 2. Imagens públicas (Cloudflare R2)
O Instagram baixa as imagens por URL, e o disco do Render se apaga a cada deploy, então os slides precisam do R2:
1. Cloudflare → **R2 → Criar bucket** (ex.: `portfolio-media`).
2. No bucket: **Configurações → Domínio personalizado** → `media.luislopes.dev.br`.
3. **R2 → Gerenciar tokens de API → Criar token** com "Leitura e gravação de objetos" só nesse bucket.
4. No Render, preencha `R2_ACCOUNT_ID`, `R2_BUCKET`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` e
   `R2_PUBLIC_DOMAIN=media.luislopes.dev.br`. (Isso vale também para as imagens dos projetos: reenvie pelo
   painel as que já estavam lá.)

### 3. Senha da API do pipeline
1. Gere: `python -c "import secrets; print(secrets.token_urlsafe(32))"`.
2. Render → Environment: `SOCIAL_API_TOKEN=<senha>` (junto com `INSTAGRAM_ACCESS_TOKEN`). Salve e espere o deploy.
3. GitHub → repositório → **Settings → Secrets and variables → Actions**: crie `SOCIAL_API_URL`
   (`https://portfolio-api-90bz.onrender.com`) e `SOCIAL_API_TOKEN` (a mesma senha).
4. Aqui no PC: copie `social/pipeline/.env.example` para `social/pipeline/.env` com a URL do Render e a mesma senha.

### 4. Tarefa diária
A rodada das 7h é uma tarefa agendada do Claude Code desktop que executa `PIPELINE.md` (o PC precisa estar
ligado; se estiver desligado, ela roda quando você abrir o app). Para rodar na mão: peça
"rode o social/pipeline/PIPELINE.md".

## TikTok depois
Só a etapa de criação muda (vídeo vertical em vez de carrossel); pauta, revisão, aprovação e agendamento são os mesmos.
