# Entrega del tercer parcial · Nucleus

App de entrenamiento de fuerza para iPhone y Apple Watch que actúa como un entrenador experto: arma el plan, lo adapta en el gimnasio y explica cada decisión.

| Punto de la rúbrica | Dónde está | Estado |
|---|---|---|
| **POC funcional:** incorporar el feedback del segundo parcial y lo nuevo que se pidió | [`01-poc-feedback.md`](01-poc-feedback.md) | ✅ Los 3 puntos están en `main` con pruebas: formulario con o sin tecnicismos, salir de la rutina cuando el usuario decide y Apple Watch. ⏳ Falta probar el reloj en hardware (gate SCRUM-261) |
| **Documento / Spec / ETS / requerimientos** | [`02-especificacion-ets.md`](02-especificacion-ets.md) | ✅ Arquitectura, stack, 33 RF con estado, RNF, reglas de negocio, privacidad, calidad y riesgos |
| **Validación de producto:** reportes de uso, evidencias, entrevistas y métricas de 3 usuarios | [`03-validacion/`](03-validacion/) | ✅ Simulación de uso de 3 usuarios ficticios durante 3 semanas: formulario, Export de la app, logs de Render y reporte. Se cumplen 6 de 7 hipótesis; la IA (H5) se queda en 88.9 %. El mismo script mide datos reales (`validacion.py real`) |
| **Matriz de product research:** productos similares y competidores directos | [`04-product-research.md`](04-product-research.md) | ✅ |
| **¿Vale la pena continuar? Sí/No y por qué** | [`05-veredicto.md`](05-veredicto.md) | ✅ |

## Evidencia técnica de hoy (2026-11-30)

```text
make test   → ✔ Test run with 1046 tests in 142 suites passed · Executed 151 tests, with 0 failures
make guards → OK: ninguna prueba se borra, desactiva ni reduce (1890 → 1890 pruebas)
```

## Cómo ver el reporte de validación

Abrir [`03-validacion/reporte-validacion.html`](03-validacion/reporte-validacion.html) en el navegador. Para regenerarlo:

```bash
python3 -I docs/entrega-tercer-parcial/03-validacion/validacion.py escenario
```
