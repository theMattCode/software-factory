# ADR-0013 · Unterbrochene Aufträge automatisch fortsetzen

> [Current release](0023-skills-only.md) · Resume only the matching run. Reconcile external effects before retrying.
> [ADR-0022](0022-skills-and-helpers.md) supersedes conflicting historical provisions below.

```mermaid
flowchart TD
  start[Auftrags- oder Dienststart nach Kompatibilitätsprüfung] --> lock{Exklusiver Zugriff auf unterbrochenen Lauf?}
  lock -->|Bereits aktiv| skip[Lauf unangetastet lassen]
  lock -->|Ja| inspect[Journal, Nachweise und tatsächlichen Stand abgleichen]
  inspect --> known{Nächster Schritt eindeutig?}
  known -->|Unklar| ask[Anhalten und nachfragen]
  ask -->|Klärung| inspect
  known -->|Freigabe ausstehend| wait[Weiter auf Freigabe warten]
  known -->|Ja| resume[Ersten fehlenden zulässigen Schritt ausführen]
  known -->|Alles erledigt| done[Abschluss festhalten]
```

Am 16.12.2026 vom Auftraggeber entschieden. Siehe [LF-15](../plan/offene-fragen.yaml).

## Entscheidung

Beim nächsten Auftragsstart oder ab Version 0.2 beim ausdrücklichen Dienststart
prüft die Factory nach erfolgreicher Kompatibilitätsprüfung unterbrochene Läufe.
Versionsabfragen, Hilfe und reine Lesezugriffe lösen keine Wiederaufnahme aus.
Fehlgeschlagene, bewusst abgebrochene und abgeschlossene Aufträge bleiben
erhalten und starten nicht von selbst neu.

GitHub-Host und stabile Repository-ID identifizieren das Projekt über mehrere
Klone hinweg. Die [lokale Laufakte](0005-lokale-pruefergebnisse.md) enthält
geschützte, versionierte Dateien und ein Ereignisjournal. Eine Betriebssystemsperre
koordiniert die Vergabe je Projekt. Nur ein Prozess darf denselben Lauf fortsetzen.
Eine frei gewordene Sperre allein beweist weder das Ende aller Unterprozesse
noch die Verfügbarkeit des [Arbeitsorts](0008-arbeitsverzeichnis.md).

## Abgleich

Vor einer Änderung hält die Factory den beabsichtigten Schritt lokal fest,
danach das überprüfte Ergebnis. Bei einer Unterbrechung gleicht sie Journal,
Laufakte, Profil, Arbeitsort, Branch, Basis, Head und die für den Schritt
erforderlichen Nachweise ab. Bei möglichen externen Änderungen prüft sie
zusätzlich den tatsächlichen Stand im Zielrepository.

Nur der erste nachweislich fehlende und zulässige Schritt wird fortgesetzt.
Offene Freigaben bleiben offen. Die [Netzwerkfreigabe](0012-lokale-sandbox.md)
gilt weiterhin nur bei belegter Übereinstimmung aller Bedingungen desselben Laufs.

Bei widersprüchlichen oder unvollständigen Belegen, unklarer Belegung oder
unerwarteten Änderungen hält die Factory an. Sie nennt die Unklarheit im
berechtigten Nutzerkontext und fragt nach. Ohne Antwort bleiben Auftrag und
Arbeitsort geschützt. Nach der Klärung wird erneut geprüft. Die Antwort
ersetzt keinen erforderlichen Nachweis und keine gesonderte Freigabe.

## Beispiel

GitHub hat den Branch angenommen, bevor die Factory das Ergebnis speichern
konnte. Stimmen Ziel und Commit überein, prüft die Factory, ob der passende
PR bereits existiert. Sie übernimmt einen eindeutig zugeordneten PR. Fehlt
er nachweislich, darf sie ihn bei gültiger Autorisierung anlegen. Bei unklarem
GitHub-Status fragt sie nach und wiederholt keinen Schreibzugriff auf Verdacht.
