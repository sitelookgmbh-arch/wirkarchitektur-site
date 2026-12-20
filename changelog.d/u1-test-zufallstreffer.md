Fixed
- Test des U1-Checks ohne Zufallstreffer: Die Prüfung, dass keine fremde Zahl aus einem
  Folgeabschnitt erfasst wird, liest nur noch die Zahlenzeilen der Ausgabe. Die Kopfzeile mit der
  zufälligen Commit-Kennung des Test-Repos zählt nicht mehr mit. Ein fest vorgegebener Fall
  (Kennung `b899548`) sichert das ab, die Gegenprobe mit einer 99 in einer Zahlenzeile bleibt rot.
