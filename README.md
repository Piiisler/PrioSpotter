<p align="center"><img src="custom_components/priospotter/brand/icon.png" width="120" alt=""></p>

# PrioSpotter

**Deutsch** · [English](README.en.md)

**Zeigt dir, was gerade wichtig ist. In einer Liste, auf dem iPhone und im Dashboard.**

PrioSpotter ist eine Integration für Home Assistant. Sie sammelt Aufgaben, Meldungen, offene Fenster, Termine und mehr an einem Ort und sortiert sie nach Wichtigkeit. Oben steht, worum du dich kümmern solltest, darunter, was nur gut zu wissen ist.

> [!WARNING]
> PrioSpotter ist eine Übersicht, **kein Alarmsystem**. Es verschickt keine Nachrichten. Rauch-, Gas- und Wassermelder müssen sich weiter selbst bemerkbar machen.

![Dashboard-Karte](docs/bilder/uebersicht.png)

*Alle Bilder zeigen ein erfundenes Haus.*

## Was es kann

- **Sortiert von selbst:** 🔴 Alarm, 🟠 Warnung, 🟡 heute erledigen, 🔵 Info, ⚪ Updates
- **Fenster nur, wenn es zählt:** wenn niemand zu Hause ist, Regen oder Sturm kommt oder es kalt ist und schon länger offen
- **Türen, Tore, Schlösser und Licht:** wenn alle weg sind
- **Abhaken heißt erledigt:** Aufgaben und Benachrichtigungen werden dort erledigt, wo sie herkommen. Alles andere bleibt weg, bis sich etwas ändert
- **Später erinnern:** für ein paar Stunden, bis heute Abend, bis morgen oder für eine Woche
- **Eine Liste je Person:** Jeder wählt selbst, was er sieht
- **Eigene Regeln:** zum Beispiel „Gas bestellen“, wenn der Tank unter 20 % fällt

| Quelle | Was erscheint |
|---|---|
| Aufgabenlisten | Offene Einträge, mit Datum ab 7 Tage vorher (einstellbar). Heute fällige und überfällige stehen oben |
| Home Assistant | Benachrichtigungen (Glocke), Reparaturen und Updates |
| Fenster, Türen, Tore, Schlösser, Licht | Siehe oben |
| Kalender | Heute und morgen, ab zwei Stunden vorher oben. Müllabfuhr auf Wunsch schon am Vorabend |
| Pakete | Sensoren, die Pakete zählen |
| Eigene Regeln | Jede Entität in Home Assistant |

## Installieren

