# 3 · Validación de producto

**Metodología: simulación de uso.** Tres usuarios ficticios usan Nucleus durante 3 semanas (del 9 al 29 de noviembre de 2026). Sus datos tienen los mismos formatos que los de usuarios reales:

- el Export de la app;
- las respuestas al formulario de 10 preguntas;
- los logs del backend en Render.

Esos datos se miden con [`validacion.py`](validacion.py) contra umbrales definidos antes de medir. El resultado está en [`reporte-validacion.html`](reporte-validacion.html).

## Usuarios

| Usuario | Perfil | Qué valida |
|---|---|---|
| Alberto Amador | Intermedio, 4 días de 60 min, con Apple Watch | El registro desde el reloj (feedback 3) |
| Paloma Villanueva | Principiante, 3 días de 45 min, sin reloj | El cuestionario sin tecnicismos (feedback 1) |
| Diego Chagoya | Avanzado, 5 días de 75 min, con Apple Watch, sin consentimiento para la IA | El lenguaje técnico y salir de la rutina cuando quiere (feedback 2) |

## Archivos

| Fuente | Archivo | Qué responde |
|---|---|---|
| Export de la app (Perfil › Exportar) | `datos/exports/<usuario>.json` | Sesiones hechas contra las planeadas, terminadas antes, abandonadas, series, minutos, sesiones con Apple Watch, sustituciones, ejercicios saltados y series con molestia |
| Formulario de 10 preguntas ([`formulario.md`](formulario.md)) | `datos/respuestas-formulario.csv` | ¿El lenguaje se ajustó al nivel? ¿Pudo salir cuando quiso? ¿Usó el reloj? ¿Pagaría? NPS |
| Logs del backend en Render | `datos/render-logs.ndjson` (658 líneas) | Llamadas a la IA, errores, latencia, cuántas cuentas la usaron, intentos rechazados y cuántas veces arrancó el servicio |
| Resultado | `datos/sesiones.csv`, `datos/metricas-uso.json` y [`reporte-validacion.html`](reporte-validacion.html) | Todo lo anterior, con las hipótesis evaluadas |

**Formato de los logs.** Son las líneas que escribe pino en el backend.

- **Una por petición** (`src/http/logger.ts`): `level`, `time`, `requestId`, `method`, `path`, `status`, `durationMs` y `errorCode`. Las que llegan con sesión llevan además `accountId` (HMAC), como dice `docs/04-seguridad-y-privacidad.md`.
- **Arranques y cierres del proceso** (`src/server.ts`): "API escuchando" con `port` y `nodeEnv`, y "cerrando" con `signal`. Render Free se duerme 15 min después de la última petición y la siguiente lo despierta. En las 3 semanas arrancó 204 veces, incluidos 3 despliegues.

**Qué tráfico hay:**

| Tipo | Peticiones |
|---|---|
| De la app: `/health` al abrir y `/v1/*` con sesión | 82 |
| Rechazadas sin sesión válida: un token vencido que la app renueva, un intento de fuerza bruta a `/v1/session` (10 × 401 y luego 3 × 429) y un cuerpo de más de 32 KB (413) | 15 |
| Escaneos de internet a rutas que no existen (`/.env`, `/wp-login.php`, `/phpmyadmin/`…) | 153 |

El health check de Render (`/health/live`) va en nivel debug y no aparece con `LOG_LEVEL=info`.

Las rutas `/v1/*` son las del contrato (`docs/02-contrato-api.md`). Hoy el backend sólo tiene `/health` (SCRUM-280, en revisión en Jira). Están por hacer:

- `/v1/session` (SCRUM-282);
- `/v1/plan/propose` y `/v1/plan/explain` (SCRUM-283);
- la app usando la API (SCRUM-285).

**Lo que el Export no guarda y por eso no se mide:**

- **Las aperturas de la app y los toques a "¿Por qué?".**
- **Desde qué equipo llegó cada serie.** Se cuenta la sesión como "con Apple Watch" si el reloj grabó en Salud o mandó comandos.

**"Terminada antes"** es una sesión cerrada con menos series de las planeadas, porque la persona terminó antes o saltó ejercicios. Lo hecho siempre se guarda.

## Umbrales de éxito y resultado

