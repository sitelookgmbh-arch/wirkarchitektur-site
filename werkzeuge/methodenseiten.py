#!/usr/bin/env python3
"""Methodenseiten fuer wirkarchitektur.de aus zfdw-ki-leitplanken erzeugen und pruefen.

Kein Build-Schritt der Seite: Das Skript schreibt statisches HTML, das wie jede andere
Datei committet wird. Ausgeliefert wird weiter nur, was im Repo liegt.

Die Seiten sind Einstiege, keine Kopien. Uebernommen werden nur die Teile, die in jeder
Methode dieselbe Form haben — Frage, wichtigster Satz, Kurzfassung, erster Absatz des
Problems, Pruefliste, Abschnittsliste. Der Volltext bleibt im Repo, eine Regel steht an
genau einer Stelle.

Dazu kommt je Methode der Abschnitt „Was die Forschung dazu zeigt“ aus werkzeuge/belege.json
(fremde Belege mit Grenze und Fundstelle, Sprint 03 B1); er steht nicht im Methoden-Repo.

Aufruf:
  werkzeuge/methodenseiten.py [PFAD-ZUM-REPO]            Seiten + Sitemap-Block schreiben
  werkzeuge/methodenseiten.py --pruefen [PFAD-ZUM-REPO]  Exit 1, wenn eine Seite nicht
                                                         mehr zum Repo passt (Drift)

PFAD-ZUM-REPO: lokaler Checkout von zfdw-ki-leitplanken, Standard ../zfdw-ki-leitplanken.
Nur Standardbibliothek.
"""
import html
import json
import pathlib
import re
import subprocess
import sys

SITE = pathlib.Path(__file__).resolve().parent.parent
BASIS = "https://wirkarchitektur.de"
GITHUB = "https://github.com/sitelookgmbh-arch/zfdw-ki-leitplanken/blob/main/"
SITEMAP_START = "  <!-- methode:start (erzeugt von werkzeuge/methodenseiten.py) -->"
SITEMAP_ENDE = "  <!-- methode:end -->"
# Cache-Kennung von styles.css (siehe _headers): bei jeder Aenderung am Stylesheet hier und in
# den handgeschriebenen Seiten mitziehen.
CSS_STAND = "2026-12-13"
# Titel bis 60 Zeichen; laengere verlieren den Zusatz, nie den Methodennamen. Reicht das nicht,
# entfaellt der Untertitel nach dem ersten Doppelpunkt (Methode 13).
TITEL_MAX = 60
TITEL_ZUSATZ = " — Wirkarchitektur"
# Pruefliste: „## Prüfen“ oder eine Langform wie „## Prüfen, ob es eingehalten wurde“.
# Nicht: „## Prüfenswert“ o. Ae. — nach „Prüfen“ darf kein Wortzeichen folgen.
PRUEFEN = re.compile(r"Prüfen(?!\w)")


