# CONTEXT.md — Dossiê Vivo do Projeto (`palavra-paz-bot` / `@palavraepaz.oficial`)

> **Última atualização:** 26/12/2026 — Este arquivo é o dossiê vivo oficial do projeto. Deve ser atualizado ao final de toda execução/conversa relevante e revisado antes de qualquer alteração. (Handoff rápido em `HANDOFF.md` e regras automáticas em `.agent/rules/`).

## 1. Diretrizes Permanentes do Projeto (`@palavraepaz.oficial`)
1. **Deus ao centro de tudo:** Em qualquer versículo, devocional, frase motivacional ou vídeo, Deus e Jesus Cristo devem ser apresentados como o centro e a resposta para todas as situações (nunca autoajuda secular sem Deus).
2. **Identidade exclusivamente cristã evangélica:** Todo conteúdo deve seguir estritamente a doutrina e a linguagem cristã evangélica bíblica, evitando sincretismo ou termos de outras religiões.
3. **Execução controlada e memória travada:** Revisar este `CONTEXT.md` antes de qualquer alteração, preservar travado o uso de `curl.exe`/Schannel no Windows e o lookup literal em `data/biblia_ntlh.json`, e sempre atualizar este dossiê ao final das entregas.

---

## 2. Grade Oficial em Produção (Horário de Brasília — BRT)

> **Arquitetura de Agendamento Pontual (26/12/2026):** O agendador nativo `on: schedule` do GitHub Actions foi desativado nos 3 workflows após auditoria comprovar atrasos globais crônicos de **4h a 7h** (mesmo em minutos fora de pico), que empurravam o `devocional_noite` para depois da meia-noite (`~00:09 BRT`) e causavam colisão de `git push`. Agora os workflows são acionados nos **horários exatos de Brasília** via `workflow_dispatch` pelo **Google Apps Script** (`scripts/google_apps_script_scheduler.gs`), iniciando em `< 5s`.

### Imagens — Instagram & Facebook (`.github/workflows/daily_posts.yml`)
- **07:00 BRT (`workflow_dispatch` → `slot=devocional_manha`)** — Carrossel 3 slides (`1080×1350`) → **Apenas Feed** (IG + FB).
- **08:00 BRT (`workflow_dispatch` → `slot=versiculo_dia`)** — Card (`1080×1350` Feed) + Story nativo (`1080×1920`) → **Feed + Stories** (IG + FB).
- **15:00 BRT (`workflow_dispatch` → `slot=palavra_animo`)** — Card (`1080×1350` Feed) + Story nativo (`1080×1920`) → **Feed + Stories** (IG + FB).
- **20:30 BRT (`workflow_dispatch` → `slot=devocional_noite`)** — Carrossel 3 slides (`1080×1350`) → **Apenas Feed** (IG + FB). *(Protegido por guarda anti-madrugada `00:00–04:59 BRT` em `main.py` para nunca consumir o devocional do dia seguinte caso ocorra atraso).*
- **Safe Zone Stories (`1080×1920`):** Topo `≥ 260px` (`275px`), rodapé `≥ 240px` (`265px`), laterais `≥ 110px` (`130px`).

### Vídeos Curtos — YouTube Shorts & TikTok (`.github/workflows/daily_videos.yml` — Isolado do IG/FB)
- **08:10 BRT (`workflow_dispatch` → `slot=versiculo_dia`)** — Vídeo `1080×1920`, 10s, `30fps`.
- **15:10 BRT (`workflow_dispatch` → `slot=palavra_animo`)** — Vídeo `1080×1920`, 10s, `30fps`.
- **YouTube Shorts:** **ATIVO** (`YOUTUBE_DRY_RUN='false'`) via `curl.exe`/`curl` + Secret `YOUTUBE_TOKEN_JSON` (descrição espelhada + link da vitrine + tentativa protegida de 1º comentário + anti-duplicidade em `data/status_publicacoes.json` sob chave `YYYY-MM-DD_video_<slot>`).
- **TikTok:** Em `TIKTOK_DRY_RUN='true'` (aguardando aprovação de app/token no TikTok for Developers).
- **Sincronização Git sem colisão:** `daily_posts.yml` e `daily_videos.yml` compartilham `concurrency: { group: palavra-paz-publish, cancel-in-progress: false }`, fazem checkout do HEAD atualizado (`ref: main`) e sincronizam `data/*.json` via `scripts/sync_data_git.py` (união JSON em memória sem conflito de merge).

