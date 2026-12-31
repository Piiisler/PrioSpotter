# Änderungen

Alle nennenswerten Änderungen an PrioSpotter. Die Versionen folgen [Semantic Versioning](https://semver.org/lang/de/), der Aufbau folgt [Keep a Changelog](https://keepachangelog.com/de/1.1.0/).

## [0.1.1] - 2026-12-31

Kürzer und übersichtlicher, vor allem im Widget der App Home Assistant.

### Neu

- Aufgaben mit Datum erscheinen erst 7 Tage vorher, einstellbar von 0 bis 365 Tagen. Vorher standen sie immer in der Liste
- Einträge weglassen, zum Beispiel eine eigene Sammelmeldung, die sonst doppelt erscheint
- Bei Aufgaben steht das Datum dabei

### Verbessert

- Kurze Namen: „Küche Fenster offen · 2 °C“ statt „Küche Öffnungssensor Fenster offen · Seit 09:15 offen, draußen 2 °C“
- Termine und Aufgaben zeigen im Widget „Heute“ und „Morgen“ statt „In 18 Stunden“
- Lange Texte enden nicht mehr mitten im Wort
- Anleitung: Was tun, wenn die Liste in der App nicht zur Auswahl steht

## [0.1.0] - 2026-12-31

Erste Version.

- Eine sortierte Liste aus Aufgaben, Benachrichtigungen, Reparaturen, Updates, Fenstern, Türen, Schlössern, Licht, Terminen und Paketen
- Eigene Regeln für jede Entität und eine eigene Liste je Person
- Abhaken und später erinnern
- Dashboard-Karte, Listen für das Widget der App Home Assistant und ein eigenes Widget für Scriptable