# ---------- ISO/IEC 42001, Anhang A (U6) ----------
# Bezug je Methode, Stand 14.12.2026. Quelle ist eine eigene Zuordnung (internes
# Arbeitsblatt); die Kurzfassungen sind eigene Worte, kein Normtext, keine offiziellen
# Titel. Je Control: Einstufung (ja / teilweise / grenze), Kurzfassung, Fundstellen je Methode in
# zfdw-ki-leitplanken als (Pfad, Zeilen oder None, Stichwort, das in diesen Zeilen stehen muss).
# Ein Control steht nur auf der Seite einer Methode, in der eine Fundstelle liegt (Pruefregel U6).
# A.5.5 ist die Grenze und steht nur auf der Startseite; A.7.2 und A.8.3 haben keine Fundstelle
# in einer Methode. iso_fundstellen_pruefen() laeuft bei jedem Aufruf, auch mit --pruefen:
# Verschiebt sich eine Zeile im Methoden-Repo, wird die Pruefung rot statt still falsch.
# Sprachregel: „Bezug zu“, „unterstützt“; die verbotenen Wörter prüft test_methodenseiten.py.
ISO42001 = {
    'A.2.2': ('teilweise', 'Leitung verabschiedet eine verbindliche KI-Richtlinie, macht sie bekannt und fordert sie ein.',
        {
            '03': [('methode/03_Kontext-Budget.md', '8-12', ', wie auch immer das Werkzeug sie nennt)')],
            '10': [('methode/10_Fremdtext-ist-Daten.md', '60-73', 'permissions": {')],
        }),
    'A.2.3': ('teilweise', 'KI-Vorgaben mit ISMS, Datenschutz, Geheimnisschutz, Verträgen, Urheberrecht und Change-Management abstimmen.',
        {
            '04': [('hooks/geschuetzte-pfade.vorlage', None, None)],
            '06': [('methode/06_Herkunft-und-Weitergabe.md', '82', 'Das Herkunfts-Gate vor jeder Veröffentli')],
            '09': [('methode/09_Systembeschreibung.md', '11', 'wie die Dinge heißen, wer sie schreiben')],
            '11': [('methode/11_Nahtstellen-Register.md', '71', 'Für automatisierte Übergaben beschreibt')],
        }),
    'A.2.4': ('ja', 'Richtlinie turnusmäßig und anlassbezogen (Modelle, Vorfälle, Werkzeuge, Recht) prüfen und fortschreiben.',
        {
            '03': [('methode/03_Kontext-Budget.md', '63-68', 'Die Regel steht dort wegen …'), ('methode/03_Kontext-Budget.md', '70-74', 'K-Regeln aus der Zeit vor dem Wechsel we')],
            '07': [('methode/07_Verortung.md', '14', 'Alle Angaben stammen aus den Projekt-Rep')],
            '09': [('methode/09_Systembeschreibung.md', '54', 'Stand eines Abschnitts steht in seiner e')],
            '12': [('methode/12_Lernschleife.md', '63', 'Freigabe vor der Aktivierung. Der Sammle')],
        }),
    'A.3.2': ('teilweise', 'Interne Zuständigkeiten für Governance, Freigabe, Datenschutz, Sicherheit, Entwicklung und Betrieb zuweisen und absichern.',
        {
            '09': [('methode/09_Systembeschreibung.md', '11', 'wie die Dinge heißen, wer sie schreiben')],
            '12': [('methode/12_Lernschleife.md', '108', 'Werden Änderungen an Regeln, Hooks und G')],
        }),
    'A.3.3': ('teilweise', 'Niedrigschwelliger, geschützter Meldeweg für Bedenken mit dokumentierter Bearbeitung.',
        {
            '06': [('methode/06_Herkunft-und-Weitergabe.md', '4', 'vorsichtiger als sie. Sie ist keine Rech')],
            '10': [('methode/10_Fremdtext-ist-Daten.md', '55', 'stehen nie auf der Liste der ohne Rückfr'), ('methode/10_Fremdtext-ist-Daten.md', '103', 'Kann der Assistent ohne Rückfrage senden')],
            '11': [('methode/11_Nahtstellen-Register.md', '33', '1. Jede Nahtstellen-Falle bekommt einen'), ('methode/11_Nahtstellen-Register.md', '51', 'Datei, die in einem Eintrag steht, nimmt')],
            '12': [('methode/12_Lernschleife.md', '28-30', '2. Aus den Belegen Vorschläge sammeln un')],
        }),
    'A.4.2': ('teilweise', 'Aktuelles Verzeichnis der KI-Betriebsmittel (Modelle, Daten, Werkzeuge, Infrastruktur, Zuständigkeiten), gegen Schatten-KI.',
        {
            '09': [('methode/09_Systembeschreibung.md', '28', 'Vier Fragen, vier Dateien')],
            '11': [('methode/11_Nahtstellen-Register.md', '73-75', 'Erfassung, Arbeitsstand, Routing, Überga')],
        }),
    'A.4.3': ('ja', 'Freigegebene und getrennte Datenbestände erfassen, mit Schutzbedarf, Zuständigkeit, Nutzungsrechten.',
        {
            '04': [('hooks/README.md', '101', 'Die Schutzmuster sucht der Guard in'), ('hooks/README.md', '490', 'Ohne geparste Kommandozeile prüft er nic')],
            '06': [('methode/06_Herkunft-und-Weitergabe.md', '82', 'Das Herkunfts-Gate vor jeder Veröffentli')],
            '09': [('methode/09_Systembeschreibung.md', '11', 'wie die Dinge heißen, wer sie schreiben')],
        }),
    'A.4.4': ('ja', 'Zugelassene Werkzeuge, Agenten, Erweiterungen, MCP-Server, Skripte erfassen, freigeben, versionieren, gegen Änderungen absichern.',
        {
            '04': [('hooks/README.md', '490', 'Ohne geparste Kommandozeile prüft er nic')],
            '10': [('methode/10_Fremdtext-ist-Daten.md', '55', 'stehen nie auf der Liste der ohne Rückfr'), ('methode/10_Fremdtext-ist-Daten.md', '88-90', '6. Werkzeugbeschreibungen sind auch Frem'), ('methode/10_Fremdtext-ist-Daten.md', '104', 'Steht ein Abrufwerkzeug (Web,')],
        }),
    'A.4.5': ('teilweise', 'Isolierte Laufzeitumgebungen, Rechte, Kapazitäts- und Kostengrenzen bereitstellen.',
        {
            '03': [('methode/03_Kontext-Budget.md', '104', 'dann beim Zuordnen und nochmals beim Emp'), ('methode/03_Kontext-Budget.md', '119', 'Den gesamten fachlichen Auftrag vergleic')],
            '10': [('methode/10_Fremdtext-ist-Daten.md', '84', 'Er hat einen harten Kostendeckel (bei Cl'), ('methode/10_Fremdtext-ist-Daten.md', '86', 'Er protokolliert seine Werkzeugaufrufe i')],
        }),
    'A.4.6': ('teilweise', 'Kompetenz von Entwicklern, Prüfern, Verantwortlichen sichern, inkl. KI-Kompetenz nach AI Act.',
        {
            '05': [('methode/05_Verifikation-statt-Behauptung.md', '58-59', 'ein Gegenbeispiel bauen, das gegen die R')],
            '09': [('methode/09_Systembeschreibung.md', '90', 'Der Nutzen dieser Ebene entsteht nicht b')],
        }),
    'A.5.2': ('teilweise', 'Festes Verfahren, wann und wie Auswirkungen vor Einführung oder wesentlicher Änderung bewertet werden.',
        {
            '10': [('methode/10_Fremdtext-ist-Daten.md', '78', 'Solange der Mensch jeden Lauf auslöst un'), ('methode/10_Fremdtext-ist-Daten.md', '89', '6. Werkzeugbeschreibungen sind auch Frem'), ('methode/10_Fremdtext-ist-Daten.md', '106', 'Läuft irgendetwas mit Fremdtext unbeaufs')],
        }),
    'A.5.3': ('teilweise', 'Ergebnisse, Annahmen, Risiken und Maßnahmen jeder Folgenabschätzung dokumentieren und aufbewahren.',
        {
            '01': [('methode/01_Sprintplan-und-Write-Scope.md', '81-84', '4. Abweichungen werden protokolliert, be')],
            '05': [('methode/05_Verifikation-statt-Behauptung.md', '94', 'Geprüfte Fläche und blinder Fleck')],
            '06': [('methode/06_Herkunft-und-Weitergabe.md', '32', 'Drei Kategorien für die Selbstprüfung')],
            '11': [('methode/11_Nahtstellen-Register.md', '33', '1. Jede Nahtstellen-Falle bekommt einen')],
        }),
    'A.5.4': ('teilweise', 'Auswirkungen auf Einzelpersonen und Gruppen bewerten (Datenschutz, Fehlentscheidungen, Benachteiligung, Grundrechte; Schnittstelle DSFA).',
        {
            '04': [('hooks/README.md', '11', ', wenn der Befehl eine geschützte Datei')],
            '05': [('methode/05_Verifikation-statt-Behauptung.md', '58', 'ein Gegenbeispiel bauen, das gegen die R')],
            '06': [('methode/06_Herkunft-und-Weitergabe.md', '82', 'Das Herkunfts-Gate vor jeder Veröffentli')],
            '08': [('methode/08_Spezifikationsguete.md', '33', 'Grundsätze ordnungsmäßiger Modellierung')],
            '10': [('methode/10_Fremdtext-ist-Daten.md', '60-73', 'permissions": {')],
            '11': [('methode/11_Nahtstellen-Register.md', '79-80', 'Schreibvorgänge und Zustandswechsel gege')],
        }),
    'A.5.5': ('grenze', 'Gesellschaftliche Auswirkungen bewerten (Energie, Arbeit und Kompetenz, Abhängigkeiten, breitere Risiken).',
        {}),
    'A.6.1.2': ('ja', 'Entwicklungsziele für eigene KI-gestützte Lösungen: Zuverlässigkeit, Datenschutz, Nachvollziehbarkeit von Anfang an.',
        {
            '05': [('hooks/tests/rot-beweis.sh', None, None)],
            '10': [('methode/10_Fremdtext-ist-Daten.md', '60-73', 'permissions": {')],
        }),
    'A.6.1.3': ('ja', 'Geordnete Entwicklungs- und Änderungsverfahren mit Rollen, Freigaben, Risikoumgang.',
        {
            '01': [('vorlagen/sprint-NN.md', None, None)],
            '12': [('methode/12_Lernschleife.md', '63', 'Freigabe vor der Aktivierung. Der Sammle'), ('methode/12_Lernschleife.md', '81', 'Gegenprobe. Nach Review und menschlicher'), ('methode/12_Lernschleife.md', '108', 'Werden Änderungen an Regeln, Hooks und G')],
        }),
    'A.6.2.2': ('ja', 'Anforderungen, Grenzen und Abnahmekriterien vor der Umsetzung festhalten.',
        {
            '08': [('methode/08_Spezifikationsguete.md', '33', 'Grundsätze ordnungsmäßiger Modellierung'), ('methode/08_Spezifikationsguete.md', '54', 'Steht der Aufwand für die Spec in einem'), ('methode/08_Spezifikationsguete.md', '65', 'Gleiche Konventionen, gleicher Abstrakti')],
        }),
    'A.6.2.3': ('ja', 'Entscheidungen, verworfene Wege, Abhängigkeiten und Stände so dokumentieren, dass sie nicht an Personen hängen.',
        {
            '01': [('methode/01_Sprintplan-und-Write-Scope.md', '81-84', '4. Abweichungen werden protokolliert, be')],
            '09': [('methode/09_Systembeschreibung.md', '28-35', 'Vier Fragen, vier Dateien')],
            '11': [('methode/11_Nahtstellen-Register.md', '71', 'Für automatisierte Übergaben beschreibt'), ('methode/11_Nahtstellen-Register.md', '84', 'Ein Adapter ist unabhängig austauschbar,')],
        }),
    'A.6.2.4': ('ja', 'Prüfverfahren und Abnahmen für technische Korrektheit und Eignung im Betrieb.',
        {
            '05': [('methode/05_Verifikation-statt-Behauptung.md', '62', 'blinden Fleck: Dort fehlt ein Testfall.'), ('methode/05_Verifikation-statt-Behauptung.md', '77', 'im Skript selbst und in seiner Ausgabe (')],
            '11': [('methode/11_Nahtstellen-Register.md', '66', 'Ein synthetischer Fehlerfall: Ein Demo-E'), ('methode/11_Nahtstellen-Register.md', '79-80', 'Schreibvorgänge und Zustandswechsel gege')],
            '12': [('methode/12_Lernschleife.md', '78-82', 'Als einziges Gegenmittel erhält der Eint')],
        }),
    'A.6.2.5': ('teilweise', 'Einführung und Aktualisierung geordnet steuern, Nachweis, dass der freigegebene Stand aktiv ist.',
        {
            '04': [('methode/04_Deterministische-Guards.md', '80', 'vor dem Befehl, git pre-commit-Hook vor'), ('hooks/README.md', '490', 'Ohne geparste Kommandozeile prüft er nic'), ('hooks/tests/test-guard.sh', '117', 'pruefe "add Pfad im Unterordner"')],
            '11': [('methode/11_Nahtstellen-Register.md', '18', 'Eine Korrektur ist im Hauptstand, aber d')],
        }),
    'A.6.2.6': ('teilweise', 'Betrieb überwachen: Qualitätsabfall, Modellwechsel, Kostenausreißer, wiederkehrende Störungen.',
        {
            '03': [('methode/03_Kontext-Budget.md', '52', 'Regeln altern mit dem Modell')],
            '10': [('methode/10_Fremdtext-ist-Daten.md', '34', 'Gelangt eine eingeschleuste Anweisung in'), ('methode/10_Fremdtext-ist-Daten.md', '84', 'Er hat einen harten Kostendeckel (bei Cl')],
            '12': [('methode/12_Lernschleife.md', '28-30', '2. Aus den Belegen Vorschläge sammeln un')],
        }),
    'A.6.2.7': ('ja', 'Aktuelle technische Unterlagen zu Aufbau, Schnittstellen, Grenzen, Voraussetzungen.',
        {
            '03': [('methode/03_Kontext-Budget.md', '32', 'Eine Regel steht an genau einer Stelle.')],
            '05': [('methode/05_Verifikation-statt-Behauptung.md', '62', 'blinden Fleck: Dort fehlt ein Testfall.'), ('methode/05_Verifikation-statt-Behauptung.md', '77', 'im Skript selbst und in seiner Ausgabe ('), ('methode/05_Verifikation-statt-Behauptung.md', '137', 'die Stelle der Beschreibung, die ihn bes')],
            '09': [('methode/09_Systembeschreibung.md', '33', 'Geprüft wird gegen'), ('methode/09_Systembeschreibung.md', '54', 'Stand eines Abschnitts steht in seiner e')],
        }),
    'A.6.2.8': ('teilweise', 'Läufe, Werkzeugaufrufe, Freigaben, Sicherheitsereignisse nachvollziehbar protokollieren; Aufbewahrung regeln.',
        {
            '01': [('methode/01_Sprintplan-und-Write-Scope.md', '181-183', 'Jedes Akzeptanzkriterium ist abgehakt')],
            '10': [('methode/10_Fremdtext-ist-Daten.md', '86', 'Er protokolliert seine Werkzeugaufrufe i')],
            '12': [('methode/12_Lernschleife.md', '30', 'oder Ergänzungen vor, mit Belegverweisen')],
        }),
    'A.7.2': ('ja', 'Festlegen, welche Daten für Training, Auswertung und Kontext zulässig sind und welche Klassen ausgeschlossen bleiben; bei reinem Einsatz fremder Modelle begründen.',
        {}),
    'A.7.3': ('ja', 'Zulässige Quellen, Rechte, Lizenzen und Vertraulichkeit klären; gesperrte Quellen benennen.',
        {
            '06': [('methode/06_Herkunft-und-Weitergabe.md', '82', 'Das Herkunfts-Gate vor jeder Veröffentli')],
            '10': [('methode/10_Fremdtext-ist-Daten.md', '60-73', 'permissions": {')],
        }),
    'A.7.4': ('ja', 'Qualitätsmaßstäbe für Eingabedaten (aktuell, vollständig, widerspruchsfrei, relevant), Veraltetes bereinigen.',
        {
            '03': [('methode/03_Kontext-Budget.md', '52', 'Regeln altern mit dem Modell')],
            '05': [('methode/05_Verifikation-statt-Behauptung.md', '137', 'die Stelle der Beschreibung, die ihn bes'), ('methode/05_Verifikation-statt-Behauptung.md', '157', 'Welche Beschreibung wird durch diesen Di')],
            '08': [('methode/08_Spezifikationsguete.md', '33', 'Grundsätze ordnungsmäßiger Modellierung')],
            '09': [('methode/09_Systembeschreibung.md', '11', 'wie die Dinge heißen, wer sie schreiben'), ('methode/09_Systembeschreibung.md', '54', 'Stand eines Abschnitts steht in seiner e')],
        }),
    'A.7.5': ('ja', 'Herkunft, Rechte, Prüfzeitpunkt und Vorrang im Konflikt nachvollziehbar halten.',
        {
            '06': [('methode/06_Herkunft-und-Weitergabe.md', '82', 'Das Herkunfts-Gate vor jeder Veröffentli'), ('werkzeuge/herkunft-check.sh', None, None)],
            '07': [('methode/07_Verortung.md', '14-15', 'Alle Angaben stammen aus den Projekt-Rep')],
            '09': [('methode/09_Systembeschreibung.md', '11', 'wie die Dinge heißen, wer sie schreiben')],
            '12': [('methode/12_Lernschleife.md', '30', 'oder Ergänzungen vor, mit Belegverweisen')],
        }),
    'A.7.6': ('ja', 'Reproduzierbar regeln, wie Rohdaten gefiltert, verdichtet und bereinigt werden, ohne Sinnentstellung oder Abfluss.',
        {
            '03': [('methode/03_Kontext-Budget.md', '105', 'können Zahlen, Negationen oder Freigabev'), ('methode/03_Kontext-Budget.md', '114', 'Freigabevorbehalte und Referenz auf den')],
            '06': [('werkzeuge/herkunft-check.sh', None, None)],
            '09': [('methode/09_Systembeschreibung.md', '4', 'Dazwischen fehlt eine Ebene — und sie be'), ('methode/09_Systembeschreibung.md', '28', 'Vier Fragen, vier Dateien')],
        }),
    'A.8.2': ('ja', 'Nutzern verständliche, aktuelle Informationen zu Zweck, Voraussetzungen, Einschränkungen und menschlicher Aufsicht geben.',
        {
            '03': [('methode/03_Kontext-Budget.md', '8-12', ', wie auch immer das Werkzeug sie nennt)')],
            '04': [('hooks/README.md', None, None)],
            '05': [('methode/05_Verifikation-statt-Behauptung.md', '94', 'Geprüfte Fläche und blinder Fleck')],
            '07': [('methode/07_Verortung.md', '11', 'Grenze verläuft: was die Frameworks lief'), ('methode/07_Verortung.md', '120', 'Wann du besser eines der fünf nimmst')],
            '09': [('methode/09_Systembeschreibung.md', '54', 'Stand eines Abschnitts steht in seiner e')],
        }),
    'A.8.3': ('teilweise', 'Erreichbarer, verbindlich bearbeiteter Meldeweg für Externe.',
        {}),
    'A.8.4': ('teilweise', 'Festlegen, wann, wie, an wen und in welcher Frist KI-Vorfälle kommuniziert werden, inkl. gesetzlicher Meldepflichten.',
        {
            '05': [('methode/05_Verifikation-statt-Behauptung.md', '82', 'Stiller Erfolg — die Befundklasse, die n')],
            '10': [('methode/10_Fremdtext-ist-Daten.md', '55', 'stehen nie auf der Liste der ohne Rückfr'), ('methode/10_Fremdtext-ist-Daten.md', '103', 'Kann der Assistent ohne Rückfrage senden')],
            '12': [('methode/12_Lernschleife.md', '76', 'wird derselben ID als Wiederholung zugeo'), ('methode/12_Lernschleife.md', '82', 'mit dem Prüfnachweis auf „abgesichert“ g')],
        }),
    'A.8.5': ('teilweise', 'Informations- und Auskunftspflichten gegenüber Behörden, Prüfern, Kunden, Öffentlichkeit ermitteln und erfüllen.',
        {
            '06': [('methode/06_Herkunft-und-Weitergabe.md', '32', 'Drei Kategorien für die Selbstprüfung')],
        }),
    'A.9.2': ('ja', 'Verbindliche Abläufe für den KI-Einsatz: Rollen, Freigabestufen, Umgang mit Abweichungen, laufende Pflege.',
        {
            '12': [('methode/12_Lernschleife.md', '63', 'Freigabe vor der Aktivierung. Der Sammle')],
        }),
    'A.9.3': ('teilweise', 'Überprüfbare Ziele und Ansprüche für den KI-Einsatz auf Unternehmensebene (Qualität, Datenschutz, Sicherheit, Wirtschaftlichkeit).',
        {
            '03': [('methode/03_Kontext-Budget.md', '52', 'Regeln altern mit dem Modell')],
            '04': [('hooks/tests/test-guard.sh', None, None)],
            '05': [('hooks/tests/rot-beweis.sh', None, None)],
            '12': [('methode/12_Lernschleife.md', '28-30', '2. Aus den Belegen Vorschläge sammeln un')],
        }),
    'A.9.4': ('ja', 'Zulässige Einsatzfelder, Werkzeuge, Modelle und ausgeschlossene Datenklassen festlegen und im Betrieb absichern (Freigaben, Schulung, Kontrollen).',
        {
            '04': [('hooks/tests/test-guard.sh', None, None), ('hooks/ci-secret-scan.sh', None, None)],
        }),
    'A.10.2': ('teilweise', 'Verantwortung entlang der Liefer- und Nutzungskette klar abgrenzen: intern, Anbieter, Unterauftragnehmer, Kunden.',
        {
            '09': [('methode/09_Systembeschreibung.md', '11', 'wie die Dinge heißen, wer sie schreiben')],
            '11': [('methode/11_Nahtstellen-Register.md', '53', '3. Wer eine neue Falle bemerkt, trägt si')],
            '12': [('methode/12_Lernschleife.md', '4', 'werden Vorschläge für technische Prüfung'), ('methode/12_Lernschleife.md', '63', 'Freigabe vor der Aktivierung. Der Sammle')],
        }),
    'A.10.3': ('ja', 'Anbieter, Werkzeuge, MCP-Server, Bibliotheken und Quellen vor und während des Einsatzes bewerten (Datenschutz, Training, Sicherheit, Lizenz, Änderungen).',
        {
            '03': [('methode/03_Kontext-Budget.md', '63', 'Die Regel steht dort wegen …'), ('methode/03_Kontext-Budget.md', '83', 'klarer Vorgabe, Doku, Aufräumen) auf mit')],
            '10': [('methode/10_Fremdtext-ist-Daten.md', '27', 'Ein MCP-Server beschreibt seine Werkzeug'), ('methode/10_Fremdtext-ist-Daten.md', '33', 'ändern; der Client lädt sie in jeder Sit'), ('methode/10_Fremdtext-ist-Daten.md', '88-90', '6. Werkzeugbeschreibungen sind auch Frem')],
        }),
    'A.10.4': ('ja', 'Kundenanforderungen, Vertraulichkeit, Nutzungsrechte und Transparenz wahren; ehrlich über Arbeitsweise und Grenzen sprechen.',
        {
            '04': [('hooks/README.md', '20', 'Schutzmuster, projektspezifisch zu setze'), ('hooks/README.md', '101', 'Die Schutzmuster sucht der Guard in')],
            '05': [('methode/05_Verifikation-statt-Behauptung.md', '94', 'Geprüfte Fläche und blinder Fleck')],
            '06': [('methode/06_Herkunft-und-Weitergabe.md', '82', 'Das Herkunfts-Gate vor jeder Veröffentli'), ('werkzeuge/herkunft-check.sh', None, None)],
        }),
}
ISO_OHNE_ZUORDNUNG = "derzeit ohne belegte Zuordnung"

