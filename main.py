FMP_BASE_URL = "https://financialmodelingprep.com/stable"


async def fetch_fmp_company(ticker: str) -> Optional[dict]:
    if not FMP_API_KEY:
        return None

    async with httpx.AsyncClient(timeout=15.0) as client:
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
    km = (
        metrics_r.json()[0]
        if metrics_r.status_code == 200 and metrics_r.json()
        else {}
    )
    rt = (
        ratios_r.json()[0]
        if ratios_r.status_code == 200 and ratios_r.json()
        else {}
    )
    gr = (
        growth_r.json()[0]
        if growth_r.status_code == 200 and growth_r.json()
        else {}
    )

    price = float(profile.get("price") or 0.0)
    pe_ratio = float(
        rt.get("priceToEarningsRatioTTM") or rt.get("peRatioTTM") or 15.0
    )
    eps = safe_div(price, pe_ratio, 1.0)
    rev_growth = float(gr.get("fiveYRevenueGrowthPerShare") or 0.08)
    dcf_est = round(eps * ((1 + min(max(rev_growth, 0.03), 0.20)) ** 5) * 15, 2)

    return {
        "ticker": ticker.upper(),
        "name": profile.get("companyName", ticker.upper()),
        "exchange": profile.get("exchangeShortName")
        or profile.get("exchange", "N/A"),
        "sector": profile.get("sector", "General"),
        "price": price,
        "roic": float(
            km.get("returnOnInvestedCapitalTTM") or km.get("roicTTM") or 0.12
        ),
        "roe": float(km.get("returnOnEquityTTM") or km.get("roeTTM") or 0.14),
        "operating_margin": float(rt.get("operatingProfitMarginTTM") or 0.15),
        "net_debt_to_ebitda": float(km.get("netDebtToEBITDATTM") or 1.5),
        "current_ratio": float(rt.get("currentRatioTTM") or 1.3),
        "interest_coverage": float(
            rt.get("interestCoverageRatioTTM")
            or km.get("interestCoverageTTM")
            or 6.0
        ),
        "revenue_cagr_5y": rev_growth,
        "eps_cagr_5y": float(gr.get("fiveYNetIncomeGrowthPerShare") or 0.09),
        "fcf_conversion": 0.80,
        "pe_ratio": pe_ratio,
        "pe_5y_avg": round(pe_ratio * 0.95, 2),
        "peg_ratio": float(
            rt.get("priceToEarningsGrowthRatioTTM")
            or rt.get("pegRatioTTM")
            or 1.4
        ),
        "dcf_intrinsic_value": dcf_est,
        "description": profile.get("description", ""),
        "business_model": (
            f"Operación en {profile.get('industry', 'su industria')} reportada en"
            f" {profile.get('exchange', 'bolsa')}."
        ),
        "moat": (
            f"Sector {profile.get('sector', 'General')}; compara con pares del"
            " mismo sector y flujo de caja libre."
        ),
    }

