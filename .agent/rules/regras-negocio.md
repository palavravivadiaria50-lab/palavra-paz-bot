---
trigger: always_on
---

# Regras de Negócio e Fluxos Obrigatórios (`palavra-paz-bot`)

## 1. Identidade, Doutrina e Segurança
- **Deus ao centro de tudo:** Todo versículo, devocional, frase ou vídeo deve apresentar Deus e Jesus Cristo como centro e resposta (nunca autoajuda secular).
- **Doutrina cristã evangélica bíblica:** Proibido sincretismo ou termos de outras religiões.
- **Conta exclusiva:** Publicar apenas nos canais **Palavra & Paz** (`@palavraepaz.oficial`).
- **Segredos isolados:** Nunca commitar `.env`, `client_secret.json` ou `token.json`; carregar via `python-dotenv` / Secrets (e `PropertiesService` no Google Apps Script).

## 2. Conteúdo Bíblico e Fallbacks (`src/content_generator.py`)
- **Base bíblica em produção:** Lookup **100% literal na NTLH** (`data/biblia_ntlh.json`) via `buscar_versiculo_ntlh`, validado por `verify_batch_literal_ntlh` (28 versículos/semana).
- **Anti-repetição e Expiração Semanal:** `data/weekly_batch.json` grava `semana_iso` (`YYYY-Www` em `America/Sao_Paulo`); se ausente, expirado ou com versículos repetidos, `get_day_content()`/`generate_weekly_batch()` força regeneração automática. `data/historico_versiculos.json` acumula todas as referências (últimas 500 no prompt + `set()` completo em Python) e `data/historico_devocionais.json` evita repetição de títulos/abordagens. Ambos + `weekly_batch.json` são persistidos via commit/push com `[skip netlify]` nos workflows.
- **Fallback de versículos:** Se o Gemini retornar referência inválida ou repetida, tenta primeiro o fallback temático da data especial do dia (`referencias_sugeridas` em NTLH) e depois `FALLBACK_CURADO`.
- **Calendário de Datas Especiais Cristãs Evangélicas:** `get_special_date_for_day()` calcula 10 datas fixas (`01/01`, `08/03`, `12/06`, `07/09`, `12/10` sem santos/padroeira, `31/10` Reforma Protestante sem Halloween, `02/11` Consolo em Cristo sem oração pelos mortos, `24/12`, `25/12`, `31/12`) e 7 datas móveis por ano (`Sexta-feira da Paixão`, `Páscoa`, `Pentecostes`, `Dia das Mães`, `Dia dos Pais`, `Ação de Graças`, `Dia da Bíblia`), ignorando feriados seculares/sincréticos (Carnaval, Corpus Christi etc.) e injetando o tema nos 4 blocos do `dia_X` ao gerar o lote semanal.
- **Fallback de modelos Gemini:** `_call_gemini_curl` alterna entre `gemini-2.5-flash` e `gemini-3-flash-preview` (até 3 rodadas) via `_curl_bin()` (`curl.exe` -> `curl`).
- **Fuso, CTA e Guarda Anti-Madrugada:** `get_day_content` usa `America/Sao_Paulo` (fallback para `dia_1`); `ensure_subtle_cta` garante CTA alternado em `palavra_animo` (15:00) e `devocional_noite` (20:30); `main.py` bloqueia `devocional_noite` entre `00:00` e `04:59 BRT` (salvo `FORCE_SLOT=true`) para nunca consumir o devocional do dia seguinte na madrugada.