# Ausgefuelltes Beispiel je Methode: Zeile unter dem Volltext-Link. Bisher nur Methode 01.
# beispiele_pruefen() laeuft bei jedem Aufruf, auch mit --pruefen: Fehlt die Datei im Repo, Exit 1.
BEISPIELE = {
    "01": ("beispiele/sprint-04-raumbuchung-ueberschneidung.md",
           "Ausgefülltes Beispiel ansehen (frei erfunden)"),
}
ISO_ANKER = "/#iso-42001"

# Praxisfaelle (Sprint 03, F1): Fallkarten unter praxisfaelle/ im Leitplanken-Repo. Je Fall Kennung,
# Pfad, Linktext und die Methoden, unter denen wir ihn verlinken. praxisfaelle_pruefen() laeuft bei
# jedem Aufruf, auch mit --pruefen: Fehlt eine Fallkarte oder nennt ihr Feld „Methode(n)“ eine
# dieser Methoden nicht, Exit 1.
PRAXISFAELLE = [
    ("PF-01", "praxisfaelle/pf-01-sperre-nach-wortlaut/README.md",
     "Eine Sperre nach Wortlaut wird über gleichwertige Schreibweisen umgangen", ("04", "05")),
    ("PF-05", "praxisfaelle/pf-05-seite-verspricht-mehr-als-repo/README.md",
     "Eine Beschreibung verspricht mehr Schutz, als geprüft ist", ("05",)),
    ("PF-25", "praxisfaelle/pf-25-muster-messen-nicht-das-verhalten/README.md",
     "Textmuster zeigten eine Wirkung, die eine Handkodierung nicht zeigt", ("05",)),
]
PRAXISFAELLE_INDEX = "praxisfaelle/README.md"
PRAXISFAELLE_EINLEITUNG = (
    "Drei Fehler aus der eigenen Arbeit mit Coding-Agenten: welche Annahme falsch war, wie der "
    "Fehler gefunden wurde und welches Gegenmittel ihn abfängt. Die Auswahl ist nicht "
    "repräsentativ: Gefunden wurde, was unsere Prüfkette sucht.")


