# 2 · Especificación técnica y de requerimientos (Spec / ETS)

**Producto:** Nucleus (en código, "PR"). App de entrenamiento de fuerza para iPhone y Apple Watch, con una API pequeña en Render.
**Versión del documento:** 2026-11-30 · sobre `main` `00a8ea9`.
**Fuentes de verdad:** este documento resume las fuentes y no las reemplaza. Si algo no coincide, mandan ellas:

- [`promptMaster.md`](../../promptMaster.md): visión, dominio y requerimientos completos.
- [`requirements-traceability.md`](../../requirements-traceability.md): qué prueba cubre cada requerimiento.
- [`mvp-plan.md`](../../mvp-plan.md): estado actual del tablero.
- Los ADR de [`docs/spec/docs/adr/`](../spec/docs/adr/).
- La documentación del backend en el repo `Nucleus_Backend`.

---

## 1. Propósito y alcance

Nucleus es **un entrenador experto digital, no un chatbot fitness ni un simple tracker**.

- **Antes del entrenamiento:** arma el plan de la semana.
- **Durante:** lo adapta a la realidad del gimnasio, como una máquina ocupada, poco tiempo o una molestia.
- **Después:** aprende de lo que pasó para ajustar la siguiente sesión.

> **North Star:** "La primera semana, Nucleus crea un buen entrenamiento. Meses después, crea TU entrenamiento."
> **Promesa:** "Tú entrenas. Nucleus administra el resto."

**Dentro del alcance del POC:**

- iPhone (iOS 26.5 o superior) y Apple Watch (watchOS 11 o superior);
- entrenamiento de fuerza e hipertrofia en gimnasio;
- en español;
- funciona sin internet.

**Fuera del alcance (antipromesas):**

- diagnosticar lesiones o prometer recuperación;
- calorías exactas;
- detectar peso o repeticiones automáticamente;
- sustituir a un médico, fisioterapeuta o nutriólogo;
- "la rutina perfecta".

## 2. Usuarios

| Perfil | Lo que quiere | Cómo le responde la app |
|---|---|---|
| Principiante | "Abrir la app y saber qué hacer hoy" (RU-001) y entender poco a poco (RU-002) | Cuestionario guiado sin tecnicismos, tarjetas que explican, "¿Por qué?" en cada decisión |
| Intermedio | Que la rutina se adapte cuando tiene menos tiempo (RU-003) | "Ajustar a mi tiempo", reordenar y sustituir sin romper el bloque |
| Avanzado | Controlar volumen, prioridades, RIR y bloques (RU-007) | Cuestionario técnico, músculos prioritarios, series por músculo contra su rango |
| Con restricción | Que el plan respete una lesión o molestia (RU-009) | Restricciones por zona con fecha de revisión. Nunca se saltan, tampoco por la IA |
| Con Apple Watch | Entrenar sin sacar el teléfono (RU-011) | App del reloj: completar serie, descanso, dolor, pausar y terminar |

## 3. Arquitectura

```text
┌───────────── iPhone (PR) ─────────────┐        ┌──── Apple Watch (PRWatch) ────┐
│ SwiftUI: sólo muestra y envía intents │◄──────►│ Completar serie, descanso,    │
│ AppEnvironment / Coordinators (PRCore)│  Watch │ dolor, pausar y terminar.     │
│ Training Engine (PRDomain, puro)      │  Conn. │ Guarda en disco antes del     │
│ Policy Validator (restricciones, IA)  │        │ háptico.                      │
│ LocalPersistence (JSON por colección) │        └───────────────────────────────┘
│ HealthKit (opcional, por permiso)     │
└──────────────┬────────────────────────┘
               │ HTTPS, sólo con consentimiento y sólo para la IA
               ▼
┌──────── Nucleus API (Render Free) ────────┐
│ Express 5 + TypeScript · pino (logs JSON) │
│ /health · /v1/session · /v1/plan/propose  │
│ /v1/plan/explain · límite diario por cuenta│
│ MongoDB Atlas M0: cuentas (HMAC), sesiones,│
│ uso. Ningún dato personal.                │
└───────────────┬───────────────────────────┘
                ▼
        Proveedor de IA (NVIDIA, sólo desarrollo)
```

