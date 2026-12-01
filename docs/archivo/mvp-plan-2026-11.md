> **Archivo de noviembre de 2026.** Aquí van el detalle, los criterios y la `Evidencia:` de cada historia terminada desde el 2026-11-03. En el tablero activo, [`mvp-plan.md`](../../mvp-plan.md) §4, queda una línea por historia. Lo de octubre está congelado en [`mvp-plan-2026-10.md`](mvp-plan-2026-10.md).

# Historias terminadas en noviembre de 2026

## SCRUM-241 · PR-E009 Cambiar un ejercicio con IA no deshace su superset

- **Épica y prioridad:** Fase E (SCRUM-10) · Should · hito 1.0 · carril 🟢 verde.
- **Estado:** PR #35, 2026-11-03. Sin auto-merge porque el epic no está autorizado para el agente: lo fusiona Jesús.
- **Por qué se hizo antes de autorizar el epic:** Jesús pidió implementarla en la sesión el 2026-11-03, aunque la cola 👤 pasa de 5.
- **Decisión que aplica:** DE-5 (SCRUM-239), por analogía en el criterio 7.

**Qué cambió:**
- Si la IA cambia un ejercicio que va en superset, el par se queda con el sustituto cuando no comparte ningún músculo con su pareja (`SupersetPairing.areCompatible`).
- Si comparte músculo, la sustitución se rechaza con el motivo nuevo `breaksSuperset`.
- El hecho `superset` ("A + B") se reescribe desde el bloque final, también en la migración de un plan guardado.

**Criterios:**
- [x] Un sustituto compatible con la pareja se queda con el par (C + B) y la sesión ahorra el mismo descanso.
- [x] Uno que comparte músculo con la pareja se rechaza con `breaksSuperset`, queda en la bitácora y no se le ofrece a la IA.
- [x] Con el ejercicio en par en varias sesiones, el sustituto tiene que ser compatible con cada pareja.
- [x] Si la IA cambia los dos del par, el segundo se mide contra la pareja ya cambiada.
- [x] Los hechos `superset` (también los que recibe la IA) y la nota de Hoy nombran al sustituto; sin sustituciones aceptadas no cambian.
- [x] Al regenerar un plan guardado, el par se conserva con el sustituto o la sustitución se rechaza; nunca queda un par roto y los hechos nombran los pares reales.
- [x] Un plan guardado con un par roto se abre igual (los dos ejercicios solos, sin perder series) y no se reescribe el disco (DE-5).
- [x] Sin red: sin IA el plan es el del motor con sus pares, y la migración no usa red.
- [x] Prohibido por una restricción se rechaza con `rejectedByPolicy`; si además rompe el par, gana `breaksSuperset`.
- [x] Formato: `supersets` ya era opcional y `PersonalizationRejection` sólo gana un caso; las muestras de `Fixtures/Persistence/` no cambian.
- [x] Catálogo real, planes de 30 y 45 min: cualquier alternativa ofrecida conserva los pares de cada sesión.

**Verificación pendiente 👤:** con la IA real (SCRUM-201), un plan de 30 min con superset. Si la IA cambia un ejercicio del par, Hoy y "Por qué tu plan es así" deben nombrar al sustituto.

Evidencia: rama `SCRUM-241-superset-sustitucion-ia`, PR #35.
- **Pruebas:** `PlanPersonalizationSupersetTests` (9 pruebas, 10 casos) y `PlanPersistenceTests.migrationKeepsSupersetsWhole` y `savedBrokenPairIsLeftUntilRegeneration` (integración con `LocalPersistence` real en un directorio temporal).
- **Rojo antes del cambio:** 8 de las 9 pruebas de la suite nueva fallaron, también la del catálogo real con 30 y 45 min: el bug existía en `main` @ `d8961f2`.
- **`make ci`** (2026-11-03) → `✔ Test run with 597 tests in 87 suites passed` + `✔ Test run with 666 tests in 112 suites passed` + `Executed 151 tests, with 0 failures`; build de iOS y de watchOS OK. Línea base: 597 + 655.
- **Guard del agente:** `OK: ninguna prueba se borra, desactiva ni reduce (base d8961f2, 1412 → 1423 pruebas).`
- **E2E:** `make test-ui-smoke` → `testFirstWorkoutReachesProgressAndExport` y `testWorkoutSurvivesForceQuitAndKeepsPain` OK.
  - `testIntermediateQuestionnaireFromAboutYouToReopening` falló en el paso del consentimiento en Perfil: el toque en la pestaña "Perfil" calculó el punto `{-1, -1}` y Perfil no se abrió.
  - Con el mismo build, `make test-ui-journey RECORRIDO="IntermediateQuestionnaireJourney"` → `OK testIntermediateQuestionnaireFromAboutYouToReopening() (53 s)`. Es una falla intermitente del tab bar, ajena a esta historia; ningún recorrido usa la IA.
- **Medición** (plan de 3 días con brazos de prioridad):
  - 30 min: de las 18 alternativas que se ofrecían para los 6 ejercicios en par, 1 chocaba con su pareja;
  - 45 min: de 12 alternativas para 4 ejercicios, 1 chocaba;
  - la lista se rellena con la siguiente opción compatible: siguen 18 y 12, y ningún ejercicio se queda sin alternativas.

## SCRUM-232 · PR-E001 Sustituto equivalente de verdad (motor)

- **Épica y prioridad:** Fase E (SCRUM-10) · Should · hito 1.0 · carril 🟢 verde.
- **Estado:** PR #36, 2026-11-05. Sin auto-merge porque el epic no está autorizado para el agente: lo fusiona Jesús.
- **Por qué se hizo antes de autorizar el epic:** excepción de Jesús del 2026-11-05 para SCRUM-232 y SCRUM-240, que no agregan pantallas.
- **Decisiones que aplica:** DE-1 y DE-3 (SCRUM-231).

**Qué cambió:**
- `substitutes(for:)` ya no sólo ordena: aplica la regla de DE-3 por etapas y, si una deja la lista vacía, dice cuál (`NoEquivalentReason`).
- La disponibilidad es por ejercicio (`unavailableExerciseIDs`). `gymProfile` sólo matiza el puntaje.
- La regla `safety.substitutionScoring` sube a v2 con `minimumScore` y `maxOptions`.
- Cada opción trae sus componentes y la regla con versión. Hoy nadie llama al motor desde la app: lo conectan PR-E003, PR-E005 y PR-E008.

**Criterios:**
- [x] Sólo salen las candidatas con el mismo patrón, al menos un músculo principal en común y la misma clase articular, permitidas, disponibles, que no están en la sesión y con puntaje ≥ el mínimo.
- [x] Para el press de banca, las aperturas no salen y el press con mancuernas sí, también con el catálogo real.
- [x] Una candidata prohibida nunca sale, aunque tenga el mejor puntaje.
- [x] Si ninguna pasa, el resultado dice por qué: sin candidatas, todas prohibidas, todas no disponibles o todas bajo el mínimo.
- [x] Con los mismos datos el orden es idéntico: si empatan, por nombre y, con el mismo nombre, por ID.
- [x] Como máximo `maxOptions` opciones, cada una con los componentes del puntaje y la regla con versión.
- [x] La regla sube a v2 con `minimumScore = 0.60` y `maxOptions = 3`. El código no lleva números de política.

**Una prueba existente cambió:** `bestEquivalentRanksFirst` esperaba 3 resultados, incluido el press de hombro (otro patrón y otro músculo), que es lo que DE-3 prohíbe. Ahora exige exactamente el Smith y el inclinado, en ese orden. La prueba sigue y es más estricta.

Evidencia: rama `SCRUM-232-sustituto-equivalente`, PR #36.
- **Pruebas:** `EquivalentSubstituteTests` (16 pruebas) y, con el catálogo real, `RestrictionsNeverBypassedTests.benchPressSubstitutesInTheRealCatalog` y las aserciones nuevas de patrón y máximo en `crossedPermissionsSubstitutionsAgentAndDropset`.
- **Rojo antes del cambio:** 11 pruebas de `SubstitutionScoringTests` y 2 del catálogo real fallaron; con el catálogo real salían sustitutos de otro patrón.
- **`make ci`** (2026-11-05) → `✔ Test run with 613 tests in 88 suites passed` + `✔ Test run with 667 tests in 112 suites passed` + `Executed 151 tests, with 0 failures`; build de iOS y de watchOS OK. Línea base: 597 + 666.
- **Guard del agente:** `OK: ninguna prueba se borra, desactiva ni reduce (base 5afbb18, 1423 → 1440 pruebas).`
- **E2E:** `make test-ui-smoke` → `OK testFirstWorkoutReachesProgressAndExport() (1 min 11 s)`, `OK testIntermediateQuestionnaireFromAboutYouToReopening() (36 s)`, `OK testWorkoutSurvivesForceQuitAndKeepsPain() (7 min 49 s)`. Ningún recorrido llama al motor.
- **Medición** (ejercicios del plan con al menos un sustituto con el mínimo de 0.60, sin contar los que ya van en su sesión):

  | Plan | Con sustituto |
  |---|---|
  | 2 días, 60 min | 7 de 7 |
  | 3 días, 45 min | 8 de 8 |
  | 3 días, 60 min | 13 de 13 |
  | 4 días, 60 min | 18 de 18 |
  | 4 días, 75 min | 25 de 25 |
  | 6 días, 60 min | 26 de 26 |
  | Hombro y rodilla restringidos, 3 días, 60 min | 14 de 14 |
  | Hombro y rodilla restringidos, 4 días, 75 min | 25 de 25 |

## SCRUM-240 · PR-E008 La IA sólo propone sustitutos equivalentes de verdad

- **Épica y prioridad:** Fase E (SCRUM-10) · Should · hito 1.0 · carril 🟢 verde.
- **Estado:** PR #37, 2026-11-05. Sin auto-merge porque el epic no está autorizado para el agente: lo fusiona Jesús.
- **Por qué se hizo antes de autorizar el epic:** excepción de Jesús del 2026-11-05 para SCRUM-232 y SCRUM-240, que no agregan pantallas.
- **Decisiones que aplica:** DE-3 (SCRUM-231) y DE-5 (SCRUM-239).

**Qué cambió:**
- `PlanPersonalizationValidator` ya no tiene su propia regla. La definición de "mismo movimiento" y el puntaje salen del motor de PR-E001, que ahora también se usa para calcular lo que se le ofrece a la IA.
- Motivos nuevos: `differentPattern` y `belowMinimumScore`. Los rechazos de equivalencia llevan la versión de la regla en la bitácora.
- `PlanPersonalizationFlow.reapply` revisa las sustituciones al migrar un plan guardado y deja el registro y la explicación coherentes con el plan final.

