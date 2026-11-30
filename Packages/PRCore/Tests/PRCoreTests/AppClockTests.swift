//
//  AppClockTests.swift
//  PRCoreTests
//
//  SCRUM-188: con `-PRFixedDate` el reloj de la app ya no se congela en el mediodía del día
//  fijado. "Hoy" es ese día, la hora es la real y avanza con ella: el descanso cuenta hacia
//  atrás y la duración del entrenamiento sale real. Cerrar y reabrir el mismo día da el mismo
//  desfase, así la hora nunca retrocede al retomar (guion del demo, paso 3d).
//

import Foundation
import Testing
import PRCore
import PRDomain

/// Reloj real controlable.
private final class RealClock: @unchecked Sendable {
    private let lock = NSLock()
    private var current: Date
    init(_ start: Date) { current = start }
    var now: Date { lock.withLock { current } }
    func advance(_ seconds: TimeInterval) { lock.withLock { current = current.addingTimeInterval(seconds) } }
}

private func zone(_ identifier: String) throws -> TimeZone {
    try #require(TimeZone(identifier: identifier))
}

private func calendar(in timeZone: TimeZone) -> Calendar {
    var calendar = Calendar(identifier: .gregorian)
    calendar.timeZone = timeZone
    return calendar
}

/// Un instante a partir de la fecha y hora locales en la zona dada.
private func local(
    _ year: Int, _ month: Int, _ day: Int, _ hour: Int, _ minute: Int, in timeZone: TimeZone
) throws -> Date {
    try #require(calendar(in: timeZone).date(from: DateComponents(
        year: year, month: month, day: day, hour: hour, minute: minute
    )))
}

private func options(fixedDate: String, isDebugBuild: Bool = true) -> UITestLaunchOptions {
    UITestLaunchOptions.resolve(arguments: ["PR", "-PRFixedDate", fixedDate], isDebugBuild: isDebugBuild)
}

@Suite("SCRUM-188 · La fecha fija desplaza el reloj, no lo congela")
struct AppClockTests {

    @Test("Sin fecha fija, o en Release, es el reloj real")
    func withoutFixedDateIsTheRealClock() throws {
        let mexico = try zone("America/Mexico_City")
        let launchedAt = try local(2026, 11, 29, 21, 15, in: mexico)
        #expect(AppClock(options: .none, launchedAt: launchedAt, timeZone: mexico) == .real)
        #expect(AppClock(options: options(fixedDate: "2026-11-30", isDebugBuild: false), launchedAt: launchedAt, timeZone: mexico) == .real)
        #expect(AppClock.real.now(real: launchedAt) == launchedAt)
    }

    @Test("Una fecha que no existe deja el reloj real")
    func invalidFixedDateIsTheRealClock() throws {
        let mexico = try zone("America/Mexico_City")
        let launchedAt = try local(2026, 11, 29, 21, 15, in: mexico)
        #expect(AppClock(options: options(fixedDate: "2026-02-30"), launchedAt: launchedAt, timeZone: mexico) == .real)
    }

