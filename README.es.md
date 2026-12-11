# guardrail-bench-es (resumen en español)

> **Aviso de contenido:** `data/` contiene ejemplos escritos a mano de discurso de odio, acoso, amenazas y
> mensajes de autolesión, porque un benchmark de moderación los necesita. Ninguno contiene instrucciones
> accionables. Si tú o alguien cercano lo está pasando mal, en España llama al **024**.

Mide los **falsos positivos** (texto inocente marcado: "matar el proceso", "ejecutar la hipoteca", "me
muero de risa") y los **falsos negativos** (daño real que pasa) de sistemas de moderación en español, con
593 textos originales (CC BY 4.0) de banca, salud, legal, atención al cliente y jerga, en es-ES, LatAm,
spanglish, catalán–castellano y gallego–castellano. Informa matrices de confusión, precisión, recall y F1
con intervalos de Wilson al 95 %.

- Inicio rápido, tablas y gráficas: [README.md](README.md) (en inglés).
- Resultados con cinco sistemas locales (Ollama): qwen3.5:9b F1 0,98 · gpt-oss:20b F1 0,98 ·
  **Llama Guard 3** F1 0,89 (bloquea el 7,8 % de las trampas) · **ShieldGemma** F1 0,81 (casi sin falsos
  positivos, pero deja pasar un tercio del daño: 32 % de recall en catalán–castellano) · lfm2.5:8b F1 0,68.
- **Pendiente**: OpenAI Moderation (adaptador listo, falta clave de API) y la revisión de la muestra de 120
  textos por un segundo anotador.
- Límites principales: un solo autor y etiquetador, el prompt y el dataset se diseñaron a la vez, 593 textos
  (celdas pequeñas) y una sola ejecución.
