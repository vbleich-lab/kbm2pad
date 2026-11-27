# kbm2pad

**PS5-Spiele über Remote Play mit Tastatur und Maus spielen.**

kbm2pad macht aus Tastatur und Maus einen virtuellen DualShock-4-Controller. chiaki-ng oder die offizielle App „PS Remote Play“ sehen diesen Controller wie ein echtes Gamepad am USB-Kabel und schicken die Eingaben an die PS5.

```
Tastatur / Maus  →  kbm2pad  →  virtueller DualShock 4  →  chiaki-ng oder PS Remote Play  →  PS5
```

Gebaut wurde es für GTA 6, mit eigener Belegung zu Fuß und im Fahrzeug. Die Tasten sind frei belegbar, es läuft also auch mit anderen Spielen.

![Übersicht](docs/uebersicht.png)

## Was es kann

- **Maus als rechter Stick** zum Umsehen und Zielen, mit einstellbarem Tempo, Glättung und Kurve
- **Zwei Belegungen**: eine zu Fuß, eine fürs Fahren (Gas und Bremse auf `W` / `S`)
- **Fahrmodus per `F`**: lang drücken = einsteigen und Fahr-Belegung, kurz tippen = zu Fuß
- **Einblendung im Spielfenster**, die zeigt, welche Belegung gerade gilt
- **Stick-Modus für Minispiele** (z. B. Auto aufknacken): Die Maus bewegt beide Sticks und sie bleiben stehen
- **Greift nur im Spielfenster**: In allen anderen Programmen arbeiten Maus und Tastatur normal
- Oberfläche auf Deutsch, alle Einstellungen werden automatisch gespeichert

## Voraussetzungen