**Invariante central:**

```text
LLM interpreta/explica  →  Training Engine decide  →  Policy Validator protege  →  la persistencia local protege los datos
```

- **El LLM nunca decide cargas, volumen, calorías ni equivalencias.** Sólo propone, y la app valida contra listas cerradas y descarta lo demás (RN-017).
- **`PRDomain` no importa SwiftUI, HealthKit ni red.** Es lógica pura y determinista: con las mismas entradas da el mismo resultado (RC-002).
- **Los entrenamientos, el perfil y el plan nunca salen del iPhone** (ADR-0005, propuesto). La API sólo abre la sesión, pide a la IA y limita el uso.

### Stack

| Capa | Tecnología |
|---|---|
| App iOS y watchOS | Swift 6 (concurrencia estricta), SwiftUI, Swift Package `PRCore` con los módulos `PRDomain` y `PRCore` |
| Persistencia | Almacén JSON propio, una carpeta por colección, con versión y migraciones (ADR-0001, ADR-0003) |
| Salud y reloj | HealthKit (`HKWorkoutSession` y `HKLiveWorkoutBuilder` en el reloj), WatchConnectivity |
| Catálogo | 678 ejercicios con nombres en español, patrón de movimiento, músculos y familia de sustitución (ADR-0002) |
| Backend | Node 26 LTS, Express 5, TypeScript, Zod, pino, MongoDB Atlas Free y Render Free (US$0 en la etapa 1) |
| IA | NVIDIA, endpoint gratuito, sólo en desarrollo. En Release responde un intérprete local, sin red |
| Pruebas | Swift Testing para lo nuevo, XCTest y XCUITest para los recorridos E2E, y Vitest en el backend |

## 4. Requerimientos funcionales

Estado según `mvp-plan.md` y `docs/archivo/`. **✅** = en `main` con pruebas. **⏳** = en código con pruebas, con una prueba en dispositivo pendiente (👤). **◐** = parcial.

| ID | Requerimiento | Estado | Historias / evidencia |
|---|---|---|---|
| RF-001 | Cuenta con Sign in with Apple | ◐ | Hecho; en dispositivo hace falta la cuenta de Apple Developer de pago. El build de prueba entra con un usuario local (SCRUM-262) |
| RF-002 | Usar la app sin HealthKit | ✅ | SCRUM-35 |
| RF-003 | Onboarding: objetivo, fase, experiencia, días, tiempo, variedad y restricciones | ✅ | SCRUM-26, SCRUM-209, **SCRUM-210 (feedback)** |
| RF-004 | Bloque de 4 a 8 semanas válido | ✅ | `BlockPlanner`, SCRUM-214, SCRUM-218 |
| RF-005 | Hoy: la sesión del día en máximo dos toques | ✅ | SCRUM-27, `TodayJourney` |
| RF-006 | Adaptar la sesión al tiempo disponible | ✅ | SCRUM-225, ADR-0004 |
| RF-007 | Registrar peso y reps con valores sugeridos | ✅ | SCRUM-24, SCRUM-301 |
| RF-008 | Descanso automático al completar serie | ✅ | `RestTimer` |
| RF-009 | Orden por prioridad, demanda y fatiga | ✅ | SCRUM-29, SCRUM-211 |
| RF-010 | Máquina ocupada: reordenar antes de sustituir | ✅ | SCRUM-233 |
| RF-011 | Máquina inexistente actualiza el gimnasio | ✅ | SCRUM-236 |
| RF-012 | Sustitución equivalente | ✅ | SCRUM-232, SCRUM-234, SCRUM-240 |
| RF-013 | Historial por máquina | ✅ | SCRUM-237 |
| RF-014 | Progresión explicable | ✅ | `ProgressionEngine`, SCRUM-270 |
| RF-015 | Récords válidos | ✅ | SCRUM-264, SCRUM-265 |
| RF-016 | Cumplimiento semanal sin castigar el descanso | ✅ | `WeeklyAdherence`, `ConsistencyStreak` |
| RF-017 | Entrenamiento en Apple Salud | ⏳ | Fase F; gate SCRUM-251 |
| RF-018 | Sesión desde el Apple Watch | ⏳ | **Fase G (feedback)**; gate SCRUM-261 |
| RF-019 | Calorías sin doble conteo | ✅ | SCRUM-245, SCRUM-250 |
| RF-020 | Entrenamientos externos sin inventar series | ✅ | SCRUM-249 |
| RF-021 | Recuperación con explicación | ✅ | Check-in de sueño, SCRUM-203 y SCRUM-222 |
| RF-022 | Semanas de descarga | ◐ | El motor existe (`DeloadEngine`); falta la pantalla |
| RF-023 | Restricciones con fecha de revisión | ✅ | SCRUM-31, SCRUM-36 |
| RF-024 | Dolor: bloquea la progresión incompatible | ✅ | SCRUM-32, SCRUM-226 |
| RF-025 | Ver la razón de cada cambio | ✅ | SCRUM-270, SCRUM-274 |
| RF-026 | Elegir el nivel de detalle educativo | ✅ | **SCRUM-267 (feedback)** |
| RF-027 | Restricciones operativas en lenguaje natural | ✅ | SCRUM-271, SCRUM-275, SCRUM-276 |
| RF-028 | Entrenamiento completo sin internet | ✅ | SCRUM-24, `WorkoutRecoveryJourney` |
| RF-029 | Sincronización idempotente | ✅ | iPhone ⇄ reloj (SCRUM-254). No hay nube, por diseño |
| RF-030 | Exportar el historial | ✅ | SCRUM-23 |
| RF-031 | Dominio de bodybuilding | ◐ | Fases y prioridades en el dominio; la UI avanzada llega después |
| RF-032 | Cambiar de gimnasio | ✅ | SCRUM-238 |
| RF-033 | Cambiar objetivo o fase sin borrar el historial | ✅ | **SCRUM-266 (feedback: salir de la rutina)** |

