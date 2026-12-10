# HANDOFF — Palavra & Paz (`palavra-paz-bot`)

## Estado Atual
- Produção ativa via GitHub Actions (`windows-latest`): 4 slots diários IG/FB (`daily_posts.yml`), 2 Shorts/dia no YouTube (`daily_videos.yml`) e `watchdog.yml` às 23:30 BRT.
- Lote semanal (`data/weekly_batch.json`, `semana_iso: 2026-W50`) com expiração automática semanal e anti-repetição anual (`historico_versiculos.json` com 133 refs + `historico_devocionais.json` com 28 títulos), persistidos via `[skip netlify]`.
- TikTok permanece em `TIKTOK_DRY_RUN='true'` aguardando aprovação do app; 1º comentário do YouTube aguarda escopo `youtube.force-ssl` no `token.json`.
- Vitrine `links/` (`https://palavraepaz.netlify.app`) protegida por `netlify.toml` + `[skip netlify]` (~60 créditos até 19/12/2026).

## Última Entrega
- Corrigida reutilização infinita de `data/weekly_batch.json` em 10/12/2026: adicionada chave `semana_iso` (`America/Sao_Paulo`), regeneração automática em virada de semana ou repetição, histórico de títulos (`data/historico_devocionais.json`), janela de 500 refs no prompt e persistência nos workflows `daily_posts.yml` e `daily_videos.yml`.
- Validado ao vivo: 28/28 versículos inéditos e 100% literais na NTLH (`2026-W50`).

## Próximo Passo Imediato
- Re-autorizar `token.json` com escopo `youtube.force-ssl` (opcional, para ativar 1º comentário automático no YouTube) ou aguardar aprovação do TikTok for Developers.
- Evitar alterações em `links/` até a renovação dos créditos do Netlify em 19/12/2026.

## Ambiente / Comandos Úteis
- Ativar venv (local): `.\.venv\Scripts\Activate.ps1`
- Testar geração NTLH + cards (sem publicar): `python main.py --test`
- Testar vídeo curto (dry-run): `python src/video_publisher.py --slot versiculo_dia --dry-run`
- Rodar Watchdog local: `python src/watchdog.py`
