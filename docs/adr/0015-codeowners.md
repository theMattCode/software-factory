# ADR-0015 · Zuständigkeiten aus CODEOWNERS des Zielprojekts

```mermaid
flowchart TD
  choice[Bestätigte Auswahl] -->|Draft| draft[Entwurfs-PR]
  choice -->|Ready for review| ready[Review bereit]
  draft -->|Späterer Wechsel| ready
  ready -->|Zurück zum Entwurf| draft
  owners[CODEOWNERS im Basisbranch] --> paths[Betroffene Pfade]
  ready --> request[GitHub fordert zuständige Code Owner an]
  paths --> request
  paths --> review{Gültige menschliche Freigabe im Profil itdesign für aktuellen Head belegt?}
  evidence[Reviews zum offenen PR in beiden Zuständen] --> review
  review -->|Ja| approved[Lokale Freigabe im Profil itdesign für geprüften Head]
  ready --> rules[GitHub prüft die bestehenden Merge-Regeln]
  review -->|Nein oder unklar| wait[Freigabe bleibt offen]
```

Am 16.12.2026 vom Auftraggeber entschieden. Siehe [LF-17](../plan/offene-fragen.yaml).

## Entscheidung

Für die Zuständigkeit im Profil `itdesign` gelten die vorhandenen CODEOWNERS-Regeln
des Zielrepositorys für die geänderten Pfade im Basisbranch. Die Factory
pflegt dafür weder eine eigene Personenliste noch eine zusätzliche Teamzuordnung.
Sie ändert keine CODEOWNERS-Dateien oder GitHub-Regeln und versendet keine
doppelten Review-Anfragen.

## Folgen für Entwürfe und Freigabe

[GitHub fordert zuständige Code Owner bei Entwürfen erst beim Wechsel zu
„Ready for review“ an](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners#about-code-owners).
Bei [direkter Veröffentlichung als Ready for review](0014-veroeffentlichung.md)
entfällt dieser Wechsel und GitHub fordert die zuständigen Code Owner bereits
bei der PR-Anlage an. Die Pflicht zur Zustimmung
vor einem GitHub-Merge hängt von den bestehenden Regeln des Zielprojekts ab.

Die Factory liest Statuswechsel auf GitHub beim nächsten Abgleich ein.
In beiden Richtungen prüft sie die lokale Freigabe am aktuellen Head erneut.
Ein reiner Statuswechsel lässt einen weiterhin gültigen Nachweis bestehen,
auch im Entwurf. Eine Review-Anfrage belegt keine Zustimmung. Für das Profil `itdesign` gilt
weiterhin die menschliche Prüfung mit `Geprüft:` zum aktuellen Commit.
Fehlen belastbare Belege für die Zuständigkeit oder die Freigabe, bleibt
der lokale Freigabestatus offen. Änderungen an CODEOWNERS im Auftragsbranch
dürfen die Zuständigkeit für den eigenen PR nicht ändern.

## Mehrere Zuständigkeiten

Am 17.12.2026 mit [LF-26](../plan/offene-fragen.yaml) entschieden.
Für den gesamten PR genügt lokal ein gültiges `APPROVED` mit der
vorgeschriebenen Zeile `Geprüft:` zum aktuellen Head. Die Person muss
nachweislich für mindestens einen geänderten Pfad zuständig sein. Die
Factory verlangt keinen weiteren Marker pro Datei, Team oder Bereich.
Offene Änderungsforderungen Berechtigter bleiben eine Sperre.

Ändert ein PR beispielsweise Frontend und Backend, kann das gültige Review
eines Frontend-Code-Owners die lokale Prüfung erfüllen. Verlangt das Zielrepo
zusätzlich die Zustimmung des Backend-Teams, bleibt diese Anforderung auf
GitHub bestehen. Die Factory weist lokale Freigabe für itdesign und GitHub-Status
getrennt aus. Sie leitet aus dem lokalen Ergebnis keine Merge-Erlaubnis ab.
