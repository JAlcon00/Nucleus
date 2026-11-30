//
//  RestrictionRationaleTests.swift
//  PRCoreTests
//
//  SCRUM-302: "Por qué tu plan es así" dice qué quita de verdad una restricción. Con
//  rodilla, la regla v1 (SCRUM-209) quita zancadas y extensiones de pierna, no "todo lo que
//  la carga": el texto lo nombra. El motor deja el hecho `avoidedPatterns` con los patrones
//  de las restricciones en vigor; un plan guardado antes (sin el hecho) conserva la frase
//  anterior. El hecho no viaja a la IA.
//

import Foundation
import Testing
import PRCore
import PRDomain

private let now = Date(timeIntervalSince1970: 1_792_670_400)
private let spanish = Locale(identifier: "es_MX")
private let english = Locale(identifier: "en_US")

private func profile(zones: Set<BodyRegion>) throws -> OnboardingProfile {
    var draft = OnboardingDraft()
    let answers: [(OnboardingStep, OnboardingAnswer)] = [
        (.goal, .goal(.hypertrophy)),
        (.phase, .phase(.maintenance)),
        (.experience, .experience(.intermediate)),
        (.daysPerWeek, .trainingDays([.monday, .tuesday, .thursday, .sunday])),
        (.sessionMinutes, .sessionMinutes(60)),
        (.variety, .variety(.balanced)),
        (.restrictions, .restrictions(RestrictionsAnswer(zones: zones))),
    ]
    for (step, answer) in answers { draft = draft.settingAnswer(answer, for: step) }
    return try OnboardingProfileBuilder(clock: { now }).build(from: draft)
}

private func facts(_ profile: OnboardingProfile) throws -> [DecisionFact] {
    let catalog = try ExerciseCatalogLoader.loadBundled()
    return try TodayPlanBuilder().generate(
        profile: profile, catalog: catalog, planner: TodayPlanBuilder.defaultPlanner(), blockID: TrainingBlockID()
    ).explanation.facts
}

private func avoided(_ facts: [DecisionFact]) -> String? {
    facts.first { $0.key == "avoidedPatterns" }?.value
}

private func lines(_ facts: [DecisionFact], _ locale: Locale = spanish) -> [String] {
    PlanRationalePresenter(locale: locale).lines(facts: facts, emphasis: [], substitutions: [])
}

@Suite("SCRUM-302 · El porqué del plan dice qué quita una restricción")
struct RestrictionRationaleTests {

    // MARK: Hecho del motor

    @Test("Con rodilla, el plan deja el hecho de los patrones que quita")
    func kneeLeavesAvoidedPatterns() throws {
        #expect(avoided(try facts(try profile(zones: [.knee]))) == "lunge, kneeExtension")
    }

    @Test("Con varias zonas, los patrones van sin repetir y en el orden del catálogo de patrones")
    func severalZonesUnionInStableOrder() throws {
        // Cadera y rodilla comparten la zancada.
        #expect(avoided(try facts(try profile(zones: [.hip, .knee]))) == "lunge, kneeExtension")
        #expect(avoided(try facts(try profile(zones: [.knee, .shoulder]))) == "verticalPress, lunge, kneeExtension, shoulderAbduction")
    }

    @Test("Sin restricciones, con todas resueltas o sin patrones, no hay hecho")
    func noFactWithoutPatternsInForce() throws {
        #expect(avoided(try facts(try profile(zones: []))) == nil)

        var resolved = try profile(zones: [])
        resolved.restrictions = [
            TrainingRestriction(bodyRegion: .knee, startDate: now, status: .resolved, forbiddenPatterns: [.lunge]),
        ]
        #expect(avoided(try facts(resolved)) == nil, "Una resuelta ya no limita el plan")

        // Sólo un ejercicio concreto (Perfil › Restricciones): la zona se cuida, sin patrones.
        let catalog = try ExerciseCatalogLoader.loadBundled()
        let legPress = try #require(catalog.exercises.first { $0.aliases.contains("Leg Press") })
        var byID = try profile(zones: [])
        byID.restrictions = [TrainingRestriction(bodyRegion: .knee, startDate: now, forbiddenExerciseIDs: [legPress.id])]
        let onlyID = try facts(byID)
        #expect(avoided(onlyID) == nil)
        #expect(onlyID.contains(DecisionFact(key: "restrictedRegions", value: "knee")))
    }

