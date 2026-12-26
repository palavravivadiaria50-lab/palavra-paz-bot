/**
 * ============================================================================
 * AGENDADOR EXTERNO PONTUAL — PALAVRA & PAZ (@palavraepaz.oficial)
 * Google Apps Script -> GitHub Actions (workflow_dispatch)
 * ============================================================================
 *
 * POR QUE ESTE SCRIPT EXISTE:
 * O agendador interno `on: schedule` do GitHub Actions sofre atrasos de 4h a 7h
 * na fila global. Já chamadas via `workflow_dispatch` (API) iniciam em < 5 segundos!
 *
 * COMO CONFIGURAR (2 MINUTOS):
 * 1. Acesse https://script.google.com/ e clique em "+ Novo projeto".
 * 2. Renomeie o projeto para: "Agendador Palavra e Paz".
 * 3. Apague tudo que estiver no editor `Código.gs` e cole este arquivo inteiro. Salve (Ctrl+S).
 * 4. Crie um Token no GitHub (com acesso ao repositório palavravivadiaria50-lab/palavra-paz-bot):
 *    - Acesse: https://github.com/settings/tokens/new
 *    - Note: "Google Apps Script - Palavra e Paz"
 *    - Expiration: "No expiration" (ou 1 ano)
 *    - Marque os escopos: [x] repo  e  [x] workflow
 *    - Clique em "Generate token" e copie o código gerado (`ghp_...`).
 * 5. No Google Apps Script, clique no ícone de Engrenagem (⚙️ Configurações do projeto) à esquerda:
 *    - Role até o final em "Propriedades do script" -> "Adicionar propriedade do script".
 *    - Propriedade: GITHUB_TOKEN
 *    - Valor: cole o seu token `ghp_...` e clique em "Salvar propriedades do script".
 * 6. Volte ao editor (`< > Editor`), selecione a função `instalarGatilhos` na barra superior
 *    e clique em "Executar" (autorize a sua conta Google quando solicitado).
 * 7. Pronto! Veja no registro de execução a mensagem de confirmação "✅ TUDO PRONTO!".
 */

const GITHUB_REPO = "palavravivadiaria50-lab/palavra-paz-bot";
const GITHUB_REF = "main";
const TIMEZONE = "America/Sao_Paulo";
const CATCHUP_WINDOW_MINUTES = 20; // Janela de tolerância caso um minuto do Google atrase

// Grade Oficial em Horário de Brasília (BRT - America/Sao_Paulo)
const GRADE_BRT = [
  { id: "0700_dev_manha",   hora: 7,  minuto: 0,  workflow: "daily_posts.yml",  inputs: { slot: "devocional_manha" } },
  { id: "0800_vers_img",    hora: 8,  minuto: 0,  workflow: "daily_posts.yml",  inputs: { slot: "versiculo_dia" } },
  { id: "0810_vers_short",  hora: 8,  minuto: 10, workflow: "daily_videos.yml", inputs: { slot: "versiculo_dia" } },
  { id: "1500_animo_img",   hora: 15, minuto: 0,  workflow: "daily_posts.yml",  inputs: { slot: "palavra_animo" } },
  { id: "1510_animo_short", hora: 15, minuto: 10, workflow: "daily_videos.yml", inputs: { slot: "palavra_animo" } },
  { id: "2030_dev_noite",   hora: 20, minuto: 30, workflow: "daily_posts.yml",  inputs: { slot: "devocional_noite" } },
  { id: "2330_watchdog",    hora: 23, minuto: 30, workflow: "watchdog.yml",     inputs: {} }
];

/**
 * 1) RODE ESTA FUNÇÃO UMA ÚNICA VEZ NO EDITOR PARA ATIVAR O AGENDADOR AUTOMÁTICO!
 */
function instalarGatilhos() {
  testarConexaoGitHub();

  // Remove gatilhos antigos para nunca duplicar
  const triggers = ScriptApp.getProjectTriggers();
  for (const t of triggers) {
    ScriptApp.deleteTrigger(t);
  }

  // Cria verificador leve a cada 1 minuto (< 1% da cota gratuita diária do Google)
  ScriptApp.newTrigger("tickAgendador")
    .timeBased()
    .everyMinutes(1)
    .create();

  Logger.log("✅ TUDO PRONTO! Gatilho automático instalado no fuso " + TIMEZONE + ".");
  Logger.log("Grade ativa: 07:00, 08:00, 08:10, 15:00, 15:10, 20:30 e 23:30 BRT.");
}

