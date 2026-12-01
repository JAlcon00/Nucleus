//
//  AppClock.swift
//  PRCore
//
//  SCRUM-188: el reloj de la app. Sin `-PRFixedDate` es el reloj real. Con la fecha fija
//  (sólo Debug) es el real desplazado días enteros: "hoy" es el día fijado, la hora es la
//  real y avanza al mismo paso. Antes se congelaba en el mediodía del día fijado: el
//  descanso, que la pantalla cuenta segundo a segundo, marcaba cientos de minutos y la
//  duración de un entrenamiento salía en 0.
//
//  El desfase sólo depende del día real del arranque: cerrar y reabrir el mismo día da el
//  mismo, así la hora nunca retrocede al retomar un entrenamiento (guion del demo, 3d). Si
//  la app sigue abierta pasada la medianoche real, "hoy" pasa al día siguiente del fijado,
//  como pasaría con el reloj real.
//

import Foundation

public struct AppClock: Equatable, Sendable {
    /// Segundos que se suman a la hora real; 0 = el reloj real.
    public let offset: TimeInterval

    /// El reloj real, sin desfase.
    public static let real = AppClock(offset: 0)

    private init(offset: TimeInterval) {
        self.offset = offset
    }

    /// El reloj de un arranque. Sin fecha fija (en Release nunca la hay) o con una que no
    /// existe, es el real. Con ella, a la hora del arranque le suma los días de calendario
    /// que hay del día real al fijado, en la zona dada: la hora local se conserva aunque
    /// entre los dos días cambie el horario (nunca 86 400 s por día).
    public init(options: UITestLaunchOptions, launchedAt: Date, timeZone: TimeZone) {
        guard let fixedNoon = options.fixedDate(timeZone: timeZone) else {
            self = .real
            return
        }
        var calendar = Calendar(identifier: .gregorian)
        calendar.timeZone = timeZone
        guard let days = calendar.dateComponents(
            [.day], from: calendar.startOfDay(for: launchedAt), to: calendar.startOfDay(for: fixedNoon)
        ).day,
              let shifted = calendar.date(byAdding: .day, value: days, to: launchedAt) else {
            self = .real
            return
        }
        self.init(offset: shifted.timeIntervalSince(launchedAt))
    }

    /// La hora de la app para una hora real.
    public func now(real: Date) -> Date {
        real.addingTimeInterval(offset)
    }
}
