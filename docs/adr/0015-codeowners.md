# ADR-0015 · Zuständigkeiten aus CODEOWNERS des Zielprojekts

```mermaid
flowchart TD
  choice[Bestätigte Auswahl] -->|Draft| draft[Entwurfs-PR]
  choice -->|Ready for review| ready[Review bereit]
  draft -->|Späterer Wechsel| ready
  owners[CODEOWNERS im Basisbranch] --> paths[Betroffene Pfade]
  paths --> request[GitHub fordert zuständige Code Owner an]
  ready --> request
  request --> review{Gültige menschliche Firmenfreigabe belegt?}
  review -->|Ja| approved[Freigabe für geprüften Head]
  review -->|Nein oder unklar| wait[Freigabe bleibt offen]
```

Am 16.12.2026 vom Auftraggeber entschieden. Siehe [LF-17](../plan/offene-fragen.yaml).

## Entscheidung

Für die geschäftliche Zuständigkeit gelten die vorhandenen CODEOWNERS-Regeln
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

Eine Review-Anfrage belegt keine Zustimmung. Für das Firmenprofil gilt
weiterhin die menschliche Prüfung mit `Geprüft:` zum aktuellen Commit.
Fehlen belastbare Belege für die Zuständigkeit oder die Freigabe, bleibt
der lokale Freigabestatus offen. Änderungen an CODEOWNERS im Auftragsbranch
dürfen die Zuständigkeit für den eigenen PR nicht ändern.

## Offene Präzisierung für mehrere Zuständigkeiten

[LF-26](../plan/offene-fragen.yaml) betrifft nur die lokale Auswertung von
`Geprüft:`. Bis zur Entscheidung bleibt eine teilweise Abdeckung gesperrt.
Die Review- und Merge-Regeln des Zielrepositories bleiben in beiden Fällen
unverändert.