# ---------- Fremde Belege je Methode (Sprint 03, B1) ----------
# Quelle ist werkzeuge/belege.json, gepflegt aus der internen Wissensbasis; jeder Eintrag ist am
# Original geprueft (Fundstelle im Eintrag). Nur R3 (tragend) und R2 (stuetzend), erste
# Veroeffentlichung ab 10/2025.
# Widerspruchsregel (Codex-Pruefung #27, B2): Ein Widerspruch steht im Feld „widerspruch“ des
# Hauptbelegs, dem er widerspricht – hoechstens einer je Hauptbeleg (ein Objekt, keine Liste),
# gekennzeichnet mit „Widerspruch:“ im selben Listenpunkt. Er darf R1 sein und zaehlt nicht zu
# den hoechstens vier Belegen je Seite.
# Woertliche Zitate (B1, Fixrunde 2): Nur das optionale Feld „zitat_original“ ({"text",
# "fundstelle"}) gibt Originalwortlaut wieder. Es steht im Listenpunkt seines Belegs in einem
# eigenen Element <q class="zitat-original">; nur innerhalb dieses Elements, und nur mit genau dem
# Text des eigenen Eintrags, ist ein Verbotswort erlaubt.
# Pruefregeln: werkzeuge/test_belege.py.
BELEGE_DATEI = SITE / "werkzeuge" / "belege.json"
BELEGE_MAX = 4
BELEGE_TITEL = "Was die Forschung dazu zeigt"
# Belegkraft neutral benannt: Ein Beleg kann die Methode auch begrenzen oder ihr widersprechen.
BELEGKRAFT = {"R3": "Belegkraft hoch", "R2": "Belegkraft mittel", "R1": "Belegkraft gering"}


