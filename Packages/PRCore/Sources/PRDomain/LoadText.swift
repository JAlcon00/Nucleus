//
//  LoadText.swift
//  PRDomain
//
//  Cómo se escribe un peso para verlo o editarlo en la serie (SCRUM-301).
//

import Foundation

/// El texto de un peso: "40", "42.5", "41.25".
///
/// - Hasta dos decimales, porque los discos más chicos son de 1.25.
/// - Sin ceros de más, y el ruido de punto flotante no se ve (7.4999999 es "7.5").
/// - Con punto y sin separador de miles: es lo que el teclado de la serie lee de vuelta, así
///   abrir el teclado nunca cambia el peso.
///
/// Nunca redondea a entero: el peso que propone la app y el que escribe el usuario se ven tal
/// cual se guardan. Las repeticiones, que son enteras, se ven enteras.
public enum LoadText {
    public static func value(_ value: Double) -> String {
        value.formatted(
            .number
                .precision(.fractionLength(0...2))
                .grouping(.never)
                .locale(Locale(identifier: "en_US_POSIX"))
        )
    }
}
