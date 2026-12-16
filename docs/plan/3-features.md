---
ebene: 3
status: ready
---
```mermaid
sequenceDiagram
  participant Job as Veröffentlichung vom Standardbranch
  participant API as GitHub
  Job->>API: Kommentare des PR zweimal abrufen
  API-->>Job: Alle Seiten
  Job->>Job: Abweichende Suchergebnisse, Mehrdeutigkeit und beschädigte Treffer ablehnen
  Job->>API: Offenen internen PR und aktuellen Head prüfen
  API-->>Job: PR-Status und Head
  alt Ungültig oder veraltet
    Job->>Job: Ohne Schreiben stoppen
  else Vorhandene Version höher
    Job->>Job: Erfolgreich überspringen
  else Kein Treffer
    Job->>API: Dossier anlegen
  else Eindeutiger Treffer
    Job->>API: Dossier anhand der ID aktualisieren

  end
```

# T1 · Ein aktuelles Dossier pro PR

Als Reviewer möchte ich das Dossier über einen stabilen Kommentarlink wiederfinden.

- **AK-1** Die erste Zeile von Dossier und Kommentar lautet exakt `<!-- factory-dossier -->`, auch bei Kürzung des Kommentars.
- **AK-2** Nur Kommentare von `github-actions[bot]` mit exakter erster Markerzeile zählen. Nach vollständiger Suche ohne Treffer entsteht genau ein neuer Kommentar. Fremde Marker und Marker im Fließtext bleiben unberührt.
- **AK-3** Ein eindeutiger Treffer auf einer beliebigen Seite wird anhand seiner ID aktualisiert, auch wenn der Bot später etwas anderes kommentiert hat.
- **AK-4** Bei Lese-, Dekodier- oder Schreibfehlern schlägt der Schritt fehl. Es gibt keinen Ersatz-POST. Auch abweichende ID-Folgen oder Dossier-Treffer zwischen den zwei vollständigen Suchen führen zum Fehler ohne Schreiben.
- **AK-5** Bei mehreren Treffern meldet der Schritt die Mehrdeutigkeit und endet mit Fehlerstatus ohne Schreibversuch.
- **AK-6** Nur der getrennte Workflow vom Standardbranch veröffentlicht. Kein PR-Checkout, kein PR-Code, keine zusätzlichen Secrets, kein Ausführen oder Entpacken fremder Dateien. Der Dossier-Job lädt den Kommentar ohne PR-Schreibrecht hoch.
- **AK-7** Nur abgeschlossene PR-Läufe der Factory im selben Repository mit genau einem zugeordneten offenen internen PR und aktuellem Head dürfen schreiben. Die Zuordnung stammt aus GitHub. Bei ungültigem Kontext, veraltetem Head oder ungültigem Artefakt Fehlerstatus ohne Schreibversuch. Erfolg und Fehlschlag des Ursprungslaufs sind zulässig.
- **AK-8** Bei erfolgreichem Schreiben nennen die Logs Methode, PR und Kommentar-ID. Weder Kommentartext noch Token, API-Rohdaten oder fremde Fehlermeldungen gelangen in Logs. Der PR-Kommentar enthält keinen Rohbericht. Der bisherige Auszug bleibt im Dossier. Der Schreib-Token gelangt nicht in Dossier, Kommentar oder Artefakte.
- **AK-9** Der Publisher versieht die Ausgabe mit Laufversion, Run-ID, Head-SHA und Hinweis auf fehlende Freigabewirkung. Eingebettete Links, Erwähnungen, Statusbehauptungen und Markdown bleiben inaktiver Text. Der fertige Kommentar einschließlich vertrauenswürdigem Rahmen hat höchstens 65.536 Zeichen. Eine ältere Laufnummer oder ein älterer Versuch desselben Laufs überschreibt kein neueres Dossier. Nur nach erfolgreicher Prüfung von Kontext, Artefakt, Kommentaren und aktuellem PR überspringt der Schritt ältere Versionen erfolgreich mit bereinigter Meldung zum Grund.
