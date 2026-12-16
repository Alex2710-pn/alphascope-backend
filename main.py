import os
from typing import List, Optional
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from google import genai
import httpx
from pydantic import BaseModel, Field

load_dotenv()

FMP_API_KEY = os.getenv("FMP_API_KEY", "").strip()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()

FMP_BASE_URL = "https://financialmodelingprep.com/api/v3"

app = FastAPI(
    title="AlphaScope Pro API",
    description="Backend para análisis fundamental, scoring a largo plazo, portafolio y asesoría financiera.",
    version="1.0.0",
)

# Permite que tu frontend (en local, GitHub Pages, Vercel o Google Sites) consulte este backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En producción restringe a tu dominio exacto
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

gemini_client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None


# --- Modelos de Datos (Pydantic) ---
class HoldingItem(BaseModel):
    ticker: str
    shares: float = Field(..., gt=0)
    avg_price: float = Field(..., ge=0)
    current_price: float = Field(..., ge=0)
    sector: str = "General"
    beta: float = 1.0


class PortfolioRequest(BaseModel):
    age: int = Field(..., ge=18, le=100)
    risk_tolerance: str = "moderado"  # conservador | moderado | agresivo
    holdings: List[HoldingItem]


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str
    history: List[ChatMessage] = []
    company_context: Optional[dict] = None
    portfolio_context: Optional[dict] = None


# --- Datos de Respaldo (Fallback) para pruebas sin API Key ---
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


# --- Motor de Scoring Fundamental (0 a 100 puntos) ---
def compute_fundamental_score(metrics: dict) -> dict:
    # 1. Rentabilidad y Moat (30 pts máx)
    rent_pts = 0.0
    if metrics["roic"] >= 0.15:
        rent_pts += 12
    elif metrics["roic"] >= 0.10:
        rent_pts += 7
    else:
        rent_pts += 2

    if metrics["roe"] >= 0.18:
        rent_pts += 10
    elif metrics["roe"] >= 0.12:
        rent_pts += 6
    else:
        rent_pts += 2

    if metrics["operating_margin"] >= 0.20:
        rent_pts += 8
    elif metrics["operating_margin"] >= 0.10:
        rent_pts += 5
    else:
        rent_pts += 2

    # 2. Salud Financiera (25 pts máx)
    fin_pts = 0.0
    nd_ebitda = metrics["net_debt_to_ebitda"]
    if nd_ebitda < 1.5:
        fin_pts += 10
    elif nd_ebitda <= 3.0:
        fin_pts += 6
    else:
        fin_pts += 2

    cr = metrics["current_ratio"]
    if cr >= 1.5:
        fin_pts += 8
    elif cr >= 1.0:
        fin_pts += 5
    else:
        fin_pts += 2

    ic = metrics["interest_coverage"]
    if ic >= 8.0:
        fin_pts += 7
    elif ic >= 3.0:
        fin_pts += 4
    else:
        fin_pts += 1

    # 3. Crecimiento y Caja (25 pts máx)
    growth_pts = 0.0
    if metrics["revenue_cagr_5y"] >= 0.10:
        growth_pts += 9
    elif metrics["revenue_cagr_5y"] >= 0.05:
        growth_pts += 5
    else:
        growth_pts += 2

    if metrics["eps_cagr_5y"] >= 0.12:
        growth_pts += 8
    elif metrics["eps_cagr_5y"] >= 0.06:
        growth_pts += 5
    else:
        growth_pts += 2

    if metrics["fcf_conversion"] >= 0.85:
        growth_pts += 8
    elif metrics["fcf_conversion"] >= 0.60:
        growth_pts += 5
    else:
        growth_pts += 2

    # 4. Valuación y Margen de Seguridad (20 pts máx)
    val_pts = 0.0
    price = metrics["price"]
    dcf = metrics["dcf_intrinsic_value"]
    margin_of_safety = safe_div(dcf - price, dcf, 0.0) if dcf > 0 else 0.0

    if margin_of_safety >= 0.15:
        val_pts += 8
    elif margin_of_safety >= -0.10:
        val_pts += 5
    else:
        val_pts += 2

    pe_ratio = metrics["pe_ratio"]
    pe_avg = metrics["pe_5y_avg"]
    if pe_avg > 0 and pe_ratio <= pe_avg:
        val_pts += 6
    elif pe_avg > 0 and pe_ratio <= pe_avg * 1.25:
        val_pts += 3
    else:
        val_pts += 1

    peg = metrics["peg_ratio"]
    if 0 < peg <= 1.2:
        val_pts += 6
    elif 0 < peg <= 1.8:
        val_pts += 4
    else:
        val_pts += 1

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

    async with httpx.AsyncClient(timeout=15.0) as client:
        profile_r = await client.get(
            f"{FMP_BASE_URL}/profile/{ticker}", params={"apikey": FMP_API_KEY}
        )
        metrics_r = await client.get(
            f"{FMP_BASE_URL}/key-metrics-ttm/{ticker}", params={"apikey": FMP_API_KEY}
        )
        ratios_r = await client.get(
            f"{FMP_BASE_URL}/ratios-ttm/{ticker}", params={"apikey": FMP_API_KEY}
        )
        growth_r = await client.get(
            f"{FMP_BASE_URL}/financial-growth/{ticker}",
            params={"limit": 5, "apikey": FMP_API_KEY},
        )

    if profile_r.status_code != 200 or not profile_r.json():
        return None

    profile = profile_r.json()[0]
    km = metrics_r.json()[0] if metrics_r.status_code == 200 and metrics_r.json() else {}
    rt = ratios_r.json()[0] if ratios_r.status_code == 200 and ratios_r.json() else {}
    gr = growth_r.json()[0] if growth_r.status_code == 200 and growth_r.json() else {}

    price = float(profile.get("price") or 0.0)
    pe_ratio = float(rt.get("peRatioTTM") or 15.0)
    # Estimación simple de valor intrínseco base (ajustable en frontend con DCF propio)
    eps = safe_div(price, pe_ratio, 1.0)
    rev_growth = float(gr.get("fiveYRevenueGrowthPerShare") or 0.08)
    dcf_est = round(eps * ((1 + min(max(rev_growth, 0.03), 0.20)) ** 5) * 15, 2)

    return {
        "ticker": ticker.upper(),
        "name": profile.get("companyName", ticker.upper()),
        "exchange": profile.get("exchangeShortName", "N/A"),
        "sector": profile.get("sector", "General"),
        "price": price,
        "roic": float(km.get("roicTTM") or 0.12),
        "roe": float(km.get("roeTTM") or 0.14),
        "operating_margin": float(rt.get("operatingProfitMarginTTM") or 0.15),
        "net_debt_to_ebitda": float(km.get("netDebtToEBITDATTM") or 1.5),
        "current_ratio": float(rt.get("currentRatioTTM") or 1.3),
        "interest_coverage": float(km.get("interestCoverageTTM") or 6.0),
        "revenue_cagr_5y": rev_growth,
        "eps_cagr_5y": float(gr.get("fiveYNetIncomeGrowthPerShare") or 0.09),
        "fcf_conversion": 0.80,
        "pe_ratio": pe_ratio,
        "pe_5y_avg": round(pe_ratio * 0.95, 2),
        "peg_ratio": float(rt.get("pegRatioTTM") or 1.4),
        "dcf_intrinsic_value": dcf_est,
        "description": profile.get("description", ""),
        "business_model": f"Operación en {profile.get('industry', 'su industria')} reportada en {profile.get('exchangeShortName', 'bolsa')}.",
        "moat": f"Sector {profile.get('sector', 'General')}; compara con pares del mismo sector y flujo de caja libre.",
    }