    @Test("Una revisión vencida sigue aplicando y sigue en el hecho")
    func reviewNeededStillCounts() throws {
        var pending = try profile(zones: [])
        pending.restrictions = [
            TrainingRestriction(bodyRegion: .knee, startDate: now, status: .reviewNeeded, forbiddenPatterns: [.lunge, .kneeExtension]),
        ]
        #expect(avoided(try facts(pending)) == "lunge, kneeExtension")
    }

    @Test("El hecho no viaja a la IA: la lista de hechos para el usuario no cambia")
    func avoidedPatternsStayLocal() {
        #expect(!PlanRationaleFacts.userFacingKeys.contains("avoidedPatterns"))
        #expect(PlanRationaleFacts.userFacing([DecisionFact(key: "avoidedPatterns", value: "lunge")]).isEmpty)
    }

    // MARK: Texto

    @Test("Con rodilla, la explicación nombra lo que se quita (el caso del demo)")
    func kneeSentenceNamesThePatterns() throws {
        let shown = lines(try facts(try profile(zones: [.knee])))
        #expect(shown.contains("Cuidamos tu Rodilla: quitamos zancadas y extensiones de pierna, que es lo que más suele cargar esa zona."))
        #expect(!shown.contains { $0.contains("evitamos los movimientos de más riesgo") })
    }

    @Test("Con varias zonas dice \"esas zonas\"")
    func severalZonesSentence() {
        let facts = [
            DecisionFact(key: "restrictedRegions", value: "shoulder, knee"),
            DecisionFact(key: "avoidedPatterns", value: "verticalPress, lunge, kneeExtension, shoulderAbduction"),
        ]
        #expect(lines(facts).contains(
            "Cuidamos tu Hombro y Rodilla: quitamos press por encima de la cabeza, zancadas, extensiones de pierna y elevaciones laterales, que es lo que más suele cargar esas zonas."
        ))
    }

    @Test("En inglés también dice qué se quita")
    func englishSentence() {
        let one = [DecisionFact(key: "restrictedRegions", value: "knee"), DecisionFact(key: "avoidedPatterns", value: "lunge, kneeExtension")]
        #expect(lines(one, english).contains("We look after your Knee: we leave out lunges and leg extensions, which load that area the most."))
        let two = [DecisionFact(key: "restrictedRegions", value: "hip, knee"), DecisionFact(key: "avoidedPatterns", value: "lunge, kneeExtension")]
        #expect(lines(two, english).contains("We look after your Hip and Knee: we leave out lunges and leg extensions, which load those areas the most."))
    }

    @Test("Un plan guardado antes (sin el hecho) conserva la frase anterior")
    func savedPlanWithoutFactKeepsOldSentence() {
        let old = [DecisionFact(key: "restrictedRegions", value: "knee")]
        #expect(lines(old).contains("Cuidamos tu Rodilla: evitamos los movimientos de más riesgo para esa zona."))
        // Un valor que no es un patrón conocido no se muestra ni rompe la frase.
        let unknown = old + [DecisionFact(key: "avoidedPatterns", value: "patronQueNoExiste")]
        #expect(lines(unknown).contains("Cuidamos tu Rodilla: evitamos los movimientos de más riesgo para esa zona."))
        let mixed = old + [DecisionFact(key: "avoidedPatterns", value: "patronQueNoExiste, lunge")]
        #expect(lines(mixed).contains("Cuidamos tu Rodilla: quitamos zancadas, que es lo que más suele cargar esa zona."))
    }

    @Test("Sin zona en los hechos, los patrones solos no inventan una frase")
    func patternsWithoutRegionSayNothing() {
        let shown = lines([DecisionFact(key: "avoidedPatterns", value: "lunge")])
        #expect(!shown.contains { $0.contains("Cuidamos") || $0.contains("zancadas") })
    }

    // MARK: Vocabulario

    @Test("Cada patrón de movimiento tiene nombre en español y en inglés", arguments: MovementPattern.allCases)
    func everyPatternHasAName(pattern: MovementPattern) {
        let es = TrainingVocabularyPresenter(locale: spanish).movementPatternName(pattern)
        let en = TrainingVocabularyPresenter(locale: english).movementPatternName(pattern)
        #expect(!es.isEmpty)
        #expect(es != pattern.rawValue, "Nunca el identificador interno")
        #expect(en != es, "\(pattern): falta la traducción al inglés")
    }

    @Test("Ningún nombre de patrón se repite")
    func patternNamesAreDistinct() {
        for locale in [spanish, english] {
            let vocabulary = TrainingVocabularyPresenter(locale: locale)
            let names = MovementPattern.allCases.map(vocabulary.movementPatternName)
            #expect(Set(names).count == names.count, "\(locale.identifier): \(names)")
        }
    }
}
