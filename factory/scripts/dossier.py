"""Erzeugt das Review-Dossier: Schaubild zuerst, Vorher/Nachher je Artefakt, Code-Diff zuletzt."""
from __future__ import annotations

import argparse
import json
import shlex
import shutil
import subprocess
import tempfile
from pathlib import Path

import yaml

from common import SEVERITIES, active_profile, git, load_config, load_results, match_any
from mermaid_diff import diff_markdown

MARKER = "<!-- factory-dossier -->"
TRUNCATED = "\n\n_… gekürzt. Vollständiges Dossier im Workflow-Artefakt `dossier`._\n"
ICON = {"pass": "✅", "fail": "❌", "missing": "⚠️"}
SEV_ICON = {"blocker": "🛑", "major": "🟠", "minor": "🔹"}
LEVEL_NAME = {"scope": "Ebene 1 · Ziel und Scope", "architektur": "Ebene 2 · Architektur",
              "features": "Ebene 3 · Features", "tests": "Ebene 4 · Tests", "tasks": "Ebene 5 · Tasks"}


class GitSource:
    def __init__(self, base: str, head: str):
        self.base, self.head = base, head

    def changed(self) -> list[str]:
        out = git("diff", "--name-only", f"{self.base}...{self.head}")
        return [l for l in out.splitlines() if l.strip()]

    def read(self, path: str, side: str) -> str | None:
        ref = self.base if side == "old" else self.head
        out = subprocess.run(["git", "show", f"{ref}:{path}"], capture_output=True, text=True)
        return out.stdout if out.returncode == 0 else None

    def stat(self) -> str:
        return git("diff", "--stat", f"{self.base}...{self.head}")


class DirSource:
    def __init__(self, old: str, new: str):
        self.old, self.new = Path(old), Path(new)

    def _files(self, root: Path) -> set[str]:
        return {str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()} if root.exists() else set()

    def changed(self) -> list[str]:
        files = self._files(self.old) | self._files(self.new)
        return sorted(f for f in files if self.read(f, "old") != self.read(f, "new"))

    def read(self, path: str, side: str) -> str | None:
        p = (self.old if side == "old" else self.new) / path
        return p.read_text(encoding="utf-8") if p.exists() else None

    def stat(self) -> str:
        return "\n".join(f" {f}" for f in self.changed())


def section_ampel(results: dict, reviewers: list[str], gate: dict, risk: dict, checks_ok: bool) -> list[str]:
    lines = ["## Ampel", "", "| Station | Ergebnis | Blocker | Major | Minor |", "|---|---|---|---|---|"]
    lines.append(f"| Deterministische Checks | {ICON['pass' if checks_ok else 'fail']} | | | |")
    names = {"architecture": "Architektur-Review", "security": "Security-Review", "quality": "Qualitäts-Review"}
    for r in reviewers:
        res = results.get(r)
        if not res:
            lines.append(f"| {names.get(r, r)} | {ICON['missing']} fehlt | | | |")
            continue
        counts = {s: sum(1 for f in res["findings"] if f["severity"] == s) for s in SEVERITIES}
        mark = ICON[res["verdict"]] + (" ungültig" if res.get("invalid") else "")
        lines.append(f"| {names.get(r, r)} | {mark} | {counts['blocker']} | {counts['major']} | {counts['minor']} |")
    status = gate.get("status", "fail")
    lines += ["", f"**Maschinelles Gate:** {ICON[status]} {status.upper()}"]
    if risk:
        human = "**Pflicht**" if risk.get("human_review") else "aus"
        lines.append(f"**Prüftiefe:** {risk.get('depth', '?')} · **Risiko-Tags:** {', '.join(risk.get('tags', [])) or '–'}"
                     f" · **Menschliche Freigabe:** {human}")
    for p in gate.get("problems", []):
        lines.append(f"- ⚠️ {p}")
    return lines + [""]