@app.get("/")
def health_check():
    return {
        "status": "ok",
        "fmp_configured": bool(FMP_API_KEY),
        "gemini_configured": bool(GEMINI_API_KEY),
    }


@app.get("/api/analyze/{ticker}")
async def analyze_company(ticker: str):
    symbol = ticker.strip().upper()
    data = await fetch_fmp_company(symbol)
    source = "financial_modeling_prep"

    if not data:
        data = FALLBACK_COMPANIES.get(symbol)
        source = "fallback_demo_data"

    if not data:
        raise HTTPException(
            status_code=404,
            detail=f"No se encontraron datos para '{symbol}'. Configura FMP_API_KEY para consultar el catálogo global.",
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
    # Regla orientativa de exposición a renta variable según edad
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
                "activar las respuestas generativas. Mientras tanto, evalúa siempre: "
                "(1) ROIC superior a tu costo de capital, (2) deuda controlada y (3) margen de seguridad en precio."
            )
        }

    system_instruction = (
        "Eres un analista de inversiones de largo plazo (Value & Quality Investing). "
        "Responde en español con claridad, rigor matemático y enfoque educativo. "
        "Nunca des garantías de rendimiento ni asesoría regulada personalizada; "
        "explica criterios, métricas, riesgos y escenarios de decisión."
    )

    context_parts = []
    if req.company_context:
        context_parts.append(f"Contexto de empresa analizada: {req.company_context}")
    if req.portfolio_context:
        context_parts.append(f"Contexto de portafolio del usuario: {req.portfolio_context}")

    prompt = req.message
    if context_parts:
        prompt = "\n".join(context_parts) + f"\n\nPregunta del usuario:\n{req.message}"

    response = gemini_client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config={"system_instruction": system_instruction, "temperature": 0.3},
    )

    return {"reply": response.text}
