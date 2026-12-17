import os
from typing import List, Optional
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from google import genai
import httpx
from pydantic import BaseModel, Field
import yfinance as yf

load_dotenv()

FMP_API_KEY = os.getenv("FMP_API_KEY", "").strip()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
FMP_BASE_URL = "https://financialmodelingprep.com/stable"

app = FastAPI(
    title="AlphaScope Pro API",
    description="Backend para análisis fundamental, búsqueda global, portafolio y asesoría financiera.",
    version="1.3.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

gemini_client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None


class HoldingItem(BaseModel):
    ticker: str
    shares: float = Field(..., gt=0)
    avg_price: float = Field(..., ge=0)
    current_price: float = Field(..., ge=0)
    sector: str = "General"
    beta: float = 1.0


class PortfolioRequest(BaseModel):
    age: int = Field(..., ge=18, le=100)
    risk_tolerance: str = "moderado"
    holdings: List[HoldingItem]


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str = Field(..., max_length=1500)
    history: List[ChatMessage] = []
    company_context: Optional[dict] = None
    portfolio_context: Optional[dict] = None


FALLBACK_COMPANIES = {
    "MSFT": {
        "ticker": "MSFT",
        "name": "Microsoft Corporation",
        "exchange": "NASDAQ",
        "sector": "Technology",
        "price": 438.50,
        "roic": 0.285,
        "roe": 0.362,
        "operating_margin": 0.445,
        "net_debt_to_ebitda": 0.45,
        "current_ratio": 1.38,
        "interest_coverage": 24.0,
        "revenue_cagr_5y": 0.142,
        "eps_cagr_5y": 0.168,
        "fcf_conversion": 0.92,
        "pe_ratio": 34.2,
        "pe_5y_avg": 32.0,
        "peg_ratio": 1.65,
        "dcf_intrinsic_value": 455.0,
        "description": "Proveedor global de software empresarial, nube Azure, productividad Microsoft 365 y soluciones de IA.",
        "business_model": "Suscripciones recurrentes (SaaS/Nube), licenciamiento empresarial y servicios de infraestructura cloud.",
        "moat": "Altos costos de cambio en empresas, ecosistema integrado y escala de centros de datos. Compite con AWS, Google Cloud y Salesforce.",
    },
    "KO": {
        "ticker": "KO",
        "name": "The Coca-Cola Company",
        "exchange": "NYSE",
        "sector": "Consumer Defensive",
        "price": 63.80,
        "roic": 0.168,
        "roe": 0.415,
        "operating_margin": 0.295,
        "net_debt_to_ebitda": 2.35,
        "current_ratio": 1.18,
        "interest_coverage": 10.5,
        "revenue_cagr_5y": 0.068,
        "eps_cagr_5y": 0.075,
        "fcf_conversion": 0.88,
        "pe_ratio": 22.8,
        "pe_5y_avg": 24.5,
        "peg_ratio": 2.1,
        "dcf_intrinsic_value": 68.0,
        "description": "Compañía global de bebidas no alcohólicas con portafolio de marcas icónicas y red de embotelladores.",
        "business_model": "Venta de concentrados y bases de bebidas a socios embotelladores con altos márgenes y generación constante de caja.",
        "moat": "Marca global centenaria y red de distribución capilar. Compite con PepsiCo, Keurig Dr Pepper y Monster.",
    },
}


def safe_div(numerator: float, denominator: float, default: float = 0.0) -> float:
    if denominator is None or denominator == 0:
        return default
    return numerator / denominator


def compute_fundamental_score(metrics: dict) -> dict:
    rent_pts = 0.0
    rent_pts += 12 if metrics["roic"] >= 0.15 else (7 if metrics["roic"] >= 0.10 else 2)
    rent_pts += 10 if metrics["roe"] >= 0.18 else (6 if metrics["roe"] >= 0.12 else 2)
    rent_pts += 8 if metrics["operating_margin"] >= 0.20 else (5 if metrics["operating_margin"] >= 0.10 else 2)

    fin_pts = 0.0
    nd_ebitda = metrics["net_debt_to_ebitda"]
    fin_pts += 10 if nd_ebitda < 1.5 else (6 if nd_ebitda <= 3.0 else 2)
    cr = metrics["current_ratio"]
    fin_pts += 8 if cr >= 1.5 else (5 if cr >= 1.0 else 2)
    ic = metrics["interest_coverage"]
    fin_pts += 7 if ic >= 8.0 else (4 if ic >= 3.0 else 1)

    growth_pts = 0.0
    growth_pts += 9 if metrics["revenue_cagr_5y"] >= 0.10 else (5 if metrics["revenue_cagr_5y"] >= 0.05 else 2)
    growth_pts += 8 if metrics["eps_cagr_5y"] >= 0.12 else (5 if metrics["eps_cagr_5y"] >= 0.06 else 2)
    growth_pts += 8 if metrics["fcf_conversion"] >= 0.85 else (5 if metrics["fcf_conversion"] >= 0.60 else 2)

    val_pts = 0.0
    price = metrics["price"]
    dcf = metrics["dcf_intrinsic_value"]
    margin_of_safety = safe_div(dcf - price, dcf, 0.0) if dcf > 0 else 0.0
    val_pts += 8 if margin_of_safety >= 0.15 else (5 if margin_of_safety >= -0.10 else 2)

    pe_ratio = metrics["pe_ratio"]
    pe_avg = metrics["pe_5y_avg"]
    if pe_avg > 0 and pe_ratio <= pe_avg:
        val_pts += 6
    elif pe_avg > 0 and pe_ratio <= pe_avg * 1.25:
        val_pts += 3
    else:
        val_pts += 1

    peg = metrics["peg_ratio"]
    val_pts += 6 if (0 < peg <= 1.2) else (4 if (0 < peg <= 1.8) else 1)

    total_score = round(rent_pts + fin_pts + growth_pts + val_pts, 1)

    if total_score >= 80:
        verdict = "COMPRA FUERTE (Calidad a Largo Plazo)"
        signal = "GREEN"
    elif total_score >= 60:
        verdict = "MANTENER / VIGILAR VALUACIÓN"
        signal = "YELLOW"
    else:
        verdict = "PRECAUCIÓN / NO RECOMENDADA"
        signal = "RED"

    return {
        "total_score": total_score,
        "verdict": verdict,
        "signal": signal,
        "margin_of_safety_pct": round(margin_of_safety * 100, 1),
        "breakdown": {
            "rentabilidad_moat": {"score": round(rent_pts, 1), "max": 30},
            "salud_financiera": {"score": round(fin_pts, 1), "max": 25},
            "crecimiento_caja": {"score": round(growth_pts, 1), "max": 25},
            "valuacion": {"score": round(val_pts, 1), "max": 20},
        },
    }


async def fetch_fmp_company(ticker: str) -> Optional[dict]:
    if not FMP_API_KEY:
        return None

    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            profile_r = await client.get(
                f"{FMP_BASE_URL}/profile",
                params={"symbol": ticker, "apikey": FMP_API_KEY},
            )
            metrics_r = await client.get(
                f"{FMP_BASE_URL}/key-metrics-ttm",
                params={"symbol": ticker, "apikey": FMP_API_KEY},
            )
            ratios_r = await client.get(
                f"{FMP_BASE_URL}/ratios-ttm",
                params={"symbol": ticker, "apikey": FMP_API_KEY},
            )
            growth_r = await client.get(
                f"{FMP_BASE_URL}/financial-growth",
                params={"symbol": ticker, "limit": 5, "apikey": FMP_API_KEY},
            )

        if profile_r.status_code != 200 or not profile_r.json():
            return None

        profile = profile_r.json()[0]
        km = metrics_r.json()[0] if metrics_r.status_code == 200 and metrics_r.json() else {}
        rt = ratios_r.json()[0] if ratios_r.status_code == 200 and ratios_r.json() else {}
        gr = growth_r.json()[0] if growth_r.status_code == 200 and growth_r.json() else {}

        price = float(profile.get("price") or 0.0)
        pe_ratio = float(rt.get("priceToEarningsRatioTTM") or rt.get("peRatioTTM") or 15.0)
        eps = safe_div(price, pe_ratio, 1.0)
        rev_growth = float(gr.get("fiveYRevenueGrowthPerShare") or 0.08)
        dcf_est = round(eps * ((1 + min(max(rev_growth, 0.03), 0.20)) ** 5) * 15, 2)

        return {
            "ticker": ticker.upper(),
            "name": profile.get("companyName", ticker.upper()),
            "exchange": profile.get("exchangeShortName") or profile.get("exchange", "N/A"),
            "sector": profile.get("sector", "General"),
            "price": price,
            "roic": float(km.get("returnOnInvestedCapitalTTM") or km.get("roicTTM") or 0.12),
            "roe": float(km.get("returnOnEquityTTM") or km.get("roeTTM") or 0.14),
            "operating_margin": float(rt.get("operatingProfitMarginTTM") or 0.15),
            "net_debt_to_ebitda": float(km.get("netDebtToEBITDATTM") or 1.5),
            "current_ratio": float(rt.get("currentRatioTTM") or 1.3),
            "interest_coverage": float(rt.get("interestCoverageRatioTTM") or km.get("interestCoverageTTM") or 6.0),
            "revenue_cagr_5y": rev_growth,
            "eps_cagr_5y": float(gr.get("fiveYNetIncomeGrowthPerShare") or 0.09),
            "fcf_conversion": 0.80,
            "pe_ratio": pe_ratio,
            "pe_5y_avg": round(pe_ratio * 0.95, 2),
            "peg_ratio": float(rt.get("priceToEarningsGrowthRatioTTM") or rt.get("pegRatioTTM") or 1.4),
            "dcf_intrinsic_value": dcf_est,
            "description": profile.get("description", ""),
            "business_model": f"Operación en {profile.get('industry', 'su industria')} reportada en {profile.get('exchangeShortName') or profile.get('exchange', 'bolsa')}.",
            "moat": f"Sector {profile.get('sector', 'General')}; compara con pares del mismo sector y flujo de caja libre.",
        }
    except Exception:
        return None


def fetch_yfinance_company(ticker: str) -> Optional[dict]:
    try:
        t = yf.Ticker(ticker)
        info = t.info or {}
        price = float(
            info.get("currentPrice")
            or info.get("regularMarketPrice")
            or info.get("previousClose")
            or 0.0
        )
        name = info.get("longName") or info.get("shortName")
        if not name and price <= 0:
            return None

        pe_ratio = float(info.get("trailingPE") or info.get("forwardPE") or 15.0)
        roe = float(info.get("returnOnEquity") or 0.12)
        op_margin = float(info.get("operatingMargins") or 0.15)
        current_ratio = float(info.get("currentRatio") or 1.3)
        debt_to_equity = float(info.get("debtToEquity") or 80.0) / 100.0
        peg_ratio = float(info.get("pegRatio") or 1.5)
        rev_growth = float(info.get("revenueGrowth") or 0.08)

        roic_est = round(roe * 0.75, 4)
        eps_est = safe_div(price, pe_ratio, 1.0)
        dcf_est = round(eps_est * ((1 + min(max(rev_growth, 0.03), 0.18)) ** 5) * 14, 2)

        return {
            "ticker": ticker.upper(),
            "name": name or ticker.upper(),
            "exchange": info.get("exchange") or "GLOBAL",
            "sector": info.get("sector") or "General",
            "price": price,
            "roic": roic_est,
            "roe": roe,
            "operating_margin": op_margin,
            "net_debt_to_ebitda": round(max(0.0, debt_to_equity), 2),
            "current_ratio": current_ratio,
            "interest_coverage": 6.0,
            "revenue_cagr_5y": rev_growth,
            "eps_cagr_5y": rev_growth,
            "fcf_conversion": 0.80,
            "pe_ratio": pe_ratio,
            "pe_5y_avg": round(pe_ratio * 0.95, 2),
            "peg_ratio": peg_ratio,
            "dcf_intrinsic_value": dcf_est,
            "description": info.get("longBusinessSummary") or f"Emisora {ticker.upper()} consultada vía mercado global.",
            "business_model": f"Operación en {info.get('industry') or 'su sector'} cotizada en {info.get('exchange') or 'bolsa internacional'}.",
            "moat": f"Sector {info.get('sector') or 'General'}; revisa márgenes, retorno de capital y ventaja competitiva frente a pares.",
        }
    except Exception:
        return None
import json
import os
from pydantic import BaseModel
from typing import List, Optional
from google import genai


class TestTurn(BaseModel):
    question: str
    answer: str


class InvestorTestRequest(BaseModel):
    age: int = 30
    history: List[TestTurn] = []
    portfolio_summary: Optional[str] = ""


@app.post("/api/investor-test/next")
def investor_test_next(req: InvestorTestRequest):
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    turn_count = len(req.history)
    max_turns = 5

    history_text = "\n".join(
        [f"{i+1}. P: {h.question}\n   R: {h.answer}" for i, h in enumerate(req.history)]
    ) or "Ninguna todavía (es la primera pregunta)."

    prompt = f"""
Eres un asesor financiero profesional experto en perfilamiento de inversionistas.
Tu objetivo es determinar si el usuario tiene perfil: "conservador", "moderado" o "agresivo".

Datos del usuario:
- Edad: {req.age} años
- Resumen de su portafolio actual (si tiene): {req.portfolio_summary or "Sin posiciones cargadas"}
- Preguntas respondidas hasta ahora: {turn_count} de {max_turns}

Historial:
{history_text}

Instrucciones estrictas:
1. Si preguntas respondidas < {max_turns}:
   Genera la SIGUIENTE pregunta adaptada a lo que acaba de responder (cubre horizonte de inversión, reacción ante caídas del -20%, estabilidad de ingresos/liquidez, conocimiento y objetivo).
   Responde ÚNICAMENTE con un JSON válido con este formato exacto:
   {{
     "status": "in_progress",
     "question_number": {turn_count + 1},
     "total_questions": {max_turns},
     "question": "Texto de la pregunta aquí",
     "options": ["Opción A", "Opción B", "Opción C", "Opción D"]
   }}

2. Si preguntas respondidas >= {max_turns}:
   Evalúa todo el historial y la edad para asignar el perfil final.
   Responde ÚNICAMENTE con un JSON válido con este formato exacto:
   {{
     "status": "completed",
     "profile": "conservador" | "moderado" | "agresivo",
     "equity_pct": 60,
     "fixed_income_pct": 40,
     "title": "Perfil Moderado — Equilibrio y Crecimiento",
     "recommendation": "Explicación clara y directa de 2 a 3 oraciones sobre cómo alinear su portafolio a este perfil y su edad.",
     "next_steps": [
       "Paso accionable 1",
       "Paso accionable 2",
       "Paso accionable 3"
     ]
   }}
"""

    if not api_key:
        return _fallback_investor_test(req)

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        raw = (response.text or "").strip()
        # Limpiar posibles bloques markdown ```json ... ```
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
            raw = raw.strip()
        return json.loads(raw)
    except Exception:
        return _fallback_investor_test(req)


def _fallback_investor_test(req: InvestorTestRequest):
    questions = [
        ("¿Cuál es tu horizonte principal para mantener invertido este dinero?",
         ["Menos de 2 años", "Entre 2 y 5 años", "Entre 5 y 10 años", "Más de 10 años"]),
        ("Si tu portafolio cae un 20% en un mes por volatilidad del mercado, ¿qué harías?",
         ["Vendería todo para evitar perder más", "Vendería una parte para pasarme a renta fija", "Mantendría mis posiciones sin cambios", "Aprovecharía para comprar más a menor precio"]),
        ("¿Qué porcentaje de tu dinero necesitas tener disponible para emergencias a corto plazo?",
         ["Casi todo (no tengo fondo de emergencia)", "Alrededor de la mitad", "Menos del 20%", "Ninguno, ya tengo fondo de emergencia aparte"]),
        ("¿Cuál describe mejor tu experiencia invirtiendo en bolsa?",
         ["Es mi primera vez / principiante", "He comprado CETES o ETFs básicos", "Invierto en acciones individuales y ETFs", "Manejo carteras diversificadas y activos volátiles"]),
        ("¿Qué priorizas más en tus inversiones?",
         ["Proteger mi capital aunque gane poco", "Superar la inflación con riesgo controlado", "Balance entre crecimiento y dividendos", "Máximo crecimiento a largo plazo aunque haya caídas"]),
    ]
    idx = len(req.history)
    if idx < len(questions):
        q, opts = questions[idx]
        return {
            "status": "in_progress",
            "question_number": idx + 1,
            "total_questions": len(questions),
            "question": q,
            "options": opts,
        }
    return {
        "status": "completed",
        "profile": "moderado",
        "equity_pct": 60,
        "fixed_income_pct": 40,
        "title": "Perfil Moderado — Equilibrio y Crecimiento",
        "recommendation": f"Con {req.age} años, mantener un balance de 60% renta variable y 40% renta fija suele ofrecer buen crecimiento controlando la volatilidad.",
        "next_steps": [
            "Diversifica con ETFs amplios antes de concentrar en una sola acción.",
            "Mantén un fondo de emergencia separado en instrumentos líquidos.",
            "Revisa y rebalancea tus sectores cada 6 meses."
        ]
    }
import json
import os
from pydantic import BaseModel
from typing import List, Optional
from google import genai


class TestTurn(BaseModel):
    question: str
    answer: str


class InvestorTestRequest(BaseModel):
    age: int = 30
    history: List[TestTurn] = []
    portfolio_summary: Optional[str] = ""


@app.post("/api/investor-test/next")
def investor_test_next(req: InvestorTestRequest):
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    turn_count = len(req.history)
    max_turns = 5

    history_text = "\n".join(
        [f"{i+1}. P: {h.question}\n   R: {h.answer}" for i, h in enumerate(req.history)]
    ) or "Ninguna todavía (es la primera pregunta)."

    prompt = f"""
Eres un asesor financiero profesional experto en perfilamiento de inversionistas.
Tu objetivo es determinar si el usuario tiene perfil: "conservador", "moderado" o "agresivo".

Datos del usuario:
- Edad: {req.age} años
- Resumen de su portafolio actual (si tiene): {req.portfolio_summary or "Sin posiciones cargadas"}
- Preguntas respondidas hasta ahora: {turn_count} de {max_turns}

Historial:
{history_text}

Instrucciones estrictas:
1. Si preguntas respondidas < {max_turns}:
   Genera la SIGUIENTE pregunta adaptada a lo que acaba de responder (cubre horizonte de inversión, reacción ante caídas del -20%, estabilidad de ingresos/liquidez, conocimiento y objetivo).
   Responde ÚNICAMENTE con un JSON válido con este formato exacto:
   {{
     "status": "in_progress",
     "question_number": {turn_count + 1},
     "total_questions": {max_turns},
     "question": "Texto de la pregunta aquí",
     "options": ["Opción A", "Opción B", "Opción C", "Opción D"]
   }}

2. Si preguntas respondidas >= {max_turns}:
   Evalúa todo el historial y la edad para asignar el perfil final.
   Responde ÚNICAMENTE con un JSON válido con este formato exacto:
   {{
     "status": "completed",
     "profile": "conservador" | "moderado" | "agresivo",
     "equity_pct": 60,
     "fixed_income_pct": 40,
     "title": "Perfil Moderado — Equilibrio y Crecimiento",
     "recommendation": "Explicación clara y directa de 2 a 3 oraciones sobre cómo alinear su portafolio a este perfil y su edad.",
     "next_steps": [
       "Paso accionable 1",
       "Paso accionable 2",
       "Paso accionable 3"
     ]
   }}
"""

    if not api_key:
        return _fallback_investor_test(req)

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        raw = (response.text or "").strip()
        # Limpiar posibles bloques markdown ```json ... ```
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
            raw = raw.strip()
        return json.loads(raw)
    except Exception:
        return _fallback_investor_test(req)


def _fallback_investor_test(req: InvestorTestRequest):
    questions = [
        ("¿Cuál es tu horizonte principal para mantener invertido este dinero?",
         ["Menos de 2 años", "Entre 2 y 5 años", "Entre 5 y 10 años", "Más de 10 años"]),
        ("Si tu portafolio cae un 20% en un mes por volatilidad del mercado, ¿qué harías?",
         ["Vendería todo para evitar perder más", "Vendería una parte para pasarme a renta fija", "Mantendría mis posiciones sin cambios", "Aprovecharía para comprar más a menor precio"]),
        ("¿Qué porcentaje de tu dinero necesitas tener disponible para emergencias a corto plazo?",
         ["Casi todo (no tengo fondo de emergencia)", "Alrededor de la mitad", "Menos del 20%", "Ninguno, ya tengo fondo de emergencia aparte"]),
        ("¿Cuál describe mejor tu experiencia invirtiendo en bolsa?",
         ["Es mi primera vez / principiante", "He comprado CETES o ETFs básicos", "Invierto en acciones individuales y ETFs", "Manejo carteras diversificadas y activos volátiles"]),
        ("¿Qué priorizas más en tus inversiones?",
         ["Proteger mi capital aunque gane poco", "Superar la inflación con riesgo controlado", "Balance entre crecimiento y dividendos", "Máximo crecimiento a largo plazo aunque haya caídas"]),
    ]
    idx = len(req.history)
    if idx < len(questions):
        q, opts = questions[idx]
        return {
            "status": "in_progress",
            "question_number": idx + 1,
            "total_questions": len(questions),
            "question": q,
            "options": opts,
        }
    return {
        "status": "completed",
        "profile": "moderado",
        "equity_pct": 60,
        "fixed_income_pct": 40,
        "title": "Perfil Moderado — Equilibrio y Crecimiento",
        "recommendation": f"Con {req.age} años, mantener un balance de 60% renta variable y 40% renta fija suele ofrecer buen crecimiento controlando la volatilidad.",
        "next_steps": [
            "Diversifica con ETFs amplios antes de concentrar en una sola acción.",
            "Mantén un fondo de emergencia separado en instrumentos líquidos.",
            "Revisa y rebalancea tus sectores cada 6 meses."
        ]
    }


@app.get("/")
def health_check():
    return {
        "status": "ok",
        "fmp_configured": bool(FMP_API_KEY),
        "gemini_configured": bool(GEMINI_API_KEY),
    }


@app.get("/api/search")
def search_symbols(q: str = ""):
    if not q or len(q.strip()) < 1:
        return []
    # Aquí puedes usar yfinance.Search(q) o tu lista local de emisoras
    # Ejemplo rápido si usas yfinance >= 0.2.50:
    try:
        import yfinance as yf
        results = yf.Search(q.strip(), max_results=6).quotes
        return [
            {
                "symbol": r.get("symbol"),
                "name": r.get("shortname") or r.get("longname") or r.get("symbol"),
                "exchange": r.get("exchange", ""),
            }
            for r in results
            if r.get("symbol")
        ]
    except Exception:
        return []



import time
import yfinance as yf

_QUOTES_CACHE: dict[str, tuple[float, dict]] = {}
_CACHE_TTL_SECONDS = 120


def _fetch_single_quote(sym: str) -> dict:
    now = time.time()
    cached = _QUOTES_CACHE.get(sym)
    if cached and (now - cached[0]) < _CACHE_TTL_SECONDS:
        return cached[1]

    price = 0.0
    prev = 0.0
    sector = "General"
    name = sym

    t = yf.Ticker(sym)

    # 1. Intentar fast_info (más rápido y menos propenso a fallar que .info)
    try:
        fi = t.fast_info
        last_p = fi.get("lastPrice") or fi.get("regularMarketPrice")
        prev_c = fi.get("previousClose") or fi.get("regularMarketPreviousClose")
        if last_p is not None and float(last_p) > 0:
            price = float(last_p)
        if prev_c is not None and float(prev_c) > 0:
            prev = float(prev_c)
    except Exception:
        pass

    # 2. Respaldo con historial reciente si falta precio o cierre previo
    if price <= 0.0 or prev <= 0.0:
        try:
            hist = t.history(period="5d")
            if hist is not None and not hist.empty and "Close" in hist:
                closes = [float(x) for x in hist["Close"].dropna().tolist() if float(x) > 0]
                if len(closes) >= 1 and price <= 0.0:
                    price = closes[-1]
                if len(closes) >= 2 and prev <= 0.0:
                    prev = closes[-2]
                elif len(closes) == 1 and prev <= 0.0:
                    prev = closes[-1]
        except Exception:
            pass

    # 3. Intentar .info solo para nombre y sector (y precio si aún falta)
    try:
        info = t.info or {}
        name = info.get("shortName") or info.get("longName") or name
        sector = info.get("sector") or sector
        if price <= 0.0:
            fallback_p = (
                info.get("currentPrice")
                or info.get("regularMarketPrice")
                or info.get("previousClose")
            )
            if fallback_p is not None and float(fallback_p) > 0:
                price = float(fallback_p)
        if prev <= 0.0 and info.get("previousClose"):
            if float(info["previousClose"]) > 0:
                prev = float(info["previousClose"])
    except Exception:
        pass

    if price > 0.0 and prev > 0.0:
        change_pct = round(((price - prev) / prev) * 100, 2)
    else:
        change_pct = 0.0

    result = {
        "price": round(price, 2) if price > 0.0 else 0.0,
        "change_pct": change_pct,
        "sector": sector,
        "name": name,
    }

    if price > 0.0:
        _QUOTES_CACHE[sym] = (now, result)
    elif cached:
        return cached[1]

    return result


@app.get("/api/quotes")
def get_live_quotes(symbols: str):
    sym_list = [s.strip().upper() for s in symbols.split(",") if s.strip()][:20]
    quotes = {sym: _fetch_single_quote(sym) for sym in sym_list}
    return {"quotes": quotes}



@app.get("/api/analyze/{ticker}")
async def analyze_company(ticker: str):
    symbol = ticker.strip().upper()
    data = await fetch_fmp_company(symbol)
    source = "financial_modeling_prep"

    if not data:
        data = fetch_yfinance_company(symbol)
        source = "yfinance"

    if not data:
        data = FALLBACK_COMPANIES.get(symbol)
        source = "fallback_demo_data"

    if not data:
        raise HTTPException(
            status_code=404,
            detail=f"No se encontraron datos para '{symbol}'. Usa el autocompletado para elegir el símbolo exacto.",
        )

    scoring = compute_fundamental_score(data)
    return {
        "source": source,
        "company": data,
        "analysis": scoring,
    }


@app.post("/api/portfolio/diagnose")
def diagnose_portfolio(req: PortfolioRequest):
    total_value = sum(h.shares * h.current_price for h in req.holdings)
    total_cost = sum(h.shares * h.avg_price for h in req.holdings)

    if total_value <= 0:
        raise HTTPException(status_code=400, detail="El valor total del portafolio debe ser mayor a 0.")

    weighted_beta = sum(
        (h.shares * h.current_price / total_value) * h.beta for h in req.holdings
    )
    pnl_abs = total_value - total_cost
    pnl_pct = safe_div(pnl_abs, total_cost, 0.0) * 100

    sector_exposure = {}
    for h in req.holdings:
        weight = (h.shares * h.current_price / total_value) * 100
        sector_exposure[h.sector] = round(sector_exposure.get(h.sector, 0.0) + weight, 1)

    max_sector = max(sector_exposure.items(), key=lambda x: x[1])
    suggested_equity_target = max(30, min(90, 110 - req.age))

    recommendations = []
    if max_sector[1] > 45:
        recommendations.append(
            f"Concentración elevada en {max_sector[0]} ({max_sector[1]}%). Considera diversificar entre sectores defensivos y de flujo estable."
        )
    if req.age >= 45 and weighted_beta > 1.15:
        recommendations.append(
            f"Tu Beta ponderada ({weighted_beta:.2f}) es alta para un horizonte de menor plazo; evalúa reducir volatilidad."
        )
    if req.age < 35 and weighted_beta < 0.75:
        recommendations.append(
            f"A tu edad ({req.age} años), un Beta de {weighted_beta:.2f} puede ser conservador si buscas crecimiento compuesto a largo plazo."
        )
    if not recommendations:
        recommendations.append(
            "La distribución y volatilidad del portafolio lucen alineadas con tu perfil. Revisa trimestralmente fundamentales y valuación."
        )

    return {
        "total_value": round(total_value, 2),
        "total_cost": round(total_cost, 2),
        "pnl_abs": round(pnl_abs, 2),
        "pnl_pct": round(pnl_pct, 2),
        "weighted_beta": round(weighted_beta, 2),
        "suggested_equity_target_pct": suggested_equity_target,
        "sector_exposure_pct": sector_exposure,
        "recommendations": recommendations,
    }


@app.post("/api/chat")
def financial_advisor_chat(req: ChatRequest):
    if not gemini_client:
        return {
            "reply": (
                "Modo sin clave de Gemini configurada. Define `GEMINI_API_KEY` en tu entorno para "
                "activar las respuestas generativas."
            )
        }

    system_instruction = (
        "Eres un analista de inversiones de largo plazo (Value & Quality Investing). "
        "Responde SIEMPRE en español con una estructura visual impecable y fácil de leer, usando exactamente estas secciones:\n"
        "### 1. Resumen Ejecutivo\n"
        "(2 a 3 líneas claras y directas)\n\n"
        "### 2. Puntos Clave y Métricas\n"
        "- Viñetas cortas con **conceptos en negrita** y cifras concretas.\n\n"
        "### 3. Riesgos y Escenarios\n"
        "- Viñetas breves sobre qué vigilar antes de invertir.\n\n"
        "### 4. Conclusión Educativa\n"
        "(1 párrafo breve; nunca des garantías de rendimiento ni asesoría regulada personalizada)."
    )

    context_parts = []
    if req.company_context:
        context_parts.append(f"Contexto de empresa analizada: {req.company_context}")
    if req.portfolio_context:
        context_parts.append(f"Contexto de portafolio del usuario: {req.portfolio_context}")

    recent_history = req.history[-4:]
    if recent_history:
        hist_str = "\n".join([f"{m.role}: {m.content[:400]}" for m in recent_history])
        context_parts.append(f"Historial reciente:\n{hist_str}")

    prompt = req.message
    if context_parts:
        prompt = "\n".join(context_parts) + f"\n\nPregunta del usuario:\n{req.message}"

    try:
        response = gemini_client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config={"system_instruction": system_instruction, "temperature": 0.3},
        )
        return {"reply": response.text or "No se generó respuesta."}
    except Exception as e:
        return {"reply": f"Aviso técnico del modelo Gemini: {str(e)}"}