ZITAT_KLASSE = "zitat-original"


def zitat_html(text):
    """Inhalt des Elements q.zitat-original, wie ihn Generator und Test gleich bilden."""
    return typografie(html.escape(text, quote=False))


def lade_belege(datei=None):
    return json.loads((datei or BELEGE_DATEI).read_text(encoding="utf-8"))


def belege_fuer(methode_nr, daten=None):
    """Belege einer Methode, R3 vor R2, sonst in der Reihenfolge der Datei."""
    daten = daten or lade_belege()
    eintraege = [b for b in daten["belege"] if b["methode"] == methode_nr]
    return sorted(eintraege, key=lambda b: b["einstufung"] != "R3")


def beleg_link(b):
    if b.get("doi"):
        return f'<a href="https://doi.org/{html.escape(b["doi"])}">doi:{html.escape(b["doi"])}</a>'
    return f'<a href="https://arxiv.org/abs/{html.escape(b["arxiv"])}">arXiv:{html.escape(b["arxiv"])}</a>'


def beleg_quelle(b):
    t = lambda s: typografie(html.escape(s, quote=False))
    titel = t(b["titel"]) + ("" if b["titel"][-1:] in "?!." else ".")
    return f'{t(b["autoren"])} ({b["jahr"]}): {titel} {t(b["ort"])}. {beleg_link(b)}'


def belege_abschnitt(methode_nr, daten=None):
    """Abschnitt „Was die Forschung dazu zeigt“; leer, wenn die Methode keinen Beleg hat."""
    daten = daten or lade_belege()
    eintraege = belege_fuer(methode_nr, daten)
    if not eintraege:
        return ""
    if len(eintraege) > BELEGE_MAX:
        sys.exit(f"Abbruch: Methode {methode_nr} hat {len(eintraege)} Belege, höchstens {BELEGE_MAX}.")
    t = lambda s: typografie(html.escape(s, quote=False))
    punkte = []
    for b in eintraege:
        w = b.get("widerspruch")
        gegen = ""
        zitat = ""
        if b.get("zitat_original"):
            z = b["zitat_original"]
            zitat = (f'\n      <br><span class="klein">Im Original ({t(z["fundstelle"])}): '
                     f'<q class="{ZITAT_KLASSE}">{zitat_html(z["text"])}</q></span>')
        if w:
            gegen = (f'\n      <br><strong>Widerspruch:</strong> {t(w["aussage"])} <em>Grenze:</em> {t(w["grenze"])}'
                     f'\n      <br><span class="klein">{beleg_quelle(w)} · {t(w["fundstelle"])} · '
                     f'{BELEGKRAFT[w["einstufung"]]}</span>')
        punkte.append(
            f'      <li>{t(b["aussage"])} <em>Grenze:</em> {t(b["grenze"])}'
            f'\n      <br><span class="klein">{beleg_quelle(b)} · {t(b["fundstelle"])} · '
            f'{BELEGKRAFT[b["einstufung"]]}</span>{zitat}{gegen}</li>')
    liste = "\n".join(punkte)
    return f"""
<section>
  <h2>{BELEGE_TITEL}</h2>
  <div>
    <p>{t(daten["einleitung"])} Stand {daten["stand"]}.</p>
    <ul>
{liste}
    </ul>
  </div>
</section>
"""


def iso_schluessel(control):
    return tuple(int(x) for x in control[2:].split("."))


def iso_zeile(methode_nr):
    """„Bezug zu ISO/IEC 42001: …“ fuer die Methode mit der Nummer methode_nr ("01").

    Aufklappbar (details/summary), damit die Kurzfassungen per Tastatur und auf dem Touchscreen
    erreichbar sind; kein title (Codex-Pruefung #26, B1). Ohne Zuordnung eine einfache Zeile."""
    eintraege = sorted((c for c, (_, _, fs) in ISO42001.items() if methode_nr in fs), key=iso_schluessel)
    link = f'<a href="{ISO_ANKER}">was bei der Organisation bleibt</a>'
    if not eintraege:
        return f'<p class="klein">Bezug zu ISO/IEC 42001: {ISO_OHNE_ZUORDNUNG} · {link}</p>'

    def nummer(c):
        return c + (" (teilweise)" if ISO42001[c][0] == "teilweise" else "")
    punkte = "\n".join(f"        <li>{nummer(c)}: {html.escape(ISO42001[c][1])}</li>" for c in eintraege)
    return (f'<details class="klein">\n'
            f'      <summary>Bezug zu ISO/IEC 42001: {", ".join(nummer(c) for c in eintraege)}</summary>\n'
            f'      <ul>\n{punkte}\n      </ul>\n'
            f'      <p>{link}</p>\n'
            f'    </details>')


def beispiel_zeile(methode_nr):
    if methode_nr not in BEISPIELE:
        return ""
    pfad, text = BEISPIELE[methode_nr]
    return f'<p><a href="{GITHUB}{pfad}">{html.escape(text)}</a></p>\n    '


def beispiele_pruefen(repo):
    """Fehlerliste: Beispieldatei fehlt im Repo oder gehoert nicht unter beispiele/."""
    fehler = []
    for nr, (pfad, _) in sorted(BEISPIELE.items()):
        if not pfad.startswith("beispiele/"):
            fehler.append(f"{nr}: {pfad} liegt nicht unter beispiele/")
        elif not (repo / pfad).is_file():
            fehler.append(f"{nr}: {pfad} fehlt")
    return fehler


def praxisfall_link(kennung, pfad, text):
    return f'<a href="{GITHUB}{pfad}">{html.escape(kennung)}: {html.escape(text)}</a>'


def praxisfall_zeile(methode_nr):
    faelle = [f for f in PRAXISFAELLE if methode_nr in f[3]]
    if not faelle:
        return ""
    vorspann = "Praxisfall zu dieser Methode:" if len(faelle) == 1 else "Praxisfälle zu dieser Methode:"
    links = " · ".join(praxisfall_link(k, p, t) for k, p, t, _ in faelle)
    return f'<p>{vorspann} {links}</p>\n    '