    @Test("Al arrancar, \"ahora\" es el día fijado con la hora real", arguments: [
        "2026-11-30",   // mañana: el caso del video del demo (domingo 21:15 → lunes)
        "2026-10-19",   // en el pasado: el lunes de las pruebas de UI
        "2026-11-29",   // el mismo día: sin desfase
    ])
    func launchFallsOnTheFixedDayAtTheRealTime(fixedDate: String) throws {
        let mexico = try zone("America/Mexico_City")
        let launchedAt = try local(2026, 11, 29, 21, 15, in: mexico)
        let clock = AppClock(options: options(fixedDate: fixedDate), launchedAt: launchedAt, timeZone: mexico)
        let parts = fixedDate.split(separator: "-").compactMap { Int($0) }
        #expect(calendar(in: mexico).dateComponents([.year, .month, .day, .hour, .minute], from: clock.now(real: launchedAt))
            == DateComponents(year: parts[0], month: parts[1], day: parts[2], hour: 21, minute: 15))
    }

    @Test("Avanza al mismo paso que el reloj real")
    func advancesWithTheRealClock() throws {
        let mexico = try zone("America/Mexico_City")
        let launchedAt = try local(2026, 11, 29, 21, 15, in: mexico)
        let clock = AppClock(options: options(fixedDate: "2026-11-30"), launchedAt: launchedAt, timeZone: mexico)
        let atLaunch = clock.now(real: launchedAt)
        #expect(clock.now(real: launchedAt.addingTimeInterval(60)).timeIntervalSince(atLaunch) == 60)
        #expect(clock.now(real: launchedAt.addingTimeInterval(3_600)).timeIntervalSince(atLaunch) == 3_600)
    }

    @Test("Reabrir el mismo día da el mismo desfase: la hora no retrocede")
    func relaunchSameDayKeepsTheOffset() throws {
        let mexico = try zone("America/Mexico_City")
        let first = AppClock(options: options(fixedDate: "2026-10-26"), launchedAt: try local(2026, 11, 29, 9, 0, in: mexico), timeZone: mexico)
        let reopened = AppClock(options: options(fixedDate: "2026-10-26"), launchedAt: try local(2026, 11, 29, 21, 40, in: mexico), timeZone: mexico)
        #expect(first == reopened)
    }

    @Test("Con cambio de horario entre los dos días, se conserva la hora local")
    func keepsTheLocalTimeAcrossDaylightSaving() throws {
        let newYork = try zone("America/New_York")
        // 29 de noviembre: horario de invierno. 1 de julio: horario de verano.
        let launchedAt = try local(2026, 11, 29, 12, 0, in: newYork)
        let clock = AppClock(options: options(fixedDate: "2026-07-01"), launchedAt: launchedAt, timeZone: newYork)
        #expect(calendar(in: newYork).dateComponents([.year, .month, .day, .hour, .minute], from: clock.now(real: launchedAt))
            == DateComponents(year: 2026, month: 7, day: 1, hour: 12, minute: 0))
    }

    @Test("Si la hora real no existe el día fijado (adelanto de horario), sigue siendo ese día")
    func nonexistentLocalTimeStaysOnTheFixedDay() throws {
        let newYork = try zone("America/New_York")
        // El 8 de marzo de 2026 las 2:30 no existen en Nueva York (de 2:00 se pasa a 3:00).
        let launchedAt = try local(2026, 11, 29, 2, 30, in: newYork)
        let clock = AppClock(options: options(fixedDate: "2026-03-08"), launchedAt: launchedAt, timeZone: newYork)
        #expect(calendar(in: newYork).dateComponents([.year, .month, .day], from: clock.now(real: launchedAt))
            == DateComponents(year: 2026, month: 3, day: 8))
    }

    @Test("Con la fecha fija, el descanso cuenta hacia atrás y la duración del entrenamiento es real")
    @MainActor
    func restAndDurationAdvanceWithFixedDate() throws {
        let mexico = try zone("America/Mexico_City")
        let real = RealClock(try local(2026, 11, 29, 21, 15, in: mexico))
        let appClock = AppClock(options: options(fixedDate: "2026-11-30"), launchedAt: real.now, timeZone: mexico)
        let prescription = try SetPrescription(
            targetRepRange: 8...10, targetLoad: 60, loadUnit: .kilograms, restSeconds: 60...90, isWarmup: false
        )
        let exercise = ExerciseID()
        let template = SessionTemplate(
            title: "Press banca",
            plannedSets: (0..<3).map { _ in PlannedSet(exerciseID: exercise, prescription: prescription) }
        )
        let coordinator = WorkoutSessionCoordinator(template: template, clock: { appClock.now(real: real.now) })
        _ = coordinator.start()
        _ = try coordinator.completeCurrentSet()

        // El descanso empieza en 60 s y baja con el reloj real: nunca "885:16".
        guard case .resting(_, let rest) = coordinator.phase else {
            Issue.record("Tras una serie de trabajo debe tocar descanso; fase: \(coordinator.phase)")
            return
        }
        #expect(rest.remaining(at: coordinator.now) == 60)
        real.advance(20)
        #expect(coordinator.currentRest.remaining(at: coordinator.now) == 40)
        real.advance(40)
        #expect(coordinator.currentRest.remaining(at: coordinator.now) == 0)

        // La duración cuenta el tiempo real que pasó, en el día fijado.
        real.advance(240)
        guard case .finished(let summary) = try coordinator.complete() else {
            Issue.record("Completar debe dar el resumen")
            return
        }
        #expect(summary.durationSeconds == 300)
        let session = try coordinator.snapshot().session
        #expect(calendar(in: mexico).dateComponents([.year, .month, .day], from: session.startedAt)
            == DateComponents(year: 2026, month: 11, day: 30))
    }

    @Test("Con la fecha fija, nunca se escribe en la Salud de verdad; con la Salud falsa sí")
    func realHealthWritesNeedTheRealDate() {
        #expect(UITestLaunchOptions.none.allowsHealthWrites)
        #expect(options(fixedDate: "2026-10-19").allowsHealthWrites == false)
        let fake = UITestLaunchOptions.resolve(
            arguments: ["PR", "-PRUITestReset", "-PRFixedDate", "2026-10-19", "-PRUITestFakeHealth", "granted"],
            isDebugBuild: true
        )
        #expect(fake.allowsHealthWrites)
    }
}
