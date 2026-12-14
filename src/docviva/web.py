"""Interface web do DocViva: mesa de revisão tipográfica.

Uma prova de impressão em papel jornal sobre a mesa do revisor: régua
metálica à esquerda, marcas de corte e barra de cor no topo, trechos
impressos à esquerda e as correções manuscritas em vermelho na margem
direita, ligadas ao trecho por um traço de lápis. Sem nenhum recurso
externo: CSS, SVG e JS vivem nesta string e a página funciona offline.
"""

PAGE = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DocViva — prova revisada</title>
<style>
  * { box-sizing: border-box; }
  :root {
    --tinta:#26221c; --apagado:#5d5342; --vermelho:#a51f16;
    --papel:#f4efe1; --papel2:#efe8d6; --fio:#c9bda0;
    --mao:"Segoe Script","Bradley Hand","Comic Sans MS",cursive;
    --impresso:Georgia,"Times New Roman",serif;
    --maquina:"Courier New",Courier,monospace;
  }
  body { margin:0; color:var(--tinta); font-family:var(--impresso);
    background:
      radial-gradient(120% 90% at 50% 0%, rgba(255,214,150,.14), transparent 55%),
      repeating-linear-gradient(to bottom, #4a3826 0 118px, #43321f 118px 121px,
        #503d2a 121px 238px, #43321f 238px 241px);
    min-height:100vh; }
  .mesa { position:relative; max-width:1120px; margin:0 auto;
          padding:42px 26px 84px 18px; }

  /* régua metálica encostada na prova */
  .regua { position:absolute; left:2px; top:120px; bottom:120px; width:36px;
    background:linear-gradient(to right,#8f9296,#c9ccd0 30%,#a8abb0 70%,#7e8186);
    border:1px solid #6d7075; border-radius:3px;
    box-shadow:2px 3px 8px rgba(0,0,0,.45); z-index:2; }
  .regua::before { content:""; position:absolute; inset:0 0 0 auto; width:16px;
    background:
      repeating-linear-gradient(to bottom, transparent 0 9px,
        rgba(38,34,28,.75) 9px 10px),
      repeating-linear-gradient(to bottom, transparent 0 49px,
        rgba(38,34,28,.9) 49px 51px);
    background-size:8px 100%, 15px 100%; background-repeat:no-repeat;
    background-position:right top, right top; }
  .regua ol { list-style:none; margin:0; padding:14px 0; height:100%;
    display:flex; flex-direction:column; justify-content:space-between;
    font-family:var(--maquina); font-size:10px; color:#33363a; }
  .regua li { padding-left:4px; }

  /* a folha de prova */
  .prova { position:relative; margin-left:58px; transform:rotate(-.35deg);
    background:
      repeating-linear-gradient(to bottom, transparent 0 27px,
        rgba(120,105,75,.055) 27px 28px),
      linear-gradient(105deg, var(--papel), var(--papel2) 78%, #e9e0ca);
    box-shadow:0 22px 44px rgba(0,0,0,.5), 0 3px 0 rgba(0,0,0,.25);
    padding:26px 46px 42px 52px; }
  .corte { position:absolute; width:22px; height:22px; opacity:.55; }
  .corte::before,.corte::after { content:""; position:absolute; background:#26221c; }
  .corte::before { width:22px; height:1px; top:10px; }
  .corte::after { width:1px; height:22px; left:10px; }
  .corte.no { top:8px; left:8px; } .corte.ne { top:8px; right:8px; }
  .corte.so { bottom:8px; left:8px; } .corte.se { bottom:8px; right:8px; }
  .barra-cor { display:flex; height:9px; margin:2px 34px 14px;
               border:1px solid rgba(38,34,28,.35); }
  .barra-cor i { flex:1; }
  .slug { display:flex; justify-content:space-between; gap:14px; flex-wrap:wrap;
    font-family:var(--maquina); font-size:11.5px; letter-spacing:.14em;
    text-transform:uppercase; color:var(--apagado);
    border-bottom:1px solid var(--fio); padding-bottom:7px; }

  header { text-align:center; margin-top:16px; }
  header .edicao { font-size:12px; letter-spacing:.34em; text-transform:uppercase;
                   color:var(--apagado); margin:0; }
  h1 { font-size:clamp(52px,9vw,86px); line-height:.95; margin:4px 0 2px;
       font-weight:normal; letter-spacing:-.01em; }
  h1 .viva { color:var(--vermelho); font-style:italic; }
  .slogan { font-style:italic; font-size:18px; color:var(--apagado); margin:4px 0 0; }
  .filete { border-top:4px solid var(--tinta); margin-top:16px; position:relative; }
  .filete::after { content:""; position:absolute; left:0; right:0; top:3px;
                   border-top:1px solid var(--tinta); }
  .data-linha { display:flex; justify-content:space-between; gap:12px; flex-wrap:wrap;
    font-size:12.5px; letter-spacing:.16em; text-transform:uppercase;
    color:var(--apagado); padding:9px 2px 0; }

  /* ordem de revisão: papelzinho preso à prova */
  .ordem { margin:26px 0 4px auto; max-width:640px; transform:rotate(.5deg);
    background:#fbf7ea; border:1px dashed #b3a37f; padding:14px 18px 16px;
    box-shadow:0 4px 12px rgba(60,48,25,.18); position:relative; }
  .ordem::before { content:""; position:absolute; top:-11px; left:50%;
    width:110px; height:20px; transform:translateX(-50%) rotate(-2deg);
    background:rgba(226,205,150,.65); border-left:1px dashed rgba(120,105,75,.5);
    border-right:1px dashed rgba(120,105,75,.5); }
  .ordem label { font-family:var(--mao); color:var(--vermelho); font-size:19px;
                 display:block; margin-bottom:4px; }
  .ordem .campos { display:flex; gap:14px; align-items:flex-end; }
  .ordem input { flex:1; min-width:0; font-family:var(--maquina); font-size:15px;
    color:var(--tinta); background:transparent; border:0;
    border-bottom:2px dotted #8a7a5c; padding:7px 2px; }
  .ordem input:focus { outline:2px solid var(--vermelho); outline-offset:3px; }
  .ordem button { font-family:var(--impresso); font-size:14px; letter-spacing:.18em;
    text-transform:uppercase; cursor:pointer; color:var(--vermelho);
    background:transparent; border:3px double var(--vermelho); border-radius:4px;
    padding:8px 16px; transform:rotate(-2deg); }
  .ordem button:hover { background:rgba(165,31,22,.08); transform:rotate(0); }
  .ordem button:focus-visible { outline:2px solid var(--tinta); outline-offset:3px; }
  .nota { font-size:13.5px; font-style:italic; color:var(--apagado);
          margin:8px 0 0; text-align:right; }

  /* ficha da prova: pontilhado de sumário, sem cartões */
  .ficha { position:relative; margin:30px 0 6px; padding:14px 150px 10px 0;
           border-top:1px solid var(--fio); border-bottom:1px solid var(--fio); }
  .ficha h2, h2.secao { font-size:15px; letter-spacing:.26em; text-transform:uppercase;
    font-weight:normal; margin:0 0 10px; }
  .ficha ul { list-style:none; margin:0; padding:0; columns:2; column-gap:44px;
              font-size:15.5px; }
  .ficha li { display:flex; align-items:baseline; gap:8px; margin:0 0 7px;
              break-inside:avoid; }
  .ficha .pontos { flex:1; border-bottom:2px dotted #b3a37f; }
  .ficha b { font-weight:normal; font-family:var(--maquina); }
  .total-marcas { position:absolute; right:6px; top:50%; width:118px; height:118px;
    transform:translateY(-50%) rotate(-7deg); border:3px solid var(--vermelho);
    border-radius:48% 52% 55% 45% / 52% 46% 54% 48%;
    color:var(--vermelho); font-family:var(--mao); text-align:center;
    display:flex; flex-direction:column; justify-content:center; line-height:1.05; }
  .total-marcas b { font-size:40px; font-weight:normal; }
  .total-marcas span { font-size:17px; }
  .total-marcas.limpo { border-color:#3d6b35; color:#3d6b35; font-size:19px;
                        padding:0 10px; }

  h2.secao { margin:32px 0 2px; border-bottom:3px double var(--tinta);
             padding-bottom:7px; }
  .sinais { font-family:var(--mao); color:var(--vermelho); font-size:17px;
            text-align:right; margin:8px 0 0; transform:rotate(-.6deg); }
  .sinais b { font-weight:normal; text-decoration:underline wavy rgba(165,31,22,.6) 1px;
              text-underline-offset:4px; }

  /* trecho impresso + correção na margem, ligados pelo traço */
  .linha { display:grid; grid-template-columns:minmax(0,1fr) 252px;
           column-gap:66px; padding:16px 0 15px;
           border-bottom:1px solid rgba(201,189,160,.75); }
  .trecho { position:relative; padding-left:46px; line-height:1.5; }
  .trecho .num { position:absolute; left:0; top:-2px; width:32px; height:32px;
    border:2.5px solid var(--vermelho); border-radius:50% 46% 54% 48%;
    color:var(--vermelho); font-family:var(--mao); font-size:17px;
    display:flex; align-items:center; justify-content:center;
    transform:rotate(-5deg); }
  .trecho .tipo { font-variant:small-caps; letter-spacing:.08em;
                  color:var(--vermelho); font-size:16px; }
  .trecho .onde { font-family:var(--maquina); font-size:13px; color:var(--apagado); }
  .trecho code.alvo { font-family:var(--maquina); font-size:16.5px;
    text-decoration:line-through rgba(165,31,22,.75) 2px,
      underline wavy var(--vermelho) 1.5px; text-underline-offset:5px;
    word-break:break-all; }
  .trecho .detalhe { margin:3px 0 0; font-size:15.5px; color:#3d372c; }
  .margem { position:relative; align-self:start; margin-top:8px;
    font-family:var(--mao); color:var(--vermelho); font-size:19px; line-height:1.3; }
  .linha:nth-child(odd) .margem { transform:rotate(-1.4deg); }
  .linha:nth-child(even) .margem { transform:rotate(.9deg); }
  .margem::before { content:""; position:absolute; left:-64px; top:16px; width:56px;
    border-top:2.5px solid var(--vermelho); transform:rotate(-3deg);
    border-radius:50%; }
  .margem::after { content:"^"; position:absolute; left:-17px; top:2px;
    font-size:22px; transform:rotate(90deg); }
  .margem svg { vertical-align:-7px; margin-right:7px; }
  .margem .talvez { display:block; margin-top:3px; }
  .margem .talvez code { font-family:var(--mao); font-size:19px;
    text-decoration:underline; text-underline-offset:4px; word-break:break-all; }
  .vale { font-family:var(--mao); color:#3d6b35; font-size:22px; margin:20px 0 6px;
          transform:rotate(-1deg); }
  .vale .stet { text-decoration:underline dotted #3d6b35 3px;
                text-underline-offset:6px; }
  .erro { font-family:var(--mao); color:var(--vermelho); font-size:21px;
          margin:24px 0; transform:rotate(-.8deg); }

  .rodape-notas { margin-top:34px; border-top:1px solid var(--tinta);
                  padding-top:10px; font-size:13.5px; color:var(--apagado); }
  .rodape-notas h2 { font-size:12.5px; letter-spacing:.22em; text-transform:uppercase;
                     font-weight:normal; color:var(--tinta); margin:0 0 6px; }
  .rodape-notas ul { margin:0; padding-left:18px; line-height:1.65;
                     word-break:break-all; }
  .rodape-notas .onde { font-family:var(--maquina); font-size:12px; }
  footer { margin-top:36px; text-align:center; font-size:12px;
    letter-spacing:.24em; text-transform:uppercase; color:var(--apagado); }

  /* lápis vermelho descansando sobre a folha */
  .lapis { position:absolute; right:-34px; bottom:6px; width:300px; max-width:56vw;
    transform:rotate(-24deg); filter:drop-shadow(3px 5px 5px rgba(0,0,0,.35));
    pointer-events:none; z-index:3; }

  @media (max-width:820px) {
    .mesa { padding:22px 12px 64px 6px; }
    .regua { width:20px; top:70px; bottom:70px; }
    .regua ol { display:none; }
    .prova { margin-left:30px; padding:20px 20px 34px 24px; }
    .ficha { padding-right:0; }
    .ficha ul { columns:1; }
    .total-marcas { position:static; transform:rotate(-5deg); margin:12px 0 4px auto; }
    .linha { grid-template-columns:minmax(0,1fr); row-gap:6px; }
    .margem { margin:2px 0 0 46px; border-left:2px dashed rgba(165,31,22,.55);
              padding-left:14px; }
    .margem::before,.margem::after { display:none; }
    .ordem .campos { flex-direction:column; align-items:stretch; }
    .lapis { width:210px; right:-16px; }
  }
  @media (prefers-reduced-motion:reduce) {
    .prova,.ordem,.margem,.total-marcas { transform:none; }
  }
</style>
</head>
<body>
<div class="mesa">
  <div class="regua" aria-hidden="true">
    <ol><li>0</li><li>5</li><li>10</li><li>15</li><li>20</li><li>25</li><li>30</li></ol>
  </div>

  <main class="prova">
    <span class="corte no" aria-hidden="true"></span>
    <span class="corte ne" aria-hidden="true"></span>
    <span class="corte so" aria-hidden="true"></span>
    <span class="corte se" aria-hidden="true"></span>
    <div class="barra-cor" aria-hidden="true">
      <i style="background:#26221c"></i><i style="background:#3d6b7a"></i>
      <i style="background:#a51f16"></i><i style="background:#d9a441"></i>
      <i style="background:#8a7a5c"></i><i style="background:#5d5342"></i>
      <i style="background:#c9bda0"></i><i style="background:#f4efe1"></i>
    </div>
    <p class="slug"><span>Prova nº 405</span><span>documentação × disco</span>
       <span>127.0.0.1:4050 · sem rede</span></p>

    <header>
      <p class="edicao">ARA 405 · ferramenta local e privada</p>
      <h1>Doc<span class="viva">Viva</span></h1>
      <p class="slogan">A documentação, conferida com o disco.</p>
      <div class="filete" aria-hidden="true"></div>
      <p class="data-linha"><span>revisão de provas</span>
         <span>links · âncoras · caminhos · comandos</span>
         <span>externos só listados</span></p>
    </header>

    <form class="ordem" id="form">
      <label for="pasta">revisar outra pasta desta máquina →</label>
      <div class="campos">
        <input type="text" id="pasta" autocomplete="off" spellcheck="false"
               placeholder="/home/voce/projeto">
        <button type="submit">Revisar</button>
      </div>
      <p class="nota">Abaixo, a prova do exemplo embutido, já marcada.</p>
    </form>

    <section id="resultado" aria-live="polite"></section>

    <footer>Composto e revisado nesta máquina · o código não sai daqui</footer>
  </main>

  <svg class="lapis" viewBox="0 0 320 44" aria-hidden="true" focusable="false">
    <polygon points="6,22 52,8 52,36" fill="#e8c898"/>
    <polygon points="6,22 26,16 26,28" fill="#a51f16"/>
    <rect x="52" y="8" width="196" height="28" fill="#b3271e"/>
    <rect x="52" y="8" width="196" height="9" fill="#cf4438"/>
    <rect x="52" y="27" width="196" height="9" fill="#8c1a12"/>
    <rect x="248" y="8" width="30" height="28" fill="#b9bcc0"/>
    <rect x="254" y="8" width="4" height="28" fill="#8f9296"/>
    <rect x="266" y="8" width="4" height="28" fill="#8f9296"/>
    <rect x="278" y="10" width="34" height="24" rx="5" fill="#d99a94"/>
  </svg>
</div>

<script>
const caixa = document.getElementById('resultado');
const esc = s => String(s).replace(/[&<>"']/g,
  c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

/* sinais clássicos de revisor, desenhados à mão em SVG */
const SINAIS = {
  link: '<svg width="38" height="34" viewBox="0 0 38 34" aria-hidden="true">'
    + '<path d="M30 5 C14 3 5 12 8 20 C11 29 26 29 27 21 C28 14 17 13 15 19 '
    + 'C13 26 24 30 35 26" fill="none" stroke="#a51f16" stroke-width="2.6" '
    + 'stroke-linecap="round"/></svg>',
  ancora: '<svg width="34" height="34" viewBox="0 0 34 34" aria-hidden="true">'
    + '<path d="M4 27 L17 7 L30 27 M17 7 L17 30" fill="none" stroke="#a51f16" '
    + 'stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  caminho: '<svg width="40" height="34" viewBox="0 0 40 34" aria-hidden="true">'
    + '<path d="M5 12 C15 4 26 4 34 11 M34 11 l-7 -1 M34 11 l-2 7 '
    + 'M35 23 C25 31 14 31 6 24 M6 24 l7 1 M6 24 l2 -7" fill="none" '
    + 'stroke="#a51f16" stroke-width="2.4" stroke-linecap="round" '
    + 'stroke-linejoin="round"/></svg>',
  comando: '<svg width="36" height="34" viewBox="0 0 36 34" aria-hidden="true">'
    + '<ellipse cx="17" cy="17" rx="14" ry="13" fill="none" stroke="#a51f16" '
    + 'stroke-width="2.5" transform="rotate(-6 17 17)"/>'
    + '<text x="17" y="24" text-anchor="middle" font-size="19" fill="#a51f16" '
    + 'font-family="Georgia,serif">?</text></svg>'
};
const NOTAS = {
  link: 'deleatur — o destino sumiu!',
  ancora: 'inserir título? âncora órfã',
  caminho: 'este caminho não confere',
  comando: 'sem alvo — conferir a receita'
};

function mostrar(dados, titulo) {
  const s = dados.stats;
  const ficha = [
    ['arquivos Markdown lidos', s.arquivos_md],
    ['títulos (âncoras possíveis)', s.titulos],
    ['links locais certos', s.links_locais_ok],
    ['âncoras certas', s.ancoras_ok],
    ['caminhos citados certos', s.caminhos_ok],
    ['comandos com alvo', s.comandos_ok],
    ['externos só listados †', s.externos_listados]
  ];
  let html = '<div class="ficha"><h2>Ficha da prova</h2><ul>';
  for (const [nome, valor] of ficha) {
    html += '<li><span>' + nome + '</span><span class="pontos"></span>'
      + '<b>' + valor + '</b></li>';
  }
  html += '</ul>';
  html += s.total_achados
    ? '<p class="total-marcas"><b>' + s.total_achados + '</b><span>marcas!</span></p>'
    : '<p class="total-marcas limpo">stet — vale o impresso</p>';
  html += '</div>';

  html += '<h2 class="secao">' + esc(titulo) + '</h2>';
  if (!dados.findings.length) {
    html += '<p class="vale"><span class="stet">stet</span> — nenhuma marca: '
      + 'a documentação confere com o disco. ✓</p>';
  } else {
    html += '<p class="sinais">sinais da margem: <b>deleatur</b> apaga · '
      + '<b>^</b> insere · <b>⇄</b> troca o caminho · <b>?</b> confere o alvo</p>';
    dados.findings.forEach((f, i) => {
      html += '<article class="linha"><div class="trecho">'
        + '<span class="num" aria-hidden="true">' + (i + 1) + '</span>'
        + '<span class="tipo">' + esc(f.label) + '</span> '
        + '<span class="onde">' + esc(f.file) + ':' + f.line + '</span><br>'
        + '<code class="alvo">' + esc(f.target) + '</code>'
        + '<p class="detalhe">' + esc(f.detail) + '.</p></div>'
        + '<p class="margem">' + (SINAIS[f.kind] || '')
        + esc(NOTAS[f.kind] || 'conferir')
        + (f.suggestion
            ? '<span class="talvez">talvez seja <code>' + esc(f.suggestion)
              + '</code> ?</span>'
            : '')
        + '</p></article>';
    });
  }
  if (dados.external.length) {
    html += '<section class="rodape-notas"><h2>† Notas de rodapé — '
      + 'links externos (não buscados)</h2><ul>';
    for (const e of dados.external) {
      html += '<li>' + esc(e.url) + ' <span class="onde">(' + esc(e.file)
        + ':' + e.line + ')</span></li>';
    }
    html += '</ul></section>';
  }
  caixa.innerHTML = html;
}

async function carregarDemo() {
  const r = await fetch('/api/demo');
  mostrar(await r.json(), 'Marcas na margem do exemplo embutido');
}
document.getElementById('form').addEventListener('submit', async ev => {
  ev.preventDefault();
  const pasta = document.getElementById('pasta').value.trim();
  if (!pasta) {
    caixa.innerHTML = '<p class="erro">escreva o caminho da pasta, por favor…</p>';
    return;
  }
  caixa.innerHTML = '<p class="erro">revisando a prova…</p>';
  const r = await fetch('/api/scan', {method:'POST',
    headers:{'Content-Type':'application/json'}, body: JSON.stringify({path:pasta})});
  const dados = await r.json();
  if (!r.ok) {
    caixa.innerHTML = '<p class="erro">' + esc(dados.error || 'Não deu para revisar.')
      + '</p>';
    return;
  }
  mostrar(dados, 'Marcas na margem de ' + dados.root);
});
carregarDemo();
</script>
</body>
</html>
"""
