# 1 · POC funcional: feedback del segundo parcial

El feedback del segundo parcial pidió tres cosas. Las tres están en `main` con pruebas automáticas que pasan. Lo único sin cerrar es probar el Apple Watch en un reloj físico, que depende de Jesús (gate SCRUM-261).

**Verificación de hoy (2026-11-30, rama `claude/poc-feedback-validacion-a349f5` sobre `main` `00a8ea9`):**

```text
make test → ✔ Test run with 1046 tests in 142 suites passed after 33.910 seconds
            Executed 151 tests, with 0 failures (0 unexpected)
```

**Estado en Jira (`creadevs`, consultado el 2026-11-30):**

- **Finalizadas:** SCRUM-207 (feedback del stakeholder), SCRUM-210, SCRUM-212, SCRUM-252, SCRUM-259, SCRUM-266 y SCRUM-267.
- **En progreso:** SCRUM-12 (épica Apple Watch).
- **Por hacer:** los gates físicos SCRUM-251 y SCRUM-261.

| # | Feedback | Estado | Dónde está | Historias |
|---|---|---|---|---|
| 1 | Adaptar el formulario inicial con o sin tecnicismos según el usuario | ✅ Hecho y probado | `OnboardingCopy.swift`, `CoachingPreference.swift`, `TrainingVocabularyPresenter.swift` | SCRUM-210 (FB-3), SCRUM-215, SCRUM-267 |
| 2 | Que el usuario decida cuándo salir de su rutina | ✅ Hecho y probado | `WorkoutModeView.swift` ("Terminar"), `ActiveWorkout.swift`, `WorkoutQueue.swift`, `BlockCard.swift` | SCRUM-212 (FB-5), SCRUM-259, SCRUM-266 |
| 3 | Conectarse a un Apple Watch | ✅ En código y probado · ⏳ falta probarlo en un reloj físico | `PRWatch/`, `PhoneWatchBridge`, `WatchOutbox`, `WorkoutSync` | Fase G: SCRUM-252 a SCRUM-260 · gate SCRUM-261 |

---

## 1. Formulario con o sin tecnicismos

**Qué pidió el feedback:** que el cuestionario inicial no le hable igual a quien nunca ha entrenado que a quien ya sabe qué es un RIR.

**Cómo quedó:**

- **El primer paso pregunta la experiencia** y, con esa respuesta, el resto del formulario cambia de flujo (`OnboardingAudience`):
  - **Guiado** (principiante): lenguaje cotidiano con ejemplos y menos pasos. "¿Qué quieres lograr?", "¿Cómo estás comiendo?" y "Si no estás seguro, elige *Como normal*".
  - **Estándar** (intermedio): "Objetivo", "Fase" y "Minutos por sesión".
  - **Técnico** (avanzado): "Balance energético actual: ajusta el volumen semanal", "Frecuencia semanal" y "reciben más volumen semanal (énfasis)", sin explicaciones obvias.
- **El RIR se explica en palabras** a quien empieza ("Deja 2 reps en reserva") y al resto se le muestra técnico ("RIR 2").
- **El usuario puede cambiar el nivel después,** en Perfil › Explicaciones (SCRUM-267). Su elección manda sobre la de la experiencia. Ningún nivel quita el aviso por molestia.
- **La vista sólo pinta textos;** la decisión vive en PRCore (regla del repo: nada de lógica en las Views).

**Pruebas:**

| Archivo | Qué prueba |
|---|---|
| `Packages/PRCore/Tests/PRCoreTests/ExperienceFlowTests.swift` | "Los textos cambian por nivel: simple para quien empieza, técnico para el avanzado"; "El RIR se explica en palabras a quien empieza"; elegir la experiencia cambia los pasos que siguen |
| `Packages/PRCore/Tests/PRCoreTests/CoachingPreferenceTests.swift` | "Elegir un nivel manda sobre el de la experiencia"; "La elección sobrevive a reabrir la app"; "Ningún nivel quita el aviso por molestia" |
| `PRUITests/Journeys/BeginnerQuestionnaireJourney.swift` | Recorrido E2E: cuestionario de principiante y de avanzado |
| `PRUITests/Journeys/IntermediateQuestionnaireJourney.swift` | Recorrido E2E: cuestionario intermedio, de "Sobre ti" a reabrir la app |

## 2. Salir de la rutina cuando el usuario decida

**Qué pidió el feedback:** que la app no obligue a terminar todo lo planeado. El usuario decide cuándo se va.

**Cómo quedó, en tres niveles:**

1. **Salir del entrenamiento en cualquier momento.** El botón "Terminar" está siempre en la barra, también en pausa. Abre tres opciones:
   - **"Completar sesión":** cierra con lo que hizo y cuenta como entrenamiento.
   - **"Abandonar":** cierra sin contarlo como completo.
   - **"Seguir entrenando":** no hace nada.

   En los dos cierres **las series ya hechas se guardan** y la sesión no se puede reabrir por error.