- Windows 10 oder 11 (64 Bit)
- Eine PS5 mit eingeschaltetem Remote Play
- [chiaki-ng](https://github.com/streetpea/chiaki-ng) oder die offizielle App [PS Remote Play](https://remoteplay.dl.playstation.net/remoteplay/lang/de/) von Sony
- Der Treiber ViGEmBus – der Installer von kbm2pad richtet ihn mit ein

## Installation

1. Unter [Releases](../../releases/latest) die Datei **`kbm2pad-Setup.exe`** herunterladen.
2. Die Datei starten. Windows zeigt eine SmartScreen-Warnung, weil die EXE nicht signiert ist: **Weitere Informationen → Trotzdem ausführen**.
3. Im Setup auf **Installieren** klicken. Es kopiert das Programm, installiert den Controller-Treiber (ViGEmBus, fragt einmal nach Administratorrechten) und legt Verknüpfungen an.

Wer nichts installieren möchte, lädt stattdessen `kbm2pad.exe` herunter und startet sie direkt. Fehlt der Treiber, bietet das Programm die Installation an.

## So spielst du

1. **kbm2pad starten.** In der Übersicht muss „DualShock 4 verbunden“ stehen.
2. **chiaki-ng oder PS Remote Play starten** und mit der PS5 verbinden. Immer in dieser Reihenfolge, damit die App den Controller findet. Keinen echten Controller zusätzlich am PC anschließen.
3. **Ins Spielfenster klicken.** Ab jetzt steuern Maus und Tastatur den Controller.
4. **Mit `F8` oder der Windows-Taste** bekommst du Maus und Tastatur zurück.

| Taste | Wirkung |
| --- | --- |
| `F8` | kbm2pad an / aus |
| `F9` | Fahr-Belegung an / aus, ohne eine Taste ans Spiel zu senden |
| `F6` / `F7` | Maus langsamer / schneller |

## Standardbelegung

Jede Taste lässt sich unter **Einstellungen → Tastenbelegung** ändern: Feld anklicken und die neue Taste drücken, Rechtsklick löscht die Belegung.

![Tastenbelegung zu Fuß](docs/tasten-zu-fuss.png)

### Zu Fuß

| Eingabe | Controller |
| --- | --- |
| `W` `A` `S` `D` | Linker Stick (laufen) |
| Maus | Rechter Stick (umsehen, zielen) |
| Linke Maustaste | R2 (schießen) |
| Rechte Maustaste | L2 (zielen) |
| `Leertaste` | □ |
| `Shift` links | ✕ |
| `R` | ○ |
| `F` | △ (ein- / aussteigen) |
| `G` | △ (aussteigen, danach immer zu Fuß) |
| `Tab` | L1 |
| `Q` | R1 |
| `Strg` links | L3 |
| `C` oder mittlere Maustaste | R3 |
| `Alt` links (halten) | langsam gehen |
| Pfeiltasten, Mausrad | Steuerkreuz |
| `Esc` oder `M` | Options |
| `V` | Touchpad |
| `Pos1` | PS-Taste |
| `X` | Stick-Modus an / aus |

### Im Fahrzeug

| Eingabe | Controller |
| --- | --- |
| `W` | R2 (Gas) |
| `S` | L2 (Bremse, rückwärts) |
| `A` `D` | Linker Stick (lenken) |
| Maus | Rechter Stick (Kamera) |
| `Leertaste` | R1 (Handbremse) |
| Linke Maustaste oder `Tab` | L1 |
| Rechte Maustaste oder `Q` | □ |
| `Shift` links | ✕ |
| `R` | ○ |
| `E` oder `Strg` links | L3 (Hupe) |
| `Num 8` / `Num 5` | Linker Stick hoch / runter |
| `F` / `G` | △ (aussteigen) |

![Tastenbelegung im Fahrzeug](docs/tasten-fahren.png)

## Fahrmodus

Das Spiel läuft auf der PS5, deshalb kann kbm2pad nicht erkennen, ob du gerade im Auto sitzt. Die Umschaltung hängt darum an der Taste, mit der du einsteigst:

- **`F` lang drücken** (ab 0,4 s): Einsteigen. Nach 1,5 s gilt die Fahr-Belegung.
- **`F` kurz tippen**: △ ohne Fahrzeug, oder aussteigen. Danach gilt die Belegung zu Fuß.
- **`G`**: Aussteigen, danach gilt immer die Belegung zu Fuß.
- **`F9`**: Belegung von Hand umschalten, falls sie einmal nicht passt.

Oben im Spielfenster zeigt eine kleine Einblendung, welche Belegung gilt:

![Einblendung: ZU FUSS, FAHREN in 1,2 s, FAHREN](docs/einblendung-modus.png)

Haltezeit, Verzögerung, Ton und Einblendung stellst du unter **Einstellungen → Fahrmodus** ein. Dort lässt sich die Automatik auch ganz abschalten.

![Einstellungen Fahrmodus](docs/fahrmodus.png)

## Stick-Modus für Minispiele

Manche Minispiele verlangen, beide Sticks langsam zu bewegen und in einer Stellung zu halten, zum Beispiel beim Aufknacken eines Autos. Dafür gibt es den Stick-Modus:

- **`X`** schaltet ihn ein und aus.
- **Die Maus bewegt den rechten Stick**, und er bleibt stehen, wenn du die Maus loslässt.
- **Der linke Stick folgt spiegelverkehrt**: Maus nach rechts heißt rechter Stick nach rechts, linker nach links.
- **Rechte Maustaste** stellt beide Sticks zurück in die Mitte.

![Einblendung im Stick-Modus](docs/einblendung-stick.png)

Das Spiegeln lässt sich unter **Einstellungen → Maus** abschalten. Dann bewegt die Maus den rechten Stick und mit gehaltener linker Maustaste den linken.

## Maus einstellen

Unter **Einstellungen → Maus** stellst du Tempo, Glättung, Kurve und die Y-Achse ein.

![Einstellungen Maus](docs/maus.png)

Fühlt sich das Zielen träge an, hilft im Spiel selbst am meisten: Zielempfindlichkeit hoch, Totzone so klein wie möglich, Zielbeschleunigung aus.

## Mit PS Remote Play statt chiaki-ng

Unter **Einstellungen → Allgemein → Spielen über** wählst du, in welchem Programm kbm2pad greift. Voreingestellt sind chiaki-ng und PS Remote Play zusammen. Für ein anderes Programm trägst du einen Teil seines EXE-Namens ein.

## Wenn etwas nicht geht

| Problem | Lösung |
| --- | --- |
| „Kein virtueller Controller“ | Der ViGEmBus-Treiber fehlt. Setup noch einmal ausführen oder im Programm auf „Treiber installieren“ klicken, danach kbm2pad neu starten. |
| Das Spiel reagiert nicht | Erst kbm2pad starten, dann chiaki-ng oder PS Remote Play. In der Übersicht muss „Aktiv“ stehen, sobald das Spielfenster vorne ist. |
| Übersicht bleibt auf „Bereit“ | Der Programmname unter Einstellungen → Allgemein passt nicht zum Streaming-Programm. |
| Maus und Tastatur hängen im Spiel fest | `F8` oder die Windows-Taste drücken. |
| Falsche Belegung im Auto oder zu Fuß | `F9` schaltet um. |

## Stand

Geprüft sind die Umsetzung der Eingaben, die Umschaltlogik und die Oberfläche, jeweils mit simulierten Eingaben auf Windows 11. Ein Test in GTA 6 über eine echte PS5-Verbindung steht noch aus – Rückmeldungen dazu sind als [Issue](../../issues) willkommen.

## Aus dem Quellcode starten

Benötigt wird Python 3.11 oder neuer.

```powershell
pip install -r requirements.txt
```

```powershell
python kbm2pad_gui.pyw
```

`pip install vgamepad` richtet dabei auch den ViGEmBus-Treiber ein. Ohne Treiber zeigt `python kbm2pad.py --dry-run` nur die berechneten Controller-Werte an.

Die beiden EXE-Dateien baut `build.ps1` mit PyInstaller in den Ordner `dist`:

```powershell
pip install pyinstaller
```

```powershell
.\build.ps1
```

| Datei | Inhalt |
| --- | --- |
| `kbm2pad.py` | Engine: Tastatur- und Maus-Hooks, Umrechnung, virtueller Controller |
| `kbm2pad_gui.pyw` | Oberfläche und Einblendung |
| `kbm2pad_setup.py` | Installer |
| `build.ps1` | Baut `kbm2pad.exe` und `kbm2pad-Setup.exe` |

## Hinweise

- kbm2pad ist ein privates Hobbyprojekt und steht in keiner Verbindung zu Sony Interactive Entertainment oder Rockstar Games. PlayStation, PS5, DualShock und GTA sind Marken ihrer jeweiligen Inhaber.
- Tastatur und Maus können in Online-Spielen gegen die Regeln des Spiels oder der Plattform verstoßen. Die Nutzung geschieht auf eigene Verantwortung.
- Die EXE-Dateien enthalten Komponenten Dritter: [ViGEmBus und ViGEmClient](https://github.com/nefarius/ViGEmBus) (Nefarius Software Solutions, BSD-3-Clause), [vgamepad](https://github.com/yannbouteiller/vgamepad) (Yann Bouteiller, MIT), [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) (Tom Schimansky, MIT).