def praxisfaelle_abschnitt():
    punkte = "\n".join(f"      <li>{praxisfall_link(k, p, t)}</li>" for k, p, t, _ in PRAXISFAELLE)
    return f"""
<section>
  <h2>Praxisfälle</h2>
  <div>
    <p>{html.escape(PRAXISFAELLE_EINLEITUNG)}</p>
    <ul>
{punkte}
    </ul>
    <p><a href="{GITHUB}{PRAXISFAELLE_INDEX}">Alle Praxisfälle im Repo</a></p>
  </div>
</section>
"""


def praxisfall_methoden(text):
    """Methodennummern aus der Zeile „| Methode(n) | … |“ einer Fallkarte, None ohne die Zeile."""
    for z in text.splitlines():
        m = re.match(r"\|\s*Methode\(n\)\s*\|(.*)\|\s*$", z)
        if m:
            return set(re.findall(r"methode/(\d\d)_", m.group(1)))
    return None


def praxisfaelle_pruefen(repo):
    """Fehlerliste: Fallkarte fehlt, hat kein Feld „Methode(n)“ oder nennt die verlinkte Methode nicht."""
    fehler = []
    if not (repo / PRAXISFAELLE_INDEX).is_file():
        fehler.append(f"{PRAXISFAELLE_INDEX} fehlt")
    for kennung, pfad, _, methoden in PRAXISFAELLE:
        datei = repo / pfad
        if not pfad.startswith("praxisfaelle/") or not datei.is_file():
            fehler.append(f"{kennung}: {pfad} fehlt")
            continue
        genannt = praxisfall_methoden(datei.read_text(encoding="utf-8"))
        if genannt is None:
            fehler.append(f"{kennung}: Feld „Methode(n)“ fehlt in {pfad}")
            continue
        for nr in methoden:
            if nr not in genannt:
                fehler.append(f"{kennung}: Feld „Methode(n)“ nennt Methode {nr} nicht")
    return fehler


def iso_fundstellen_pruefen(repo):
    """Fehlerliste: Datei fehlt, Zeilen ausserhalb, Stichwort nicht in den Zeilen, falsche Methode."""
    fehler = []
    for c, (_, _, fundstellen) in sorted(ISO42001.items(), key=lambda e: iso_schluessel(e[0])):
        for methode_nr, liste in fundstellen.items():
            if not liste:
                fehler.append(f"{c} → {methode_nr}: keine Fundstelle")
            for pfad, zeilen, stichwort in liste:
                if pfad.startswith("methode/") and not pfad.startswith(f"methode/{methode_nr}_"):
                    fehler.append(f"{c} → {methode_nr}: {pfad} gehoert zu einer anderen Methode")
                datei = repo / pfad
                if not datei.is_file():
                    fehler.append(f"{c} → {methode_nr}: {pfad} fehlt")
                    continue
                if zeilen is None:
                    continue
                von, _, bis = zeilen.partition("-")
                von, bis = int(von), int(bis or von)
                text = datei.read_text(encoding="utf-8").splitlines()
                if bis > len(text):
                    fehler.append(f"{c} → {methode_nr}: {pfad}:{zeilen} ausserhalb ({len(text)} Zeilen)")
                elif stichwort not in "\n".join(text[von - 1:bis]):
                    fehler.append(f"{c} → {methode_nr}: {pfad}:{zeilen} ohne „{stichwort}“ (verschoben?)")
    return fehler


# ---------- Markdown, nur das Noetigste ----------

def slug_github(text):
    """Anker so, wie GitHub ihn aus einer Ueberschrift bildet."""
    s = text.strip().lower()
    s = re.sub(r"[^\w\- ]", "", s, flags=re.UNICODE)
    return s.replace(" ", "-")


def seiten_slug(dateiname):
    return pathlib.Path(dateiname).stem.lower().replace("_", "-")


def link_ziel(ziel, quelle_dir):
    """Relativen Repo-Link auf eine Methodenseite oder auf GitHub abbilden."""
    if ziel.startswith(("http://", "https://", "mailto:")):
        return ziel
    pfad, _, anker = ziel.partition("#")
    if pfad == "" and anker:
        return "#" + anker
    aufgeloest = (pathlib.PurePosixPath(quelle_dir) / pfad).as_posix()
    teile = []
    for t in aufgeloest.split("/"):
        if t == "..":
            if teile:
                teile.pop()
        elif t not in ("", "."):
            teile.append(t)
    aufgeloest = "/".join(teile)
    if re.fullmatch(r"methode/\d\d_[^/]+\.md", aufgeloest) and not anker:
        return "/methode/" + seiten_slug(aufgeloest)
    return GITHUB + aufgeloest + ("#" + anker if anker else "")


def inline(text, quelle_dir="methode"):
    """Inline-Markdown -> HTML: Code, Links, fett, kursiv. Alles andere wird escaped."""
    platzhalter = []

    def merke(fragment):
        platzhalter.append(fragment)
        return f"\x00{len(platzhalter) - 1}\x00"

    text = re.sub(r"`([^`]+)`", lambda m: merke("<code>" + html.escape(m.group(1)) + "</code>"), text)
    text = re.sub(
        r"\[([^\]]+)\]\(([^)\s]+)\)",
        lambda m: merke(f'<a href="{html.escape(link_ziel(m.group(2), quelle_dir))}">')
        + m.group(1) + merke("</a>"),
        text,
    )
    text = typografie(html.escape(text, quote=False))
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", text)
    return re.sub(r"\x00(\d+)\x00", lambda m: platzhalter[int(m.group(1))], text)


def typografie(text):
    """„…" -> „…“: Die Quellen schliessen deutsche Anfuehrungen oft mit dem geraden Zeichen.
    Nur fuer Text ohne Code: inline() hat Code vorher durch Platzhalter ersetzt."""
    return re.sub(r'„([^"“„\n]*)"', "„\\1“", text)


def typografie_md(text):
    """typografie() fuer Markdown: Code-Spannen in Backticks bleiben unveraendert."""
    return "".join(t if t.startswith("`") else typografie(t) for t in re.split(r"(`[^`]+`)", text))


def seitentitel(titel):
    lang = titel + TITEL_ZUSATZ
    if len(lang) <= TITEL_MAX:
        return lang
    if len(titel) <= TITEL_MAX or ":" not in titel:
        return titel
    name = titel.split(":", 1)[0].rstrip()
    return name + TITEL_ZUSATZ if len(name + TITEL_ZUSATZ) <= TITEL_MAX else name


def beschreibung(text, laenge=155):
    """Ganze Saetze bis zur Laenge; erst wenn schon der erste Satz zu lang ist, Wortschnitt."""
    text = klartext(typografie_md(text))
    if len(text) <= laenge:
        return text
    teil = ""
    for satz in re.split(r"(?<=[.!?])\s+", text):
        kandidat = (teil + " " + satz).strip()
        if len(kandidat) > laenge:
            break
        teil = kandidat
    return teil or kuerzen(text, laenge)


def klartext(text):
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = text.replace("**", "").replace("`", "")
    return re.sub(r"(?<!\w)\*(.+?)\*(?!\w)", r"\1", text)


def kuerzen(text, laenge=155):
    if len(text) <= laenge:
        return text
    return text[: laenge - 1].rsplit(" ", 1)[0] + " …"


# ---------- Quellen lesen ----------