def section_vorher_nachher(source, cfg: dict, full: bool) -> list[str]:
    lines = ["## Vorher / Nachher", ""]
    changed = source.changed()
    any_output = False
    for d in cfg.get("differs", []):
        files = [f for f in changed if match_any(f, d["paths"])]
        if not files:
            continue
        if d.get("builtin") == "mermaid":
            for f in files:
                diffs = diff_markdown(source.read(f, "old"), source.read(f, "new"))
                for item in diffs:
                    any_output = True
                    if item["mode"] == "diff":
                        s = item["stats"]
                        lines += [f"### {d['name']}: `{f}` (Diagramm {item['index'] + 1})",
                                  f"Neu: {s['neu']} · Geändert: {s['geaendert']} · Entfernt: {s['entfernt']}", "",
                                  "```mermaid", item["diagram"], "```", ""]
                    else:
                        lines += [f"### {d['name']}: `{f}` (Diagramm {item['index'] + 1})", "",
                                  "**Vorher**", "", "```mermaid", item["old"] or "flowchart LR\n  leer[nicht vorhanden]",
                                  "```", "", "**Nachher**", "", "```mermaid",
                                  item["new"] or "flowchart LR\n  leer[entfernt]", "```", ""]
        elif full and d.get("command"):
            for f in files:
                any_output = True
                lines += [f"### {d['name']}: `{f}`", "", run_external(d["command"], source, f), ""]
        elif full and d.get("note"):
            any_output = True
            lines += [f"### {d['name']}", "", f"Geänderte Dateien: {', '.join(f'`{x}`' for x in files)}", "",
                      f"Hinweis: {d['note']}", ""]
    if not any_output:
        lines += ["Keine Änderungen an Artefakten mit Vorher/Nachher-Darstellung.", ""]
    return lines


def run_external(command: str, source, path: str) -> str:
    tool = shlex.split(command)[0]
    if not shutil.which(tool):
        return f"_Werkzeug `{tool}` ist nicht installiert. Diff für diese Artefaktart übersprungen._"
    with tempfile.TemporaryDirectory() as tmp:
        old_p, new_p = Path(tmp) / "old", Path(tmp) / "new"
        old_p.write_text(source.read(path, "old") or "", encoding="utf-8")
        new_p.write_text(source.read(path, "new") or "", encoding="utf-8")
        cmd = command.format(old=shlex.quote(str(old_p)), new=shlex.quote(str(new_p)))
        res = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=120)
        return (res.stdout or res.stderr or "(keine Ausgabe)")[:10_000]


def section_findings(results: dict, accepted_ids: set[str] | None = None) -> list[str]:
    accepted_ids = accepted_ids or set()
    all_f = [{**f, "reviewer": r} for r, res in results.items() for f in res.get("findings", [])]
    all_f.sort(key=lambda f: SEVERITIES.index(f["severity"]))
    lines = ["## Befunde", ""]
    if not all_f:
        return lines + ["Keine Befunde.", ""]
    lines += ["| | ID | Reviewer | Regel | Stelle | Befund |", "|---|---|---|---|---|---|"]
    for f in all_f:
        where = f"`{f.get('file', '')}:{f.get('line', '')}`" if f.get("file") else "–"
        title = f["title"] + (" _(akzeptiert)_" if f["id"] in accepted_ids else "")
        lines.append(f"| {SEV_ICON[f['severity']]} {f['severity']} | {f['id']} | {f['reviewer']} | {f['rule']} | {where} | {title} |")
    lines += ["", "<details><summary>Belege und Empfehlungen</summary>", ""]
    for f in all_f:
        lines += [f"**{f['id']}** – {f['title']}", f"- Beleg: {f['evidence']}"]
        if f.get("recommendation"):
            lines.append(f"- Empfehlung: {f['recommendation']}")
        lines.append("")
    return lines + ["</details>", ""]


def section_plan_feedback(results: dict) -> list[str]:
    back = [{**f, "reviewer": r} for r, res in results.items() for f in res.get("findings", [])
            if f.get("plan_level") in LEVEL_NAME]
    if not back:
        return []
    lines = ["## Zurück an die Planung", "", "Diese Befunde haben ihre Ursache im Plan. Erst den Plan korrigieren, dann den Code.", ""]
    for level, name in LEVEL_NAME.items():
        items = [f for f in back if f["plan_level"] == level]
        if items:
            lines.append(f"- **{name}:** " + "; ".join(f"{f['id']} ({f['title']})" for f in items))
    return lines + [""]


def section_open_questions(source) -> list[str]:
    text = source.read("docs/plan/offene-fragen.yaml", "new")
    if not text:
        return []
    data = yaml.safe_load(text) or {}
    open_q = [q for q in data.get("fragen") or [] if q.get("status", "offen") == "offen"]
    if not open_q:
        return []
    lines = ["## Offene Fragen (Refinement)", ""]
    for q in open_q:
        flag = " 🛑 kritisch" if q.get("kritisch") else ""
        lines.append(f"**{q.get('id')}** ({q.get('ebene')}, Runde {q.get('runde', 1)}){flag}: {q.get('frage')}")
        for o in q.get("optionen") or []:
            lines.append(f"- {o}")
        lines.append("")
    return lines