## 3. Agendamento Pontual, Cards e Renderização (`scripts/google_apps_script_scheduler.gs`, `src/card_renderer.py`)
- **Disparo externo pontual (`workflow_dispatch`):** O `on: schedule` interno do GitHub permanece desativado nos workflows (devido a atrasos de 4h–7h na fila cron do GitHub); os disparos ocorrem via Google Apps Script (`America/Sao_Paulo`) nos horários exatos.
- **Sincronização Git sem colisão:** `daily_posts.yml` e `daily_videos.yml` compartilham `concurrency: { group: palavra-paz-publish, cancel-in-progress: false }`, fazem checkout com `ref: main` e usam `scripts/sync_data_git.py` (união JSON sem conflito antes do `git push`).
- **Grade IG/FB (`daily_posts.yml`):** `07:00` (`devocional_manha`, carrossel 3 slides Feed), `08:00` (`versiculo_dia`, Feed + Story), `15:00` (`palavra_animo`, Feed + Story), `20:30` (`devocional_noite`, carrossel 3 slides Feed).
- **Safe Zone Stories (`1080x1920`):** Topo `>= 260px` (`275px`), rodapé `>= 240px` (`265px`), laterais `>= 110px` (`130px`).
- **Fallback visual:** Se a foto da Pixabay falhar, usa foto local ou recua para `papel_minimalista`; fotos temporárias da Pixabay são limpas automaticamente.
- **FFmpeg Windows:** Proibido emojis em `drawtext`; escapar `:` no caminho de fontes.

## 4. Publicação Meta (`src/meta_publisher.py`)
- **Transporte travado:** 100% via `_curl_bin()` (`curl.exe`/Schannel no Windows, `--max-time 30`).
- **Fluxo IG:** Upload oculto no FB (`published=false`) para obter URL CDN pública -> cria/publica container IG -> deleta foto oculta do FB.
- **Retry progressivo:** Aguarda `10s`, `15s`, `20s` (até 4 tentativas) para erros transitórios (`code` `9007, 1, 2, 4, 17`; `error_subcode` `2207027, 2207052`; `is_transient=True`).
- **Anti-duplicidade:** Registro obrigatório em `data/status_publicacoes.json` por data BRT + tipo + hash.

## 5. Vídeos Curtos (`src/video_generator.py` & `src/video_publisher.py`)
- **Grade (`daily_videos.yml`):** `08:10` (`versiculo_dia`) e `15:10` (`palavra_animo`), 10s, `1080x1920`, `30fps`, `libx264`, `yuv420p`, `aac`.
- **Reaproveitamento (0 tokens):** Lê textos de `data/weekly_batch.json`.
- **Fallback de vídeo de fundo:** Pixabay vertical (`medium`/`small`, anti-repetição em `data/historico_videos.json`) -> vídeos locais em `assets/videos/` -> fundo sólido FFmpeg (`0x111827`).
- **Validação, limpeza e anti-duplicidade:** Valida MP4 via `ffprobe` antes do upload; remove vídeo bruto e PNG intermediário imediatamente após renderizar; registra `YYYY-MM-DD_video_<slot>` em `data/status_publicacoes.json` para evitar uploads duplicados no YouTube Shorts.
- **YouTube & TikTok:** YouTube ativo (`YOUTUBE_DRY_RUN='false'`) com descrição + link da vitrine e tentativa protegida de 1º comentário (não falha o upload se faltar escopo `youtube.force-ssl`). TikTok mantido em `TIKTOK_DRY_RUN='true'` (ou se `TIKTOK_ACCESS_TOKEN` estiver ausente).

## 6. Watchdog, Faxina e Netlify (`src/watchdog.py`, `netlify.toml`)
- **Watchdog (`23:30 BRT` via `workflow_dispatch` + `workflow_run`):** Re-executa no máx. 1x falhas transitórias (`9007`/`2207027`/`is_transient`), valida APIs e vitrine `palavraepaz.netlify.app`, abre/fecha Issues `alerta-automacao`.
- **Retenção de mídia:** Limpa `temp/`, `tmp/`, `cache/`, `downloads/` e mantém no máx. 5 arquivos `<= 2 dias` em `output/`.
- **Economia Netlify:** `netlify.toml` ignora builds sem alteração em `links/`; commits automáticos devem conter `[skip netlify]`.
