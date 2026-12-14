"""Interface web do DocViva: revisão de provas tipográficas.

Papel pautado, margem vermelha, marcas de revisor à mão — sem nenhum
recurso externo: CSS e JS vivem nesta string e a página funciona offline.
"""

PAGE = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DocViva — prova revisada</title>
<style>
  * { box-sizing: border-box; }
  body { margin:0; background:#e9e0cb; color:#2b2620;
         font-family: Georgia, 'Times New Roman', serif; }
  .folha { max-width: 920px; margin: 28px auto 48px; background:#fffdf6;
           border:1px solid #d8cdb4; box-shadow: 0 10px 28px rgba(60,48,25,.22);
           padding: 34px 44px 40px 104px; position:relative; }
  .folha::before { content:""; position:absolute; top:0; bottom:0; left:76px;
                   border-left:2px solid rgba(192,57,43,.5); }
  .folha::after { content:""; position:absolute; inset:0; pointer-events:none;
                  background: repeating-linear-gradient(to bottom,
                    transparent 0, transparent 31px, rgba(120,105,75,.10) 32px); }
  header .kicker { font-size:12px; letter-spacing:.28em; text-transform:uppercase;
                   color:#8a7a5c; margin:0 0 6px; }
  h1 { font-size:44px; margin:0; font-weight:normal; }
  h1 .viva { color:#b3271e; font-style:italic; }
  .slogan { font-style:italic; color:#6b5f4c; margin:6px 0 0; font-size:17px; }
  .carimbo { position:absolute; top:36px; right:40px; transform:rotate(7deg);
             border:3px double #b3271e; color:#b3271e; padding:6px 14px;
             font-size:15px; letter-spacing:.14em; text-transform:uppercase;
             border-radius:4px; opacity:.85; }
  form { display:flex; gap:10px; margin:28px 0 8px; position:relative; z-index:1; }
  input[type=text] { flex:1; font:inherit; font-size:16px; padding:10px 12px;
                     background:#fff; border:1px solid #c9bb9c; border-radius:3px; }
  button { font:inherit; font-size:16px; padding:10px 20px; cursor:pointer;
           background:#2b2620; color:#f7f1e3; border:0; border-radius:3px; }
  button:hover { background:#b3271e; }
  .nota { color:#6b5f4c; font-size:14px; font-style:italic; margin:4px 0 0; }
  .resumo { display:flex; flex-wrap:wrap; gap:12px; margin:26px 0 6px;
            position:relative; z-index:1; }
  .resumo div { border:1px solid #d8cdb4; background:#fbf7ea; padding:10px 16px;
                min-width:128px; }
  .resumo b { display:block; font-size:26px; font-weight:normal; }
  .resumo span { font-size:12px; letter-spacing:.12em; text-transform:uppercase;
                 color:#8a7a5c; }
  .resumo .ruim b { color:#b3271e; }
  h2 { font-size:22px; font-weight:normal; margin:30px 0 10px;
       border-bottom:1px solid #d8cdb4; padding-bottom:6px; }
  ol.marcas { margin:0; padding-left:30px; position:relative; z-index:1; }
  ol.marcas li { margin:0 0 16px; line-height:1.5; }
  .tipo { color:#b3271e; font-variant:small-caps; letter-spacing:.06em; }
  .onde { color:#6b5f4c; font-size:14px; }
  code { font-family:'Courier New', monospace; font-size:15px; background:#f4edda;
         padding:1px 5px; }
  code.alvo { text-decoration: underline wavy #b3271e 1.5px; text-underline-offset:4px;
              background:none; }
  .sugestao { color:#b3271e; font-style:italic; }
  .sugestao::before { content:"✎ "; font-style:normal; }
  .limpo { font-size:18px; font-style:italic; color:#3d6b35; }
  .erro { color:#b3271e; font-style:italic; }
  ul.externos { margin:0; padding-left:22px; line-height:1.6; word-break:break-all; }
  footer { margin-top:36px; color:#8a7a5c; font-size:13px; font-style:italic; }
  @media (max-width:640px){ .folha{padding:26px 20px 32px 44px}
    .folha::before{left:30px} .carimbo{display:none} h1{font-size:34px}
    form{flex-direction:column} }
</style>
</head>
<body>
<main class="folha">
  <div class="carimbo">revisado</div>
  <header>
    <p class="kicker">ARA 405 · ferramenta local e privada</p>
    <h1>Doc<span class="viva">Viva</span></h1>
    <p class="slogan">A documentação, conferida com o disco.</p>
  </header>

  <form id="form">
    <input type="text" id="pasta" placeholder="Pasta do projeto nesta máquina (ex.: /home/voce/projeto)"
           aria-label="Pasta do projeto">
    <button type="submit">Revisar a prova</button>
  </form>
  <p class="nota">Sem rede: links externos são só listados, nunca buscados.
     Abaixo, a revisão do exemplo embutido.</p>

  <section id="resultado" aria-live="polite"></section>

  <footer>DocViva roda só em 127.0.0.1 — o seu código não sai desta máquina.</footer>
</main>
<script>
const caixa = document.getElementById('resultado');
const esc = s => String(s).replace(/[&<>"']/g,
  c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

function mostrar(dados, titulo) {
  const s = dados.stats;
  let html = '<div class="resumo">'
    + '<div class="ruim"><b>' + s.total_achados + '</b><span>marcas de drift</span></div>'
    + '<div><b>' + s.arquivos_md + '</b><span>arquivos .md</span></div>'
    + '<div><b>' + s.links_locais_ok + '</b><span>links certos</span></div>'
    + '<div><b>' + s.comandos_ok + '</b><span>comandos com alvo</span></div>'
    + '<div><b>' + s.externos_listados + '</b><span>externos listados</span></div>'
    + '</div>';
  html += '<h2>' + esc(titulo) + '</h2>';
  if (!dados.findings.length) {
    html += '<p class="limpo">Nenhuma marca: a documentação confere com o disco. ✓</p>';
  } else {
    html += '<ol class="marcas">';
    for (const f of dados.findings) {
      html += '<li><span class="tipo">' + esc(f.label) + '</span> '
        + '<span class="onde">' + esc(f.file) + ':' + f.line + '</span><br>'
        + '<code class="alvo">' + esc(f.target) + '</code> — ' + esc(f.detail) + '.'
        + (f.suggestion
            ? '<br><span class="sugestao">talvez seja <code>' + esc(f.suggestion)
              + '</code></span>'
            : '')
        + '</li>';
    }
    html += '</ol>';
  }
  if (dados.external.length) {
    html += '<h2>Links externos (não buscados)</h2><ul class="externos">';
    for (const e of dados.external) {
      html += '<li>' + esc(e.url) + ' <span class="onde">(' + esc(e.file)
        + ':' + e.line + ')</span></li>';
    }
    html += '</ul>';
  }
  caixa.innerHTML = html;
}

async function carregarDemo() {
  const r = await fetch('/api/demo');
  mostrar(await r.json(), 'Marcas no exemplo embutido');
}
document.getElementById('form').addEventListener('submit', async ev => {
  ev.preventDefault();
  const pasta = document.getElementById('pasta').value.trim();
  if (!pasta) { caixa.innerHTML = '<p class="erro">Escreva o caminho da pasta.</p>'; return; }
  caixa.innerHTML = '<p class="nota">Revisando…</p>';
  const r = await fetch('/api/scan', {method:'POST',
    headers:{'Content-Type':'application/json'}, body: JSON.stringify({path:pasta})});
  const dados = await r.json();
  if (!r.ok) {
    caixa.innerHTML = '<p class="erro">' + esc(dados.error || 'Não deu para revisar.')
      + '</p>';
    return;
  }
  mostrar(dados, 'Marcas em ' + dados.root);
});
carregarDemo();
</script>
</body>
</html>
"""
