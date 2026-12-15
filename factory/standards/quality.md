# Standard: Qualitäts-Review

| ID | Regel |
|---|---|
| Q1 | Jedes Akzeptanzkriterium (`AK-<n>`) der betroffenen Features ist erfüllt und durch mindestens einen Test belegt. |
| Q2 | Tests stammen aus dem Testplan (Ebene 4). Tests, die nachträglich an den Code angepasst wurden, statt das Kriterium zu prüfen, sind ein Befund. |
| Q3 | Testgüte: Fehler- und Randfälle sind getestet; Tests würden bei falschem Verhalten wirklich fehlschlagen. |
| Q4 | Lesbarkeit: verständliche Namen, keine überlangen Funktionen, keine unnötige Komplexität. |
| Q5 | Kein toter, auskommentierter oder doppelter Code. |
| Q6 | Doku und Schaubilder sind aktualisiert, wo sich Verhalten ändert. |
| Q7 | Fehlermeldungen sind für Betrieb und Nutzer verständlich. |

Im Plan-Review (Stufe `plan`) prüfst du: Sind die Akzeptanzkriterien eindeutig und testbar? Deckt der Testplan (Ebene 4) alle Kriterien ab, auch Fehlerfälle?
