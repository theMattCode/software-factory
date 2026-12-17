# ADR-0014 · Erste Veröffentlichung nach ausdrücklicher Bestätigung

```mermaid
flowchart TD
  gate{Lokale Prüfung grün?} -->|Nein| stop[Kein Schreibzugriff]
  gate -->|Ja| preview[Veröffentlichung lokal vorlegen]
  preview --> choice{PR-Status wählen}
  choice -->|Draft| consent{Vorschau bestätigen?}
  choice -->|Ready for review| consent
  choice -->|Keine Wahl| stop
  consent -->|Nein oder offen| stop
  consent -->|Ja| verify{Bestätigter Stand noch gültig?}
  verify -->|Nein| blocked[Anhalten und neu prüfen]
  verify -->|Ja| push[Geprüften Branch pushen]
  push --> check{Ziel und Stand erneut bestätigt?}
  check -->|Nein| partial[Teilerfolg melden und anhalten]
  check -->|Ja| create[PR direkt im bestätigten Status anlegen]
```

Am 16.12.2026 vom Auftraggeber entschieden. Siehe [LF-16 und LF-25](../plan/offene-fragen.yaml).

## Entscheidung

Nach erfolgreicher lokaler Prüfung zeigt die Factory dem Nutzer in beiden
Profilen das GitHub-Zielrepository, das verwendete Konto, Auftragsbranch,
Zielbranch und Basis, den Diff, die vollständige Commit-ID sowie den
vorgesehenen PR-Titel und Beschreibungstext. In derselben Vorschau wählt
der Nutzer ausdrücklich **Draft** oder **Ready for review**. Mit einer
Bestätigung autorisiert er den ersten Push und die Anlage genau eines PRs
direkt im gewählten Status. Ohne Auswahl bleibt der Auftrag lokal.

Bei **Draft** bleibt der PR im Entwurf. Die Factory stellt ihn später
nicht automatisch um. Bei **Ready for review** kann GitHub unmittelbar
die [zuständigen Code Owner](0015-codeowners.md) anfordern.

Die Zielwahl beim Start genügt dafür nicht. Ein Skill darf die Entscheidung
nicht selbst treffen. Bei Ablehnung oder ausbleibender Antwort bleiben die
Änderungen lokal. Die Vorschau unterliegt den Empfängergrenzen aus LF-21.

## Gültigkeit und Wiederaufnahme

Vor jedem Schreiben gleicht die Factory die bestätigten Angaben mit dem
aktuellen Stand und den Prüfnachweisen ab. Bei Änderungen hält sie an.
Auch ein Wechsel der Auswahl erfordert eine neue Bestätigung der Vorschau.

Bei der [Wiederaufnahme](0013-wiederaufnahme.md) gilt die Bestätigung nur
für denselben unveränderten Veröffentlichungsvorgang. Fehlt der Nachweis,
bleibt der Schreibzugriff gesperrt. Ist der Push bereits erfolgt, wird nach
eindeutigem Abgleich nur der fehlende Schritt nachgeholt. Bei unklarem
Remote-Stand fragt die Factory nach und weist auf mögliche Teilerfolge hin.
Ein bereits vorhandener PR mit abweichendem Status wird weder automatisch
umgestellt noch ein zweites Mal angelegt.

Die Bestätigung ersetzt weder die menschliche Freigabe im Profil itdesign für den
aktuellen Commit noch eine Merge-Entscheidung. Die Regeln für spätere
[Nacharbeit an bestehenden PRs](0009-review-kommentare.md) bleiben bestehen.