## 5. Requerimientos no funcionales

| ID | Requerimiento | Cómo se verifica |
|---|---|---|
| RNF-001 | Offline-first: toda acción del entrenamiento se guarda primero en el teléfono | Pruebas con `LocalPersistence` real en un directorio temporal; recorrido de cierre forzado |
| RNF-002 | Respuesta inmediata, menos de 100 ms en mutaciones locales | Escritura única por cambio de estado (`WorkoutClosingTests`) |
| RNF-004 | Ningún fallo borra una serie ya confirmada | `WorkoutRecoveryTests`, `WatchOutboxTests` y la cola de pendientes |
| RNF-005 | Swift 6 con concurrencia estricta | Compila sin avisos en `make ci` |
| RNF-007 / 008 | Privacidad y seguridad: sin secretos en el código, sin datos de salud en el servidor | `scripts/check_secrets.sh` y `check_privacy_logs.sh` en `make ci`; en el backend, logs con lista blanca y `redact` |
| RNF-009 | Accesibilidad: VoiceOver, Dynamic Type, contraste y áreas de toque de 44 pt | Previews en `.accessibility3`, contraste medido con `contrast_check.py`, verificaciones 👤 en el iPhone |
| RNF-010 | El motor corre sin frameworks de dispositivo | `PRDomain` sin imports de Apple de UI ni de salud |
| RNF-011 | Cero lógica de negocio en las Views | Presenters y coordinators en PRCore; revisión por historia |
| RNF-013 | Español primero, listo para inglés | `String(localized:)` y `Localizable.xcstrings` |
| RNF-014 | Reintentos sin duplicar | `WorkoutSyncConvergenceTests` y `PendingOperationStoreTests` |
| RNF-015 | Cambio de modelo guardado = versión + migración + muestra + prueba | `PersistenceFormatTests` y `Fixtures/Persistence/` (ADR-0003) |

## 6. Reglas de negocio que nunca se rompen

