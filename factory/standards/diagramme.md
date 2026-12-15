# Standard: Schaubild zuerst

- Jedes Planungsartefakt beginnt mit einem Mermaid-Diagramm. Text ergänzt nur Begründungen und Entscheidungen.
- Diagramme sind Code: versioniert, im Pull Request reviewt, nie als Bild-Datei ohne Quelle.
- Bevorzugt `flowchart`, weil das Dossier dafür einen farbigen Vorher/Nachher-Diff erzeugt. Für andere Typen zeigt es Vorher und Nachher nebeneinander.
- Stabile Knoten-IDs verwenden (`api`, `db`), damit der Diff Änderungen korrekt erkennt. Umbenennen nur über das Label.
- Im Refinement werden Optionen als nebeneinanderliegende Skizzen vorgelegt.

Diff-Farben im Dossier: grün = neu, gelb = geändert, rot gestrichelt = entfernt.
