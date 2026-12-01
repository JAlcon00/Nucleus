# 5 · ¿Vale la pena continuar con el desarrollo?

## Sí, con condiciones medibles.

El mercado de apps de entrenamiento está lleno, pero **la gente sí paga por entrenamiento personalizado con seguimiento**, y en México hay un hueco entre la app barata que sólo registra y el entrenador personal caro. Nucleus está construido para ese hueco: un entrenador que decide con reglas, se adapta al gimnasio real, cuida las lesiones y explica cada decisión.

## Por qué sí

1. **El gasto crece aunque haya mucha oferta.**
   - Las compras dentro de apps de Salud y Fitness llegaron a US$4.5B en 2025 (+13 %), con descargas casi planas (+0.8 %). Los usuarios que ya están pagan más.
   - Ladder pasó a ~150,000 suscriptores de pago a US$29.99/mes.
   - Fitbod llegó a US$20M de ARR siendo rentable.
   - Future tiene más de 100,000 miembros pagando desde US$179/mes por seguimiento humano.
2. **El seguimiento personalizado vale mucho más que el registro.**
   - Un tracker cuesta en México de MXN 59 a 105 al mes (Hevy, Strong).
   - Una app que arma el plan, de MXN 149 a 219 (Gravl, Planfit, Fitbod, Alpha).
   - Un entrenador en línea, de MXN 800 a 1,600 al mes.

   Nucleus puede cobrar como app de plan y ofrecer algo cercano al entrenador.
3. **México está poco atendido en fuerza.**
   - Ninguna app de fuerza está entre las 5 de Salud y Fitness que más ingresan en el país.
   - RP, JuggernautAI, Ladder, Caliber, Boostcamp y Future no están en español; Future ni siquiera está en la App Store de México.
   - Hay 1.1M de clientes sólo en Smart Fit México.
4. **La diferenciación es de seguridad y confianza, justo lo que pide el usuario.**
   - Sólo el 10 % prefiere un entrenamiento hecho por IA a uno guiado por una persona, y el 54 % de quienes quieren empezar fuerza se pierde con consejos contradictorios (Les Mills 2026).
   - Nucleus no se vende como "IA": se vende como un entrenador que explica.
   - Ningún competidor revisado confirma todo esto a la vez:
     - no subir carga con dolor;
     - restricciones que nunca se saltan;
     - funcionar sin internet;
     - IA que no decide;
     - Salud sin duplicar.
5. **El producto ya existe y es sólido.**
   - Los tres puntos del feedback están hechos.
   - De 33 requerimientos funcionales, 28 están completos en `main`, 2 sólo esperan la prueba en dispositivo y 3 son parciales.
   - 1,197 pruebas unitarias y de integración en verde.
   - Costo de operación de US$0 en la etapa 1 (Render Free, Atlas Free).

## Los riesgos

| Riesgo | Dato | Qué hacemos |
|---|---|---|
| Poca conversión a pago | 2.9 % en Salud y Fitness; 1.5 % en apps latinoamericanas | Prueba gratuita con paywall (10.7 % contra 2.1 % del freemium); medirlo desde la beta |
| Poca retención | 30.3 % renueva la primera vez | La retención tiene que venir del valor: el plan mejora con tu historial (RNEG-003) |
| Hevy fija el precio muy abajo | MXN 59/mes con Watch y plan incluido | No competir por precio: competir por seguimiento y seguridad |
| Gravl ya cubre lesiones y el "por qué" | 5.1K calificaciones en México, MXN 149/mes | Diferenciarse en dolor durante la sesión, sin internet y la IA que no decide; probarlo en la validación real |
| **Falta validación real** | La validación de esta entrega es una simulación de uso | Condición 1, abajo |
| Sin cuenta de Apple Developer de pago | No hay TestFlight ni distribución | Pagarla (US$99/año) antes de la beta |

## Condiciones para seguir (y para parar)

Seguir sólo si se cumplen en las próximas 6 semanas:

1. **Validación real.** Al menos 10 usuarios que no sean familiares ni amigos, 3 semanas cada uno, con el [formulario](03-validacion/formulario.md) y la [entrevista grabada](03-validacion/guion-entrevista.md). Éxito si:
   - adherencia ≥ 75 %;
   - ≥ 60 % elige "$50–$99 MXN" o más;
   - NPS > 30.
2. **Gates físicos.** SCRUM-251 (Salud) y SCRUM-261 (Apple Watch) pasados en el iPhone y el reloj.
3. **Backend mínimo.** SCRUM-281 a SCRUM-285, para que la IA funcione fuera de Debug sin llaves en la app.

**Parar o pivotar si:**

- la adherencia real baja de 50 %;
- menos de 30 % pagaría.

En ese caso, el pivote natural es vender el motor como herramienta para entrenadores humanos, que dan el seguimiento mientras Nucleus administra el plan.

## Propuesta de precio para probar

| Plan | Precio | Qué incluye |
|---|---|---|
| Prueba | 14 días gratis | Todo |
| Nucleus | MXN 129/mes o MXN 999/año | Plan, progresión, sustituciones, Apple Watch, Salud y "¿Por qué?" |
| Nucleus + coach *(experimento)* | MXN 399/mes | Lo anterior y una revisión mensual con un entrenador humano |

El plan con coach prueba directamente la hipótesis de esta entrega: **¿la gente paga más por seguimiento?** Si la respuesta es sí, ese plan es el negocio.