### Monitoramento e Faxina — Watchdog (`.github/workflows/watchdog.yml`)
- **23:30 BRT (`workflow_dispatch`)** + gatilho automático `workflow_run` (30s após qualquer falha em `daily_posts.yml` ou `daily_videos.yml`).
- Valida workflows das últimas 24h (máx. 1 re-run automático em erros transitórios como `9007`/`2207027`/`is_transient`), tokens (Meta, Pixabay, Gemini), vitrine `palavraepaz.netlify.app`, abre/fecha Issues com rótulo `alerta-automacao` e executa retenção de mídia (limpa `temp/` e mantém no máx. 5 arquivos `≤ 2 dias` em `output/`).

---

## 3. Motores e Recursos Prontos
- **Conteúdo (`src/content_generator.py`):** Base literal NTLH (`data/biblia_ntlh.json`), expiração semanal automática via `semana_iso` (`YYYY-Www` em `America/Sao_Paulo`), **calendário automático de 17 datas especiais cristãs evangélicas** (`get_special_date_for_day()` e `get_movable_special_dates()`: 10 fixas `01/01`, `08/03`, `12/06`, `07/09`, `12/10`, `31/10`, `02/11`, `24/12`, `25/12`, `31/12` + 7 móveis calculadas por ano `Sexta-feira da Paixão`, `Domingo de Páscoa`, `Pentecostes`, `Dia das Mães`, `Dia dos Pais`, `Ação de Graças`, `Dia da Bíblia` — ignorando integralmente feriados seculares/sincréticos e injetando tema + fallback temático NTLH nos 4 horários e Shorts do dia), anti-repetição anual de versículos (`data/historico_versiculos.json`, últimos 500 no prompt + `set()` completo em Python) e de títulos devocionais (`data/historico_devocionais.json`), fallback curado (`FALLBACK_CURADO` + varredura segura NTLH), fallback Gemini (`gemini-2.5-flash` → `gemini-3-flash-preview` via `_curl_bin()` `curl.exe`/`curl`), inteligência de contexto semanal (`get_weekly_context()`), e CTA discreto garantido (`ensure_subtle_cta`) em `palavra_animo` e `devocional_noite`. Persistência automática dos JSONs no GitHub Actions (`daily_posts.yml` e `daily_videos.yml`) com `[skip netlify]`.
- **Cards (`src/card_renderer.py`):** `papel_minimalista`, `foto_aesthetic` (`GaussianBlur(5)`, overlay quente `RGBA(20,15,10,120)`, vinheta, `#FCFAF6`) e `palavra_animo` editorial, com fallback local/`papel_minimalista` e auto-cleanup de fotos temporárias da Pixabay.
- **Publicação Meta (`src/meta_publisher.py`):** 100% via `_curl_bin()` (`curl.exe`/Schannel no Windows, `curl` no Linux), upload oculto CDN nativa, retry progressivo (`10s/15s/20s` para erros `9007`/`2207027`) e anti-duplicidade via `data/status_publicacoes.json`.
- **Vídeos (`src/video_generator.py` + `src/video_publisher.py`):** Reaproveita textos de `data/weekly_batch.json` (0 tokens), fontes portáveis `assets/fonts/Lora-*.ttf`, 6 trilhas instrumentais de oração (`assets/audio/trilha_01.mp3` a `trilha_06.mp3`, `volume=0.45`, fade-in `1.5s`, fade-out `2.5s`), anti-repetição (`data/historico_videos.json`), anti-duplicidade diária (`data/status_publicacoes.json`), fallback local/FFmpeg sólido (`0x111827`), validação `ffprobe` e auto-cleanup imediato.
- **Agendador Externo (`scripts/google_apps_script_scheduler.gs` — ATIVO):** Google Apps Script instalado e validado em produção no fuso explícito `America/Sao_Paulo`, com janela de catch-up de 20 min e deduplicação diária em `PropertiesService`, acionando `workflow_dispatch` nos 3 workflows via API REST do GitHub.

---

## 4. Vitrine Link da Bio (`links/` — `https://palavraepaz.netlify.app`)
- **Deploy Netlify:** Publish directory `links`.
- **Layout:** Grade responsiva (3 colunas desktop, 2 colunas tablet/mobile), logo `links/assets/logo.jpg`, **botão do YouTube (`https://www.youtube.com/@palavraepaz.oficial`) no topo** (estilo editorial branco/creme) e **6 materiais cristãos** com capas em `links/assets/produto_1..6`.
- **Créditos Netlify:** Protegido por `netlify.toml` (`ignore` quando `links/` não muda) + `[skip netlify]` nos commits automáticos.

---

## 5. Pendências Opcionais (Futuro)
- **Comentário automático no YouTube Shorts:** Re-autorizar `token.json` incluindo escopo `https://www.googleapis.com/auth/youtube.force-ssl` (hoje possui `youtube.upload`; o upload e a descrição com link já funcionam 100%).
- **TikTok API:** Configurar `TIKTOK_ACCESS_TOKEN` e alterar `TIKTOK_DRY_RUN='false'` quando o app for aprovado.
