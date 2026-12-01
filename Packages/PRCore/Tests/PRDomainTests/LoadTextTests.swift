import Testing
@testable import PRDomain

/// SCRUM-301: al entrenar, 7.5 kg se veía "8 kg" y 42.5 kg se veía "43 kg".
/// El peso del usuario es la verdad: se muestra tal cual, sin redondear a entero.
@Suite("Texto de la carga (SCRUM-301)")
struct LoadTextTests {

    @Test("medio kilo no se redondea a entero", arguments: [
        (7.5, "7.5"),
        (42.5, "42.5"),
        (102.5, "102.5"),
    ])
    func halfKilo(value: Double, expected: String) {
        #expect(LoadText.value(value) == expected)
    }

    @Test("con discos de 1.25 se ven los dos decimales", arguments: [
        (41.25, "41.25"),
        (21.25, "21.25"),
        (8.75, "8.75"),
    ])
    func twoDecimals(value: Double, expected: String) {
        #expect(LoadText.value(value) == expected)
    }

    @Test("un peso entero va sin decimales", arguments: [
        (40.0, "40"),
        (0.0, "0"),
        (100.0, "100"),
    ])
    func wholeNumber(value: Double, expected: String) {
        #expect(LoadText.value(value) == expected)
    }

    @Test("el ruido de punto flotante no se ve", arguments: [
        (7.4999999, "7.5"),
        (0.1 + 0.2, "0.3"),
        (41.250000001, "41.25"),
        (39.999999, "40"),
    ])
    func floatingPointNoise(value: Double, expected: String) {
        #expect(LoadText.value(value) == expected)
    }

    @Test("las repeticiones se siguen viendo enteras")
    func reps() {
        #expect(LoadText.value(8) == "8")
        #expect(LoadText.value(12) == "12")
    }

    @Test("punto decimal y sin separador de miles, como lo lee el teclado")
    func machineReadable() {
        #expect(LoadText.value(1250) == "1250")
        #expect(LoadText.value(1250.5) == "1250.5")
    }

    @Test("el teclado lee de vuelta el mismo peso que se muestra", arguments: [
        7.5, 41.25, 42.5, 40, 0, 102.75,
    ])
    func roundTrip(value: Double) throws {
        let parsed = try #require(Double(LoadText.value(value)))
        #expect(parsed == value)
    }
}