| Regla | Qué dice |
|---|---|
| RN-002 | Más tiempo no da más volumen. El volumen lo marca la experiencia; el tiempo sólo lo limita (ADR-0004) |
| RN-003 | No subir carga con dolor moderado o alto |
| RN-004 | Una restricción no se borra sola por fecha |
| RN-008 | No sumar dos veces las calorías del mismo entrenamiento (reloj e iPhone) |
| RN-009 | No inventar series de un entrenamiento externo |
| RN-015 | La IA nunca diagnostica |
| RN-016 | La IA no puede bloquear el entrenamiento sin internet |
| RN-017 | Toda acción del agente que cambia datos pasa por el validador y el motor |

**Prioridad cuando chocan:** integridad de datos > seguridad del usuario > corrección del plan > flujo principal usable > todo lo demás.

## 7. Datos y privacidad

- **En el iPhone:** perfil, plan, entrenamientos, restricciones, gimnasios y la auditoría del agente (sin texto). El usuario puede exportarlo todo (RF-030).
- **En el servidor:**
  - una cuenta como HMAC, sin poder ligarla al Apple ID sin el pepper;
  - refresh tokens como SHA-256;
  - contadores de uso.

  Mongo rechaza cualquier campo personal con validadores `$jsonSchema` estrictos.
- **En los logs de Render:** método, ruta sin query, estado, duración, `requestId`, `accountId` (HMAC) y un código de error fijo. **Nunca** el cuerpo, el prompt, la respuesta del modelo, la IP completa ni el correo.
- **Consentimiento:** la IA sólo se usa si la persona acepta que sus datos vayan a un proveedor externo (SCRUM-277). Sin consentimiento, la app funciona igual con el motor local.

## 8. Calidad y pruebas

```text
Develop → Test → Prove
```

| Momento | Comando | Resultado de hoy |
|---|---|---|
| Mientras se programa | `make test`: unitarias e integración | `✔ Test run with 1046 tests in 142 suites passed` y `Executed 151 tests, with 0 failures` (2026-11-30) |
| Al cerrar una historia | `make ci`, `make test-ui-smoke` y los recorridos que toca | Verde en el PR #51 (2026-11-29) |
| Al cerrar una fase | `make test-ui`: 9 recorridos E2E en `PRUITests/Journeys/` | Verde en las Fases E a I |

**Guardas automáticas en `make ci`:**

- ninguna prueba se borra, se desactiva ni se reduce (`scripts/guard_agente.py`);
- ningún color fuera de `DesignTokens.swift`;
- ningún log con datos de "Sobre ti";
- ninguna llave de la IA en el repositorio.

## 9. Riesgos y pendientes

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Sin Apple Developer de pago: perfiles de 7 días, sin TestFlight ni Sign in with Apple en dispositivo | No se puede distribuir a usuarios externos | Build de prueba con cuenta gratuita (SCRUM-262). Pagar la cuenta (US$99/año) antes de una beta |
| Gates físicos pendientes (Salud SCRUM-251, reloj SCRUM-261) | El reloj y Salud no se han probado en hardware | Sesión 👤 con el iPhone y el Apple Watch de Jesús |
| La IA en producción no está decidida (ADR-0005 propuesto). El backend sólo tiene `/health` (SCRUM-280 en revisión); SCRUM-281 a SCRUM-288 están por hacer | Sin backend vivo, la IA sólo corre en Debug | El motor local cubre todo: ningún error de la IA bloquea el plan |
| Render Free se duerme tras 15 min | La primera petición tarda 50 s o más | La app pide `/health` al abrir para despertarlo y nunca espera a la IA para entrenar |
| La validación es una simulación de uso | Todavía no hay datos de usuarios reales | Ver [`03-validacion/`](03-validacion/): el mismo script mide datos reales (`validacion.py real`), y hay un guion para correr la validación real |

## 10. Glosario

- **Bloque:** plan de 4 a 8 semanas con un objetivo y una fase.
- **Fase:** volumen, mantenimiento o definición, según cómo come la persona.
- **RIR:** repeticiones en reserva, las que quedaban antes del fallo.
- **Superset:** dos ejercicios compatibles alternados sin descanso entre ellos.
- **Sustituto equivalente:** ejercicio con el mismo patrón de movimiento y músculo que no viola ninguna restricción.
- **Deload:** semana de descarga con menos volumen o intensidad.
- **Gate 👤:** prueba que sólo puede hacer una persona en un dispositivo físico.