def lies_index(repo):
    """Tabelle und Reihenfolge-Abschnitt aus methode/README.md."""
    zeilen = (repo / "methode" / "README.md").read_text(encoding="utf-8").splitlines()
    eintraege = {}
    for z in zeilen:
        m = re.match(r"\| \[(\d\d) — ([^\]]+)\]\(([^)]+)\) \| (.+?) \| (.+?) \|$", z)
        if m:
            eintraege[m.group(3)] = {"nr": m.group(1), "kurztitel": m.group(2),
                                     "frage": m.group(4), "satz": m.group(5)}
    reihenfolge = []
    if "## Reihenfolge" in zeilen:
        absatz = []
        for z in zeilen[zeilen.index("## Reihenfolge") + 1:]:
            if z.startswith("## "):
                break
            if z.strip():
                absatz.append(z.strip())
            elif absatz:
                reihenfolge.append(" ".join(absatz)); absatz = []
        if absatz:
            reihenfolge.append(" ".join(absatz))
    return eintraege, reihenfolge


def lies_methode(datei):
    zeilen = datei.read_text(encoding="utf-8").splitlines()
    titel = zeilen[0].lstrip("# ").strip()
    kurz, i, status = [], 1, ""
    while i < len(zeilen) and not zeilen[i].startswith("> **Kurz:**"):
        # Statuskopf vor der Kurzfassung (z. B. „Fassung 2 — in Überarbeitung“) wandert in
        # die Metazeile, damit die Seite den Stand der Methode nicht verschweigt.
        treffer = re.match(r"> \*\*(.+?)\*\*", zeilen[i])
        if treffer and not status:
            status = treffer.group(1).rstrip(".")
        i += 1
    while i < len(zeilen) and zeilen[i].startswith(">"):
        kurz.append(zeilen[i].lstrip("> ").strip()); i += 1
    kurz = " ".join(kurz).replace("**Kurz:** ", "", 1)

    abschnitte = [z[3:].strip() for z in zeilen if z.startswith("## ")]

    # Erster Absatz unter der ersten H2.
    erste = next(k for k, z in enumerate(zeilen) if z.startswith("## "))
    absatz, k = [], erste + 1
    while k < len(zeilen) and not zeilen[k].strip():
        k += 1
    while k < len(zeilen) and zeilen[k].strip() and not zeilen[k].startswith(("#", "-", "|", "```", ">")):
        absatz.append(zeilen[k].strip()); k += 1

    pruefen = []
    pruef_zeile = next((k for k, z in enumerate(zeilen)
                        if z.startswith("## ") and PRUEFEN.match(z[3:].strip())), None)
    pruef_titel = zeilen[pruef_zeile][3:].strip() if pruef_zeile is not None else None
    if pruef_zeile is not None:
        offen = False  # gehoert eine eingerueckte Folgezeile zum letzten Punkt?
        for z in zeilen[pruef_zeile + 1:]:
            if z.startswith("## "):
                break
            m = re.match(r"- \[ \] (.+)", z)
            if m:
                pruefen.append(m.group(1).strip())
                offen = True
            elif offen and z[:1] in (" ", "\t") and z.strip():
                # Fortsetzungszeile eines mehrzeiligen Punkts. Eine eingerueckte Liste
                # darunter kann die Seite nicht abbilden: lieber abbrechen als still kuerzen.
                if re.match(r"\s+([-*+]|\d+[.)])\s", z):
                    sys.exit(f"Abbruch: {datei.name}, ## Prüfen: verschachtelte Liste unter "
                             f"einem Prüfpunkt wird nicht unterstützt: {z.strip()!r}")
                pruefen[-1] += " " + z.strip()
            else:
                offen = False
    return {"titel": titel, "kurz": kurz, "abschnitte": abschnitte,
            "problem_titel": zeilen[erste][3:].strip(), "problem": " ".join(absatz),
            "pruefen": pruefen, "pruef_titel": pruef_titel, "status": status}


def stand(repo, datei):
    return subprocess.run(["git", "-C", str(repo), "log", "-1", "--format=%cs", "--", str(datei)],
                          capture_output=True, text=True, check=True).stdout.strip()


# ---------- HTML ----------

def kopf(titel, beschreibung, pfad):
    t, b = html.escape(titel), html.escape(beschreibung)
    return f"""<!doctype html>
<html lang="de">
<!-- Erzeugt von werkzeuge/methodenseiten.py aus zfdw-ki-leitplanken. Nicht von Hand aendern. -->
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t}</title>
<meta name="description" content="{b}">
<link rel="canonical" href="{BASIS}{pfad}">
<meta property="og:type" content="article">
<meta property="og:url" content="{BASIS}{pfad}">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{b}">
<meta property="og:locale" content="de_DE">
<meta property="og:image" content="https://wirkarchitektur.de/og-wirkarchitektur.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="/styles.css?v={CSS_STAND}">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><rect width='100' height='100' fill='%23111'/><path d='M20 25v50M50 25v50M80 25v50M20 50h60' stroke='%23e8623a' stroke-width='9' fill='none'/></svg>">
</head>
<body>
<a class="skip" href="#inhalt">Zum Inhalt springen</a>

<header class="top">
  <a class="wordmark" href="/">Wirk<span>architektur</span></a>
  <span class="traeger">Werkstatt der <a href="https://sitelook.de"><strong>sitelook GmbH</strong></a></span>
  <nav aria-label="Hauptnavigation">
    <a href="/">Start</a>
    <a href="/methode/">Methode</a>
    <a href="https://github.com/sitelookgmbh-arch/zfdw-ki-leitplanken">Repo</a>
  </nav>
</header>

<main id="inhalt">
"""


FUSS = """</main>

<footer>
  <nav class="fusszeile" aria-label="Fußzeile">
    <a href="/#mit-sitelook">Mit sitelook</a>
    <a href="/#kontakt">Kontakt</a>
    <a href="/">Start</a>
    <a href="/methode/">Methode</a>
    <a href="/impressum">Impressum</a>
    <a href="/datenschutz">Datenschutz</a>
    <a href="https://github.com/sitelookgmbh-arch/zfdw-ki-leitplanken">Repo</a>
  </nav>
  <p class="klein">Wirkarchitektur ist eine beim DPMA angemeldete Marke der sitelook GmbH, Neuss. Texte © sitelook GmbH; Methode und Werkzeuge Apache-2.0, ohne Markenrechte.</p>
</footer>

</body>
</html>
"""


def methodenseite(nr, gesamt, idx, m, datei, datum, vor, nach):
    pfad = "/methode/" + seiten_slug(datei.name)
    quelle = GITHUB + "methode/" + datei.name
    teile = [kopf(seitentitel(m['titel']), beschreibung(m["kurz"]), pfad)]
    teile.append(f"""<section class="hero">
  <p class="meta">Methode {nr} von {gesamt:02d} · Stand {datum}{" · " + inline(m["status"]) if m["status"] else ""}</p>
  <h1>{inline(m['titel'])}</h1>
  <p class="lead">{inline(m['kurz'])}</p>
</section>

<section>
  <h2>Die Frage</h2>
  <div>
    <p>{inline(idx['frage'])}</p>
    <p class="callout">{inline(idx['satz'])}</p>
  </div>
</section>
""")
    if m["problem"]:
        teile.append(f"""
<section>
  <h2>{inline(m['problem_titel'])}</h2>
  <p>{inline(m['problem'])}</p>
</section>
""")
    if m["pruefen"]:
        punkte = "\n".join(f"    <li>{inline(p)}</li>" for p in m["pruefen"])
        teile.append(f"""
<section>
  <h2>Prüfliste</h2>
  <ul>
{punkte}
  </ul>
</section>
""")
    teile.append(belege_abschnitt(nr))
    abschnitte = "\n".join(
        f'      <li><a href="{quelle}#{slug_github(a)}">{inline(a)}</a></li>' for a in m["abschnitte"] if a != m["pruef_titel"])
    navi = []
    if vor:
        navi.append(f'<a href="/methode/{seiten_slug(vor)}">← vorherige Methode</a>')
    navi.append('<a href="/methode/">Übersicht</a>')
    if nach:
        navi.append(f'<a href="/methode/{seiten_slug(nach)}">nächste Methode →</a>')
    teile.append(f"""
<section>
  <h2>Im Volltext</h2>
  <div>
    <p>Diese Seite ist der Einstieg. Begründungen, Beispiele und Grenzen stehen im Volltext —
    eine Regel steht an genau einer Stelle, und das ist das Repo.</p>
    <ul>
{abschnitte}
    </ul>
    <p class="callout"><a href="{quelle}">Volltext lesen: methode/{datei.name}</a><br>
    Stand {datum} · Apache-2.0 · Fehler oder Gegenbeispiel bitte als Issue im Repo.</p>
    {beispiel_zeile(datei.name[:2])}{praxisfall_zeile(datei.name[:2])}{iso_zeile(datei.name[:2])}
    <p class="klein">{" · ".join(navi)}</p>
  </div>
</section>
""")
    teile.append(FUSS)
    return pfad, "".join(teile)