| Hipótesis | Métrica | Éxito si | Resultado |
|---|---|---|---|
| H1. El plan se sigue | Adherencia (sesiones hechas / planeadas) | ≥ 75 % | ✓ 86.1 % (31 de 36) |
| H2. El lenguaje se ajusta al nivel | P3 = "En mi nivel" | todos | ✓ 3 de 3 |
| H3. El usuario sale cuando quiere | P4 distinta de "No" | todos | ✓ 3 de 3; 7 sesiones terminadas antes y 2 abandonadas, todas con sus series |
| H4. El reloj sirve | Sesiones con Apple Watch, entre quien lo tiene | ≥ 60 % | ✓ 88 % |
| H5. La IA responde | Llamadas a `/v1/plan/*` con sesión, sin error 5xx | ≥ 90 % | ✗ 88.9 % (8 de 9; un 504 del proveedor; la app siguió con el motor local) |
| H6. Hay disposición a pagar | P9 ≥ "$50–$99 MXN" | ≥ 60 % | ✓ 3 de 3 |
| H7. Lo recomendarían | NPS | > 30 | ✓ 67 (con 3 respuestas sólo es ilustrativo) |

## Hallazgos

1. **"Terminar" no se encuentra fácil cuando apenas empiezas.** La principiante dice que le costó (P4 y P8). Propuesta: una pista de una línea bajo el botón en el primer entrenamiento.
2. **La primera semana del principiante es la más frágil.** Paloma hizo 1 de 3 sesiones en la semana 1 (adherencia total de 66.7 %). Propuesta: un recordatorio el día que toca entrenar durante las primeras dos semanas.
3. **La IA no llega al umbral y su lentitud molesta (H5 no se cumple).** Una de 9 llamadas se pasó de los 15 s del proveedor (504), y Alberto lo menciona en P8. El plan nunca se bloqueó, porque la app siguió con el motor local. Propuestas:
   - decir "seguimos con tu plan local" en vez de esperar;
   - medir con un proveedor de pago antes de la beta, porque el endpoint gratuito de NVIDIA no garantiza tiempos.
4. **El avanzado no da su consentimiento a la IA.** Diego entrenó todo sin ella: la app vale sin IA porque el motor local decide.
5. **El servicio pasa dormido casi todo el día.** Arrancó 204 veces para 250 peticiones. Con Render Free, la primera petición después de 15 min sin tráfico espera a que despierte. La app ya lo mitiga pidiendo `/health` al abrir.
6. **Los controles de seguridad funcionan.** El intento de fuerza bruta se frenó con 429 a la undécima llamada, y los 153 escaneos recibieron 404 sin tocar nada.

## Regenerar

```bash
python3 -I docs/entrega-tercer-parcial/03-validacion/validacion.py escenario
```

Es determinista: con la semilla `20261130` da los mismos archivos.

## Con datos de usuarios reales

El mismo script mide datos reales con `real`. El reporte sale igual; arriba dice "Datos de uso reales" y nombra sus fuentes.

1. **Crear la carpeta de trabajo.** `reales/` está en `.gitignore`, así que los datos personales no se suben al repo:

   ```bash
   python3 -I docs/entrega-tercer-parcial/03-validacion/validacion.py plantilla docs/entrega-tercer-parcial/03-validacion/reales
   ```

2. **Juntar los archivos en `reales/`:**
   - el Export de cada persona en `exports/`;
   - el CSV del formulario, con una primera pregunta "Nombre";
   - los logs de Render (opcional);
   - las grabaciones de la [entrevista](guion-entrevista.md) en `entrevistas/`.
3. **Llenar `reales/participantes.json`** y correr:

   ```bash
   python3 -I docs/entrega-tercer-parcial/03-validacion/validacion.py real docs/entrega-tercer-parcial/03-validacion/reales/participantes.json
   ```

El modo `real` reconoce los archivos de la simulación por su huella (los IDs de sus sesiones, sus cuentas y las marcas de su formulario) y se niega a mezclarlos con datos reales.

## Pruebas del script

```bash
python3 -I -B -m unittest discover -s docs/entrega-tercer-parcial/03-validacion -p "test_*.py"
```

Las 13 pruebas cubren:

- cómo se clasifican y filtran las sesiones del Export, incluidas las fechas numéricas de Foundation;
- formularios con acentos, guiones distintos y respuestas que no son opciones;
- logs de Render con prefijo de fecha, `/health/live`, arranques, cierres y líneas que no son JSON;
- que en el escenario cada petición llegue con el servicio despierto, que cada despliegue lo arranque y que la fuerza bruta reciba 429 después de 10 intentos;
- que el modo real rechace los archivos de la simulación;
- que la simulación sea determinista y que ni sus logs ni sus nombres de archivo digan "simulado".