def section_scope(results: dict) -> list[str]:
    lines = ["## Prüfumfang je Reviewer", "", "Auch ein grünes Ergebnis muss begründen, was geprüft wurde.", ""]
    for r, res in results.items():
        lines.append(f"**{r}** ({res.get('engine') or 'unbekannt'}):")
        lines += [f"- {s}" for s in res.get("checked_scope", [])]
        lines.append("")
    return lines


def section_accepted(gate: dict) -> list[str]:
    if not gate.get("accepted"):
        return []
    lines = ["## Akzeptierte Risiken", ""]
    for a in gate["accepted"]:
        acc = a["acceptance"]
        lines.append(f"- **{a['id']}** ({a['severity']}): {acc['begruendung']} – akzeptiert von {acc['akzeptiert_von']}"
                     + (f", gültig bis {acc['gueltig_bis']}" if acc.get("gueltig_bis") else ""))
    return lines + [""]


def section_approval(profile: dict) -> list[str]:
    marker = profile.get("approval_marker", "Geprüft:")
    return ["## Deine Freigabe", "",
            "1. Kurz selbst in den Code-Diff schauen, **bevor** du die Befunde liest.",
            "2. Schaubilder und Befunde oben prüfen.",
            f"3. Pull Request mit **Approve** freigeben. Der Kommentar braucht eine Zeile `{marker} …` "
            "mit dem, was du geprüft hast. Ohne diese Zeile zählt die Freigabe nicht.", ""]


def build(source, results: dict, gate: dict, risk: dict, cfg: dict, profile: dict,
          checks_ok: bool = True, checks_report: str = "") -> tuple[str, str]:
    full = profile.get("dossier") == "full"
    out = [MARKER, f"# Review-Dossier · Profil `{profile['name']}` · Stufe `{risk.get('stage', '?')}`", ""]
    out += section_ampel(results, cfg["reviewers"], gate, risk, checks_ok)
    out += section_vorher_nachher(source, cfg, full)
    out += section_findings(results, {a["id"] for a in gate.get("accepted", [])})
    out += section_plan_feedback(results)
    out += section_open_questions(source)
    out += section_accepted(gate)
    if full:
        out += section_scope(results)
    if risk.get("human_review"):
        out += section_approval(profile)
    report = []
    if checks_report:
        report = ["<details><summary>Bericht der deterministischen Checks</summary>", "", checks_report[:15_000], "",
                "</details>", ""]
    diff = ["<details><summary>Code-Diff (Übersicht)</summary>", "", "```", source.stat().rstrip(), "```", "",
            "</details>", ""]
    return "\n".join(out + report + diff), "\n".join(out + diff)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True)
    ap.add_argument("--gate", required=True)
    ap.add_argument("--risk", required=True)
    ap.add_argument("--profile")
    ap.add_argument("--base")
    ap.add_argument("--head", default="HEAD")
    ap.add_argument("--old-dir")
    ap.add_argument("--new-dir")
    ap.add_argument("--checks-status", default="success")
    ap.add_argument("--checks-report")
    ap.add_argument("--max-chars", type=int, default=60_000)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    cfg = load_config()
    prof = active_profile(cfg, args.profile)
    source = DirSource(args.old_dir, args.new_dir) if args.old_dir else GitSource(args.base, args.head)
    load = lambda p: json.loads(Path(p).read_text(encoding="utf-8")) if p and Path(p).exists() else {}
    report = Path(args.checks_report).read_text(encoding="utf-8") if args.checks_report and Path(args.checks_report).exists() else ""

    limit = min(args.max_chars, 60_000)
    if limit < len(MARKER) + len(TRUNCATED):
        ap.error("--max-chars zu klein für Marker und Kürzungshinweis")
    text, comment = build(source, load_results(args.results), load(args.gate), load(args.risk), cfg, prof,
                          args.checks_status == "success", report)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(text, encoding="utf-8")
    if len(comment) > limit:
        comment = comment[:limit - len(TRUNCATED)] + TRUNCATED
    Path(args.out).with_name("dossier-kommentar.md").write_text(comment, encoding="utf-8")
    print(f"Dossier geschrieben: {args.out} ({len(text)} Zeichen)")


if __name__ == "__main__":
    main()