**Criterios:**
- [x] La personalización usa la regla de PR-E001 para ofrecer y para aceptar, sin una segunda copia; con el catálogo real da lo mismo que el motor.
- [x] Otro patrón se rechaza con `differentPattern`, el plan queda igual y la bitácora guarda el motivo.
- [x] Bajo el mínimo se rechaza con `belowMinimumScore` y la bitácora lleva la versión de la regla.
- [x] A la IA se le ofrecen como máximo `maxAlternativesPerExercise` opciones, todas equivalentes, por puntaje y, si empatan, por nombre; sin equivalentes, el ejercicio no aparece.
- [x] Un equivalente prohibido nunca se ofrece y se rechaza con `rejectedByPolicy`, también con la revisión vencida.
- [x] El motivo es el primero que falla, en el orden fijo de la regla.
- [x] Un plan guardado con una sustitución que ya no pasa se abre igual y no se reescribe el disco (DE-5).
- [x] Al migrar, lo que no pasa vuelve al ejercicio del motor y queda rechazado con su motivo; la explicación ya no lo menciona y lo que pasa se conserva con su hecho `substitution`.
- [x] Sin red: la regla corre local y la migración no usa la IA.
- [x] Formato: `PersonalizationRejection` sólo gana casos; las muestras de `Fixtures/Persistence/` no cambian.

**Una prueba existente cambió:** en `crossedPermissionsSubstitutionsAgentAndDropset`, el caso "permitido sólo por la otra zona" se armaba sobre el plan restringido. Ahí ya no puede existir, porque el sustituto hace el mismo movimiento que el original. Ahora se arma sobre el plan del mismo perfil sin restricciones; el `#require` y la aserción no cambian.

**Verificación pendiente 👤:** con la IA real (SCRUM-201), que cada ejercicio que cambie en el plan haga el mismo movimiento que el original.

Evidencia: rama `SCRUM-240-ia-equivalencia-estricta`, PR #37.
- **Pruebas:** `PlanPersonalizationEquivalenceTests` (9 pruebas, 11 casos) y 3 de integración en `PlanPersistenceTests` con `LocalPersistence` real en un directorio temporal.
- **Rojo antes del cambio:** 10 de esas 12 pruebas fallaron.
- **`make ci`** (2026-11-05) → `✔ Test run with 613 tests in 88 suites passed` + `✔ Test run with 679 tests in 113 suites passed` + `Executed 151 tests, with 0 failures`; build de iOS y de watchOS OK. Línea base: 613 + 667.
- **Guard del agente:** `OK: ninguna prueba se borra, desactiva ni reduce (base 965f01a, 1440 → 1452 pruebas).`
- **E2E:** `make test-ui-smoke` → `OK testFirstWorkoutReachesProgressAndExport() (37 s)`, `OK testIntermediateQuestionnaireFromAboutYouToReopening() (38 s)`, `OK testWorkoutSurvivesForceQuitAndKeepsPain() (50 s)`. Ningún recorrido usa la IA.
- **Medición** (lo que se le ofrecía a la IA antes y después, sin restricciones):

  | Plan | Ejercicios con alternativas (antes y después) | Ofrecidas antes | De otro patrón antes | Ofrecidas después |
  |---|---|---|---|---|
  | 2 días, 60 min | 7 de 7 | 21 | 4 | 20 |
  | 3 días, 45 min | 8 de 8 | 24 | 4 | 23 |
  | 3 días, 60 min | 13 de 13 | 39 | 10 | 37 |
  | 4 días, 60 min | 18 de 18 | 54 | 17 | 48 |
  | 4 días, 75 min | 25 de 25 | 75 | 27 | 64 |
  | 6 días, 60 min | 26 de 26 | 78 | 27 | 67 |

  Ahora ninguna alternativa es de otro patrón y ningún ejercicio se queda sin opciones.

---

## Fase E en un solo PR (PR #38)

- **Épica:** Fase E (SCRUM-10) · hito 1.0 · carril 🟡 amarillo por `LocalPersistence.swift` y `CodableRepositories.swift`.
- **Estado:** PR #38, rama `SCRUM-10-fase-e`, 2026-11-05. Un commit por historia; lo fusiona Jesús con merge commit.
- **Por qué en un PR:** excepción de Jesús del 2026-11-05 para toda la fase, con la cola 👤 sobre el límite.
- **Decisiones que aplica:** DE-1 a DE-4 (SCRUM-231) y DE-5 (SCRUM-239).
- **También corrige:** el puntaje de sustitución de SCRUM-232 cambiaba en el último dígito según el orden de un diccionario, y eso hacía fallar de vez en cuando la prueba de paridad. Ahora suma con claves ordenadas (commit `4aabd25`, prueba `realCatalogScoresAreStable`).

### SCRUM-235 · PR-E004 Mi gimnasio

**Qué cambió:** `GymCoordinator` nuevo; colección `.gyms` por usuario; `FileGymRepository.save` guarda sin la ocupación; Perfil › Gimnasio; el export lleva los gimnasios.

**Criterios:**
- [x] Sin gimnasio guardado se crea "Mi gimnasio", sin pasos nuevos y con el mismo plan.
- [x] Perfil lo muestra y se renombra; el nombre vacío se rechaza y el nombre sobrevive a reabrir.
- [x] Dos cuentas en el mismo iPhone tienen cada una su gimnasio.
- [x] Lo guardado nunca lleva ocupación.
- [x] Un error al escribir avisa, no bloquea y no se traga.
- [x] El export incluye los gimnasios.
- [x] Los datos anteriores se ven igual.
- [x] El gimnasio vive en su propia colección, fuera del plan y del perfil.

### SCRUM-233 · PR-E002 Máquina ocupada

**Qué cambió:** `ExerciseQueueState` gana `order` y `occupied`, opcionales; `WorkoutQueue` y `ReorderBeforeReplaceController` trabajan sobre la cola real; "Máquina ocupada" (`workout.occupied`) reemplaza a "Para después" en la pantalla.

**Criterios:**
- [x] Con adelanto seguro, B pasa a ser el actual, A queda justo después y la pantalla lo dice.
- [x] Sin adelanto seguro, A va al final y lo dice. Desde SCRUM-234 primero se ofrece la hoja y "Esperar" lo manda al final.
- [x] Si A es lo único pendiente, nada cambia y se ofrece esperar o saltar.
- [x] Las series hechas no cambian, el descanso sigue y no se crea ninguna serie.
- [x] La ocupación no pasa a otra sesión.
- [x] En superset el par se separa y la pareja sigue sola.
- [x] Tras un cierre forzado sigue el mismo orden.
- [x] En pausa no está disponible.
- [ ] En el descanso la acción está sobre "Sigue: X". Está en la pantalla, pero sin prueba automática: va en la verificación 👤.
- [x] "Para después" desaparece de la pantalla. `deferCurrentExercise` sigue en el coordinador porque "Esperar" usa la misma cola.

### SCRUM-234 · PR-E003 Sustituto durante el entrenamiento

**Qué cambió:** `SessionSubstitution` y `WorkoutSessionRecord.substitutions`, opcional; `OccupiedChoiceSheet`; el resumen dice "A → B (máquina ocupada)". La plantilla de la sesión pasa a ser lo planeado para hoy, ya adaptado: el plan guardado no cambia.

**Criterios:**
- [x] Hasta 3 sustitutos con su razón, más esperar y saltar.
- [x] Lo pendiente pasa a B, lo hecho se queda como A y el total no cambia.
- [x] El peso de B nunca es el de A.
- [x] Con restricciones no aparece nada prohibido; sin sustitutos, la hoja lo dice.
- [x] Con dolor moderado o alto no se ofrecen sustitutos: sale la recomendación y saltar.
- [x] Tras un cierre forzado se sigue con B.
- [x] Otro día toca A.
- [x] El resumen y el export dicen A → B y las series de B salen como B.
- [x] Los récords de B sólo se comparan con B: la base es por ejercicio.
- [x] La sesión guarda objetivo, elegido, puntaje, regla y versión.

### SCRUM-237 · PR-E006 Mis cargas por máquina

**Qué cambió:** `EquipmentType.loadIsPerMachine`, `LastLoadIndex` e `ImplicitMachine.id(gym:exercise:)`; cada serie "por máquina" se guarda con su máquina; `workout.lastWeight` dice "Tu último peso en esta máquina".

**Criterios:**
- [x] La misma máquina en el mismo gimnasio trae el último peso y lo dice.
- [x] La segunda serie trae el peso de la anterior.
- [x] Sin historial en el gimnasio activo aparece vacío, aunque haya historial en otro.
- [x] Barra, mancuernas y kettlebell comparten el peso entre gimnasios.
- [x] Los calentamientos no cuentan.
- [x] Un sustituto trae su último peso, nunca el del original.
- [x] La serie se guarda con su máquina.
- [x] Las series viejas sin máquina no son historial de máquina; para barra sí cuentan.
- [x] Los récords se comparan por máquina.
- [x] Se precarga lo último hecho: no sube carga y después de dolor nunca propone más.

**Medición:** abrir el entrenamiento con 500 sesiones de 20 series tarda 117 ms en debug; armar el índice, 25 ms.

### SCRUM-236 · PR-E005 "No hay esta máquina aquí"

**Qué cambió:** `GymSessionAdapter` aplica el gimnasio encima del plan al armar el día, sin tocar el bloque guardado; `GymProfile.missingExercises`, opcional; notas en Hoy y Semana; Perfil › Máquinas que no hay.

**Criterios:**
- [x] Marcar sigue hoy con B y guarda la marca antes de cambiar la pantalla.
- [x] Una sesión futura trae B, con su nota.
- [x] Quitar devuelve A a la siguiente sesión.
- [x] Marcar y quitar no regeneran el plan guardado.
- [x] Una restricción nueva descarta a B y propone otro; sin ninguno, A se omite y se explica.
- [x] Si B ya está en la sesión se usa el siguiente equivalente.
- [x] Sin sustituto se guarda igual y nunca se programa la máquina.
- [x] Un error al guardar no marca el gimnasio y avisa.
- [x] Marcar sólo afecta al gimnasio activo.

**Diferencias con la tarjeta:**
- El paso E2E de quitar la marca está en `WorkoutRecoveryJourney`, no en `ProfileJourney`, porque necesita una marca hecha en ese mismo recorrido.
- La nota de Semana es un aviso general en la pestaña Plan, no una nota por día.

**Sin prueba propia:** "quitar la marca con un entrenamiento activo no cambia la sesión". Se cumple porque la sesión tiene su propia plantilla.

**Limitaciones conocidas:**
- `reorderSession` valida contra el bloque del motor: en una sesión con sustituto del gimnasio, reordenar falla sin dañar nada.
- `timeRoles` no trata al sustituto de un ancla como ancla, y la explicación no lo menciona (caso límite de la tarjeta, sin cubrir).

### SCRUM-238 · PR-E007 Varios gimnasios

**Qué cambió:** `GymCoordinator.addGym` y `select(_:duringWorkout:)`; `renameActive` también rechaza repetidos; lista "Mis gimnasios" en Perfil; "En: Oficina" en Hoy sólo con más de un gimnasio.

