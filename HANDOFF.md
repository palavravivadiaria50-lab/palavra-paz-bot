# HANDOFF — Palavra & Paz (`palavra-paz-bot`)

## Estado Atual
- Produção 100% ativa via GitHub Actions (`windows-latest`), acionada pontualmente por Google Apps Script (`scripts/google_apps_script_scheduler.gs` — instalado e validado em `America/Sao_Paulo`) via `workflow_dispatch` às `07:00`, `08:00`, `08:10`, `15:00`, `15:10`, `20:30` e `23:30` BRT.
- Blindagens ativas: `concurrency: palavra-paz-publish` + `ref: main` + união JSON sem conflito (`scripts/sync_data_git.py`), bloqueio anti-madrugada (`00:00–04:59 BRT`) para `devocional_noite` em `main.py`, e anti-duplicidade de YouTube Shorts em `data/status_publicacoes.json`.
- Lote semanal NTLH literal com expiração `semana_iso` e anti-repetição anual preservados; vitrine `palavraepaz.netlify.app` protegida por `netlify.toml` + `[skip netlify]`.

## Última Entrega
- Eliminado o atraso de 4h–7h do `on: schedule` do GitHub (26/12/2026): crons internos desativados e migrados para gatilho externo Google Apps Script (`workflow_dispatch`, validado às 18:32 BRT com os 3 workflows).
- Publicado `palavra_animo` de 26/12 (IG/FB + YouTube Short `6eScF8CYy0M`), criado `scripts/sync_data_git.py` para eliminar colisões de `git push` em `data/*.json`, e adicionadas travas anti-madrugada e anti-duplicidade nos Shorts.

## Próximo Passo Imediato
- Acompanhar o ciclo automático de amanhã (27/12) confirmando disparos exatos em `07:00`, `08:00`, `08:10`, `15:00`, `15:10`, `20:30` e `23:30` BRT (e o fechamento automático da Issue #3 pelo Watchdog após 24h sem falhas).
- Opcional futuro: adicionar escopo `youtube.force-ssl` ao `token.json` para 1º comentário nos Shorts ou ativar `TIKTOK_ACCESS_TOKEN` quando aprovado.

## Ambiente / Comandos Úteis
- Ativar venv (local): `.\.venv\Scripts\Activate.ps1`
- Disparar slot manual via CLI: `gh workflow run daily_posts.yml -f slot=palavra_animo`
- Disparar Short manual via CLI: `gh workflow run daily_videos.yml -f slot=palavra_animo`
- Testar geração NTLH + cards (sem publicar): `python main.py --test`
- Rodar Watchdog local: `python src/watchdog.py`
