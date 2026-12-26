# HANDOFF — Palavra & Paz (`palavra-paz-bot`)

## Estado Atual
- Produção ativa via GitHub Actions (`windows-latest`), agora acionada via `workflow_dispatch` pontual (`07:00`, `08:00`, `08:10`, `15:00`, `15:10`, `20:30` e `23:30` BRT) pelo Google Apps Script (`scripts/google_apps_script_scheduler.gs`), eliminando o atraso de 4h–7h do `on: schedule` do GitHub.
- Blindagens ativas: `concurrency: palavra-paz-publish` + `git pull --rebase` com retry nos workflows, bloqueio anti-madrugada (`00:00–04:59 BRT`) para `devocional_noite` em `main.py`, e anti-duplicidade de YouTube Shorts em `data/status_publicacoes.json` (`src/video_publisher.py`).
- Lote semanal NTLH literal com expiração `semana_iso` e anti-repetição anual preservados; vitrine `palavraepaz.netlify.app` protegida por `netlify.toml` + `[skip netlify]`.

## Última Entrega
- Auditoria de 24/12 a 26/12/2026 comprovou que o `on: schedule` do GitHub seguia atrasando +4h a +7h mesmo fora de pico, fazendo `devocional_noite` virar a meia-noite (~00:09 BRT) e colidindo `git push` entre Imagens e Vídeos.
- Removido `on: schedule` dos 3 workflows, criado agendador externo gratuito `scripts/google_apps_script_scheduler.gs` (`America/Sao_Paulo`), adicionados `concurrency` + retry de `git push`, guarda anti-madrugada e anti-duplicidade no YouTube Shorts, e disparado `palavra_animo` de 26/12.

## Próximo Passo Imediato
- Colar `scripts/google_apps_script_scheduler.gs` em https://script.google.com, salvar `GITHUB_TOKEN` nas Propriedades do Script e executar `instalarGatilhos` (leva 2 minutos).
- Acompanhar o próximo ciclo diário confirmando disparos exatos em `07:00`, `08:00`, `08:10`, `15:00`, `15:10`, `20:30` e `23:30` BRT (e fechamento automático da Issue #3 pelo Watchdog após 24h verdes).

## Ambiente / Comandos Úteis
- Ativar venv (local): `.\.venv\Scripts\Activate.ps1`
- Disparar slot manual via CLI: `gh workflow run daily_posts.yml -f slot=palavra_animo`
- Disparar Short manual via CLI: `gh workflow run daily_videos.yml -f slot=palavra_animo`
- Testar geração NTLH + cards (sem publicar): `python main.py --test`
- Rodar Watchdog local: `python src/watchdog.py`
