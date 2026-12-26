# HANDOFF — Palavra & Paz (`palavra-paz-bot`)

## Estado Atual
- Produção 100% ativa via GitHub Actions (`windows-latest`), acionada pontualmente por Google Apps Script (`scripts/google_apps_script_scheduler.gs` em `America/Sao_Paulo`) via `workflow_dispatch` às `07:00`, `08:00`, `08:10`, `15:00`, `15:10`, `20:30` e `23:30` BRT.
- Calendário automático de **17 datas especiais cristãs evangélicas** (10 fixas + 7 móveis por ano) integrado em `src/content_generator.py`: na virada para `2026-W53` (28/12), `31/12/2026` (`dia_4`) e `01/01/2027` (`dia_5`) já serão gerados tematicamente com lookup literal NTLH e anti-repetição.
- Blindagens ativas: `concurrency` + `scripts/sync_data_git.py`, bloqueio anti-madrugada (`00:00–04:59 BRT`), anti-duplicidade nos Shorts (`data/status_publicacoes.json`) e vitrine protegida por `netlify.toml` + `[skip netlify]`.

## Última Entrega
- Implementado calendário evangélico em `src/content_generator.py` (`get_special_date_for_day`, `get_movable_special_dates`, `build_special_dates_prompt_context` + fallback temático NTLH), ignorando feriados seculares/sincréticos.
- Validado via suíte unitária `tests/test_special_dates.py` (7/7 testes OK para datas fixas/móveis de 2026 e 2027, salvaguardas doutrinárias e detecção de `31/12/2026` + `01/01/2027` em `2026-W53`).

## Próximo Passo Imediato
- Acompanhar os ciclos automáticos de 27/12 (pontualidade do Google Apps Script) e de segunda 28/12 às 07:00 BRT (regeneração automática do lote `2026-W53` já com os temas de Fim de Ano e Ano Novo).
- Opcional futuro: adicionar escopo `youtube.force-ssl` ao `token.json` para 1º comentário nos Shorts ou ativar `TIKTOK_ACCESS_TOKEN` quando aprovado.

## Ambiente / Comandos Úteis
- Ativar venv (local): `.\.venv\Scripts\Activate.ps1`
- Rodar testes do calendário evangélico: `python -m unittest tests/test_special_dates.py -v`
- Testar geração NTLH + cards (sem publicar): `python main.py --test`
- Disparar slot manual via CLI: `gh workflow run daily_posts.yml -f slot=palavra_animo`
- Rodar Watchdog local: `python src/watchdog.py`