**Criterios:**
- [x] Agregar aparece en la lista; vacío o repetido, sin importar mayúsculas, se rechaza con mensaje.
- [x] Elegir cambia lo que dice Hoy y la sesión se arma con lo de ese gimnasio.
- [x] Con un entrenamiento activo la opción está desactivada y dice por qué.
- [x] Cambiar no toca el plan guardado ni el historial. La racha sale del historial.
- [x] El activo sobrevive a reabrir y es por usuario.
- [x] Una prensa sin historial en ese gimnasio aparece sin peso.
- [x] VoiceOver dice "Gimnasio activo: Oficina".
- [ ] Letra grande sin cortes y áreas de toque de 44 × 44 pt: sin prueba automática, van en la verificación 👤.

**Pruebas existentes que cambiaron:** en el commit de SCRUM-234, cinco casos de `OccupiedMachineTests` (escritos en SCRUM-233) se ajustaron porque sin adelanto seguro ahora primero se pregunta: `.movedToEnd` pasa a `needsChoice` más `waitForOccupiedExercise()`, y `.onlyExercise` pasa a `needsChoice` con `isOnlyExercise`. Ninguna prueba se borró ni se desactivó. Las muestras de `Fixtures/Persistence/` no cambian.

**Verificaciones pendientes 👤:** en `mvp-plan.md` §2.

Evidencia: rama `SCRUM-10-fase-e`, PR #38.
- **Pruebas nuevas:** `GymCoordinatorTests`, `OccupiedMachineTests`, `LiveSubstitutionTests`, `MachineLoadTests` y `GymAdaptationTests`, con `LocalPersistence` real en un directorio temporal.
- **`make ci`** (2026-11-05) → `✔ Test run with 613 tests in 88 suites passed` + `✔ Test run with 748 tests in 119 suites passed` + `Executed 151 tests, with 0 failures`; build de iOS y de watchOS OK. Línea base: 613 + 679.
- **Guard del agente:** `OK: ninguna prueba se borra, desactiva ni reduce (base 88d4db9, 1452 → 1521 pruebas).`
- **E2E:** `make test-ui` completa, 9 de 9 a la primera (incluye los 3 recorridos del smoke, así que `make test-ui-smoke` no se corrió aparte):
  - `OK testBeginnerAndAdvancedQuestionnaires() (1 min 16 s)`
  - `OK testFirstWorkoutReachesProgressAndExport() (47 s)`
  - `OK testIntermediateQuestionnaireFromAboutYouToReopening() (44 s)`
  - `OK testPendingPlanShowsLoadingThenExplainsTheWeek() (31 s)`
  - `OK testProfileRestrictionsSignOutAndRedo() (1 min 42 s)`
  - `OK testSundayIsRestDayWithoutStartButton() (10 s)`
  - `OK testSupersetFromTodayThroughTheRound() (24 s)`
  - `OK testTodayFromSleepCheckInToTheWeek() (1 min 11 s)`
  - `OK testWorkoutSurvivesForceQuitAndKeepsPain() (2 min 35 s)`

## SCRUM-245 · PR-F002 La energía del mismo entrenamiento se cuenta una vez (motor)

- **Épica y prioridad:** Fase F (SCRUM-11) · Should · hito 1.0 · carril 🟡 amarillo.
- **Estado:** PR #40, en `main` el 2026-11-06.
- **Por qué amarillo y no 🟢:** el criterio 5 necesita representar fuerza funcional y carrera, y `HealthWorkoutActivityType` vive en `HealthWorkout.swift`, que entra en `Health*.swift`. La tarjeta no lo preveía.
- **Decisión que aplica:** ninguna abierta. La tolerancia de 10 minutos la fija la regla v1 para cubrir la prueba 7 del gate (SCRUM-251) también en entrenamientos cortos.

**Qué cambió:**
- `WorkoutReconciliationEngine` mide el solapamiento sobre el más corto, no intersección sobre unión.
- También son el mismo los que comparten tiempo y tienen inicio y fin dentro de la tolerancia (§15.4). Sin un segundo en común, nunca.
- Los grupos son componentes conexas: el resultado ya no depende del orden de entrada.
- Umbral, tolerancia y confianza por fuente salen de la regla `health.workoutReconciliation` v1 (`ReconciliationRule.swift`).
- Un candidato sin duración o con el fin antes del inicio se ignora: no se une a nada ni aporta energía. Energía negativa, `NaN` o infinita no cuenta como energía real.
- `HealthWorkoutActivityType` gana `functionalStrengthTraining` y `running`. `WorkoutEnergyCandidate` gana `identifier`, que `ExternalWorkout.asCandidate` llena con su referencia.

**Criterios:**
- [x] A de 18:00 a 19:00 y B de 18:10 a 18:50 son el mismo.
- [x] A de 18:00 a 19:00 y B de 18:30 a 19:30 son distintos.
- [x] A de 18:00 a 19:00 y B de 19:00 a 20:00 son distintos.
- [x] Fuera del umbral, con inicio y fin dentro de la tolerancia, son el mismo.
- [x] Fuerza tradicional y funcional pueden ser el mismo; fuerza y carrera, nunca.
- [x] Gana la fuente de mayor prioridad con energía real, sin sumar. Sin energía, no hay energía.
- [x] A igual prioridad gana la mayor duración; si empatan, el menor identificador. Cualquier orden da lo mismo.
- [x] Umbral, tolerancia y confianza salen de una regla versionada.

Evidencia: rama `SCRUM-245-energia-una-vez`, PR #40.
- **Pruebas:** suite `WorkoutEnergyCountedOnceTests` (24 pruebas) en `ReconciliationTests.swift`, con una de 200 barajas de semilla fija. Las 8 pruebas de PR-1105 quedan sin cambios: ninguna afirmaba intersección sobre unión, sólo lo decía un comentario.
- **`make ci`** (2026-11-05) → `✔ Test run with 613 tests in 88 suites passed` + `✔ Test run with 772 tests in 120 suites passed` + `Executed 151 tests, with 0 failures`; build de iOS y de watchOS OK.
- **Guard del agente:** `OK: ninguna prueba se borra, desactiva ni reduce (base b5b2d9d, 1521 → 1545 pruebas).`
- **E2E:** `make test-ui-smoke` → `testFirstWorkoutReachesProgressAndExport` (1 min 29 s), `testIntermediateQuestionnaireFromAboutYouToReopening` (54 s) y `testWorkoutSurvivesForceQuitAndKeepsPain` (2 min 16 s) OK. El motor no se llama desde la app: ningún recorrido cambia.

## Fase G en un solo PR

- **Épica y prioridad:** Fase G (SCRUM-12) · Could · hito 1.0 · carril 🟡 amarillo (`*.pbxproj`, `.github/`, `Health*.swift`, `PendingOperationStore.swift`). Lo fusiona Jesús.
- **Por qué así:** Jesús pidió toda la fase en una rama, varios commits y un PR, el 2026-11-05. Es una excepción a la cola 👤 y a esperar el gate de F (SCRUM-251).
- **Decisiones:** DG-1 a DG-5 (SCRUM-243).
- **Firma:** la cuenta gratuita firma iPhone y reloj con HealthKit, con perfiles de 7 días.

**Qué cambió:**
- **SCRUM-254:** `WorkoutSyncEngine` da lo mismo en cualquier orden de llegada. Una revocación gana aunque llegue antes y dos series en una ranura no pierden ninguna. Un error real, reproducido con una prueba antes de arreglarlo.
- **SCRUM-253:** `WatchSessionSnapshot` trae lo que falta en el orden de la cola del iPhone. El reloj no calcula el orden.
- **SCRUM-252:** `PR.app` embebe `PRWatch.app`, con entitlement, equipo, modo de segundo plano y textos propios.
- **SCRUM-255:** `PhoneWatchBridge` guarda cada serie en la cola antes de aplicarla, en pantalla o sobre lo guardado.
- **SCRUM-256:** `WatchSessionController` escribe en disco antes del háptico y conserva el buzón hasta que un estado lo confirme.
- **SCRUM-257:** la pantalla del reloj, con Corona, un botón grande, descanso por hora de fin y sin contador con la muñeca abajo.
- **SCRUM-260:** el dolor usa la misma escala y el mismo motor. El reporte no sale del buzón hasta que el iPhone lo guarde.
- **SCRUM-259:** pausar y terminar, también sin iPhone, con su hora real. El resumen deja elegir entre series en conflicto.
- **SCRUM-258:** sesión de Salud en el reloj, apagada por `watch.health_session.enabled` hasta el gate. `make install-iphone` la enciende con `PR_DEVICE_TEST`.

