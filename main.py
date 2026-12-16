<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>AlphaScope Pro | Mente Inversionista</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
  <style>
    body { background-color: #090d16; color: #f1f5f9; font-family: system-ui, -apple-system, sans-serif; }
    .card { background-color: #111827; border: 1px solid #1f2937; border-radius: 0.75rem; }
    .nav-item { display: flex; align-items: center; gap: 0.75rem; width: 100%; padding: 0.65rem 0.9rem; border-radius: 0.6rem; font-size: 0.875rem; font-weight: 500; transition: all 0.15s; text-align: left; }
    .nav-active { background-color: #2563eb; color: #ffffff; }
    .nav-inactive { color: #9ca3af; }
    .nav-inactive:hover { background-color: #1f2937; color: #f3f4f6; }
  </style>
</head>
<body class="min-h-screen flex flex-col md:flex-row">

  <!-- MENÚ LATERAL IZQUIERDO (SIDEBAR) -->
  <aside class="w-full md:w-64 bg-gray-950 border-b md:border-b-0 md:border-r border-gray-800 flex flex-col justify-between shrink-0">
    <div class="p-4">
      <div class="flex items-center gap-3 pb-4 mb-4 border-b border-gray-800">
        <div class="w-10 h-10 rounded-xl bg-blue-600 flex items-center justify-center font-extrabold text-xl text-white shadow-lg shadow-blue-600/20">α</div>
        <div>
          <h1 class="font-bold text-base leading-tight text-white">AlphaScope <span class="text-blue-400">Pro</span></h1>
          <p class="text-[11px] text-gray-400">Mente Inversionista</p>
        </div>
      </div>

      <p class="px-2 mb-2 text-[10px] font-semibold uppercase tracking-wider text-gray-500">Módulos de Análisis</p>
      <nav class="flex md:flex-col gap-1.5 overflow-x-auto pb-2 md:pb-0">
        <button onclick="switchTab('analisis')" id="btn-analisis" class="nav-item nav-active whitespace-nowrap">
          <span>📊</span> <span>Análisis & Scoring</span>
        </button>
        <button onclick="switchTab('empresa')" id="btn-empresa" class="nav-item nav-inactive whitespace-nowrap">
          <span>🏢</span> <span>Sobre la Empresa</span>
        </button>
        <button onclick="switchTab('portafolio')" id="btn-portafolio" class="nav-item nav-inactive whitespace-nowrap">
          <span>💼</span> <span>Mi Portafolio</span>
        </button>
        <button onclick="switchTab('mercados')" id="btn-mercados" class="nav-item nav-inactive whitespace-nowrap">
          <span>🌎</span> <span>Bolsas del Mundo</span>
        </button>
        <button onclick="switchTab('chat')" id="btn-chat" class="nav-item nav-inactive whitespace-nowrap">
          <span>🤖</span> <span>Asesor IA</span>
        </button>
        <button onclick="switchTab('sugerencias')" id="btn-sugerencias" class="nav-item nav-inactive whitespace-nowrap">
          <span>💡</span> <span>Sugerencias</span>
        </button>
      </nav>
    </div>

    <div class="p-4 border-t border-gray-800/80 hidden md:block">
      <div id="apiStatusBadge" class="text-xs px-3 py-2 rounded-lg bg-amber-950/60 text-amber-300 border border-amber-800/60 text-center">
        Conectando servidor...
      </div>
      <p class="text-[10px] text-gray-500 mt-3 leading-relaxed">
        Análisis fundamental cuantitativo. Uso educativo, no constituye asesoría financiera regulada.
      </p>
    </div>
  </aside>

  <!-- CONTENIDO PRINCIPAL DERECHO -->
  <div class="flex-1 flex flex-col min-w-0">

    <!-- Barra Superior con Autocompletado -->
    <header class="bg-gray-950/90 border-b border-gray-800 px-6 py-4 sticky top-0 z-30 backdrop-blur">
      <div class="max-w-6xl mx-auto flex flex-col sm:flex-row gap-3 items-stretch sm:items-center">
        <div class="relative flex-1">
          <div class="flex items-center bg-gray-900 border border-gray-700 rounded-lg px-3 focus-within:border-blue-500">
            <span class="text-gray-400 text-sm mr-2">🔍</span>
            <input id="tickerInput" type="text" value="MSFT" autocomplete="off"
              placeholder="Escribe nombre o ticker (ej. Sea, Nvidia, Walmart, AAPL, WALMEX.MX)..."
              oninput="handleSearchInput(this.value)"
              onkeydown="if(event.key==='Enter'){ hideSuggestions(); analyzeTicker(); }"
              class="w-full bg-transparent py-2 text-sm text-white focus:outline-none" />
          </div>
          <!-- Lista desplegable de autocompletado -->
          <div id="autocompleteDropdown" class="hidden absolute left-0 right-0 mt-1 bg-gray-900 border border-gray-700 rounded-lg shadow-2xl z-50 max-h-64 overflow-y-auto divide-y divide-gray-800"></div>
        </div>

        <div class="flex gap-2">
          <button onclick="hideSuggestions(); analyzeTicker()" id="analyzeBtn"
            class="bg-blue-600 hover:bg-blue-500 text-white text-sm font-semibold px-5 py-2 rounded-lg transition">
            Analizar Reportes
          </button>
          <button onclick="addCurrentToPortfolio()"
            class="bg-emerald-600/20 hover:bg-emerald-600/30 text-emerald-300 border border-emerald-700/50 text-sm font-medium px-4 py-2 rounded-lg transition">
            + Portafolio
          </button>
        </div>
      </div>

      <div id="loadingNotice" class="max-w-6xl mx-auto hidden mt-2.5 text-xs text-blue-300">
        Extrayendo estados financieros y calculando ratios teóricos...
      </div>
      <div id="errorNotice" class="max-w-6xl mx-auto hidden mt-2.5 text-xs text-red-300 bg-red-950/50 border border-red-800 rounded-lg p-2.5"></div>
    </header>

    <!-- ÁREA DE MÓDULOS -->
    <main class="flex-1 p-6 max-w-6xl w-full mx-auto">

      <!-- 1. ANÁLISIS Y SCORING -->
      <div id="tab-analisis" class="space-y-6">
        <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <!-- Tarjeta de Veredicto -->
          <div class="card p-6 flex flex-col justify-between">
            <div>
              <div class="flex justify-between items-start gap-2">
                <div>
                  <span id="compExchange" class="text-[11px] px-2 py-0.5 rounded bg-gray-800 text-gray-300">NASDAQ</span>
                  <h2 id="compName" class="text-xl font-bold mt-1.5 text-white">Microsoft Corporation</h2>
                  <p id="compSector" class="text-xs text-gray-400">Technology</p>
                </div>
                <div class="text-right">
                  <span class="text-xs text-gray-400">Precio</span>
                  <p id="compPrice" class="text-2xl font-bold text-white">$438.50</p>
                </div>
              </div>

              <div class="mt-6 p-5 rounded-xl bg-gray-900 border border-gray-800 text-center">
                <p class="text-[11px] uppercase tracking-wider text-gray-400">Scoring Teórico Largo Plazo</p>
                <div class="flex items-baseline justify-center gap-1 my-1.5">
                  <span id="totalScore" class="text-5xl font-extrabold text-emerald-400">84</span>
                  <span class="text-gray-400 text-lg">/ 100</span>
                </div>
                <span id="verdictBadge" class="inline-block mt-1 px-3 py-1 rounded-full text-xs font-semibold bg-emerald-950 text-emerald-300 border border-emerald-700">
                  COMPRA FUERTE (Calidad a Largo Plazo)
                </span>
              </div>
            </div>

            <div class="mt-5 pt-4 border-t border-gray-800 flex justify-between text-xs text-gray-400">
              <span>Valor Intrínseco (DCF): <strong id="dcfValue" class="text-white">$455.00</strong></span>
              <span>Margen Seguridad: <strong id="mosValue" class="text-emerald-400">+3.6%</strong></span>
            </div>
          </div>

          <!-- Gráfica de Barras + Línea con Puntos + Simulador de Horizonte -->
          <div class="card p-6 lg:col-span-2 flex flex-col justify-between">
            <div>
              <div class="flex flex-wrap items-center justify-between gap-2 mb-3">
                <h3 class="font-semibold text-base text-white">Desglose Gráfico de los 4 Pilares Fundamentales</h3>
                <span class="text-[11px] text-gray-400">Barras: Puntos obtenidos · Línea: Puntaje máximo</span>
              </div>
              <div class="h-56 w-full bg-gray-900/60 p-3 rounded-xl border border-gray-800">
                <canvas id="pillarsChart"></canvas>
              </div>
            </div>

            <!-- Simulador de Horizonte en Años y Conveniencia de Compra -->
            <div class="mt-5 p-4 rounded-xl bg-gray-900 border border-gray-800">
              <div class="flex flex-wrap items-center justify-between gap-3 mb-3">
                <div>
                  <h4 class="text-sm font-bold text-blue-400">Simulador de Horizonte y Conveniencia de Compra</h4>
                  <p class="text-xs text-gray-400">Elige a cuántos años planeas mantener esta inversión</p>
                </div>
                <div class="flex items-center gap-3">
                  <label class="text-xs text-gray-300">Monto ($):</label>
                  <input id="simAmount" type="number" value="1000" min="100" step="100" oninput="updateHorizonSimulation()"
                    class="w-24 bg-gray-950 border border-gray-700 rounded px-2.5 py-1 text-xs text-white" />
                  <label class="text-xs text-gray-300">Años: <strong id="horizonYearsLabel" class="text-blue-400">5 años</strong></label>
                  <input id="horizonYears" type="range" min="1" max="25" value="5" oninput="updateHorizonSimulation()"
                    class="w-28 accent-blue-500 cursor-pointer" />
                </div>
              </div>
              <div id="horizonResultBox" class="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs"></div>
            </div>
          </div>
        </div>

        <!-- Métricas Clave Extraídas -->
        <div class="card p-6">
          <h3 class="font-semibold text-base mb-3 text-white">Métricas Clave Extraídas de Estados Financieros</h3>
          <div class="grid grid-cols-2 sm:grid-cols-4 gap-3 text-sm" id="metricsGrid"></div>
        </div>
      </div>

      <!-- 2. SOBRE LA EMPRESA (SIN CAMBIOS) -->
      <div id="tab-empresa" class="hidden space-y-6">
        <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div class="card p-6">
            <h3 class="text-blue-400 font-semibold text-xs uppercase tracking-wider mb-2">1. ¿Quién es la empresa?</h3>
            <p id="aboutWho" class="text-sm text-gray-300 leading-relaxed"></p>
          </div>
          <div class="card p-6">
            <h3 class="text-emerald-400 font-semibold text-xs uppercase tracking-wider mb-2">2. ¿Cómo gana dinero? (Modelo de Negocio)</h3>
            <p id="aboutModel" class="text-sm text-gray-300 leading-relaxed"></p>
          </div>
          <div class="card p-6">
            <h3 class="text-purple-400 font-semibold text-xs uppercase tracking-wider mb-2">3. Ventaja Competitiva (Moat) y Rivales</h3>
            <p id="aboutMoat" class="text-sm text-gray-300 leading-relaxed"></p>
          </div>
          <div class="card p-6">
            <h3 class="text-amber-400 font-semibold text-xs uppercase tracking-wider mb-2">4. ¿Cuánto vale vs. Precio de Mercado?</h3>
            <p id="aboutValuation" class="text-sm text-gray-300 leading-relaxed"></p>
          </div>
        </div>
      </div>

      <!-- 3. MI PORTAFOLIO (COMPRAR, VENDER, EDITAR Y SECTOR AUTOMÁTICO) -->
      <div id="tab-portafolio" class="hidden space-y-6">
        <div class="card p-6">
          <div class="flex flex-wrap items-end justify-between gap-4 mb-6">
            <div>
              <h2 class="text-lg font-bold text-white">Gestión y Diagnóstico de Portafolio</h2>
              <p class="text-xs text-gray-400">Compra, vende o edita tus posiciones; el sector y precio se extraen automáticamente al agregar.</p>
            </div>
            <div class="flex flex-wrap items-end gap-3">
              <div>
                <label class="block text-xs text-gray-400 mb-1">Tu Edad</label>
                <input id="userAge" type="number" value="30" min="18" max="99"
                  class="w-20 bg-gray-900 border border-gray-700 rounded-lg px-3 py-1.5 text-sm" />
              </div>
              <div>
                <label class="block text-xs text-gray-400 mb-1">Perfil de Riesgo</label>
                <select id="riskProfile" class="bg-gray-900 border border-gray-700 rounded-lg px-3 py-1.5 text-sm">
                  <option value="conservador">Conservador</option>
                  <option value="moderado" selected>Moderado</option>
                  <option value="agresivo">Agresivo</option>
                </select>
              </div>
              <button onclick="refreshPortfolioPrices()" class="bg-gray-800 hover:bg-gray-700 px-3.5 py-1.5 rounded-lg text-sm font-medium">
                ↻ Actualizar Precios y Sectores
              </button>
              <button onclick="diagnosePortfolio()" class="bg-blue-600 hover:bg-blue-500 px-4 py-1.5 rounded-lg text-sm font-semibold">
                Diagnosticar
              </button>
            </div>
          </div>

          <!-- Formulario rápido para agregar posición (extrae sector y precio si no los pones) -->
          <div class="grid grid-cols-2 sm:grid-cols-5 gap-2 mb-4 bg-gray-900/70 p-3 rounded-lg border border-gray-800">
            <input id="pTicker" placeholder="Ticker (ej. NVDA, SE)" class="bg-gray-950 border border-gray-700 rounded px-2.5 py-1.5 text-xs uppercase" />
            <input id="pShares" type="number" step="any" placeholder="Títulos" class="bg-gray-950 border border-gray-700 rounded px-2.5 py-1.5 text-xs" />
            <input id="pAvgPrice" type="number" step="any" placeholder="Costo Prom ($) (opcional)" class="bg-gray-950 border border-gray-700 rounded px-2.5 py-1.5 text-xs" />
            <input id="pSector" placeholder="Sector (auto si lo dejas vacío)" class="bg-gray-950 border border-gray-700 rounded px-2.5 py-1.5 text-xs" />
            <button onclick="manualAddHolding()" id="addHoldBtn" class="bg-emerald-600 hover:bg-emerald-500 rounded text-xs font-semibold py-1.5">
              + Agregar Posición
            </button>
          </div>

          <!-- Tabla con botones de Comprar, Vender y Editar -->
          <div class="overflow-x-auto">
            <table class="w-full text-left text-sm">
              <thead class="text-xs text-gray-400 border-b border-gray-800">
                <tr>
                  <th class="py-2">Ticker</th>
                  <th class="py-2">Títulos</th>
                  <th class="py-2">Costo Prom.</th>
                  <th class="py-2">Precio Actual</th>
                  <th class="py-2">Valor Total</th>
                  <th class="py-2">Sector</th>
                  <th class="py-2 text-right">Operar / Editar</th>
                </tr>
              </thead>
              <tbody id="portfolioBody" class="divide-y divide-gray-800/70"></tbody>
            </table>
          </div>

          <div id="portfolioDiagnosisBox" class="mt-6 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4"></div>
          <div id="portfolioRecs" class="mt-4 space-y-2"></div>
        </div>
      </div>

      <!-- 4. BOLSAS DEL MUNDO CON COTIZACIÓN EN TIEMPO REAL -->
      <div id="tab-mercados" class="hidden space-y-6">
        <div class="card p-6">
          <div class="flex flex-wrap items-center justify-between gap-3 mb-5">
            <div>
              <h2 class="text-lg font-bold text-white">Bolsas Globales — Cotizaciones en Tiempo Real</h2>
              <p class="text-xs text-gray-400">Haz clic en cualquier emisora para cargar su análisis fundamental completo.</p>
            </div>
            <button onclick="loadGlobalQuotes()" class="bg-blue-600 hover:bg-blue-500 px-3.5 py-1.5 rounded-lg text-xs font-semibold">
              ↻ Actualizar Cotizaciones
            </button>
          </div>
          <div class="grid grid-cols-1 md:grid-cols-3 gap-5" id="globalMarketsGrid"></div>
        </div>
      </div>

      <!-- 5. ASESOR IA CON FORMATO ORDENADO -->
      <div id="tab-chat" class="hidden">
        <div class="card p-6 flex flex-col h-[560px]">
          <div class="flex justify-between items-center pb-3 border-b border-gray-800">
            <div>
              <h2 class="font-bold text-base text-white">Asesor Teórico de Inversiones</h2>
              <p class="text-xs text-gray-400">Respuestas estructuradas bajo el contexto de la acción en pantalla y tu portafolio.</p>
            </div>
            <span class="text-xs px-2.5 py-1 rounded bg-blue-950 text-blue-300 border border-blue-800">Gemini IA</span>
          </div>

          <div id="chatMessages" class="flex-1 overflow-y-auto py-4 space-y-4 text-sm">
            <div class="bg-gray-900 border border-gray-800 rounded-xl p-4 max-w-3xl text-gray-200 leading-relaxed">
              <h4 class="font-bold text-blue-400 text-xs uppercase tracking-wider mb-1">Asesor Listo</h4>
              Tengo cargado el análisis fundamental de la empresa actual y tu portafolio. Pregúntame sobre valuación, ventajas competitivas, riesgos o cómo encaja en tu estrategia.
            </div>
          </div>

          <div class="pt-3 border-t border-gray-800 flex gap-2">
            <input id="chatInput" type="text" maxlength="1400" placeholder="Ej. Analiza si esta empresa tiene ventaja competitiva y qué riesgos vigilar..."
              onkeydown="if(event.key==='Enter') sendChat()"
              class="flex-1 bg-gray-900 border border-gray-700 rounded-lg px-3.5 py-2 text-sm focus:outline-none focus:border-blue-500" />
            <button onclick="sendChat()" class="bg-blue-600 hover:bg-blue-500 px-5 py-2 rounded-lg text-sm font-semibold">
              Enviar
            </button>
          </div>
        </div>
      </div>

      <!-- 6. SUGERENCIAS -->
      <div id="tab-sugerencias" class="hidden space-y-6">
        <div class="card p-6">
          <h2 class="text-lg font-bold mb-1 text-white">Sugerencias de la Comunidad</h2>
          <p class="text-xs text-gray-400 mb-4">Propón nuevas métricas, mercados o herramientas para integrar en futuras versiones.</p>
          <div class="flex gap-2 mb-6">
            <input id="suggestionInput" type="text" placeholder="Escribe tu sugerencia..."
              class="flex-1 bg-gray-900 border border-gray-700 rounded-lg px-3.5 py-2 text-sm" />
            <button onclick="addSuggestion()" class="bg-blue-600 hover:bg-blue-500 px-4 py-2 rounded-lg text-sm font-semibold">Publicar</button>
          </div>
          <div id="suggestionsList" class="space-y-3"></div>
        </div>
      </div>

    </main>
  </div>

  <!-- MODAL PARA COMPRAR / VENDER / EDITAR POSICIÓN -->
  <div id="tradeModal" class="hidden fixed inset-0 bg-black/75 backdrop-blur-sm z-50 flex items-center justify-center p-4">
    <div class="card p-6 max-w-md w-full space-y-4">
      <div class="flex justify-between items-center border-b border-gray-800 pb-3">
        <h3 id="modalTitle" class="font-bold text-base text-white">Operar Posición</h3>
        <button onclick="closeTradeModal()" class="text-gray-400 hover:text-white text-lg">✕</button>
      </div>
      <div class="space-y-3 text-sm">
        <div>
          <label id="modalQtyLabel" class="block text-xs text-gray-400 mb-1">Cantidad de Títulos</label>
          <input id="modalQty" type="number" step="any" min="0.0001" class="w-full bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-white" />
        </div>
        <div>
          <label id="modalPriceLabel" class="block text-xs text-gray-400 mb-1">Precio por Acción ($)</label>
          <input id="modalPrice" type="number" step="any" min="0" class="w-full bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-white" />
        </div>
        <div id="modalSectorWrapper" class="hidden">
          <label class="block text-xs text-gray-400 mb-1">Sector</label>
          <input id="modalSector" type="text" class="w-full bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-white" />
        </div>
      </div>
      <div class="flex justify-end gap-2 pt-2">
        <button onclick="closeTradeModal()" class="px-4 py-2 rounded-lg bg-gray-800 hover:bg-gray-700 text-xs font-medium">Cancelar</button>
        <button onclick="confirmTradeModal()" class="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-xs font-semibold">Guardar Operación</button>
      </div>
    </div>
  </div>

  <script>
    const API_BASE_URL = "https://alphascope-backend-ut8s.onrender.com";

    let currentAnalysis = null;
    let lastDiagnosis = null;
    let chatHistory = [];
    let pillarsChartInstance = null;
    let searchTimer = null;
    let activeTrade = { idx: -1, mode: "buy" };

    let holdings = JSON.parse(localStorage.getItem("alphascope_holdings")) || [
      { ticker: "MSFT", shares: 5, avg_price: 390, current_price: 438.5, sector: "Technology", beta: 0.95 },
      { ticker: "KO", shares: 20, avg_price: 58, current_price: 63.8, sector: "Consumer Defensive", beta: 0.60 }
    ];

    let suggestions = JSON.parse(localStorage.getItem("alphascope_suggestions")) || [
      { id: 1, text: "Integrar valuación especializada para FIBRAs (FFO / AFFO y Dividend Yield)", votes: 14 },
      { id: 2, text: "Comparador lado a lado de hasta 3 empresas del mismo sector", votes: 9 },
      { id: 3, text: "Alertas cuando una empresa de calidad caiga por debajo de su Valor Intrínseco DCF", votes: 7 }
    ];

    const globalExchanges = [
      { region: "Norteamérica", markets: "NYSE · NASDAQ · TSX · BMV (México)", samples: ["MSFT", "AAPL", "NVDA", "V", "KO", "WALMEX.MX"] },
      { region: "Europa", markets: "LSE (Londres) · XETRA · Euronext", samples: ["ASML", "NVO", "SAP", "MC.PA"] },
      { region: "Asia y Emergentes", markets: "TSE (Tokio) · HKEX · B3 (Brasil)", samples: ["TSM", "SE", "MELI", "NU"] }
    ];

    function switchTab(tabId) {
      ["analisis", "empresa", "portafolio", "mercados", "chat", "sugerencias"].forEach(id => {
        document.getElementById("tab-" + id).classList.add("hidden");
        const btn = document.getElementById("btn-" + id);
        btn.classList.remove("nav-active");
        btn.classList.add("nav-inactive");
      });
      document.getElementById("tab-" + tabId).classList.remove("hidden");
      const activeBtn = document.getElementById("btn-" + tabId);
      activeBtn.classList.remove("nav-inactive");
      activeBtn.classList.add("nav-active");

      if (tabId === "mercados") loadGlobalQuotes();
    }

    // --- 1. AUTOCOMPLETADO EN BUSCADOR ---
    function handleSearchInput(val) {
      clearTimeout(searchTimer);
      const q = val.trim();
      if (q.length < 2) {
        hideSuggestions();
        return;
      }
      searchTimer = setTimeout(async () => {
        try {
          const res = await fetch(`${API_BASE_URL}/api/search?q=${encodeURIComponent(q)}`);
          const data = await res.json();
          const drop = document.getElementById("autocompleteDropdown");
          if (!data.results || !data.results.length) {
            hideSuggestions();
            return;
          }
          drop.innerHTML = data.results.map(item => `
            <button type="button" onclick="selectSuggestion('${item.symbol}')"
              class="w-full px-4 py-2.5 text-left hover:bg-gray-800 flex items-center justify-between gap-2 text-xs">
              <div>
                <span class="font-bold text-blue-400 mr-2">${item.symbol}</span>
                <span class="text-gray-200">${item.name}</span>
              </div>
              <span class="text-[10px] px-2 py-0.5 rounded bg-gray-950 text-gray-400 border border-gray-800">${item.exchange}</span>
            </button>`).join("");
          drop.classList.remove("hidden");
        } catch (e) {
          hideSuggestions();
        }
      }, 280);
    }

    function selectSuggestion(symbol) {
      document.getElementById("tickerInput").value = symbol;
      hideSuggestions();
      analyzeTicker(symbol);
    }

    function hideSuggestions() {
      document.getElementById("autocompleteDropdown").classList.add("hidden");
    }

    document.addEventListener("click", (e) => {
      if (!e.target.closest("#tickerInput") && !e.target.closest("#autocompleteDropdown")) {
        hideSuggestions();
      }
    });

    async function checkBackendHealth() {
      const badge = document.getElementById("apiStatusBadge");
      if (!badge) return;
      try {
        const res = await fetch(`${API_BASE_URL}/`);
        const data = await res.json();
        if (data.status === "ok") {
          badge.textContent = "🟢 Backend Live Conectado";
          badge.className = "text-xs px-3 py-2 rounded-lg bg-emerald-950/70 text-emerald-300 border border-emerald-700/70 text-center";
        }
      } catch (e) {
        badge.textContent = "🟡 Despertando servidor...";
        badge.className = "text-xs px-3 py-2 rounded-lg bg-amber-950/60 text-amber-300 border border-amber-800/60 text-center";
      }
    }

    async function analyzeTicker(customSymbol) {
      const input = document.getElementById("tickerInput");
      const symbol = (customSymbol || input.value || "MSFT").trim().toUpperCase();
      input.value = symbol;

      const loading = document.getElementById("loadingNotice");
      const errBox = document.getElementById("errorNotice");
      loading.classList.remove("hidden");
      errBox.classList.add("hidden");

      try {
        const res = await fetch(`${API_BASE_URL}/api/analyze/${encodeURIComponent(symbol)}`);
        if (!res.ok) {
          const errData = await res.json().catch(() => ({}));
          throw new Error(errData.detail || `Error HTTP ${res.status}`);
        }
        const payload = await res.json();
        currentAnalysis = payload;
        renderAnalysis(payload);
        checkBackendHealth();
      } catch (err) {
        errBox.textContent = `No se pudo obtener datos de ${symbol}: ${err.message}`;
        errBox.classList.remove("hidden");
      } finally {
        loading.classList.add("hidden");
      }
    }

    // --- 2. RENDERIZADO DE SCORING + GRÁFICA BARRAS/LÍNEA + HORIZONTE ---
    function renderAnalysis(payload) {
      const c = payload.company;
      const a = payload.analysis;

      document.getElementById("compExchange").textContent = `${c.exchange} · ${payload.source === "fallback_demo_data" ? "Demo" : "En Vivo"}`;
      document.getElementById("compName").textContent = `${c.name} (${c.ticker})`;
      document.getElementById("compSector").textContent = c.sector;
      document.getElementById("compPrice").textContent = `$${Number(c.price).toFixed(2)}`;

      const scoreEl = document.getElementById("totalScore");
      const badgeEl = document.getElementById("verdictBadge");
      scoreEl.textContent = a.total_score;
      badgeEl.textContent = a.verdict;

      if (a.signal === "GREEN") {
        scoreEl.className = "text-5xl font-extrabold text-emerald-400";
        badgeEl.className = "inline-block mt-1 px-3 py-1 rounded-full text-xs font-semibold bg-emerald-950 text-emerald-300 border border-emerald-700";
      } else if (a.signal === "YELLOW") {
        scoreEl.className = "text-5xl font-extrabold text-amber-400";
        badgeEl.className = "inline-block mt-1 px-3 py-1 rounded-full text-xs font-semibold bg-amber-950 text-amber-300 border border-amber-700";
      } else {
        scoreEl.className = "text-5xl font-extrabold text-rose-400";
        badgeEl.className = "inline-block mt-1 px-3 py-1 rounded-full text-xs font-semibold bg-rose-950 text-rose-300 border border-rose-700";
      }

      document.getElementById("dcfValue").textContent = `$${Number(c.dcf_intrinsic_value).toFixed(2)}`;
      document.getElementById("mosValue").textContent = `${a.margin_of_safety_pct > 0 ? "+" : ""}${a.margin_of_safety_pct}%`;

      // Gráfica combinada: Barras (Puntos obtenidos) + Línea con puntos (Máximo teórico)
      const b = a.breakdown;
      const labels = ["Rentabilidad & Moat", "Salud Financiera", "Crecimiento & Caja", "Valuación & Margen"];
      const obtained = [b.rentabilidad_moat.score, b.salud_financiera.score, b.crecimiento_caja.score, b.valuacion.score];
      const maxPoints = [b.rentabilidad_moat.max, b.salud_financiera.max, b.crecimiento_caja.max, b.valuacion.max];

      const ctx = document.getElementById("pillarsChart").getContext("2d");
      if (pillarsChartInstance) pillarsChartInstance.destroy();
      pillarsChartInstance = new Chart(ctx, {
        data: {
          labels,
          datasets: [
            {
              type: "bar",
              label: "Puntos Obtenidos",
              data: obtained,
              backgroundColor: "rgba(37, 99, 235, 0.75)",
              borderColor: "#3b82f6",
              borderWidth: 1.5,
              borderRadius: 6,
              barPercentage: 0.5
            },
            {
              type: "line",
              label: "Puntaje Máximo Ideal",
              data: maxPoints,
              borderColor: "#10b981",
              backgroundColor: "#10b981",
              borderWidth: 2.5,
              pointRadius: 5,
              pointHoverRadius: 7,
              tension: 0.25,
              fill: false
            }
          ]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { labels: { color: "#cbd5e1", font: { size: 11 } } }
          },
          scales: {
            x: { ticks: { color: "#94a3b8", font: { size: 11 } }, grid: { color: "rgba(51,65,85,0.3)" } },
            y: { beginAtZero: true, max: 35, ticks: { color: "#94a3b8", font: { size: 11 } }, grid: { color: "rgba(51,65,85,0.3)" } }
          }
        }
      });

      updateHorizonSimulation();

      const metrics = [
        { label: "ROIC", val: `${(c.roic * 100).toFixed(1)}%` },
        { label: "ROE", val: `${(c.roe * 100).toFixed(1)}%` },
        { label: "Margen Operativo", val: `${(c.operating_margin * 100).toFixed(1)}%` },
        { label: "Deuda Neta/EBITDA", val: `${Number(c.net_debt_to_ebitda).toFixed(2)}x` },
        { label: "Razón Circulante", val: `${Number(c.current_ratio).toFixed(2)}x` },
        { label: "Crec. Ventas 5A", val: `${(c.revenue_cagr_5y * 100).toFixed(1)}%` },
        { label: "PER (P/E)", val: `${Number(c.pe_ratio).toFixed(1)}x` },
        { label: "PEG Ratio", val: `${Number(c.peg_ratio).toFixed(2)}` }
      ];

      document.getElementById("metricsGrid").innerHTML = metrics.map(m => `
        <div class="bg-gray-900/80 p-3 rounded-lg border border-gray-800">
          <p class="text-xs text-gray-400">${m.label}</p>
          <p class="font-bold text-white mt-0.5">${m.val}</p>
        </div>`).join("");

      // Módulo 2: Sobre la empresa (sin cambios)
      document.getElementById("aboutWho").textContent = c.description || "Información corporativa reportada en bolsa.";
      document.getElementById("aboutModel").textContent = c.business_model;
      document.getElementById("aboutMoat").textContent = c.moat;
      document.getElementById("aboutValuation").textContent =
        `Cotiza actualmente a $${Number(c.price).toFixed(2)} con un múltiplo PER de ${Number(c.pe_ratio).toFixed(1)}x. ` +
        `Nuestro modelo DCF base estima un valor intrínseco cercano a $${Number(c.dcf_intrinsic_value).toFixed(2)} ` +
        `(margen de seguridad de ${a.margin_of_safety_pct}%).`;
    }

    function updateHorizonSimulation() {
      const years = parseInt(document.getElementById("horizonYears").value || "5", 10);
      const amount = parseFloat(document.getElementById("simAmount").value || "1000");
      document.getElementById("horizonYearsLabel").textContent = `${years} ${years === 1 ? "año" : "años"}`;

      if (!currentAnalysis) return;
      const c = currentAnalysis.company;
      const a = currentAnalysis.analysis;

      // Tasa compuesta anual prudente acotada entre 4% y 18%
      const rawRate = Number(c.eps_cagr_5y || c.revenue_cagr_5y || 0.08);
      const annualRate = Math.min(Math.max(rawRate, 0.04), 0.18);
      const futureValue = amount * Math.pow(1 + annualRate, years);
      const gainPct = ((futureValue - amount) / amount) * 100;

      let advice = "";
      let adviceColor = "text-amber-300";
      if (a.total_score >= 75 && years >= 3 && a.margin_of_safety_pct >= -10) {
        advice = "SÍ CONVIENE (Calidad sólida y horizonte adecuado para interés compuesto).";
        adviceColor = "text-emerald-400";
      } else if (years < 3) {
        advice = "HORIZONTE CORTO (En menos de 3 años predomina la volatilidad de mercado).";
        adviceColor = "text-amber-300";
      } else if (a.total_score < 60) {
        advice = "NO CONVIENE (Fundamentales débiles para mantener a largo plazo).";
        adviceColor = "text-rose-400";
      } else {
        advice = "CONVIENE CON COMPRAS ESCALONADAS (Buena empresa, vigila precio de entrada).";
        adviceColor = "text-blue-300";
      }

      document.getElementById("horizonResultBox").innerHTML = `
        <div class="bg-gray-950 p-3 rounded-lg border border-gray-800">
          <p class="text-gray-400">Valor Estimado en ${years} años</p>
          <p class="text-lg font-bold text-white mt-0.5">$${futureValue.toLocaleString("en-US", { maximumFractionDigits: 2 })}</p>
          <p class="text-[11px] text-emerald-400">+${gainPct.toFixed(1)}% acumulado (~${(annualRate * 100).toFixed(1)}% anual)</p>
        </div>
        <div class="bg-gray-950 p-3 rounded-lg border border-gray-800 sm:col-span-2 flex flex-col justify-center">
          <p class="text-gray-400 mb-0.5">Veredicto según tu Horizonte (${years} años) y Scoring (${a.total_score}/100)</p>
          <p class="font-bold ${adviceColor}">${advice}</p>
        </div>`;
    }

    // --- 4. MI PORTAFOLIO (COMPRAR, VENDER, EDITAR Y SECTOR AUTOMÁTICO) ---
    function renderPortfolioTable() {
      localStorage.setItem("alphascope_holdings", JSON.stringify(holdings));
      const tbody = document.getElementById("portfolioBody");
      tbody.innerHTML = holdings.map((h, idx) => `
        <tr>
          <td class="py-2.5 font-bold text-blue-400">${h.ticker}</td>
          <td class="py-2.5">${Number(h.shares).toFixed(2).replace(/\.00$/, "")}</td>
          <td class="py-2.5">$${Number(h.avg_price).toFixed(2)}</td>
          <td class="py-2.5">$${Number(h.current_price).toFixed(2)}</td>
          <td class="py-2.5 font-semibold">$${(h.shares * h.current_price).toFixed(2)}</td>
          <td class="py-2.5"><span class="text-[11px] px-2 py-0.5 rounded bg-gray-800 text-gray-300">${h.sector}</span></td>
          <td class="py-2.5 text-right space-x-1 whitespace-nowrap">
            <button onclick="openTradeModal(${idx}, 'buy')" class="px-2 py-1 rounded bg-emerald-600/20 hover:bg-emerald-600/40 text-emerald-300 text-xs font-semibold" title="Comprar más">+ Comprar</button>
            <button onclick="openTradeModal(${idx}, 'sell')" class="px-2 py-1 rounded bg-amber-600/20 hover:bg-amber-600/40 text-amber-300 text-xs font-semibold" title="Vender títulos">- Vender</button>
            <button onclick="openTradeModal(${idx}, 'edit')" class="px-2 py-1 rounded bg-blue-600/20 hover:bg-blue-600/40 text-blue-300 text-xs font-semibold" title="Editar posición">Editar</button>
            <button onclick="removeHolding(${idx})" class="px-2 py-1 rounded bg-rose-600/20 hover:bg-rose-600/40 text-rose-300 text-xs font-semibold">✕</button>
          </td>
        </tr>`).join("");
    }

    function openTradeModal(idx, mode) {
      activeTrade = { idx, mode };
      const h = holdings[idx];
      const modal = document.getElementById("tradeModal");
      const title = document.getElementById("modalTitle");
      const qtyLabel = document.getElementById("modalQtyLabel");
      const priceLabel = document.getElementById("modalPriceLabel");
      const sectorWrap = document.getElementById("modalSectorWrapper");

      if (mode === "buy") {
        title.textContent = `Comprar más títulos de ${h.ticker}`;
        qtyLabel.textContent = "Títulos a sumar (+)";
        priceLabel.textContent = "Precio de compra ($)";
        document.getElementById("modalQty").value = 1;
        document.getElementById("modalPrice").value = h.current_price;
        sectorWrap.classList.add("hidden");
      } else if (mode === "sell") {
        title.textContent = `Vender títulos de ${h.ticker} (Tienes: ${h.shares})`;
        qtyLabel.textContent = "Títulos a restar (-)";
        priceLabel.textContent = "Precio de venta ($)";
        document.getElementById("modalQty").value = 1;
        document.getElementById("modalPrice").value = h.current_price;
        sectorWrap.classList.add("hidden");
      } else {
        title.textContent = `Editar posición de ${h.ticker}`;
        qtyLabel.textContent = "Total de Títulos";
        priceLabel.textContent = "Costo Promedio ($)";
        document.getElementById("modalQty").value = h.shares;
        document.getElementById("modalPrice").value = h.avg_price;
        document.getElementById("modalSector").value = h.sector;
        sectorWrap.classList.remove("hidden");
      }
      modal.classList.remove("hidden");
    }

    function closeTradeModal() {
      document.getElementById("tradeModal").classList.add("hidden");
    }

    function confirmTradeModal() {
      const { idx, mode } = activeTrade;
      if (idx < 0 || !holdings[idx]) return;
      const h = holdings[idx];
      const qty = parseFloat(document.getElementById("modalQty").value);
      const price = parseFloat(document.getElementById("modalPrice").value);
      if (isNaN(qty) || qty <= 0) return;

      if (mode === "buy") {
        const totalCost = (h.shares * h.avg_price) + (qty * (price || h.current_price));
        h.shares += qty;
        h.avg_price = totalCost / h.shares;
        if (price > 0) h.current_price = price;
      } else if (mode === "sell") {
        if (qty >= h.shares) {
          holdings.splice(idx, 1);
        } else {
          h.shares -= qty;
        }
      } else {
        h.shares = qty;
        if (!isNaN(price) && price >= 0) h.avg_price = price;
        const sec = document.getElementById("modalSector").value.trim();
        if (sec) h.sector = sec;
      }

      closeTradeModal();
      renderPortfolioTable();
      diagnosePortfolio();
    }

    function addCurrentToPortfolio() {
      if (!currentAnalysis) return;
      const c = currentAnalysis.company;
      const existing = holdings.find(h => h.ticker === c.ticker);
      if (existing) {
        const totalCost = (existing.shares * existing.avg_price) + c.price;
        existing.shares += 1;
        existing.avg_price = totalCost / existing.shares;
        existing.current_price = c.price;
        existing.sector = c.sector || existing.sector;
      } else {
        holdings.push({
          ticker: c.ticker,
          shares: 1,
          avg_price: c.price,
          current_price: c.price,
          sector: c.sector || "General",
          beta: 1.0
        });
      }
      renderPortfolioTable();
      switchTab("portafolio");
      diagnosePortfolio();
    }

    async function manualAddHolding() {
      const ticker = document.getElementById("pTicker").value.trim().toUpperCase();
      const shares = parseFloat(document.getElementById("pShares").value);
      let avg_price = parseFloat(document.getElementById("pAvgPrice").value);
      let sector = document.getElementById("pSector").value.trim();
      if (!ticker || !shares || shares <= 0) return;

      const btn = document.getElementById("addHoldBtn");
      btn.textContent = "Extrayendo sector...";
      let current_price = avg_price || 0;

      try {
        const res = await fetch(`${API_BASE_URL}/api/quotes?symbols=${encodeURIComponent(ticker)}`);
        const data = await res.json();
        const q = data.quotes && data.quotes[ticker];
        if (q) {
          if (q.price > 0) current_price = q.price;
          if (!sector && q.sector) sector = q.sector;
        }
      } catch (e) {}

      if (!avg_price) avg_price = current_price;
      if (!sector) sector = "General";

      holdings.push({ ticker, shares, avg_price, current_price, sector, beta: 1.0 });
      document.getElementById("pTicker").value = "";
      document.getElementById("pShares").value = "";
      document.getElementById("pAvgPrice").value = "";
      document.getElementById("pSector").value = "";
      btn.textContent = "+ Agregar Posición";

      renderPortfolioTable();
      diagnosePortfolio();
    }

    async function refreshPortfolioPrices() {
      if (!holdings.length) return;
      const symbols = holdings.map(h => h.ticker).join(",");
      try {
        const res = await fetch(`${API_BASE_URL}/api/quotes?symbols=${encodeURIComponent(symbols)}`);
        const data = await res.json();
        holdings.forEach(h => {
          const q = data.quotes && data.quotes[h.ticker];
          if (q) {
            if (q.price > 0) h.current_price = q.price;
            if (q.sector && q.sector !== "General") h.sector = q.sector;
          }
        });
        renderPortfolioTable();
        diagnosePortfolio();
      } catch (e) {}
    }

    function removeHolding(idx) {
      holdings.splice(idx, 1);
      renderPortfolioTable();
      diagnosePortfolio();
    }

    async function diagnosePortfolio() {
      if (!holdings.length) return;
      const age = parseInt(document.getElementById("userAge").value || "30", 10);
      const risk_tolerance = document.getElementById("riskProfile").value;

      try {
        const res = await fetch(`${API_BASE_URL}/api/portfolio/diagnose`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ age, risk_tolerance, holdings })
        });
        const diag = await res.json();
        lastDiagnosis = diag;

        document.getElementById("portfolioDiagnosisBox").innerHTML = `
          <div class="bg-gray-900 p-4 rounded-lg border border-gray-800">
            <p class="text-xs text-gray-400">Valor Total Portafolio</p>
            <p class="text-xl font-bold text-white">$${diag.total_value.toLocaleString()}</p>
          </div>
          <div class="bg-gray-900 p-4 rounded-lg border border-gray-800">
            <p class="text-xs text-gray-400">Rendimiento Latente</p>
            <p class="text-xl font-bold ${diag.pnl_abs >= 0 ? 'text-emerald-400' : 'text-rose-400'}">
              ${diag.pnl_pct >= 0 ? '+' : ''}${diag.pnl_pct}% ($${diag.pnl_abs})
            </p>
          </div>
          <div class="bg-gray-900 p-4 rounded-lg border border-gray-800">
            <p class="text-xs text-gray-400">Beta Ponderada</p>
            <p class="text-xl font-bold text-blue-400">${diag.weighted_beta}</p>
          </div>
          <div class="bg-gray-900 p-4 rounded-lg border border-gray-800">
            <p class="text-xs text-gray-400">Renta Variable Sugerida (${age} años)</p>
            <p class="text-xl font-bold text-amber-400">${diag.suggested_equity_target_pct}%</p>
          </div>`;

        document.getElementById("portfolioRecs").innerHTML = diag.recommendations.map(r => `
          <div class="p-3 rounded-lg bg-blue-950/40 border border-blue-800/60 text-xs text-blue-200">
            ${r}
          </div>`).join("");
      } catch (e) {}
    }

    // --- 5. BOLSAS DEL MUNDO CON COTIZACIÓN EN TIEMPO REAL ---
    function renderMarkets(liveQuotes = {}) {
      document.getElementById("globalMarketsGrid").innerHTML = globalExchanges.map(g => `
        <div class="bg-gray-900 p-4 rounded-xl border border-gray-800">
          <h3 class="font-bold text-blue-400 text-sm">${g.region}</h3>
          <p class="text-xs text-gray-400 mt-1 mb-3">${g.markets}</p>
          <div class="space-y-2">
            ${g.samples.map(sym => {
              const q = liveQuotes[sym];
              const priceTxt = q && q.price > 0 ? `$${q.price.toFixed(2)}` : "Cargando...";
              const chg = q ? q.change_pct : 0;
              const chgColor = chg > 0 ? "text-emerald-400" : (chg < 0 ? "text-rose-400" : "text-gray-400");
              const chgTxt = q && q.price > 0 ? `${chg >= 0 ? "+" : ""}${chg}%` : "";
              return `
                <button onclick="switchTab('analisis'); analyzeTicker('${sym}')"
                  class="w-full px-3 py-2 rounded-lg bg-gray-950 hover:bg-gray-800 border border-gray-800 flex items-center justify-between text-xs transition">
                  <span class="font-bold text-white">${sym}</span>
                  <span class="flex items-center gap-2">
                    <span class="text-gray-200 font-semibold">${priceTxt}</span>
                    <span class="${chgColor} font-medium">${chgTxt}</span>
                  </span>
                </button>`;
            }).join("")}
          </div>
        </div>`).join("");
    }

    async function loadGlobalQuotes() {
      const allSyms = globalExchanges.flatMap(g => g.samples).join(",");
      try {
        const res = await fetch(`${API_BASE_URL}/api/quotes?symbols=${encodeURIComponent(allSyms)}`);
        const data = await res.json();
        if (data.quotes) renderMarkets(data.quotes);
      } catch (e) {}
    }

    // --- 6. FORMATEO ORDENADO PARA EL ASESOR IA ---
    function formatAdvisorMarkdown(rawText) {
      let html = rawText
        .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
        .replace(/^### (.*$)/gim, '<h4 class="font-bold text-blue-400 text-xs uppercase tracking-wider mt-3 mb-1.5 border-b border-gray-800 pb-1">$1</h4>')
        .replace(/\*\*(.*?)\*\*/g, '<strong class="text-white font-semibold">$1</strong>')
        .replace(/^\- (.*$)/gim, '<li class="ml-4 list-disc text-gray-300 my-1">$1</li>');
      return html.replace(/\n/g, "<br>");
    }

    async function sendChat() {
      const input = document.getElementById("chatInput");
      const msg = input.value.trim();
      if (!msg) return;
      input.value = "";

      const box = document.getElementById("chatMessages");
      box.innerHTML += `<div class="bg-blue-600 text-white rounded-xl p-3.5 max-w-xl ml-auto">${msg}</div>`;
      box.scrollTop = box.scrollHeight;

      try {
        const res = await fetch(`${API_BASE_URL}/api/chat`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            message: msg,
            history: chatHistory,
            company_context: currentAnalysis,
            portfolio_context: lastDiagnosis || { holdings }
          })
        });
        const data = await res.json();
        chatHistory.push({ role: "user", content: msg }, { role: "assistant", content: data.reply });
        box.innerHTML += `<div class="bg-gray-900 border border-gray-800 rounded-xl p-4 max-w-3xl text-gray-200 leading-relaxed">${formatAdvisorMarkdown(data.reply)}</div>`;
        box.scrollTop = box.scrollHeight;
      } catch (e) {
        box.innerHTML += `<div class="bg-red-950/60 border border-red-800 rounded-xl p-3 text-xs text-red-200">Error al conectar con el asesor IA. Verifica que el backend esté activo.</div>`;
      }
    }

    function renderSuggestions() {
      localStorage.setItem("alphascope_suggestions", JSON.stringify(suggestions));
      document.getElementById("suggestionsList").innerHTML = suggestions.map((s, idx) => `
        <div class="flex items-center justify-between bg-gray-900 p-3.5 rounded-lg border border-gray-800">
          <span class="text-sm text-gray-200">${s.text}</span>
          <button onclick="voteSuggestion(${idx})" class="px-3 py-1 rounded-lg bg-gray-800 hover:bg-blue-600 text-xs font-semibold">
            ▲ Votar (${s.votes})
          </button>
        </div>`).join("");
    }

    function addSuggestion() {
      const inp = document.getElementById("suggestionInput");
      if (!inp.value.trim()) return;
      suggestions.unshift({ id: Date.now(), text: inp.value.trim(), votes: 1 });
      inp.value = "";
      renderSuggestions();
    }

    function voteSuggestion(idx) {
      suggestions[idx].votes += 1;
      renderSuggestions();
    }

    checkBackendHealth();
    renderMarkets();
    renderPortfolioTable();
    renderSuggestions();
    analyzeTicker("MSFT");
    diagnosePortfolio();
  </script>
</body>
</html>
