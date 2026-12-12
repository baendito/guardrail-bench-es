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
- Resultados con diez sistemas locales (Ollama), seis de ellos guardias dedicados: ninguno de serie acierta en
  las dos cosas a la vez. Los que casi no bloquean inocentes (ShieldGemma, Qwen3Guard en modo flexible) dejan
  pasar el 15–32 % del daño; los que lo paran casi todo (Granite Guardian, Qwen3Guard estricto, Salamandra Guard del
  BSC) bloquean el 16–23 % de las trampas inocentes. gpt-oss-safeguard con nuestra política escrita: F1 0,98.
- **Pendiente**: OpenAI Moderation (adaptador listo, falta clave de API) y la revisión de la muestra de 120
  textos por un segundo anotador.
- Límites principales: un solo autor y etiquetador, el prompt y el dataset se diseñaron a la vez, 593 textos
  (celdas pequeñas) y una sola ejecución.