def uebersicht(liste, reihenfolge):
    zeilen = "\n".join(
        f"""      <tr>
        <td class="wb-name"><a href="/methode/{seiten_slug(d.name)}">{idx['nr']} — {inline(idx['kurztitel'])}</a></td>
        <td class="wb-was">{inline(idx['frage'])}<br><strong>{inline(idx['satz'])}</strong></td>
      </tr>""" for d, idx, _ in liste)
    absaetze = "\n".join(f"    <p>{inline(a)}</p>" for a in reihenfolge)
    return "".join([
        kopf("Methode — Wirkarchitektur",
             f"{len(liste)} Methodentexte für Repos, in denen ein KI-Assistent mitschreibt: "
             "Sprint und Write-Scope, Guards, Verifikation, Herkunft, Fremdtext. Apache-2.0.",
             "/methode/"),
        f"""<section class="hero">
  <p class="meta">zfdw-ki-leitplanken · {len(liste)} Methodentexte</p>
  <h1>Methode</h1>
  <p class="lead">Jeder Text beantwortet eine Frage, nennt zuerst das Problem und dann die Regel —
  wer nur die Regel liest, kann sie nicht sinnvoll anpassen. Hier je Methode der Einstieg, der
  Volltext liegt im Repo.</p>
</section>

<section>
  <h2>Übersicht</h2>
  <table class="werkbank">
    <thead class="nur-vorlesen">
      <tr><th scope="col">Methode</th><th scope="col">Frage und wichtigster Satz</th></tr>
    </thead>
    <tbody>
{zeilen}
    </tbody>
  </table>
</section>
{praxisfaelle_abschnitt()}
<section>
  <h2>Reihenfolge</h2>
  <div>
{absaetze}
  </div>
</section>
""",
        FUSS])


# ---------- Ablauf ----------

def erzeuge(repo):
    index, reihenfolge = lies_index(repo)
    dateien = sorted((repo / "methode").glob("[0-9][0-9]_*.md"))
    liste = []
    for d in dateien:
        if d.name not in index:
            sys.exit(f"Abbruch: {d.name} fehlt in der Tabelle von methode/README.md.")
        liste.append((d, index[d.name], lies_methode(d)))
    ausgabe = {}
    for i, (d, idx, m) in enumerate(liste):
        vor = liste[i - 1][0].name if i > 0 else None
        nach = liste[i + 1][0].name if i + 1 < len(liste) else None
        pfad, inhalt = methodenseite(idx["nr"], len(liste), idx, m, d, stand(repo, d), vor, nach)
        ausgabe[SITE / (pfad.lstrip("/") + ".html")] = (pfad, stand(repo, d), inhalt)
    ausgabe[SITE / "methode" / "index.html"] = ("/methode/", max(v[1] for v in ausgabe.values()),
                                                uebersicht(liste, reihenfolge))
    sitemap = "\n".join(f"  <url><loc>{BASIS}{p}</loc><lastmod>{s}</lastmod></url>"
                        for p, s, _ in sorted(ausgabe.values()))
    return ausgabe, sitemap


def sitemap_mit(block):
    alt = (SITE / "sitemap.xml").read_text(encoding="utf-8")
    if SITEMAP_START in alt:
        vorne, rest = alt.split(SITEMAP_START, 1)
        hinten = rest.split(SITEMAP_ENDE, 1)[1]
    else:
        vorne, hinten = alt.split("</urlset>")[0], "\n</urlset>\n"
    return f"{vorne.rstrip()}\n{SITEMAP_START}\n{block}\n{SITEMAP_ENDE}{hinten if hinten.startswith(chr(10)) else chr(10) + hinten}"


def main():
    args = sys.argv[1:]
    pruefen = "--pruefen" in args
    args = [a for a in args if a != "--pruefen"]
    repo = pathlib.Path(args[0] if args else SITE.parent / "zfdw-ki-leitplanken").resolve()
    if not (repo / "methode" / "README.md").exists():
        sys.exit(f"Abbruch: kein zfdw-ki-leitplanken unter {repo}")
    ausgabe, block = erzeuge(repo)
    sitemap_neu = sitemap_mit(block)
    iso_fehler = iso_fundstellen_pruefen(repo)
    if iso_fehler:
        print("ISO/IEC 42001 — diese Fundstellen passen nicht mehr zum Repo:")
        for f in iso_fehler:
            print("  " + f)
        sys.exit(1)
    beispiel_fehler = beispiele_pruefen(repo)
    if beispiel_fehler:
        print("Beispiele — diese Verweise passen nicht mehr zum Repo:")
        for f in beispiel_fehler:
            print("  " + f)
        sys.exit(1)
    praxis_fehler = praxisfaelle_pruefen(repo)
    if praxis_fehler:
        print("Praxisfälle — diese Verweise passen nicht mehr zum Repo:")
        for f in praxis_fehler:
            print("  " + f)
        sys.exit(1)

    if pruefen:
        abweichend = [str(p.relative_to(SITE)) for p, (_, _, inhalt) in ausgabe.items()
                      if not p.exists() or p.read_text(encoding="utf-8") != inhalt]
        vorhanden = {p for p in (SITE / "methode").glob("*.html")}
        abweichend += [str(p.relative_to(SITE)) + " (verwaist)" for p in vorhanden - set(ausgabe)]
        if (SITE / "sitemap.xml").read_text(encoding="utf-8") != sitemap_neu:
            abweichend.append("sitemap.xml")
        if abweichend:
            print("Drift — diese Dateien passen nicht mehr zum Repo:")
            for a in abweichend:
                print("  " + a)
            print("Beheben: werkzeuge/methodenseiten.py, Diff lesen, committen.")
            sys.exit(1)
        print(f"Methodenseiten passen zum Repo ({len(ausgabe)} Seiten).")
        return

    (SITE / "methode").mkdir(exist_ok=True)
    for p, (_, _, inhalt) in ausgabe.items():
        p.write_text(inhalt, encoding="utf-8")
    (SITE / "sitemap.xml").write_text(sitemap_neu, encoding="utf-8")
    print(f"{len(ausgabe)} Seiten geschrieben, Sitemap aktualisiert.")


if __name__ == "__main__":
    main()
