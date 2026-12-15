# ADR-0003 · Veröffentlichung vom Standardbranch

```mermaid
flowchart LR
  pr[Factory im PR] -->|Textartefakt| github[GitHub Actions]
  github -->|workflow_run| trusted[Standardbranch]
  trusted -->|PR-Schreibrecht| comment[Kommentar]
```

Der Auftraggeber hat am 15.12.2026 [T1-F2](../plan/offene-fragen.yaml) mit A entschieden.
Ein separater Lauf vom Standardbranch veröffentlicht das Dossier. Der bisherige
Dossier-Job benötigt kein Schreibrecht mehr. Ein reiner Artefakt-Upload würde
die Aktualisierung im PR nicht erfüllen.

Der Folgelauf hat einen eigenen Status. Er ändert weder Gate noch Freigabe und
ist erst nach Installation auf dem Standardbranch verfügbar. Auch bei einem
roten Gate muss ein vorhandenes Dossier veröffentlicht werden können.
Der Text stammt aus dem PR und ist kein vertrauenswürdiger Freigabenachweis.
Siehe [GitHubs Sicherheitshinweise](https://docs.github.com/en/actions/reference/security/secure-use#mitigating-the-risks-of-untrusted-code-checkout).