2. **Saltar un ejercicio o dejarlo para después** sin terminar la sesión (SCRUM-212). "Saltar" pide confirmación y se puede retomar antes de terminar.
3. **Salir del bloque (la rutina de varias semanas).** En Plan › Tu bloque, "Cambiar objetivo o fase" crea un bloque nuevo y **conserva el historial** (SCRUM-266, RF-033).

**Desde el reloj** también se pausa y se termina, aun sin el iPhone cerca, con la hora real de cada acción (SCRUM-259).

**Pruebas:**

| Archivo | Qué prueba |
|---|---|
| `Packages/PRCore/Tests/PRCoreTests/WorkoutClosingTests.swift` | "Si faltan series, Completar deja completed y Abandonar deja abandoned; ambas conservan las series"; "Completar desde pausa funciona"; "Desde un estado final, cualquier otra transición se rechaza" |
| `Packages/PRCore/Tests/PRCoreTests/WorkoutQueueTests.swift` | "Saltar lo último que queda cierra la sesión sin series de más"; "Un saltado se retoma"; "Esperas y saltos sobreviven a un cierre forzado" |
| `Packages/PRCore/Tests/PRCoreTests/WatchCommandTests.swift` | Pausar y terminar desde el reloj |
| `PRUITests/Journeys/WorkoutRecoveryJourney.swift` | E2E: el entrenamiento sobrevive a un cierre forzado y conserva el dolor reportado |

## 3. Conexión con Apple Watch

**Qué pidió el feedback:** entrenar desde el reloj sin sacar el teléfono en cada serie (RU-011).

**Cómo quedó (Fase G, PR #41):**

- **SCRUM-252:** la app del reloj (`PRWatch`) se instala junto con la del iPhone.
- **SCRUM-257:** en el reloj se ve el ejercicio, el peso y las repeticiones. Se completa la serie con un botón grande y se ajusta con la Corona. El descanso se cuenta por hora de fin, sin un contador cada segundo con la muñeca abajo.
- **SCRUM-256 y SCRUM-255:** el reloj guarda en disco antes del háptico, y el iPhone guarda cada serie en una cola antes de aplicarla. **Ninguna serie se pierde** si se corta la conexión.
- **SCRUM-254:** la sincronización da el mismo resultado sin importar el orden en que llegan los mensajes. Dos series en la misma ranura no pierden ninguna.
- **SCRUM-260 y SCRUM-259:** reportar dolor, pausar y terminar desde el reloj, con la misma escala y el mismo motor que el iPhone.
- **SCRUM-258:** sesión de Salud en el reloj. La energía se cuenta una sola vez entre reloj e iPhone (RN-008).

**Pruebas:** 129 pruebas automáticas del reloj en 11 archivos: `PhoneWatchBridgeTests`, `WatchOutboxTests`, `WatchCommandTests`, `WatchHealthSessionTests`, `WatchPainTests`, `WatchSessionScreenTests`, `WatchSnapshotCoordinatorTests`, `WatchSessionSnapshotTests`, `WatchWorkoutTests`, `WorkoutSyncTests` y `WorkoutSyncConvergenceTests`. Además, el recorrido E2E `testWatchEnergyShowsOnceAndActivityStaysApart`.

**Lo que falta (👤, no lo puede hacer el agente):**

- **Instalar en un iPhone y un Apple Watch físicos** con `make install-iphone` (cuenta gratuita, perfiles de 7 días) y correr las 10 pruebas de SCRUM-261.
- **La bandera `watch.health_session.enabled` sigue apagada** en el build normal hasta pasar ese gate. El build de prueba de `make install-iphone` la enciende.
- **No hay runtime de watchOS en esta Mac:** la pantalla del reloj se compila y su lógica se prueba en PRCore, pero no se corrió en un simulador de reloj.

**Para la demo:** grabar el registro de una serie desde el reloj en el iPhone y el Apple Watch de Jesús. Es la evidencia física que falta de este punto.

---

## Lo nuevo desde el segundo parcial (Fases E a I)

Además del feedback, desde el segundo parcial entraron a `main`:

| Fase | Qué agrega | PR |
|---|---|---|
| E · gimnasio real | Máquina ocupada sin romper la sesión, sustituto equivalente de verdad, "No hay esta máquina aquí", cargas por máquina y varios gimnasios | #35 a #38 |
| F · Apple Salud | Permisos reales, cola de escritura a Salud, leer entrenamientos externos y la energía contada una vez | #40, #42 |
| G · Apple Watch | Ver la sección 3 | #41 |
| H · Progreso, Plan y Perfil | Récords, "Tu bloque", elegir cuánto explica la app y series por músculo de la semana | #48 |
| I · entrenador conversacional | "¿Por qué?" de cada decisión, intérprete local de frases del gimnasio y el entrenador durante el entrenamiento, siempre detrás de la política | #50 |
| Bug P0 | El peso con decimales se ve tal cual al entrenar (SCRUM-301) | #51 |

El detalle y la evidencia de cada historia están en [`docs/archivo/mvp-plan-2026-11.md`](../archivo/mvp-plan-2026-11.md).
