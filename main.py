@app.post("/api/chat")
def financial_advisor_chat(req: ChatRequest):
  if not gemini_client:
    return {
        "reply": (
            "Modo sin clave de Gemini configurada. Define `GEMINI_API_KEY` en"
            " tu entorno para activar las respuestas generativas."
        )
    }

  system_instruction = (
      "Eres un analista de inversiones de largo plazo (Value & Quality"
      " Investing). Responde en español con claridad, rigor matemático y"
      " enfoque educativo. Nunca des garantías de rendimiento ni asesoría"
      " regulada personalizada; explica criterios, métricas, riesgos y"
      " escenarios de decisión."
  )

  context_parts = []
  if req.company_context:
    context_parts.append(f"Contexto de empresa analizada: {req.company_context}")
  if req.portfolio_context:
    context_parts.append(
        f"Contexto de portafolio del usuario: {req.portfolio_context}"
    )

  recent_history = req.history[-4:]
  if recent_history:
    hist_str = "\n".join(
        [f"{m.role}: {m.content[:400]}" for m in recent_history]
    )
    context_parts.append(f"Historial reciente:\n{hist_str}")

  prompt = req.message
  if context_parts:
    prompt = "\n".join(context_parts) + f"\n\nPregunta del usuario:\n{req.message}"

  response = gemini_client.models.generate_content(
      model="gemini-3.5-flash-lite",
      contents=prompt,
      config={"system_instruction": system_instruction, "temperature": 0.3},
  )

  return {"reply": response.text}
