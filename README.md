# QR-Code-Aufsteller (OpenSCAD-Customizer)

Zweiteiliger, 3D-druckbarer Aufsteller für QR-Codes – für WLAN-Zugang, Bewertungs-Links oder beliebigen Text.
Der QR-Code wird **direkt in OpenSCAD erzeugt** (eingebettete Bibliothek [scadqr](https://github.com/xypwn/scadqr), MIT), es sind keine externen Tools nötig.

| WLAN | Bewerte mich | Free WiFi |
|:---:|:---:|:---:|
| ![WLAN](images/preview_wlan.png) | ![Bewerte mich](images/preview_bewertung.png) | ![Free WiFi](images/preview_freewifi.png) |

## Aufbau

- **Fuß** mit gerundeten Kanten und Nut, rechts offen, links Anschlag
- **Karte** mit QR-Code, Text und optionalem Logo – flach, wird seitlich in den Fuß geschoben (kein Kleber)
- **Rastung**: kleine Nase in der Nut greift in eine Kerbe der Karte – versteckt im Fuß, die Karte lässt sich nicht nach oben herausziehen
- Karte und Fuß sind **seitlich bündig** und wirken wie ein Teil; am Anschlag ist die Karte unten passend ausgespart
- Je Teil **nur ein Farbwechsel** bzw. zwei Filamente
- Zwei Druckvarianten:
  - **Farbwechsel** (ohne AMS): Motiv erhaben, Farbwechsel auf Schichthöhe
  - **AMS**: Motiv bündig eingelegt, Karte mit Sichtseite nach unten gedruckt
- Karte und Fuß werden auf **getrennten Druckplatten** gedruckt
- Optimiert für 0,4-mm-Düse

## Customizer-Parameter

### Ausgabe
| Parameter | Beschreibung |
|---|---|
| `part` | `karte` (Druckplatte 1), `fuss` (Druckplatte 2) oder `vorschau` (zusammengebaut, nur Ansicht) |
| `variant` | `farbwechsel` (ohne AMS) oder `ams` (Motiv bündig eingelegt) |
| `color_part` | `alle`, `koerper` oder `motiv` – Export einzelner Farben, falls der 3MF-Export keine Farben unterstützt |

### Vorlage
| Parameter | Beschreibung |
|---|---|
| `preset` | `eigen` (Werte aus „QR-Inhalt“ und „Text & Logo“), `wlan`, `bewertung`, `freewifi` – siehe [Vorlagen](#vorlagen) |

### QR-Inhalt
| Parameter | Beschreibung |
|---|---|
| `qr_mode` | `wlan` (WLAN-Zugangsdaten) oder `link` (URL / beliebiger Text) |
| `wifi_ssid` | WLAN-Name |
| `wifi_password` | WLAN-Passwort (Sonderzeichen `\ ; , : "` werden automatisch maskiert) |
| `wifi_security` | `WPA` (WPA/WPA2/WPA3), `WEP` oder `nopass` (offen) |
| `link` | URL oder Text bei `qr_mode = link` |
| `error_correction` | `L` / `M` / `Q` / `H` – **L** ergibt die gröbsten, am besten druckbaren Module |

### Größe & Form
| Parameter | Bereich | Beschreibung |
|---|---|---|
| `qr_size` | 30–120 mm | Kantenlänge des QR-Codes |
| `qr_margin` | 2–15 mm | Ruhezone um den Code (automatisch mind. 2 Module) |
| `angle` | 60–90° | Neigung der Karte zur Waagerechten (Standard 70°) |
| `card_thickness` | 2–5 mm | Kartendicke = Höhe des Farbwechsels der Karte |
| `card_radius` | 0–15 mm | Eckenradius der Karte |
| `relief_height` | 0,2–1,6 mm | Höhe bzw. Tiefe von QR, Text und Logo (Vielfaches der Schichthöhe) |
| `base_front` | 10–50 mm | Platz vor der Karte auf dem Fuß (für Logo/Text); Fußbreite = Kartenbreite, Fußtiefe ergibt sich automatisch |
| `base_radius` | 2–20 mm | Eckenradius des Fußes |

### Text & Logo
| Parameter | Beschreibung |
|---|---|
| `label` / `label_size` | Text unter dem QR-Code (leer = kein Text); zu lange Texte werden automatisch verkleinert |
| `base_text` / `base_text_size` | Text vorne auf dem Fuß (leer = kein Text) |
| `font` | Schriftart für die Texte |
| `logo` | `kein`, `wlan`, `stern`, `herz`, `zeichen` |
| `logo_char` / `logo_font` | Unicode-Zeichen für `logo = zeichen` (z. B. ☕ ♥ ★ ✈ ☎ ✉ ⌂) – muss in der Schriftart enthalten sein, nur einfarbige Glyphen |
| `logo_position` | `karte` (über dem QR-Code) oder `fuss` (vorne auf dem Fuß) |
| `logo_size` | Logo-Größe in mm |

### Passung
| Parameter | Beschreibung |
|---|---|
| `tolerance` | Spiel je Seite zwischen Karte und Nut (PLA: 0,15–0,25 mm) |
| `slot_depth` | Wie tief die Karte im Fuß steckt |

### Konsolen-Ausgabe
Beim Rendern gibt OpenSCAD QR-Version, Modulgröße, Maße sowie (Variante Farbwechsel) die **Z-Höhen für den Farbwechsel** von Karte und Fuß aus.
Ist ein Modul kleiner als 1,6 mm (4 × Düse), erscheint eine Warnung – dann `qr_size` erhöhen oder Fehlerkorrektur `L` wählen.

## Vorlagen

Die drei Beispiele sind direkt in `qr_stand.scad` hinterlegt (Parameter `preset`, keine JSON-Datei nötig).
Eine Vorlage überschreibt QR-Inhalt, Texte und Logo; Größe, Form, Variante und Passung bleiben einstellbar.

| `preset` | Inhalt |
|---|---|
| `wlan` | Beispiel-WLAN `Gast-WLAN` / `Willkommen123`, Text „Gäste-WLAN“ auf dem Fuß |
| `bewertung` | „Bewerte mich!“ – Link zum MakerWorld-Profil (Platzhalter `@DEIN-PROFIL` im Code ersetzen) |
| `freewifi` | Beschriftet als „Free WiFi“ – der Code führt aber zu einem Rickroll 🎵 |

**Eigene Daten** (echtes WLAN-Passwort usw.) optional als OpenSCAD-Preset in `qr_stand.local.json` speichern – die Datei ist per `.gitignore` ausgeschlossen.

## Drucken

Schichthöhe 0,2 mm, keine Stützen. Karte und Fuß liegen auf **getrennten Druckplatten**.
Die fertigen Bambu-Studio-Projekte aus `build.bat 3mf` enthalten bereits beide Platten (Platte 1 Fuß, Platte 2 Karte), die Druckeinstellungen aus `tools/qr_stand_template.3mf` und – bei der Variante Farbwechsel – den Farbwechsel je Platte.

**Variante Farbwechsel**
1. Karte: Sichtseite oben, Grundfarbe Weiß, bei `Z = card_thickness` Wechsel auf Schwarz.
2. Fuß: neutrale Farbe (z. B. Grau), bei `Z = Fußhöhe` Wechsel auf Schwarz (nur bei Text/Logo auf dem Fuß).

**Variante AMS**
1. Karte liegt mit der Sichtseite nach unten (Motiv gespiegelt, bündig eingelegt) – Grundkörper und Motiv als ein Objekt mit zwei Teilen laden und Filamente zuweisen.
2. Fuß wird aufrecht gedruckt, Motiv oben bündig eingelegt.

Anschließend die Karte seitlich in den Fuß schieben.

## Tools

`tools\build.bat` (Windows, benötigt OpenSCAD – Pfad ggf. per `set OPENSCAD=...` setzen):

| Aufruf | Aktion |
|---|---|
| `build.bat` | Menü |
| `build.bat render` | Vorschaubilder der Vorlagen → `images\preview_*.png` |
| `build.bat 3mf` | Bambu-Projekt je Vorlage und Variante → `makerworld\3mf\qr_stand_<vorlage>_<farbwechsel\|ams>.3mf` |
| `build.bat all` | beides, Bilder zusätzlich nach `makerworld\images\` |
| `build.bat local` | eigene Presets aus `qr_stand.local.json` → `export\` (Bambu-Projekte + PNG, optional) |

Der 3MF-Export nutzt `tools\make_3mf.py` (**Python 3** nötig, nur Standardbibliothek). Das Skript übernimmt Drucker-, Filament- und Druckeinstellungen sowie die Platzierung aus `tools\qr_stand_template.3mf` und setzt:
- Platte 1 = Fuß, Platte 2 = Karte
- Farbwechsel: beide Teile Filament 1, Farbwechsel (M600) automatisch an der ersten Motiv-Schicht je Platte
- AMS: Grundkörper Filament 1, Motiv Filament 2

Andere Drucker-/Filamenteinstellungen: Vorlage in Bambu Studio öffnen, anpassen, als `tools\qr_stand_template.3mf` speichern.

Vorschau-Farben: QR/Text schwarz, Karte weiß, Fuß und Einsteckbereich neutral grau.

## Lizenz

Siehe [LICENSE](LICENSE). Eingebettete QR-Bibliothek: scadqr © 2024 Darwin Schuppan, MIT-Lizenz.
