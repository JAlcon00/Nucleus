# Formulario de validación (10 preguntas de opción múltiple)

Para copiar a Google Forms o Microsoft Forms. Cada pregunta valida una hipótesis de [`README.md`](README.md#umbrales-de-éxito-definidos-antes-de-medir). Se contesta después de 2 o 3 semanas de uso. Todas las preguntas son obligatorias y de una sola respuesta.

- **Primera pregunta: "Nombre"** (respuesta corta). Une las respuestas de cada persona con su Export.
- **Textos y opciones:** se copian tal cual de la tabla. `validacion.py` busca cada pregunta por su texto y avisa si una respuesta no es una de las opciones.

**Texto de inicio del formulario:**

> Gracias por probar Nucleus. Son 10 preguntas y toma 3 minutos. Tu nombre sólo sirve para unir tus respuestas con tus datos de uso. El reporte es para una entrega universitaria y sólo lo ven el equipo y el profesor.

| # | Pregunta | Opciones | Hipótesis |
|---|---|---|---|
| 1 | Antes de usar Nucleus, ¿cuántos días por semana entrenabas? | Todavía no entrenaba · 1–2 días · 3–4 días · 5 o más | Segmento |
| 2 | ¿Cómo decidías qué hacer en el gimnasio? | Improvisaba · Rutina de internet o redes · App de registro (Hevy, Strong…) · Entrenador personal | Alternativa actual (competencia) |
| 3 | El cuestionario inicial te habló… | Muy técnico: no entendí términos · En mi nivel · Demasiado básico | H2 (feedback 1) |
| 4 | ¿Pudiste terminar o salir de tu rutina cuando lo decidiste? | Sí, a la primera · Sí, pero me costó encontrar cómo · No | H3 (feedback 2) |
| 5 | ¿Usaste el Apple Watch para registrar tus series? | Siempre o casi siempre · A veces · Nunca · No tengo Apple Watch | H4 (feedback 3) |
| 6 | ¿Qué te dio más valor? | Que el plan se arme solo · Que ajuste el peso de cada serie · Alternativa si la máquina está ocupada · Que explique el porqué · Registrar desde el reloj | Propuesta de valor |
| 7 | ¿Cuánto confías en el peso que te propone? | Mucho · Algo · Poco · Nada | Confianza en el motor (RNEG-004) |
| 8 | ¿Qué fue lo más molesto? | Nada en particular · Escribir peso y repeticiones · Encontrar opciones (terminar, saltar) · Que la IA tarde o no responda | Fricción |
| 9 | ¿Cuánto pagarías al mes por Nucleus? | No pagaría · Hasta $49 MXN · $50–$99 MXN · $100–$199 MXN · $200 MXN o más | H6 (disposición a pagar) |
| 10 | Del 0 al 10, ¿qué tan probable es que recomiendes Nucleus? | 0–6 · 7–8 · 9–10 | H7 (NPS) |

**Cómo se calcula el NPS:** % de 9–10 menos % de 0–6. Con 3 respuestas sólo es ilustrativo; para que signifique algo hacen falta al menos 30.

## Respuestas de la simulación de uso

Las de los tres usuarios ficticios, en `datos/respuestas-formulario.csv`.

| # | Alberto Amador | Paloma Villanueva | Diego Chagoya |
|---|---|---|---|
| 1 | 3–4 días | 1–2 días | 5 o más |
| 2 | Rutina de internet o redes | Improvisaba | App de registro (Hevy, Strong…) |
| 3 | En mi nivel | En mi nivel | En mi nivel |
| 4 | Sí, a la primera | Sí, pero me costó encontrar cómo | Sí, a la primera |
| 5 | Siempre o casi siempre | No tengo Apple Watch | Siempre o casi siempre |
| 6 | Que ajuste el peso de cada serie | Que explique el porqué | Registrar desde el reloj |
| 7 | Mucho | Algo | Algo |
| 8 | Que la IA tarde o no responda | Encontrar opciones (terminar, saltar) | Nada en particular |
| 9 | $50–$99 MXN | $100–$199 MXN | $50–$99 MXN |
| 10 | 9–10 | 9–10 | 7–8 |