/**
 * 2) FUNÇÃO EXECUTADA AUTOMATICAMENTE A CADA MINUTO PELO GOOGLE
 */
function tickAgendador() {
  const agora = new Date();
  const dataBrt = Utilities.formatDate(agora, TIMEZONE, "yyyy-MM-dd");
  const horaBrt = parseInt(Utilities.formatDate(agora, TIMEZONE, "HH"), 10);
  const minBrt = parseInt(Utilities.formatDate(agora, TIMEZONE, "mm"), 10);
  const agoraTotalMin = horaBrt * 60 + minBrt;

  // Filtro rápido em memória: sai imediatamente (<10ms) fora das janelas de disparo
  const candidatos = GRADE_BRT.filter(function (item) {
    const alvoMin = item.hora * 60 + item.minuto;
    return agoraTotalMin >= alvoMin && agoraTotalMin <= (alvoMin + CATCHUP_WINDOW_MINUTES);
  });

  if (candidatos.length === 0) {
    return;
  }

  const props = PropertiesService.getScriptProperties();
  for (const item of candidatos) {
    const propKey = "LAST_RUN_" + item.id;
    if (props.getProperty(propKey) === dataBrt) {
      continue; // Já disparado hoje
    }

    const ok = dispararWorkflowGitHub(item.workflow, item.inputs);
    if (ok) {
      props.setProperty(propKey, dataBrt);
      Logger.log(
        "[DISPARADO] " + dataBrt + " " +
        String(horaBrt).padStart(2, "0") + ":" + String(minBrt).padStart(2, "0") +
        " BRT -> " + item.id + " (" + item.workflow + ")"
      );
    }
  }
}

/**
 * 3) VALIDA O GITHUB_TOKEN E AS PERMISSÕES DO REPOSITÓRIO SEM PUBLICAR NADA
 */
function testarConexaoGitHub() {
  const token = obterToken_();
  const url = "https://api.github.com/repos/" + GITHUB_REPO + "/actions/workflows";
  const resp = UrlFetchApp.fetch(url, {
    method: "get",
    headers: headersGitHub_(token),
    muteHttpExceptions: true
  });

  const code = resp.getResponseCode();
  if (code !== 200) {
    throw new Error(
      "Falha ao autenticar no GitHub (HTTP " + code + "): " + resp.getContentText()
    );
  }
  const data = JSON.parse(resp.getContentText());
  Logger.log(
    "Conexão GitHub OK! Repositório: " + GITHUB_REPO +
    " (" + data.total_count + " workflows encontrados)."
  );
}

/**
 * Envia POST /dispatches para a API oficial do GitHub Actions
 */
function dispararWorkflowGitHub(workflowFile, inputsObj) {
  const token = obterToken_();
  const url =
    "https://api.github.com/repos/" + GITHUB_REPO +
    "/actions/workflows/" + workflowFile + "/dispatches";

  const payload = { ref: GITHUB_REF };
  if (inputsObj && Object.keys(inputsObj).length > 0) {
    payload.inputs = inputsObj;
  }

  const resp = UrlFetchApp.fetch(url, {
    method: "post",
    contentType: "application/json",
    headers: headersGitHub_(token),
    payload: JSON.stringify(payload),
    muteHttpExceptions: true
  });

  const code = resp.getResponseCode();
  if (code === 204 || code === 200) {
    return true;
  }

  Logger.log(
    "[ERRO GITHUB] HTTP " + code + " ao disparar " + workflowFile + ": " + resp.getContentText()
  );
  return false;
}

function obterToken_() {
  const token = (PropertiesService.getScriptProperties().getProperty("GITHUB_TOKEN") || "").trim();
  if (!token) {
    throw new Error(
      "GITHUB_TOKEN não encontrado! Vá em Configurações do Projeto (⚙️) -> Propriedades do script e adicione GITHUB_TOKEN."
    );
  }
  return token;
}

function headersGitHub_(token) {
  return {
    "Authorization": "Bearer " + token,
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
    "User-Agent": "palavra-paz-gas-scheduler"
  };
}