[![PrioSpotter im Marketplace öffnen](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Piiisler&repository=PrioSpotter&category=integration)

Oder von Hand: **Einstellungen › Marketplace › Über Link hinzufügen**, `Piiisler/PrioSpotter` eintragen, installieren und Home Assistant neu starten. Du brauchst Home Assistant 2026.11 oder neuer.

## Einrichten

**Einstellungen › Geräte & Dienste › Integration hinzufügen › PrioSpotter.** Drei Schritte, das meiste ist schon vorausgewählt:

1. **Was soll in die Liste?** Aufgabenlisten, Kalender, Pakete und Home Assistant selbst
2. **Fenster, Licht und Wetter**
3. **Für wen ist die Liste?** Name, Inhalt und das Handy mit dem Widget

Danach im Dashboard die Karte **PrioSpotter** hinzufügen (`type: custom:priospotter-card`). Über das Zahnrad änderst du alles, über **Liste hinzufügen** und **Eigene Regel hinzufügen** kommt mehr dazu.

**Etwas steht doppelt in der Liste?** Zum Beispiel jedes offene Fenster einzeln und dazu deine eigene Sammelmeldung. Trage deren Titel unter **Diese Einträge weglassen** ein. An der Quelle ändert sich nichts.

## Widget

![Widget](docs/bilder/widget.png)

Es gibt zwei Wege, beide gehen gleichzeitig:

| | App Home Assistant | Eigenes Widget |
|---|---|---|
| Abhaken im Widget | Ja | Nein |
| Wichtig und Info zusammen | Nein, zwei Listen | Ja |
| Was du brauchst | Nichts extra | Kostenlose App [Scriptable](https://scriptable.app) |

### Mit der App Home Assistant

Lege auf dem Home-Bildschirm das **To-do-Widget** an und wähle die Liste **Wichtig** deiner Person. Wer mag, legt ein zweites mit **Info** daneben. Für den Sperrbildschirm nimmst du das Widget **Details** mit dem Sensor **Wichtigster Eintrag**.

**Die Liste fehlt in der Auswahl?** Die App merkt sich die Listen und kennt neue noch nicht. Öffne in der App **Einstellungen › Widgets › Widget erstellen › Objekt hinzufügen**, zieh die Liste nach unten, bis sie neu geladen ist, und geh ohne zu speichern zurück.

Hast du bei der Einrichtung dein Handy ausgewählt, bittet PrioSpotter es bei Änderungen, die Widgets neu zu laden. Wann das passiert, entscheidet iOS.

### Eigenes Widget

1. Lade [Scriptable](https://scriptable.app) aus dem App Store.
2. Öffne [dieses Skript](docs/widget/PrioSpotter.js), kopiere alles und füge es in Scriptable als neues Skript ein. Nenne es **PrioSpotter**.
3. Erstelle in Home Assistant einen Zugangsschlüssel: **dein Profil › Sicherheit › Langlebige Zugriffstokens**.
4. Starte das Skript einmal in Scriptable und gib Adresse und Zugangsschlüssel ein.
5. Lege auf dem Home- oder Sperrbildschirm ein Scriptable-Widget an und wähle darin **PrioSpotter**.

> [!IMPORTANT]
> Der Zugangsschlüssel öffnet dein Home Assistant wie ein Passwort. Erstelle dafür am besten einen eigenen Benutzer ohne Administratorrechte. Der Schlüssel bleibt im Schlüsselbund deines iPhones. Hast du das iPhone verloren, lösche ihn in Home Assistant.

Das Widget braucht eine Adresse, die auch unterwegs erreichbar ist, oder ein VPN. Ohne Verbindung zeigt es den letzten Stand mit Uhrzeit. Für ein zweites Widget mit einer anderen Liste trägst du deren Sensor **Überblick** als Parameter ein, zum Beispiel `sensor.anna_uberblick`.

## Eigene Meldungen einsortieren

Schreibst du mit einer Automation in eine Aufgabenliste, kannst du die Wichtigkeit mitgeben. Entweder mit einem Zeichen am Anfang (🔴, 🟠, 🟡) oder mit einer Zeile in der Beschreibung:

```yaml
action: todo.add_item
target:
  entity_id: todo.meldungen
data:
  item: Wasser unter der Spüle
  description: |
    Der Sensor in der Küche ist nass.
    prio=alarm
```

Möglich sind `alarm`, `warnung`, `heute` und `info`.

## Aktionen für eigene Automationen

`priospotter.done` und `priospotter.snooze`

## Fehler, Wünsche, Feedback

[**Hier melden**](https://github.com/Piiisler/PrioSpotter/issues/new/choose) und aussuchen, was passt. Du brauchst nur ein kostenloses GitHub-Konto.

Bei Fehlern hilft die Diagnose: **Einstellungen › Geräte & Dienste › PrioSpotter › drei Punkte › Diagnose herunterladen**. Darin stehen nur Zahlen, keine Namen und keine Texte deiner Einträge.

## Datenschutz

PrioSpotter läuft komplett in deinem Home Assistant, ohne Konto und ohne eigene Cloud. Ausgewählte Handys bekommen über die App Home Assistant nur die Bitte, ihre Widgets neu zu laden, ohne Inhalt.

[Änderungen](CHANGELOG.md) · [MIT-Lizenz](LICENSE)
