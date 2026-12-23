# HANDOFF — Palavra & Paz (`palavra-paz-bot`)

## Estado Atual
- Produção ativa via GitHub Actions (`windows-latest`), agora em crons fora de pico: `daily_posts.yml` (`47 9`, `49 10`, `47 17`, `17 23` UTC = 06:47/07:49/14:47/20:17 BRT), `daily_videos.yml` (`57 10`, `57 17` UTC = 07:57/14:57 BRT) e `watchdog.yml` (`17 2` UTC = 23:17 BRT).
- Lote semanal em `2026-W52` (`historico_versiculos.json`: 189 refs; `historico_devocionais.json`: 56 títulos), com NTLH literal, expiração `semana_iso` e anti-repetição preservados.
- `meta_publisher.py`, `content_generator.py`, `card_renderer.py`, `video_publisher.py`, `video_generator.py` e `watchdog.py` usam `_curl_bin()` portátil (`curl.exe` → `curl`).
- TikTok em `TIKTOK_DRY_RUN='true'`; 1º comentário YouTube aguarda escopo `youtube.force-ssl`. Vitrine `palavraepaz.netlify.app` protegida por `netlify.toml` + `[skip netlify]`.

## Última Entrega
- Diagnóstico real dos últimos 100 runs no GitHub Actions (23/12/2026): atraso de +18m a +44m até 20/12 e salto para +4,0h a +9,6h de 21/12 a 23/12 — 100% antes de `created_at` (`BOOT=0s`), causado pela fila cron do GitHub.
- Crons deslocados para minutos quebrados/antecipados nos 3 workflows (incluindo `switch` de slots), fallback `_curl_bin()` adicionado em `meta_publisher.py`, `content_generator.py` e `card_renderer.py`, e `CONTEXT.md`/`HANDOFF.md` atualizados.

## Próximo Passo Imediato
- Acompanhar 1–2 ciclos com os novos crons; se atrasos de horas persistirem por congestionamento do GitHub, considerar gatilho externo (`workflow_dispatch` via cron-job.org).
- Opcional: migrar workflows para `ubuntu-latest` (reduz ~30–40s de execução e consumo 2×→1×, exigindo fontes portáveis `assets/fonts/Lora-*.ttf` em `card_renderer.py` e troca de `choco` por `apt-get` em `daily_videos.yml`).

## Ambiente / Comandos Úteis
- Ativar venv (local): `.\.venv\Scripts\Activate.ps1`
- Testar geração NTLH + cards (sem publicar): `python main.py --test`
- Testar vídeo curto (dry-run): `python src/video_publisher.py --slot versiculo_dia --dry-run`
- Rodar Watchdog local: `python src/watchdog.py`