**Criterios sin cerrar:**
- [x] SCRUM-258 c3: el iPhone respeta `healthRecording.watchOwnsHealthWorkout` (PR #42, `watchOwnsTheWorkout`).
- [x] SCRUM-258 c4: si el reloj falla, el iPhone escribe con el mismo identificador. Ver "SCRUM-258: un solo entrenamiento", abajo.
- [x] SCRUM-258 c9: la energía del reloj gana y se ve una vez (PR #42, `watchSessionEnergyWins`).
- [ ] 👤 Todo lo de dispositivo: instalar en el reloj (SCRUM-252 c6) y las 10 pruebas de SCRUM-261. Nada de WatchConnectivity ni HealthKit se ejecutó en un dispositivo.

**Hallazgos:**
- Las publicaciones al reloj corrían en tareas sueltas y podían llegar desordenadas. Ahora se encadenan.
- El identificador de la tarjeta de conflicto tapaba el de sus botones. Lo encontró el recorrido E2E.
- Medido: 60 series = 13 877 bytes por estado. El reloj en Debug pesa 30 MB con el catálogo de PRCore.

Evidencia: rama `SCRUM-12-fase-g`, PR #41.
- **`make ci`** (2026-11-06) → `✔ Test run with 648 tests in 91 suites passed` + `✔ Test run with 857 tests in 127 suites passed` + `Executed 151 tests, with 0 failures`; build de iOS y de watchOS OK.
- **Guard del agente:** `OK: ninguna prueba se borra, desactiva ni reduce (base 58babf7, 1545 → 1666 pruebas).`
- **Firma real:** `xcodebuild` para iPhone con reloj embebido, cuenta gratuita, `BUILD SUCCEEDED`, sin instalar.
- **E2E:** `make test-ui-smoke` → `testFirstWorkoutReachesProgressAndExport`, `testIntermediateQuestionnaireFromAboutYouToReopening`, `testSetConflictIsResolvedInTheSummary` (nuevo) y `testWorkoutSurvivesForceQuitAndKeepsPain` OK. Dos corridas anteriores fallaron por carga de la Mac (carga promedio de 164, con otra sesión corriendo UI), no por el código; sí encontraron el error del identificador.
- **Sin prueba automática:** no hay target de UI del reloj ni runtime de watchOS en esta Mac. La pantalla se compila, y su lógica se prueba en PRCore.

### SCRUM-258: un solo entrenamiento

La revisión en `main` tras los PR #41 y #42 encontró que c4 no se cumplía, por dos huecos. Los dos se reprodujeron con pruebas que fallaban.

- **Identificador distinto:** el reloj lo escribía en minúsculas y el iPhone en mayúsculas, y Salud compara el texto exacto. Ahora los dos salen de `HealthWorkoutWrite.syncIdentifier(for:)`, y el contrato `LiveWorkoutBuilder.tag` recibe el texto ya armado. Lo que escribe el reloj también cuenta como propio en `HealthWorkoutClassifier.isOwn`.
- **Fallo tardío:** si el aviso de fallo llegaba cuando la sesión ya había terminado, nadie la escribía. Ahora `retryPending` la recoge, al abrir la app y al volver a primer plano.

Evidencia: `make ci` (2026-11-06) → `✔ Test run with 648 tests in 91 suites passed` + `✔ Test run with 961 tests in 133 suites passed` + `Executed 151 tests, with 0 failures`; guard `1770 → 1775 pruebas`. Pruebas: `sameSyncIdentifierAsPhone`, `watchWorkoutIsOwn`, `lateWatchFailureWritesOnce`, `lateWatchFailureWaitsForPermission` y `retryLeavesWatchWorkoutsAlone`.

**Por verificar en el gate (SCRUM-261):** qué versión conserva Salud si el iPhone y el reloj escriben los dos con el mismo identificador y la misma versión. Esa regla no se puede probar sin dispositivo.

## Fase F en un solo PR (PR #42)

- **Épica:** Fase F (SCRUM-11) · hito 1.0 · carril 🟡 amarillo. SCRUM-245 entró antes, por el PR #40.
- **Estado:** PR #42, rama `SCRUM-11-fase-f`, en `main` el 2026-11-06 con merge commit. Un commit por historia.
- **Por qué en un PR:** Jesús lo pidió el 2026-11-05, igual que la Fase E.
- **Decisiones que aplica:** DF-1 a DF-5 (SCRUM-242).
- **También cierra:** los dos criterios de SCRUM-258 que dependían de esta fase.

### SCRUM-262 · PR-F009 Build de prueba para iPhone

**Qué cambió:** `make install-iphone` compila Debug, firma con `scripts/device/PR.device.entitlements` e instala con `devicectl`. `AuthLaunchMode.resolve` admite `isDeviceTestBuild`, que sale de `PR_DEVICE_TEST`.

**Criterios:**
- [x] Compila Debug, firma sólo con HealthKit. Verificado con la firma real, sin instalar.
- [x] Release es siempre `.appleID`, aunque traiga la condición o el argumento.
- [x] Debug sin la condición decide como antes.
- [x] `PR/PR.entitlements` no cambia.
- [x] Sin iPhone falla con mensaje y código distinto de 0.
- [x] Con varios iPhone se elige con `DEVICE=<nombre>`; ningún identificador queda en el repo.
- [x] El README explica el comando, los 7 días y que no sirve para TestFlight.
- [ ] 👤 Abrir desde el ícono en el iPhone sin inicio de sesión (en simulador limpio sí).
- [ ] 👤 Mismo usuario tras cierre forzado.
- [ ] 👤 Perfil vencido: renueva sin borrar datos.

### SCRUM-244 · PR-F001 Permisos de Salud reales

**Qué cambió:** `HealthAccessRequest.workouts`, `HealthSystemPermissionProvider`, `HealthWorkoutsAccess` y el estado `.notVisible`. El flag `health.workouts.enabled` viene apagado; lo enciende sólo el build de prueba, porque abre sin argumentos y es el que usa el gate.

**Prueba modificada:** `usageDescriptionsCorrect` ahora afirma `NSHealthUpdateUsageDescription` para `workout`, porque el criterio 7 lo pide.

**Criterios:**
- [x] Se piden exactamente escribir entrenamientos, leerlos y leer energía activa. Sin ritmo cardiaco. Visto también en la hoja real del simulador.
- [x] Negar escribir deja `workout` negado; conceder, concedido.
- [x] Un permiso de lectura es "no visible"; la energía se conserva con él y se quita con negado.
- [x] Sin Salud es un fallo recuperable.
- [x] `Info.plist` coincide con `HealthUsageDescription` y no dice que la app no escribe.
- [x] Con el flag apagado no se pide ni se lee nada.
- [x] "Usar datos de Salud" funciona igual.

### SCRUM-246 · PR-F003 Cola de escritura a Salud

**Qué cambió:** campo opcional `healthWriteStatus`, `HealthWorkoutWrite`, protocolo `HealthWorkoutWriting` y `HealthWriteCoordinator`, un actor por cuenta. Se engancha por `onPersisted`: `LocalPersistence.swift` sólo gana la colección de SCRUM-248.

**Criterios:**
- [x] Queda pendiente en disco antes de llamar a Salud; guardado después, con la referencia llena.
- [x] Si Salud falla queda pendiente y se reintenta al abrir y al volver a primer plano.
- [x] Cerrar entre escribir y marcar no duplica.
- [x] Abandonada, sin series o anterior a esta historia no se escribe.
- [x] Apagado o negado no deja nada pendiente; negado con algo pendiente no falla ni lo pierde.
- [x] Series, horas y resumen no cambian.
- [x] El resumen no espera a Salud.
- [x] Dos cuentas: sólo la activa.
- [x] A Salud sólo van inicio, fin, tipo e identificador.

### SCRUM-247 · PR-F004 Guardar en Salud de verdad

**Qué cambió:** `HealthKitWorkoutStore` con `HKWorkoutBuilder`, `HealthSaveDisplay` y la Salud falsa de las pruebas de UI (`-PRUITestFakeHealth`). Con Salud falsa el reloj fijo avanza, porque una sesión sin duración no va a Salud.

**Condición de paro revisada:** en simulador, tres escrituras con el mismo identificador y versión dejaron un entrenamiento. El `uuid` cambia en cada escritura: la última reemplaza a la anterior.

**Criterios:**
- [x] Fuerza tradicional, horas reales, en interiores, con Nucleus como fuente (simulador).
- [x] Identificador de la sesión, versión 1.
- [x] Sin energía ni ritmo cardiaco.
- [x] El resumen dice "Guardado en Salud" o "Se guardará en Salud"; apagado o negado, nada.
- [ ] 👤 Con letra grande y VoiceOver en el iPhone. Tiene previews por estado.

### SCRUM-248 · PR-F005 Pedir permiso en el momento correcto

**Qué cambió:** colección `health-preference`, `HealthPermissionOffer`, `HealthWriteSetting`, la tarjeta del resumen y el interruptor de Perfil. Nota de DF-2 en `promptMaster.md` §4.1.

**Criterios:**
- [x] La tarjeta sale tras un entrenamiento completado sin haber decidido, nunca al empezar ni durante.
- [x] "Guardar en Salud" abre la hoja real sobre el resumen y guarda ese entrenamiento (simulador, de punta a punta).
- [x] "Ahora no" no vuelve a salir y Perfil sigue ofreciéndolo.
- [x] El interruptor explica el caso negado; apagar no borra lo guardado.
- [x] Negar en la hoja no insiste.
- [x] La decisión es por usuario y sobrevive a reabrir.
- [ ] 👤 Letra grande, claro y oscuro, y VoiceOver en el iPhone.

### SCRUM-249 · PR-F006 Leer entrenamientos externos

**Qué cambió:** `HealthExternalWorkouts.swift` clasifica y filtra; `HealthKitWorkoutStore` lee de Salud. `HealthWorkoutActivityType` gana `other`.

**Criterios:**
- [x] Lo externo llega con inicio, fin, tipo, energía y fuente, de los últimos 14 días.
- [x] Lo propio se filtra por fuente y por identificador.
- [x] Apple Watch y otra app se distinguen con una función pura.
- [x] Un tipo desconocido llega como otro.
- [x] Sin permiso es vacío, sin error.
- [x] Sin series, reps ni peso, y sin duplicados.
- [x] Nada entra a la IA ni a los logs.
- [ ] 👤 Confirmar en el gate el identificador real de la fuente de Apple.

### SCRUM-250 · PR-F007 Ver la energía una sola vez

**Qué cambió:** `EnergySource` y `CanonicalWorkoutEnergy` pasan a PRDomain con las mismas claves; campo opcional `energy` en la sesión; `HealthEnergyCoordinator`; fila "Actividad de Salud" en Progreso; el export lleva `healthActivities`.

**Criterios:**
- [x] Con un entrenamiento de reloj que se solapa, la sesión muestra "Energía activa · Apple Watch" una vez.
- [x] Sin coincidencia no hay energía.
- [x] Nada suma dos fuentes; el total semanal lo prueba.
- [x] Si el reloj llega tarde, la energía aparece al abrir el historial.
- [x] Un externo sin sesión sale como "Actividad de Salud", sin series.
- [x] No cuenta en la racha ni en el historial.
- [x] El export lleva la energía con su fuente y las actividades aparte.
- [x] Con Salud apagada no entra energía nueva y lo guardado se queda.
- [x] Nada entra al contexto de la IA.

**Verificación pendiente 👤:** el gate SCRUM-251 completo, en iPhone y reloj, y las filas de SCRUM-262 y SCRUM-248 en `mvp-plan.md` §2.

Evidencia: rama `SCRUM-11-fase-f`, PR #42, sobre `main` @ `c011a98`.
- **`make ci`** (2026-11-06) → `✔ Test run with 648 tests in 91 suites passed` + `✔ Test run with 956 tests in 133 suites passed`; build de iOS y de watchOS OK.
- **Guard del agente:** `OK: ninguna prueba se borra, desactiva ni reduce (base c011a98, 1666 → 1770 pruebas).`
- **E2E:** `make test-ui` → 15 de 15 OK, entre ellas `testSummaryOffersHealthAndSavesTheWorkout`, `testRefusingTheSheetDoesNotInsist`, `testSummarySaysItWasSavedInHealth`, `testWatchEnergyShowsOnceAndActivityStaysApart` y `testHealthSwitchInProfile`.
- **Fallas que encontró la E2E, ya arregladas:** la tarjeta pisaba los identificadores de sus botones, y Progreso no recibía las actividades, así que la fila nunca salía.
- **Salud real en simulador:** la hoja pide lo correcto, con nuestros textos. Tarjeta, hoja y "Guardado en Salud" de punta a punta. iOS 27 agrega un segundo paso: cuántos datos históricos compartir.
- **Firma real:** `xcodebuild` con cuenta gratuita sobre `main` @ `e86b7ec`, con las opciones de `make install-iphone` y destino `generic/platform=iOS`: `BUILD SUCCEEDED`, sin instalar. `codesign` muestra HealthKit y no `applesignin` en `PR.app` ni en el `PRWatch.app` embebido.
- **iPhone fuera de alcance, caso real:** `devicectl` reporta `connection.state` = `unavailable`, y `make install-iphone` responde `no hay ningún iPhone conectado` con código distinto de 0.


## Fase H en un solo PR (PR #48)

- **Épica:** Fase H (SCRUM-13) · hito 1.0 · carril 🟡 amarillo por la colección nueva de SCRUM-267 (`LocalPersistence.swift`, `PersistenceSchemas.swift` y la muestra `Fixtures/Persistence/v1/coaching-preference.json`, que se agrega sin cambiar ninguna).
- **Estado:** PR #48, rama `SCRUM-13-fase-h`, en `main` el 2026-11-08 con merge commit (`f68e976`); el CI de `main` pasó en ese commit. Un commit por historia.
- **Por qué en un PR:** Jesús lo pidió en el chat el 2026-11-07 ("ahora sigue hacer la fase H completa en otra sesión"), con la cola 👤 sobre el límite, como las Fases E, F y G.
- **Revisión del alcance contra `main` `216f698`:** evolución (SCRUM-213), constancia semanal (SCRUM-213), cambiar objetivo o fase (Perfil › Rehacer cuestionario, SCRUM-218), datos y preferencias (SCRUM-198, 202, 208 y 248) y gimnasios (SCRUM-235, 236 y 238) ya estaban. Faltaban las cuatro historias de abajo. RF-035, citado en la épica, no existe en `promptMaster.md` ni en la trazabilidad.
- **Decisiones:** DH-1 y DH-2 en SCRUM-263, decididas por Jesús el 2026-11-07 ("Sí, apruébalas"). DH-1 = A: "accesibilidad" en Perfil no lleva pantalla; la app respeta los ajustes de iOS. DH-2 = A: SCRUM-229 se parte; su primera parte es SCRUM-268 y el mapa espera la dependencia y dos decisiones.

### SCRUM-264 · PR-H002 Los récords se cuentan igual en Progreso que en el resumen

**Qué cambió:** la regla "un récord por ejercicio, el mejor" pasa a `PersonalRecordRanking.bestPerExercise` (PRDomain); la usan `PRCelebrationBuilder` y `ProgressOverviewBuilder`. Antes Progreso contaba cada serie sobre la marca: tres series de press banca eran "1 récord" en el resumen y "3 récords" en Progreso.

**Criterios:**
- [x] Tres series sobre la marca anterior cuentan 1 récord, igual que la celebración del resumen.
- [x] Récord en dos ejercicios del mismo entrenamiento cuenta 2.
- [x] "Récords del bloque" suma las entradas del bloque con la misma regla.
- [x] La regla vive una vez en PRDomain y la usan el resumen y Progreso.
- [x] Integración con `LocalPersistence` real: dos entrenamientos guardados dan 1 récord.

### SCRUM-265 · PR-H003 Ver cuáles son mis récords

**Qué cambió:** `WorkoutLogEntry.records` (uno por ejercicio) y `ProgressInsights.blockRecords` (del más reciente al más antiguo; la KPI cuenta esas filas). La KPI "Récords del bloque" abre `BlockRecordsView`; el detalle de un entrenamiento marca "Récord: 85 kg × 6".

**Criterios:**
- [x] El detalle del entrenamiento sabe qué ejercicio tuvo récord y con qué serie.
- [x] La lista del bloque tiene tantas filas como la KPI, de la más reciente a la más antigua.
- [x] Sin récords en el bloque, la lista vacía dice cómo se logran (paso E2E en `FirstWorkoutJourney`).
- [x] Un ejercicio que ya no está en el catálogo no tiene nombre inventado.
- [x] Cada récord va en su unidad, sin convertir.
- [x] La lista y el número salen de PRCore.

### SCRUM-266 · PR-H004 Tu bloque en Plan: objetivo, fase y semana

**Qué cambió:** `BlockOverviewBuilder` (PRCore, puro) y `TodayPlanCoordinator.blockOverview`; tarjeta `BlockCard` arriba de "Tu semana" con "Cambiar objetivo o fase", que abre el mismo cuestionario prellenado que Perfil. La confirmación es una sola para Plan y Perfil (`redoQuestionnaireConfirmation`).

**Criterios:**
- [x] Un bloque de 6 semanas que empezó el lunes 19 de octubre va en la semana 2 el miércoles 28, con su objetivo y su fase.
- [x] Semanas de lunes a domingo: si empezó un jueves, el lunes siguiente ya es la semana 2.
- [x] Pasada la última semana se lee que terminó, nunca "semana 7 de 6".
- [x] "Cambiar objetivo o fase" pide la misma confirmación que Perfil y abre el cuestionario (paso E2E en `ProfileJourney`).
- [x] Cambiar el objetivo abre un bloque nuevo en la semana 1 y el anterior queda cerrado con su historial (integración con `LocalPersistence` real).
- [x] Fecha y zona inyectadas; el cambio de horario no mueve la semana.

### SCRUM-267 · PR-H005 Elegir cuánto me explica la app

**Qué cambió:** `CoachingPreferenceCoordinator` y `CoachingPreferenceStore` (PRCore), colección nueva `coaching-preference` por usuario, versión 1 con su muestra. Perfil › Explicaciones (`CoachingLevelView`, debajo de Restricciones): Guiado, Equilibrado o Avanzado, y "Usar el de mi experiencia". El entrenamiento y el resumen usan el nivel efectivo (`AppEnvironment.coachingPrefs`) en lugar de calcularlo siempre de la experiencia.

**Criterios:**
- [x] Sin elección, el nivel es el de la experiencia y Perfil lo dice.
- [x] Elegir un nivel manda sobre el de la experiencia y queda como elegido (paso E2E en `ProfileJourney`).
- [x] Ningún nivel quita el aviso por molestia.
- [x] La elección se guarda por usuario en su colección, sobrevive a reabrir y no reescribe el plan.
- [x] Rehacer el cuestionario con otra experiencia no la pisa; "Usar el de mi experiencia" la quita.
- [x] Un error al guardar se avisa y sigue lo guardado; no hay `try?` sobre la escritura.
- [x] Dos cuentas en el mismo iPhone tienen cada una el suyo.
- [x] Sin registro (datos de antes) o con uno ilegible: según la experiencia, sin borrar nada ni migrar.

### SCRUM-268 · PR-H006 Series por músculo de la semana contra su rango

**Qué cambió:** `WeeklyMuscleVolumeRule` (PRDomain, pura): cada serie completada cuenta una vez para el músculo principal de su ejercicio (`CatalogExercisePrimaryResolver`, como reparte el motor), y el rango sale de `volume.weeklySetsPerMuscle` según la prioridad del músculo en el bloque. `ProgressInsights.muscleVolume` (PRCore) y `MuscleVolumeView`, que se abre desde la KPI "Series esta semana".

**Ajuste al criterio 1:** la lista no va suelta en Progreso, se abre desde la KPI, como los récords. Una tarjeta más arriba del registro lo sacaba de la pantalla del iPhone de las pruebas (comentario en SCRUM-268).

**Criterios:**
- [x] Al tocar "Series esta semana", cada músculo del plan con sus series, su objetivo y su rango (paso E2E en `FirstWorkoutJourney`).
- [x] Cada serie cuenta una vez, para el músculo principal; los secundarios no suman; la suma es igual a "Series esta semana".
- [x] Tres niveles con texto e icono: faltan N para el mínimo, en rango, sobre el máximo; los bordes del rango están dentro.
- [x] Semana de lunes a domingo.
- [x] Sin entrenamientos esta semana, los músculos del plan en 0 y "Aún no entrenas esta semana".
- [x] Fuera del plan se dice, sin nivel; un ejercicio desconocido no suma.
- [x] La regla vive en PRDomain y es pura; integración con `LocalPersistence` y el catálogo reales.

**Verificación pendiente 👤:** las filas de SCRUM-265, SCRUM-266, SCRUM-267 y SCRUM-268 en `mvp-plan.md` §2.

Evidencia: rama `SCRUM-13-fase-h`, PR #48, sobre `main` @ `216f698`. Terminadas el 2026-11-07 y 2026-11-08; finalizadas el 2026-11-08, al entrar a `main`.
- **Línea base:** `make test` → `✔ Test run with 961 tests in 133 suites passed` + `✔ Test run with 648 tests in 91 suites passed` + `Executed 151 tests, with 0 failures`.
- **SCRUM-264, al cerrarla (commit `888fe35`):** la prueba nueva falló primero con `Expectation failed: entry.recordCount == 1` (Progreso contaba 3). Después, `make ci` → `✔ Test run with 966 tests in 134 suites passed` + 648 + 151; guard `1775 → 1780 pruebas`; builds de iOS y watchOS OK. `make test-ui-smoke` → 8 de 8 OK (`FirstWorkoutJourney`, `IntermediateQuestionnaireJourney` y `WorkoutRecoveryJourney`); el script apagó el simulador.
- **Cada commit por su cuenta:** `make ci` en un worktree temporal sobre `6a16618` (SCRUM-265) → 973 + 648 + 151 pruebas, guard `1775 → 1787`; sobre `3db18aa` (SCRUM-266) → 980 + 648 + 151, guard `1775 → 1794`. Builds de iOS y watchOS OK en los dos.
- **Final (`387e963`):** `make ci` → `✔ Test run with 991 tests in 137 suites passed` + `✔ Test run with 648 tests in 91 suites passed` + `Executed 151 tests, with 0 failures`; builds de iOS y watchOS OK.
- **Guard del agente:** `OK: ninguna prueba se borra, desactiva ni reduce (base 216f698, 1775 → 1805 pruebas).`
- **E2E:** `make test-ui-smoke` → 8 de 8 OK, con el paso nuevo de "Récords del bloque" en `FirstWorkoutJourney`. `make test-ui` completa → 15 de 15 OK, entre ellas `testProfileRestrictionsSignOutAndRedo` (con los pasos de SCRUM-266 y SCRUM-267) y `testTodayFromSleepCheckInToTheWeek`.
- **Falla que encontró la E2E, ya arreglada:** `make test-ui-journey RECORRIDO="ProfileJourney TodayJourney"` falló con `No aparece 'profile.restrictions'`: la fila "Explicaciones" había quedado arriba de "Restricciones" y la empujó fuera de la pantalla. Ahora va debajo; la prueba no se tocó.
- **Contraste** (`contrast_check.py`, sobre `surface`): récord 5.76:1 claro y 6.51:1 oscuro; aviso 6.40:1 y 10.75:1; marca de selección 5.56:1 y 4.82:1. Todo pasa AA.
- **Warnings nuevos:** ninguno. Sigue el de `ProfileView.swift` (Toggle con `Binding(get:set:)`), que ya estaba en `main`.
- **SCRUM-268, al cerrarla (commit `b761b11`, 2026-11-08):** `make ci` → `✔ Test run with 1002 tests in 138 suites passed` + `✔ Test run with 648 tests in 91 suites passed` + `Executed 151 tests, with 0 failures`; guard `OK: ninguna prueba se borra, desactiva ni reduce (base 216f698, 1775 → 1816 pruebas).`; builds de iOS y watchOS OK, sin warnings nuevos. `make test-ui` completa → **15 de 15 OK**, con el paso de series por músculo en `testFirstWorkoutReachesProgressAndExport`; incluye los 3 recorridos del smoke, así que el smoke no se corrió aparte. Contraste de "En rango" (`success` sobre `surface`): 6.19:1 claro y 8.39:1 oscuro. La regla se escribió antes que sus pruebas; las 11 pasaron a la primera.

## Fase I en un solo PR (PR #50)

- **Épica:** Fase I (SCRUM-14) · Could · hito 1.0.
- **Estado:** PR #50, rama `SCRUM-14-fase-i`, sobre `main` @ `84d4b90`. Un commit por historia. En revisión: el merge es de Jesús (carril 🟡).
- **Por qué en un PR:** Jesús lo pidió el 2026-11-09 ("quiero que empecemos la fase I en una nueva sesión al igual que las fases anteriores"), con la cola 👤 sobre el límite, como las Fases E a H.
- **Revisión del alcance contra `main` `84d4b90`:** el gateway del agente, el intérprete local, la política, el escritor de acciones, la auditoría, `LLMBackendTransport` y `AgentUsage` ya existían en PRDomain y PRCore, pero nada llegaba a la app. Ninguna decisión visible llegaba como `DecisionRecord` (el del dolor se armaba y se tiraba) y `FileDecisionRepository` y `FileAgentAuditRepository` no se usaban. RNF-020, RNF-021 y RNEG-010, citados en la épica, no existen en `promptMaster.md` ni en la trazabilidad; se cambiaron por RNEG-004 y RNF-012.
- **La IA en producción no está decidida** (ADR-0005, Propuesto): en Release responde el intérprete local; la IA sólo en Debug con la llave local y consentimiento, detrás de `AgentBackendTransport`. Ni el backend ni ADR-0005 ni SCRUM-221 se tocaron.
- **Decisiones DI-1 a DI-6 (SCRUM-269):** decididas por Jesús el 2026-11-09 en el chat, A en las seis. SCRUM-8 (Fase D) pasó a Finalizada con su sí.

### SCRUM-270 · PR-I001 "¿Por qué?" sale del registro de la decisión

**Qué cambió:** `ExplainableDecisionBuilder` (PRDomain, puro) arma un `DecisionRecord` por decisión visible: orden de hoy, ajuste al tiempo, día aligerado por el sueño, cada cambio del gimnasio, peso precargado y dolor. Lleva los hechos que usó el motor y su regla cuando existe (bloque y `safety.substitutionScoring`); el ID sale del tema y los hechos (`StableDecisionID`, FNV-1a). `DecisionExplanationPresenter` (PRCore) da de 1 a 4 razones sólo con esos hechos. `TodayPlanCoordinator.todayDecisions`, `WorkoutSessionCoordinator.suggestedLoadDecision` y `painDecision()`: el registro de `PainFeedbackEngine` ya no se tira. Nada nuevo se guarda: los registros salen de lo que ya está guardado.

**Criterios:**
- [x] Un registro por decisión visible del día; en descanso, ninguno (`DecisionExplanationTests.restDayHasNone`).
- [x] Cada registro lleva los hechos del motor y la referencia de su regla cuando existe (`ExplainableDecisionsTests`).
- [x] El peso precargado dice si viene de la última vez (en esta máquina), de la prescripción o no hay dato (integración `workoutDecisions`).
- [x] El dolor conserva el registro del motor y su explicación dice lo mismo que "¿Te dolió?" (`painMatchesRecommendation`).
- [x] De 1 a 4 razones sólo con los hechos; ningún número inventado; un hecho desconocido se omite; sin hechos lo dice (`noInventedNumbers`, `unknownAndEmpty`).
- [x] Un orden elegido por la persona lo dice.
- [x] Mismo estado, mismos registros e IDs: integración con `LocalPersistence` real, reabrir con el tiempo elegido y el sueño corto.

### SCRUM-271 · PR-I002 El intérprete local entiende las frases del gimnasio

**Qué cambió:** `LocalPhraseVocabulary` (PRDomain, versión 1) y `LocalFallbackInterpreter.analyze`, que además dice sobre qué pide aclarar (`AgentClarification`). `AgentContext` trae el ejercicio actual, los gimnasios y las decisiones que se pueden explicar (campos opcionales). `MedicalBoundary`: "¿por qué me duele?" también es pedir un diagnóstico.

**Criterios:**
- [x] "Media hora", "una hora", "hora y media", "40 min", "2 horas"; "poco tiempo", dos cantidades o fuera de rango piden minutos.
- [x] "Está ocupada" sin nombrar la máquina: dentro del entrenamiento, la del ejercicio actual; fuera, pide cuál. "Estoy ocupado" no es una máquina.
- [x] "¿Por qué…?" con tema pide el registro de ese tema; a secas, el único o pregunta cuál; sin ninguno lo dice.
- [x] "Cámbiame este ejercicio" en el entrenamiento; fuera pide entrar.
- [x] Gimnasio por su nombre sin mayúsculas ni acentos; un nombre que no existe pide cuál; nunca se inventa.
- [x] Dolor con nivel y zona ("no me duele mucho" es leve); sin nivel pregunta cuánto; el diagnóstico se declina.
- [x] Fatiga con una tabla fija de 1 a 5.
- [x] Sinónimos de objetivo y fase; siguen pidiendo confirmación.
- [x] La suite de frases de SCRUM-33 da el mismo resultado (`AgentUnderstandsTests.phraseSuite` sin cambios).
- [x] Integración sin transporte con el escritor y la política reales: "tengo media hora" → `recomputeSession(.hard(30))`.

### SCRUM-272 · PR-I003 El entrenador en PRCore, siempre por la política

**Qué cambió:** `CoachConversationCoordinator` (PRCore, `@MainActor @Observable`) y `CoachReplyPresenter`. Primero el intérprete local; sólo si no entiende y hay transporte (Debug con llave y consentimiento) pregunta al LLM por `AgentGateway`, que cae al local en el tiempo límite. Toda intención pasa por `AgentActionWriter` y `ActionPolicyValidator`; lo importante pide confirmar, se revalida con el estado de ese momento y abre el flujo que ya existe (`CoachFlow`). La app implementa `CoachActionHandling` con los comandos que ya tiene. `WorkoutSessionCoordinator.substitutionChoice()` da la hoja de sustitutos sin mover la cola. Auditoría sin texto en `agent-audit` (`LocalPersistence.agentAuditRepository()`); la conversación vive en memoria.

**Criterios:**
- [x] "Tengo 30 minutos" en Hoy usa `setTimeBudget` y dice qué cambió; con el entrenamiento en curso no cambia nada.
- [x] Objetivo, fase, restricción y plan piden confirmar; confirmar abre el flujo que ya existe y cancelar no cambia nada.
- [x] Con dolor moderado o alto se rechaza lo que podría subir carga o volumen, también si el dolor llega antes de confirmar.
- [x] "¿Por qué…?" responde con el registro, nunca con el LLM (el transporte no se llama).
- [x] Una pregunta de diagnóstico no se responde ni llega al modelo; ofrece registrar el dolor o una restricción.
- [x] Lo ambiguo pregunta con opciones y no ejecuta nada.
- [x] Sin IA responde el local y lo dice; con IA sin red cae al local en el tiempo límite sin congelarse.
- [x] En el entrenamiento: ocupada, sustituto, "no hay esta máquina" y dolor usan lo que ya tiene la pantalla; otra máquina no se marca.
- [x] Auditoría sin texto; si falla al guardar se avisa y la acción no se deshace.
- [x] Un mensaje a la vez; cancelar corta la espera y no aplica nada.
- [x] Fatiga y ajustar el plan: lo dice con honestidad y ofrece la pantalla que sí lo hace.
- [x] Integración con `LocalPersistence` real: el ajuste queda guardado con el plan y la auditoría en `agent-audit` sin el texto.

### SCRUM-274 · PR-I005 "¿Por qué?" en Hoy y en el entrenamiento

**Qué cambió:** `DecisionExplanationSheet` y `WhyButton` (`PR/App/Coach/`). Hoy: "¿Por qué?" dentro de las tarjetas de sueño, tiempo y gimnasio (no como fila nueva), con `AppEnvironment.todayWhy`. Entrenamiento: "¿Por qué este peso?" debajo del peso (no aparece sin dato, `ExplainableDecision.hasSomethingToExplain`) y "¿Por qué?" en "¿Te dolió?", que abre las razones ahí mismo.

**Criterios:**
- [x] En Hoy, sueño, tiempo y gimnasio tienen "¿Por qué?" con las razones de su registro; "¿Por qué este orden?" sigue igual (paso E2E en `TodayJourney`, con "Dormí mal").
- [x] En el entrenamiento, "¿Por qué este peso?" junto al peso precargado; "Completar serie" sigue a la mano al cerrar (paso E2E en `WorkoutRecoveryJourney`).
- [x] En "¿Te dolió?", después de elegir el nivel, "¿Por qué?" muestra las razones del registro del dolor.
- [x] La hoja no cambia la sesión ni el plan y se cierra con un toque.
- [x] Sin dato de peso no hay botón (`ExplainableDecisionsTests.somethingToExplain`).
- [x] Botón de 44 pt o más con etiqueta de VoiceOver que nombra la decisión; contraste AA (5.56:1 claro, 4.82:1 oscuro).
- **👤 pendiente:** en el iPhone, VoiceOver, letra grande, Reduce Transparency e Increase Contrast.

### SCRUM-277 · PR-I008 El consentimiento dice que un tercero procesa los datos

**Qué cambió:** `AIConsentView` nombra al proveedor externo (hoy NVIDIA, sólo en pruebas) y suma "Lo que le escribes al entrenador"; la nota de Perfil dice lo mismo. `AIConsentCoordinator.isOffered(flags:connection:)` (DI-6): con la conexión en `.releaseBuild` no se pide ni sale el interruptor. `AIConnection.coachTransport(consent:)`: el entrenador sólo usa la IA con conexión y consentimiento, y se pide en cada mensaje.

**Criterios:**
- [x] El consentimiento dice que los datos y lo que se le escribe al entrenador van a un proveedor externo, cuál es hoy, y que nunca va el nombre.
- [x] La lista incluye "Lo que le escribes al entrenador".
- [x] Perfil › Inteligencia artificial dice lo mismo.
- [x] En Release (`.releaseBuild`) no se pide ni se muestra el interruptor; en Debug y en pruebas de UI sí (`AIConsentOfferTests`).
- [x] Sin consentimiento el entrenador no usa la IA aunque haya llave; retirarlo la apaga en el siguiente mensaje.
- **👤 pendiente:** leer el texto en el iPhone (claro, oscuro y letra grande).

### SCRUM-273 · PR-I004 Medir tokens y latencia de cada llamada a la IA

**Qué cambió:** `MeteredLLMProvider` y `AgentUsageRecorder` (PRCore) dejan un `AgentUsageRecord` sin texto por llamada en la colección nueva `agent-usage` v1 (en la raíz, con su muestra `Fixtures/Persistence/v1/agent-usage.json`). `AgentUsageSummary` (PRDomain, puro) da por operación llamadas, mediana y p95 de la latencia (rango más cercano), tokens promedio y respaldos. La app mide `planPersonalization`, `planRationale` (con un `AICoach` aparte) y `coachInterpret`; Perfil muestra "Uso de la IA (pruebas)" sólo en Debug y nunca en pruebas de UI. "¿Por qué?" del entrenador no llama a la IA, así que no hay operación de explicar del chat.

**Criterios:**
- [x] Cada llamada deja su registro con operación, tokens, milisegundos y resultado (respondió o cayó al respaldo y por qué) (`AgentUsageTests.meteredProviderRecordsEveryOutcome`).
- [x] El registro no lleva el texto de la persona ni el del modelo.
- [x] La latencia se mide con reloj inyectado, también al fallar o cancelarse.
- [x] Resumen por operación sin inventar números con 0 llamadas (`summaryRows`, `emptyAndWithoutTokens`).
- [x] La fila de Perfil sólo existe en Debug y fuera de las pruebas de UI.
- [x] Un error al guardar se avisa y no rompe la llamada (`saveFailureDoesNotBreakTheCall`).
- [x] El costo en dinero no se calcula (falta el precio, ADR-0005).
- [x] Integración con `LocalPersistence` real: reabrir da el mismo resumen; muestra v1 en `PersistenceFormatTests` y clasificación sin ambigüedad en `LegacyPersistenceMigrationTests`.
- **👤 pendiente:** en el simulador con la llave, armar un plan y hacer 3 preguntas; revisar Perfil › Uso de la IA.

### SCRUM-275 · PR-I006 Hablar con el entrenador desde Hoy

**Qué cambió:** `CoachChatView` y `CoachBridge` (`PR/App/Coach/`). Botón secundario "Entrenador" en la barra de Hoy; mensajes con quién lo dijo, sus razones y la nota "Sin conexión a la IA: entiendo frases cortas" (DI-1 A); frases sugeridas; "Pensando…" con Cancelar; botones de confirmar, cancelar, abrir y explicar. Lo que abre es lo que ya existe ("Cambiar objetivo o fase" con la misma confirmación de Plan y Perfil, Restricciones). `AppEnvironment` arma un entrenador para Hoy y otro para el entrenamiento, con la política real y la auditoría en `agent-audit`.

**Criterios:**
- [x] "Entrenador" en la barra abre la hoja; "Empezar" sigue siendo la acción principal (paso E2E en `TodayJourney`).
- [x] Frases sugeridas según el día.
- [x] "Tengo 30 minutos" ajusta la sesión y Hoy muestra la tarjeta del tiempo al cerrar (paso E2E).
- [x] Lo que pide confirmar trae "Confirmar" y "Cancelar" (lógica en SCRUM-272).
- [x] Si respondió el intérprete local, lo dice (paso E2E).
- [x] Mientras responde no se manda otro; cerrar la hoja cancela.
- [x] VoiceOver lee quién lo dijo, el texto, las razones y la nota; áreas de toque de 44 pt.
- **👤 pendiente:** en el iPhone sin IA y en el simulador con la llave, con letra grande y VoiceOver.

### SCRUM-276 · PR-I007 El entrenador durante el entrenamiento

**Qué cambió:** "Entrenador" junto a "Terminar" (sólo con la sesión corriendo) abre `CoachChatView` a media pantalla. "Está ocupada" hace lo mismo que "Máquina ocupada"; "Cámbiame este ejercicio" y "No hay esta máquina" cierran la hoja y abren la de sustitutos con `substitutionChoice()`; "Me duele" abre "¿Te dolió?". El descanso sigue corriendo.

**Criterios:**
- [x] El botón está junto a "Terminar"; "Completar serie" sigue siendo la acción grande (paso E2E en `WorkoutRecoveryJourney`).
- [x] Frases del entrenamiento: "Está ocupada", "Cámbiame este ejercicio", "Me duele", "¿Por qué este peso?" (la primera dice "Está ocupada" en vez de "La máquina está ocupada": así se refiere siempre al ejercicio actual).
- [x] "Está ocupada" deja el mismo aviso que el botón (paso E2E).
- [x] Sustitutos y dolor abren las hojas que ya existen (lógica en SCRUM-272).
- [x] El descanso no se detiene; nada queda a medio aplicar al cerrar la app (la conversación vive en memoria).
- **👤 pendiente:** en el iPhone durante un entrenamiento real, con una mano entre series, letra grande y Reduce Transparency.

### Evidencia de la Fase I

- **Commits (uno por historia):** `d410d99` SCRUM-270, `d085f1d` SCRUM-271, `b51f925` SCRUM-272, `ef7cc1e` SCRUM-274, `0b16155` SCRUM-277, `ee4759f` SCRUM-273, `882257e` SCRUM-275, `084e147` SCRUM-276.
- **Línea base** (`make test` sobre `84d4b90`): `✔ Test run with 648 tests in 91 suites passed` + `✔ Test run with 1002 tests in 138 suites passed` + `Executed 151 tests, with 0 failures`.
- **`make ci` en cada historia, en verde.** Al final (SCRUM-276): `✔ Test run with 671 tests in 93 suites passed` + `✔ Test run with 1046 tests in 142 suites passed` + `Executed 151 tests, with 0 failures`; guard `OK: ninguna prueba se borra, desactiva ni reduce (base 84d4b90, 1816 → 1883 pruebas).`; builds de iOS y watchOS OK. Warnings nuevos: ninguno (siguen los dos de `ProfileView.swift`, Toggle con `Binding(get:set:)`, que ya estaban en `main`).
- **E2E completa** (`make test-ui`, sobre `084e147`): **15 de 15 OK** en 576 s, con los pasos nuevos de "¿Por qué?" (sueño en `TodayJourney`, peso en `WorkoutRecoveryJourney`), el entrenador de Hoy (`TodayJourney`) y el del entrenamiento (`WorkoutRecoveryJourney`); `ProfileJourney` e `IntermediateQuestionnaireJourney` siguen pasando con el consentimiento nuevo. Incluye los 3 recorridos del smoke.
- **Smokes por historia:** SCRUM-270 y 271, 8 de 8. SCRUM-272, 7 de 8: `testSummarySaysItWasSavedInHealth` no vio "summary.health" en 10 s; repetido sobre el mismo build, 5 de 5. SCRUM-274, 6 de 8 con la Mac a carga ~88 (la app tardó 92 s en abrir); los dos pasaron en la E2E completa. SCRUM-277: el simulador no inicializó ("Timed out while loading Accessibility"), con la carga en ~400 al despertar la Mac; cubierto por la E2E completa.
- **Contraste** de "¿Por qué?" (`primaryAction` sobre `surface`): 5.56:1 claro y 4.82:1 oscuro (AA).
- **Una corrección durante la fase:** al cancelar un mensaje y mandar otro, la tarea vieja apagaba "pensando" de la nueva; quedó dentro del commit de SCRUM-272, con su prueba (`lateCancelledTaskKeepsNewOneThinking`). La prueba de "sin red" mide con `SuspendingClock`: la Mac se dormía a ratos y el reloj normal contaba ese tiempo.
- **No verificado en dispositivo:** todo lo 👤 de la sección 2 de `mvp-plan.md` (SCRUM-273 a 277); la IA real (Debug con llave) no se probó en esta sesión.

Evidencia: rama `SCRUM-14-fase-i`, PR #50, sobre `main` @ `84d4b90`. Terminadas el 2026-11-09 y 2026-11-10.

## SCRUM-301 · Bug (P0): el peso con decimales se ve tal cual al entrenar

- **Prioridad:** P0, porque la app mostraba una carga distinta a la que propone y a la que escribió el usuario ("Peso y reps del usuario son la verdad"). Sin épica.
- **Encontrado** el 2026-11-29 al grabar el video de respaldo de SCRUM-188 en el simulador: 7.5 kg se veía "8 kg".
- **Estado:** PR #51, 2026-11-29. Carril: no toca rutas de `CODEOWNERS`, pero sin épica autorizada no va con auto-merge; lo fusiona Jesús.

**Qué pasaba:**
- `SetInputControl` redondeaba a entero siempre que el paso era de 1 o más, y el paso del peso es 2.5 o 5: 7.5 se veía "8" y 42.5 se veía "43".
- Lo guardado sí era 7.5 o 42.5.
- El teclado usaba `%.1f`: con 41.25 mostraba "41.2", y tocar [−] o [+] con el teclado abierto dejaba el peso en 41.2.
- La unidad salía dos veces ("40 kg" y debajo "kg"), y VoiceOver decía "Peso: 8", sin unidad.

**Qué cambió:**
- `LoadText.value(_:)` en PRDomain: hasta dos decimales, sin ceros de más, con punto y sin separador de miles. Es lo que el teclado lee de vuelta.
- `SetInputControl` lo usa para el número, el teclado y VoiceOver ("Peso: 7.5 kg"). El número grande va sin unidad y la unidad queda una sola vez, abajo.
- Identificadores `workout.weight.value` y `workout.weight.field` para la prueba de UI.
- Una vista previa nueva: 102.25 kg en oscuro con `accessibility3`.

**Criterios:**
- [x] 7.5, 42.5 y 41.25 se ven "7.5", "42.5" y "41.25"; 40 se ve "40" (`LoadTextTests`).
- [x] El ruido de punto flotante no se ve: 7.4999999 es "7.5" y 0.1 + 0.2 es "0.3".
- [x] El teclado lee de vuelta el mismo número que se muestra, así abrirlo no cambia el peso.
- [x] Las repeticiones se siguen viendo enteras.
- [x] Escribir 7.5 en la serie se ve "Peso: 7.5 kg" (paso E2E en `WorkoutRecoveryJourney`, en el smoke).
- **👤 pendiente:** en el iPhone, un peso de 102.25 con letra grande entre [−] y [+], y VoiceOver diciendo el peso con su unidad.

**Fuera de alcance:**
- El paso de 2.5 o 5 lo decide la vista con un 25 fijo (`WorkoutModeView`); va como deuda aparte.
- El reloj ya mostraba 2 decimales.

**Pruebas:**
- **Línea base** (`make test` sobre `025272d`): `✔ Test run with 671 tests in 93 suites passed` + `✔ Test run with 1046 tests in 142 suites passed` + `Executed 151 tests, with 0 failures`.
- **En rojo:** `LoadTextTests` no compilaba sin `LoadText` (`cannot find 'LoadText' in scope`).
- **`make ci`:** `✔ Test run with 678 tests in 94 suites passed` + `✔ Test run with 1046 tests in 142 suites passed`; guard `OK: ninguna prueba se borra, desactiva ni reduce (base 025272d, 1883 → 1890 pruebas).`; builds de iOS y watchOS OK.
- **Warnings nuevos:** ninguno. Siguen los dos de `ProfileView.swift`, que ya estaban en `main`.
- **Smoke** (`make test-ui-smoke`): 7 de 8 OK, incluido el paso nuevo de `WorkoutRecoveryJourney` (escribe 7.5 y ve "Peso: 7.5 kg").
  - `testWatchEnergyShowsOnceAndActivityStaysApart` terminó con SIGTERM: otra sesión corrió `make test-ui-build` a las 22:59 y apagó el simulador compartido a media prueba.
  - Repetido con `make test-ui-journey RECORRIDO="FirstWorkoutJourney"`, sin recompilar: 5 de 5 OK.

Evidencia: rama `SCRUM-301-peso-con-decimales`, PR #51, sobre `main` @ `025272d`. Terminada el 2026-11-29.

## SCRUM-302 · "Por qué tu plan" dice qué quita de verdad una restricción

- **Prioridad y carril:** High (bug de texto, no P0) · sin épica · carril 🟢 verde. Sin auto-merge: no hay epic autorizado, lo fusiona Jesús.
- **Por qué:** grabando el demo (2026-11-29, `main` en `025272d`), con restricción de Rodilla el plan trae Prensa de piernas (5 series, "Ideal para dropset") y Sentadilla con barra.
  - **No es un bug del motor.** La regla de rodilla v1 (`BodyRegionRestrictionRule`, SCRUM-209) sólo quita zancadas y extensiones de pierna, y la prueba de SCRUM-37 (`CatalogClassificationTests.loads`) lo fija. Si quitara también la sentadilla, cuádriceps se quedaría sin ejercicios.
  - **Lo que fallaba eran los textos:** el guion prometía "Mi plan nunca me pone algo que la cargue" y la tarjeta decía "evitamos los movimientos de más riesgo para esa zona", sin decir cuáles.
- **Decisión de Jesús (2026-11-29):** opción A, la regla se queda y los textos dicen la verdad. Siguen abiertas:
  - B, con rodilla quitar también la sentadilla libre y dejar la prensa;
  - C, quitar todo el patrón de sentadilla (cuádriceps sale del plan);
  - D, no recomendar dropset en ejercicios de una zona restringida.

**Qué cambió:**
- `BlockPlanner`: hecho nuevo `avoidedPatterns` con los patrones de las restricciones en vigor, sin repetir y en el orden de `MovementPattern`. No viaja a la IA (`PlanRationaleFacts.userFacingKeys` no cambia).
- `PlanRationalePresenter`: con el hecho, la frase nombra lo que se quita: "Cuidamos tu Rodilla: quitamos zancadas y extensiones de pierna, que es lo que más suele cargar esa zona." Con varias zonas dice "esas zonas". Sin el hecho (plan guardado antes, o restricción sólo por ejercicio) queda la frase anterior.
- `TrainingVocabularyPresenter.movementPatternName`: nombre de cada uno de los 22 patrones, en plural y a media oración. `Localizable.xcstrings`: 24 textos nuevos al final, con inglés.
- `docs/poc/guion-demo.md` §3f: *"Mi plan quita lo que más carga la rodilla: zancadas y extensiones de pierna."*, con la nota de no decir que quita todo. `docs/poc/ambiente-demo.md` dice que la prensa y la sentadilla sí salen.
- `PRUITests/Journeys/ProfileJourney.swift`: el paso de la restricción de codo revisa que "Por qué tu plan" diga "quitamos curls de bíceps y extensiones de tríceps".
- No se sube la versión del generador: un plan guardado conserva su frase hasta que se regenere (al cambiar el perfil o una restricción).

**Criterios:**
- [x] Una restricción en vigor con patrones deja el hecho `avoidedPatterns`, sin repetir y en orden estable; sin restricciones, con todas resueltas o sólo por ejercicio, no hay hecho; una revisión vencida sigue contando (`RestrictionRationaleTests`).
- [x] "Por qué tu plan es así" nombra lo que se quita, en español y en inglés, y con varias zonas dice "esas zonas" (`RestrictionRationaleTests`; paso E2E en `ProfileJourney`).
- [x] Un plan guardado sin el hecho muestra la frase anterior; un valor desconocido no rompe la frase (`savedPlanWithoutFactKeepsOldSentence`).
- [x] Cada patrón tiene nombre en español y en inglés, sin repetirse (`everyPatternHasAName`, `patternNamesAreDistinct`).
- [x] El guion §3f y el ambiente demo dicen lo que el plan de verdad quita.

**Evidencia:**
- **Línea base** (`make test` sobre `025272d`): `✔ Test run with 671 tests in 93 suites passed` + `✔ Test run with 1046 tests in 142 suites passed` + `Executed 151 tests, with 0 failures`.
- **Pruebas primero:** con el vocabulario listo y sin el hecho, 7 de las 12 pruebas nuevas fallaron por lo esperado (no había `avoidedPatterns` ni frase nueva).
- **`make ci`:** `✔ Test run with 671 tests in 93 suites passed` + `✔ Test run with 1058 tests in 143 suites passed` + `Executed 151 tests, with 0 failures`; guard `OK: ninguna prueba se borra, desactiva ni reduce (base 025272d, 1883 → 1895 pruebas).`; builds de iOS y watchOS OK. Warnings nuevos: ninguno (siguen los dos de `ProfileView.swift`).
- **E2E:** `make test-ui-smoke` 8 de 8 OK; `make test-ui-journey RECORRIDO="ProfileJourney PendingPlanJourney SupersetJourney"` 4 de 4 OK, con el paso nuevo de `ProfileJourney` ("quitamos curls de bíceps y extensiones de tríceps"). El simulador quedó apagado en las dos corridas. La carga de la Mac rondaba 150–230.
- **Pendiente aparte (sin tarjeta):** en "¿Por qué este orden?" todos los ejercicios dicen "Trabaja un músculo que priorizas", porque los 8 grupos principales están en prioridad normal y esa prioridad también suma puntos. El orden sale bien; la frase no.

Evidencia: rama `SCRUM-302-textos-restriccion`, PR #52, sobre `main` @ `025272d`. Terminada el 2026-11-29.

## SCRUM-188 · S-01 La fecha fija desplaza el reloj, no lo congela

**Qué pasó:** al grabar el video del demo (2026-11-29, simulador, `main` en `025272d`) con `-PRFakeSignIn -PRFixedDate 2026-11-30`, lanzado un domingo a las 21:15, el descanso tras la primera serie marcó "885:16" en vez de ~1:00. El reloj de la app se congelaba en el mediodía del día fijado, pero la pantalla contaba el descanso con la hora real: 14 h 45 min de diferencia. La duración de un entrenamiento salía en 0. El video se grabó sin fecha fija.

**Qué cambió:**
- `AppClock` (PRCore, nuevo): con `-PRFixedDate` el reloj es el real desplazado días enteros. "Hoy" es el día fijado, la hora es la real y avanza.
  - El desfase depende sólo del día real del arranque: reabrir el mismo día no hace retroceder la hora (guion del demo, 3d "Cerrar y retomar").
  - Se descartó anclar al mediodía en cada arranque: al reabrir, la hora volvería a mediodía y el descanso marcaría más de lo que le queda.
- `AppEnvironment`: un solo reloj para toda la app. Antes había 11 cierres `fixedDate ?? Date()` congelados y otro que avanzaba sólo con la Salud falsa (SCRUM-247).
- `WorkoutModeView`: el descanso se cuenta con `WorkoutSessionCoordinator.now` (nuevo), no con `Date()`, también en el primer cuadro.
- `UITestLaunchOptions.allowsHealthWrites`: con la fecha fija y la Salud de verdad, `health.workouts.enabled` queda apagado. Antes lo evitaba de rebote la duración 0; las fechas desplazadas no deben llegar a la Salud real.
- `RestTimerView`: identificador `workout.restTimer` para la prueba de UI.
- `docs/poc/ambiente-demo.md`: qué cambia con la fecha fija.

**Criterios:**
- [x] Con `-PRFixedDate`, al arrancar "ahora" es el día fijado con la hora real, para un día pasado, futuro o el mismo (`AppClockTests.launchFallsOnTheFixedDayAtTheRealTime`).
- [x] El reloj avanza al paso del real y reabrir el mismo día da el mismo desfase (`advancesWithTheRealClock`, `relaunchSameDayKeepsTheOffset`).
- [x] Con un cambio de horario entre los dos días se conserva la hora local, y una hora que no existe ese día sigue en el día fijado.
- [x] Con la fecha fija, el descanso baja de 60 a 40 s en 20 s reales y la duración del entrenamiento es la real (`restAndDurationAdvanceWithFixedDate`).
- [x] Sin fecha fija, en Release o con una fecha que no existe, el reloj es el real.
- [x] Con la fecha fija no se guarda en la Salud de verdad; con la Salud falsa de las pruebas, sí (`realHealthWritesNeedTheRealDate`).
- [x] E2E: en `WorkoutRecoveryJourney` el descanso empieza en su duración, "+30 s" lo alarga y al reabrir marca lo que de verdad queda.
- **👤 pendiente:** grabar otra vez el video de respaldo con `-PRFixedDate` y revisar el descanso y la duración del resumen.

**Evidencia:**
- **Línea base** (`make test` sobre `025272d`): `✔ Test run with 671 tests in 93 suites passed` + `✔ Test run with 1046 tests in 142 suites passed` + `Executed 151 tests, with 0 failures`.
- **Rojo primero:**
  - `AppClockTests` no compilaba sin `AppClock`, `coordinator.now` ni `allowsHealthWrites`.
  - El paso nuevo de `WorkoutRecoveryJourney`, corrido contra la app de `main`, falló con `El descanso empieza en su duración: 0 s`.
- **`make ci`:** `✔ Test run with 671 tests in 93 suites passed` + `✔ Test run with 1055 tests in 143 suites passed` + `Executed 151 tests, with 0 failures`; guard `OK: ninguna prueba se borra, desactiva ni reduce (base 025272d, 1883 → 1892 pruebas).`; builds de iOS y watchOS OK. Warnings nuevos: ninguno (siguen los dos de `ProfileView.swift`).
- **E2E completa** (`make test-ui`): **15 de 15 OK** en 726 s (`Executed 15 tests, with 0 failures`). Incluye los 3 recorridos del smoke y el paso nuevo de `WorkoutRecoveryJourney`. Todas las pruebas de UI arrancan con `-PRFixedDate`, así que todas corrieron con el reloj nuevo.
- **Riesgos:**
  - Las pruebas de UI ya no corren siempre a mediodía, sino a la hora real. Si una corrida cruza la medianoche real, "hoy" pasa al día siguiente del fijado a mitad de una prueba.
  - El Apple Watch recibe las horas desplazadas del iPhone: con la fecha fija su descanso no cuadra. Sólo pasa en un iPhone real con el reloj; las pruebas de UI no conectan el reloj.

Evidencia: rama `SCRUM-188-fecha-fija-avanza`, PR #53, sobre `main` @ `025272d`. Terminada el 2026-11-29.
