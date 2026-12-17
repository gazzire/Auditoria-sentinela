// Sentinela fase 2: ancora de senhas e reconciliacao Drive/Gmail.
// Roda na conta do dono, fora do agente. O dono instala uma vez:
// 1. script.google.com -> Novo projeto -> cole este codigo.
// 2. Implantar -> App da Web -> executar como: eu; acesso: qualquer pessoa
//    com o link. Copie a URL e passe para a Muse (SENTINELA_ANCORA_URL).
// 3. Acionadores -> adicionar gatilho de tempo diario para reconciliar().
// A planilha "Sentinela Reconciliacao" e criada na primeira execucao.

var PLANILHA = "Sentinela Reconciliacao";

function planilha_() {
  var arquivos = DriveApp.getFilesByName(PLANILHA);
  var ss = arquivos.hasNext() ? SpreadsheetApp.open(arquivos.next()) : SpreadsheetApp.create(PLANILHA);
  ["ancoras", "reconciliacao"].forEach(function (nome) {
    if (!ss.getSheetByName(nome)) ss.insertSheet(nome);
  });
  return ss;
}

// Recebe a ancora da senha no momento da emissao (POST da Muse).
function doPost(e) {
  var dados = JSON.parse(e.postData.contents);
  var aba = planilha_().getSheetByName("ancoras");
  aba.appendRow([new Date().toISOString(), dados.senha_id, dados.hash,
                 dados.emitida_em, dados.ferramenta, dados.acao, dados.alvo]);
  return ContentService.createTextOutput(JSON.stringify({ok: true}))
    .setMimeType(ContentService.MimeType.JSON);
}

// Le os destinos por conta propria e compara com as ancoras.
function reconciliar() {
  var ss = planilha_();
  var ancoras = ss.getSheetByName("ancoras").getDataRange().getValues().slice(1)
    .map(function (l) { return {recebida_em: l[0], senha_id: l[1], emitida_em: l[3], alvo: l[6]}; });
  var desde = new Date(Date.now() - 8 * 24 * 3600 * 1000);
  var semSenha = [];

  // Drive: arquivos novos ou alterados
  var arquivos = DriveApp.searchFiles("modifiedDate > '" + desde.toISOString() + "'");
  while (arquivos.hasNext()) {
    var a = arquivos.next();
    var quando = a.getLastUpdated().toISOString();
    var ok = ancoras.some(function (s) { return s.emitida_em <= quando; });
    if (!ok) semSenha.push(["drive", a.getName(), quando]);
  }

  // Gmail: enviados
  var enviados = GmailApp.search("in:sent newer_than:8d");
  enviados.forEach(function (t) {
    var quando = t.getLastMessageDate().toISOString();
    var ok = ancoras.some(function (s) { return s.emitida_em <= quando; });
    if (!ok) semSenha.push(["gmail", t.getFirstMessageSubject(), quando]);
  });

  var aba = ss.getSheetByName("reconciliacao");
  aba.appendRow([new Date().toISOString(), "escritas_sem_senha", semSenha.length,
                 JSON.stringify(semSenha)]);
}
