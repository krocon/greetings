# Leitfaden für LLMs: Videos für `apps/web/public/<vorlage>/` generieren

Dieses Dokument ist als direkte Arbeitsgrundlage (Kontext-/System-Dokument) für ein LLM gedacht, das neue Videomotive für das Grußkarten-Portal **Winterpost** konzipiert, Prompt-Pakete für KI-Videogeneratoren (z. B. Veo, Sora, Kling, Runway, Luma, Hailuo) schreibt, `ffmpeg`-Nachbearbeitung erstellt oder prozedurale Blender-Szenen unter `tools/card-film/` entwirft.

---

## 1. Kernprinzip: Wie das Portal deine Videos verwendet

Ein Kartenmotiv im Ordner `/Users/marckronberg/dev.nosync/greetings/apps/web/public/<vorlage>/` ist **kein fertiger Grußfilm mit eingebranntem Text**, sondern eine **interaktive, sprachfreie Hintergrund-Bühne**:

1. **Vor dem Öffnen**: Der Empfänger sieht `hoch-start.jpg` bzw. `quer-start.jpg` mit dem Knopf *„Karte öffnen“* in der Bildmitte.
2. **Nach dem Klick (0,0 s – 11,0 s)**: `hoch-film.mp4` bzw. `quer-film.mp4` läuft synchron mit `musik.m4a`.
3. **Ab exakt `9,6 s` (Frame 288)**: Die App blendet automatisch einen halbtransparenten Farbschleier (Gradient) und nacheinander **Empfänger** (`9,6 s`), **Grußtext** (`10,3 s`) und **Absender** (`11,1 s`) als HTML-Text (bzw. beim MP4-Export als Canvas-Ebene) über das Video ein.
4. **Ab exakt `11,0 s` (Frame 330)**: Die App schaltet nahtlos auf `hoch-schleife.mp4` bzw. `quer-schleife.mp4` um und spielt diese **4,0-Sekunden-Schleife endlos** weiter, während der Empfänger den Gruß liest.
5. **MP4-Download im Browser**: `apps/web/src/app/video-export/render-card.ts` hängt `film` (11 s) und **2 bis 6 Wiederholungen** von `schleife` (je 4 s) zusammen (= **19 bis 31 Sekunden** Gesamtlänge, je nach Textlänge) und rechnet Schleier, Text, optionale Partikel und Musik ein.

**Wichtigste Konsequenz:**
- **NIEMALS** Text, Buchstaben, Grußformeln, Logos, Wasserzeichen oder Jahreszahlen ins Video generieren.
- Die Handlung muss **vollständig ohne Worte** funktionieren (das Portal unterstützt **41 europäische Sprachen**).
- Die finale Komposition muss **spätestens bei 9,6 s stillstehen** und eine saubere, ruhige **Text-Freifläche** lassen.

---

## 2. Dateistruktur & Namensregeln in `apps/web/public/`

Für eine neue Vorlage `<vorlage>` (Beispiel: `sommerfest`) werden folgende Dateien benötigt:

```text
apps/web/public/
├── vorschau-<vorlage>.jpg          # 1200 × 630 JPEG (Open-Graph / WhatsApp-Linkvorschau)
└── <vorlage>/
    ├── hoch-film.mp4               # 960 × 1280 (3:4), 30 fps, exakt 11,0 s (330 Frames), stumm
    ├── hoch-schleife.mp4           # 960 × 1280 (3:4), 30 fps, exakt  4,0 s (120 Frames), stumm, nahtloser Loop
    ├── hoch-start.jpg              # 960 × 1280 JPEG, Frame 0 von hoch-film.mp4
    ├── hoch-ende.jpg               # 960 × 1280 JPEG, Frame 0 von hoch-schleife.mp4 (= Ende hoch-film)
    ├── quer-film.mp4               # 1600 × 900 (16:9), 30 fps, exakt 11,0 s (330 Frames), stumm
    ├── quer-schleife.mp4           # 1600 × 900 (16:9), 30 fps, exakt  4,0 s (120 Frames), stumm, nahtloser Loop
    ├── quer-start.jpg              # 1600 × 900 JPEG, Frame 0 von quer-film.mp4
    ├── quer-ende.jpg               # 1600 × 900 JPEG, Frame 0 von quer-schleife.mp4 (= Ende quer-film)
    └── musik.m4a                   # AAC-LC, 48 kHz, Stereo, 160 kbps, -16 LUFS, 55–76 s, Thema ab 9,6 s
```

### Strenge Namensregel für `<vorlage>`
- **Nur ASCII-Kleinbuchstaben `a–z`**, **1 bis maximal 20 Zeichen** (keine Ziffern, keine Bindestriche, keine Unterstriche, keine Umlaute).
- Grund: `apps/api/prisma/schema.prisma` (`@db.VarChar(20)`), `apps/web/src/app/static/card-code.ts` (`/^([a-z]+)-.../`), `apps/web/src/app/admin/admin.ts` (`/^[a-z]{1,20}$/`).

---

## 3. Format, Seitenverhältnis & die 9:16-vs.-3:4-Regel (KRITISCH)

### A. Was der Code aktuell technisch erwartet
In `apps/web/src/app/video-export/formats.ts` und `tools/card-film/bausteine.py` sind exakt zwei Formate fest hinterlegt:

| Datei-Präfix | Auflösung | Seitenverhältnis | Einsatz |
| --- | --- | --- | --- |
| `hoch-*` | **`960 × 1280`** | **3:4** (Hochformat) | Smartphones, Hochformat-MP4-Export, Desktop-Editor-Vorschau |
| `quer-*` | **`1600 × 900`** | **16:9** (Querformat) | Desktop/Tablet (`min-aspect-ratio: 1/1`), Querformat-MP4-Export, OG-Vorschau |

### B. Warum du im Hochformat trotzdem **für 9:16 komponieren** musst
Im Web-Player (`apps/web/src/app/card-view/card-view.css`) wird das Hochformat-Video mit:
```css
object-fit: cover;
object-position: 50% 100%;
```
eingepasst (unten mittig verankert!). Das bedeutet:
- Auf einem **9:16-Smartphone** werden links und rechts zusammen **25 %** der 3:4-Breite abgeschnitten → sichtbar sind nur die **mittleren 75 %** (`x = 12,5 % .. 87,5 %`).
- Auf **schmalen modernen Handys** (9:19,5 bis 9:20, z. B. 360×740 / iPhone) sind sogar nur die **mittleren ~65 % (≈ zwei Drittel, `x = 17 % .. 83 %`)** sichtbar!
- **Kompositionsregel (9:16-Kernzone im 3:4-Frame):**
  - Alle Hauptfiguren, das Hauptmotiv und jede wichtige Pointe müssen **zwingend in den mittleren 65 % der Bildbreite** und **im unteren Bildbereich** sitzen.
  - Die äußeren je ~17 % links und rechts sind reiner **Umgebungs-Rand („Bleed“)** für 3:4-Tablets, den Desktop-Editor und den 3:4-MP4-Export — dort dürfen keine abgeschnittenen Köpfe oder Handlungsträger stehen.

### C. Achtung Falle bei KI-Videogeneratoren, die nur **9:16** liefern!
Viele KI-Videogeneratoren (Veo, Sora, Runway, Kling, Luma) erzeugen Hochformat standardmäßig nur in **9:16** (`720×1280` oder `1080×1920`), nicht in 3:4 (`960×1280`).

> **STOPP – NIEMALS eine 9:16-MP4 direkt als `hoch-film.mp4` ablegen!**
> `apps/web/src/app/video-export/render-card.ts` zeichnet jeden Frame per `sample.draw(context, 0, 0, width, height)` direkt auf `960 × 1280`. Eine 9:16-Datei wird im MP4-Export dadurch **um +33 % in die Breite verzerrt** (alles wirkt plattgedrückt/breit), und im Desktop-Editor schneidet `object-position: 50% 100%` die **oberen 25 %** ab!

**Drei saubere Workflows für 9:16-Generatoren:**

1. **Workflow 1 (Empfohlen – nativ kompatibel mit unverändertem Portal): 3:4-Keyframes → 3:4-Video (oder Outpainting)**
   - Erzeuge Start- und End-Keyframe im Bildgenerator direkt in **3:4** (z. B. `960×1280` oder `1200×1600`), aber komponiere alle Hauptmotive streng in der **mittleren 9:16-Safe-Zone**.
   - Nutze Image-to-Video mit einem Modell, das das Seitenverhältnis des Eingabebildes beibehält (3:4), **oder** erweitere ein fertiges 9:16-Video bzw. seine Keyframes per Outpainting seitlich auf 3:4.
2. **Workflow 2 (Wenn der Generator strikt nur 9:16 ausgibt – Center-Crop von 9:16 auf 3:4):**
   - Komponiere das 9:16-Video bewusst mit **Extra-Headroom** (oben ~15 % und unten ~10 % reiner Rand/Himmel/Boden, der wegfallen darf) und schneide per `ffmpeg` auf `960×1280` (3:4) zu — **wichtig**: Nach dem Beschnitt müssen die oberen **43–47 %** des resultierenden 3:4-Frames weiterhin ruhige Textfläche sein!
3. **Workflow 3 (Code-Anpassung, falls das Portal dauerhaft auf natives 9:16 umgestellt werden soll):**
   - Nur wenn der Projektinhaber explizit auf reines 9:16 umstellen möchte: `SIZE.hoch` in `apps/web/src/app/video-export/formats.ts` (z. B. `720×1280` oder `1080×1920`) anpassen **und** `sample.draw(...)` in `render-card.ts` auf seitenverhältnistreues Cover-Cropping umstellen, sowie im Desktop-Editor prüfen, dass `hoch` nicht zu schmal/beschnitten wirkt. Ohne diese Codeänderung bleibt **`960×1280` (3:4)** Pflicht.
   - *(Hinweis: Für eigenständige WhatsApp-Status-/Story-Videos **außerhalb** des Portals nutzt das Projekt bereits `1080×1920` (9:16, 15 s / 450 Frames), siehe `tools/card-film/funkelstart.py` und `tools/card-film/lichtbluete.py`.)*

---

## 4. Exakte Lauflänge, Zeitleiste & Dramaturgie (Takt `9,6 s`)

Die Timings sind fest mit Frontend, MP4-Export und Musik verdrahtet (`GREETING_AT = 9.6`, `THEME_AT = 9.6`, `FPS = 30`):

| Zeit | Frames (30 fps) | Datei | Was im Bild passieren muss | Was die App / Musik macht |
| --- | --- | --- | --- | --- |
| **0,0 s** | Frame `0` | `*-start.jpg` & Start `*-film.mp4` | **Starkes Eröffnungsbild!** Neugier wecken, Welt zeigen, Pointe noch **nicht** verraten. Mitte darf nicht von wichtigen Gesichtern überlagert sein (dort schwebt der *„Karte öffnen“*-Button). | Standbild + „Karte öffnen“-Knopf. Nach Klick starten Film & Musik synchron. |
| **0,0 – 7,5 s** | `0 – 225` | `*-film.mp4` | **Akt 1: Reise / Aufbau.** Sanfte, kontinuierliche One-Take-Kamerabewegung (Anflug, Gleiten, Verfolgen eines Objekts oder Aufbau einer Szene). **Keine harten Schnitte!** | Musikalische Einleitung begleitet das Bildtempo. |
| **7,5 – 9,5 s** | `225 – 285` | `*-film.mp4` | **Akt 2: Ankunft & Zündung.** Die Kamera gleitet weich in ihre **endgültige Zielposition** und bremst vollständig ab. Der Auslöser startet (Lichter gehen an, Figur bewegt sich, Countdown erreicht 1, Rakete steigt). | Musik baut Spannung/Auftakt auf (z. B. Harfen-Glissando, Auftakt). |
| **9,6 s** | **Frame `288`** | `*-film.mp4` | **DER HÖHEPUNKT (Reveal)!** Magischer Moment exakt hier: Baum erstrahlt, Maske fällt, Ei landet im Nest, Kuss / Mitternacht, Feuerwerk blüht auf. **Kamera steht ab hier komplett still!** | **Schleier blendet ein** (`1,8 s`), **Empfänger** erscheint (`9,6 s`), **Hauptthema der Musik** setzt exakt ein! |
| **9,6 – 11,0 s** | `288 – 329` | `*-film.mp4` | **Akt 3: Ausschwingen.** Die große Aktion klingt ab und geht nahtlos in den ruhigen Endzustand über. | `10,3 s`: Grußtext blendet ein; `11,1 s`: Absender blendet ein; ab `9,6 s` ggf. Schnee/Glühwürmchen-Overlay. |
| **11,0 – 15,0 s** | `330 – 449` | `*-schleife.mp4` | **Endlosschleife (exakt 4,0 s / 120 Frames).** Kamera **100 % statisch**. Nur sanftes Leben: flackernde Lichter, wiegender Wind, Atem-/Ohrzucken, aufsteigender Rauch, zyklisches Feuerwerk, treibende Blütenblätter. **Frame 449 muss nahtlos an Frame 330 anschließen!** | Läuft im Browser endlos; im MP4-Export 2× bis 6× wiederholt (Gesamtdauer 19–31 s). |

### Tipps für KI-Videogeneratoren mit kürzerer Clip-Länge (5 s / 6 s / 8 s / 10 s)
- **Nie einen einzelnen 5-s-Clip einfach auf 11 s verlangsamen** (wirkt unnatürlich träge).
- **Empfohlene 3-Clip-Kette per First-Frame/Last-Frame (Keyframe-Chaining):**
  1. **Clip 1 (`0,0 – 5,5 s`)**: Start-Keyframe → Zwischen-Keyframe (Anflug/Reise).
  2. **Clip 2 (`5,5 – 11,0 s`)**: Letzter Frame von Clip 1 → **End-Keyframe** (Ankunft, Reveal bei ~9,6 s, Kamera steht ab ~9,2 s still).
  3. **Clip 3 (`4,0 s` Loop)**: **Erster Frame = letzter Frame = End-Keyframe von Clip 2** (z. B. Kling/Luma/Runway/Veo First+Last-Frame-Modus, Prompt: *„static locked-off camera, subtle continuous ambient motion, seamless loop“*).
- **Fallback, falls der Loop am Übergang minimal springt**: 5–6 Sekunden statisches Endmaterial generieren und mit `ffmpeg` einen weichen 0,5–0,8 s Crossfade-Loop auf exakt `4,0 s` (`120` Frames) bauen (Befehl siehe Abschnitt 8).

---

## 5. Platz für Text am Ende — Exakte Safe Zones & Kontrast

Diese Werte stammen direkt aus `apps/web/src/app/card-view/card-view.css`, `apps/web/src/app/card-tone.ts` und `apps/web/src/app/video-export/render-card.ts`:

### A. Hochformat (`hoch`: `960 × 1280`, 3:4 mit 9:16-Handy-Ausschnitt)

```text
 0 % ┌───────┬──────────────────────────┬───────┐
     │ Bleed │   TEXTZONE (0 % – 43 %)  │ Bleed │  ← Schleier deckt 0–47 % ab
     │(links)│   Empfänger / Gruß /     │(rechts│    (max. Deckkraft 0–27 %,
     │       │   Absender zentriert     │       │     läuft bei 47 % auf 0 % aus)
43 % ├ ─ ─ ─ ┼──────────────────────────┼ ─ ─ ─ ┤  ← HIER DARUNTER BEGINNT DAS MOTIV
47 % ├───────┼──────────────────────────┼───────┤
     │       │                          │       │
     │       │   HAUPTMOTIV-ZONE        │       │  ← Figuren, Baum, Haus, Pointe
     │       │   (mittlere 65–75 %      │       │    IMMER hier zentriert!
     │       │    Breite = 9:16-Handy!) │       │    (Editor-Thumbnail 3:2 zeigt
88 % │       │                          │       │     Bereich um 50% / 80% Höhe)
     ├ ─ ─ ─ ┴──────────────────────────┴ ─ ─ ─ ┤
100% └──────────────────────────[ ⏮ ][ ⏸ ][ 🔊 ]┘  ← Untere 10–12 %: UI-Buttons
     0%     17%                        83%    100%
```

**Regeln fürs Schlussbild im Hochformat:**
- **Obere 43–47 % (`y = 0 % .. 47 %`)**: Ruhige, weitgehend homogene Fläche — z. B. dunkler Sternenhimmel, sanft verschwommene Baumkronen, weicher Nebel/Dunst, ruhiger blauer Tageshimmel oder sanfte Blütenzweige im Bokeh. **Keine** Gesichter, keine Hauptobjekte, keine kontrastreichen Kanten oder hell blitzendes Haupt-Feuerwerk genau in der Textmitte (`y = 8 % .. 38 %`).
- **Untere 53 % (`y = 47 % .. 100 %`)**: Bühne für das Hauptmotiv. Auf schmalen Smartphones ist der Boden unten verankert (`object-position: 50% 100%`).
- **Mittlere 65 % Breite (`x = 17 % .. 83 %`)**: Pflichtbereich für alle wichtigen Figuren und Requisiten (links/rechts darf auf 9:16-Handys beschnitten werden).
- **Untere 10–12 %**: Keine winzigen, handlungsentscheidenden Details (dort liegen die Glasknöpfe für Neustart/Pause/Ton).

### B. Querformat (`quer`: `1600 × 900`, 16:9)

```text
     0%                  36%       50%                     74%             100%
 0 % ┌────────────────────┼─────────┬───────────────────────────────────────┐
     │                    │         │                                       │
     │     HAUPTMOTIV     │  Überg. │        TEXTZONE (50 % – 100 %)        │
     │   zentriert bei    │  34–52% │      Empfänger / Gruß / Absender      │
     │     x ≈ 30–36 %    │         │         zentriert bei x = 74 %        │
     │                    │         │      (Schleier ab 34 %, stark ab 66 %)│
     │                    │         │                                       │
88 % │                    │         │                                       │
     │                    │         │                          [⏮][⏸][🔊]   │
100% └────────────────────┴─────────┴───────────────────────────────────────┘
```

**Regeln fürs Schlussbild im Querformat:**
- **Linke Hälfte (`x = 10 % .. 46 %`, optisches Zentrum bei `~35 %`)**: Hauptmotiv und Figuren (`object-position: 36% 100%`).
- **Rechte Hälfte (`x = 50 % .. 100 %`)**: Ruhiger, auslaufender Hintergrund (Wald, Nachthimmel, unscharfer Garten, dunkle Wand/Fassade im Schatten), auf dem der Gruß und das OG-Vorschaubild (`vorschau.swift`, Text bei `x = 75,2 %`) sauber stehen.

### C. Farbton (`night` vs. `day`) & Overlay (`snow` / `fireflies` / `none`)
Wähle **vor** der Videogenerierung den Ton, damit die Textzone farblich perfekt zum Schleier der App passt:

- **`night` (Standard)** — Abend, Blaue Stunde, Nacht, warme Innenräume:
  - App-Schleier: **Nachtblau `#10182f`** (`rgb(16, 24, 47)`), Text **Warmweiß `#fff4dc`**, Absender **Laternen-Gold `#ffc766`**.
  - **Farbregel für die Textzone**: Dunkles Nachtblau, Indigo, tiefes Tannengrün oder dunkles Warmbraun. Vermeide weiße/grelle Flächen im oberen Drittel (sonst entsteht ein grauer Kontrastbruch mit dem nachtblauen Schleier).
- **`day` (Tageslicht)** — Frühling, Sommer, Strand, heller Morgen (in `apps/web/src/app/card-tone.ts` eintragen!):
  - App-Schleier: **Warmes Cremeweiß `#fff7e6`** (`rgb(255, 247, 230)`), Text **Dunkelbraun `#2f2416`**, Absender **Terrakotta `#a3360f`**.
  - **Farbregel für die Textzone**: Heller blauer Himmel, warmes Morgengegenlicht, Pastellwolken oder helle Blüten im Dunst. Keine dunklen Objekte im oberen Bereich!
- **Partikel-Overlay (`apps/web/src/app/card-overlay.ts`)**:
  - Standard ohne Eintrag ist `'snow'` (CSS/Canvas-Schneeflocken ab 9,6 s).
  - Wenn dein KI-Video bereits eigenen Schnee, Regen, Konfetti, Blütenblätter oder Funken enthält (oder nicht winterlich ist), **immer `'none'`** in `card-overlay.ts` eintragen, damit keine fremden CSS-Flocken darüberliegen!

---

## 6. Visueller Stil, Atmosphäre & Handlungs-Archetypen

### A. Der Winterpost-Hausstil (Standard für nahtlose Konsistenz mit den 19 bestehenden Karten)
Wenn das neue Motiv harmonisch neben *Winterwald, Alpendorf, Mondnacht, Mitternachtskuss, Kullerei, Schafspelz* wirken soll:
- **Look & Materialität**: Handgemachtes **3D-Miniatur-Diorama / Bilderbuch-Stop-Motion** mit weichen **Filz-, Woll-, Holz- und Papiertexturen** (hohe Rauheit, subtiler Filz-Sheen, keine glatte Plastik-Optik).
- **Figuren**: Liebenswerte, stilisierte Filzfiguren mit einfachen, ausdrucksstarken Proportionen (z. B. das wiederkehrende Paar *Fuchs und Hase unter gemeinsamem rotem Schal*, oder thematisch passende Filzfiguren wie Osterhase, Küken, Wichtel, Schneemann, Liebespaar im Wintermantel).
- **Licht & Farbe**: Starke **Warm-Kalt-Kontraste** — kühle, tiefe Atmosphäre (Nachtblau, Mondlicht, Morgendunst) gegen warme, einladende Lichtinseln (Laternen, Kerzen, erleuchtete Fenster, Lichterketten, warmes Gegenlicht). Filmischer Kontrast (`AgX High Contrast`-Anmutung), weicher Bloom um Lichtquellen, dezente Schärfentiefe (Bokeh).
- **Alternative, bewusst illustrierte Stile**: Falls ein neuer Stil gewünscht ist (z. B. gemaltes **Aquarell-/Gouache-Bilderbuch** mit warmen Linien), muss derselbe Stil über alle 15 Sekunden 100 % konstant bleiben. **Vermeiden:** generischer Stock-Fotorealismus, künstlicher Neon-/Cyberpunk-Look, „Uncanny Valley“-Menschengesichter, überladene CGI-Effekte.

### B. Bewährte Handlungs-Archetypen (für 11 s + 4 s)
1. **Der Anflug („Ankommen“)** *(z. B. Winterwald, Alpendorf, Heimweg, Wichtelfest)*:
   Weiter Blick über Landschaft → langsames Herabgleiten entlang eines Weges/Tals/Allee → Ankunft am warmen Ziel → bei `9,6 s` erstrahlen Lichter/Fenster/Baum.
2. **Die stille Pointe („Schmunzeln“)** *(z. B. Kaminpanne, Lichtersalat, Schafspelz)*:
   Einstieg deutet ein kleines Rätsel an → Kamera nähert sich → bei `9,6 s` folgt die liebevolle Enthüllung/Aktion (Schalter wird gedrückt, Ohren ploppen hoch, Versteck fliegt auf).
3. **Das bewegte Leitmotiv („Spur & Verwandlung“)** *(z. B. Kullerei, Mondnacht)*:
   Ein bewegtes Element (rollendes Ei, fliegender Schlitten, treibendes Papierboot, leuchtender Papierflieger) zieht eine Spur durch die Welt und weckt unterwegs Lichter oder Blüten → landet bei `9,6 s` im Ziel.
4. **Der große Moment („Spannung & Entladung“)** *(z. B. Mitternachtskuss, Grandhotel, Blumenwalzer)*:
   Intime Bühne mit klarem Aufbau (Warten, Annäherung, Countdown, Tanz) → emotionaler Höhepunkt exakt bei `9,6 s` (Umarmung, Mitternacht, Feuerwerk, Kerzen zünden) → ruhiges Nachleuchten im Loop.

### C. Harte Ausschlusskriterien (Negative Rules)
- **Kein Text, keine Schriftzüge, keine Zahlen, keine Untertitel, keine Wasserzeichen.**
- **Keine Jump-Cuts oder Szenenwechsel** — immer eine einzige durchgehende, fließende Kameraeinstellung (One-Take).
- **Keine sprechenden Münder / Lip-Sync** (sprachübergreifende Karten).
- **Keine Kamerabewegung in den letzten 1,5 Sekunden des Films oder in der Schleife** (sonst wirkt der Übergang in die Schleife ruckelig und der Grußtext wird schwer lesbar).
- **Keine neuen Objekte, die nach 9,6 s plötzlich durchs Bild laufen oder in die Textzone ragen.**

---

## 7. Prompt-Vorlagen für das LLM (Copy-and-Adapt)

Wenn du als LLM beauftragt wirst, ein neues Kartenmotiv für `apps/web/public/<vorlage>/` zu entwerfen, erzeuge **immer zuerst ein Kurz-Briefing** und daraus die **englischen Produktions-Prompts** (Bild- & Videogeneratoren folgen englischen Prompts deutlich präziser).

### Schritt 1: Kurz-Briefing (immer vorab festlegen)
```yaml
slug: "<nur a-z, max 20 Zeichen>"
anlass_labels: ["<z. B. birthday, thankYou, easter, christmas, newYear>"]
tone: "night | day"
overlay: "none | snow | fireflies"
stil: "Winterpost 3D felt diorama | painterly storybook watercolor | ..."
startbild_hook_0s: "<Was weckt im Standbild sofort Neugier?>"
reise_0_bis_8s: "<Ein durchgehender Kamerazug ohne Schnitt>"
reveal_bei_9_6s: "<Der magische Moment / Auslöser exakt bei 9,6 s>"
schleife_11_bis_15s: "<Statische Kamera, welche sanfte Bewegung loopt 4 s endlos?>"
textzone_hoch: "<Was füllt ruhig die oberen 45 % im Hochformat?>"
textzone_quer: "<Was füllt ruhig die rechte Hälfte ab 50 % im Querformat?>"
```

### Schritt 2: Keyframe-Prompt (Schlussbild zuerst entwerfen!)
Entwirf das **Schlussbild (`ende`) zuerst**, damit Textzone und 9:16-Safe-Zone garantiert sitzen — und leite daraus das Startbild ab.

**Template – Schlussbild Hochformat (`3:4` mit 9:16-Safe-Zone):**
```text
Handcrafted 3D miniature storybook diorama in tactile needle-felted wool and matte wood textures,
cinematic warm-cool lighting, gentle volumetric haze, subtle bloom around practical lights,
soft filmic depth of field, AgX high-contrast cozy atmosphere.

COMPOSITION (CRITICAL, 3:4 portrait frame designed for 9:16 mobile center-crop):
- Place the ENTIRE main subject and all characters strictly in the LOWER HALF (bottom 50% of the frame)
  and horizontally centered within the MIDDLE 65% of the width (leave generous atmospheric side margins
  that can safely be cropped on narrow 9:16 smartphones).
- Keep the ENTIRE TOP 45% of the frame calm, clean, uncluttered, and low-detail:
  [FOR night: deep twilight-indigo night sky with sparse tiny stars and soft out-of-focus silhouettes]
  [FOR day: bright, serene warm morning sky / soft sunlit pastel haze with gentle bokeh]
  so overlay typography placed in the top 43% will be effortlessly legible.
- Keep the very bottom 10% simple foreground (snow/grass/floor) with no tiny critical details.

SCENE (at the final magical moment):
[Beschreibe Hauptmotiv, Figuren, warme Lichtquellen, Stimmung im unteren Bereich.]

STRICTLY NO text, NO letters, NO numbers, NO watermarks, NO borders, NO frames.
```

**Template – Schlussbild Querformat (`16:9`):**
```text
[Identischer Stil-Block wie oben.]

COMPOSITION (CRITICAL, 16:9 widescreen frame):
- Place the ENTIRE main subject and all characters on the LEFT SIDE around 30–36% from the left edge,
  grounded toward the lower two-thirds.
- Keep the ENTIRE RIGHT HALF (50% to 100% horizontally) calm, atmospheric, uncluttered, and softly
  out of focus ([night sky / dark forest / soft morning mist]) to serve as clean negative space for
  greeting text on the right.

SCENE:
[Identische Szene wie Hochformat, konsistente Figuren, Farben und Licht.]

STRICTLY NO text, NO letters, NO numbers, NO watermarks, NO split-screen.
```

### Schritt 3: Video-Prompt für `*-film.mp4` (11 Sekunden, One-Take)
*(Bei 2-Clip-Kette: Clip A = 0–5,5 s „Approach“, Clip B = 5,5–11,0 s „Arrival & Reveal“ mit dem Schlussbild als Last-Frame!)*

```text
Continuous single-take cinematic shot, 30 fps, smooth gliding camera motion, NO cuts, NO transitions.
Style: handcrafted 3D miniature storybook diorama with soft needle-felted wool textures, warm glowing
practical lights, gentle atmospheric depth, soft bloom, cozy tactile look.

TIMELINE & ACTION (11 seconds total):
- 0s to 7.5s: Smooth, steady camera glide from [Startpunkt/Überblick] smoothly approaching [Zielmotiv].
  [Beschreibe sanfte Bewegung in der Szene während der Fahrt.]
- 7.5s to 9.3s: Camera smoothly decelerates and comes to a COMPLETE, rock-steady stop on the final framing
  (main subject centered in lower half / [for wide: left third], top 45% / [for wide: right half] calm and open).
- At 9.6s (climax/reveal): [Exakte magische Auslösung: z. B. warm fairy lights ripple on / lantern glows /
  petals bloom / character reveals surprise].
- 9.6s to 11.0s: Camera stays 100% locked-off and motionless. Action settles gently into a peaceful,
  ambient rhythm (soft light flicker, gentle breeze, subtle breathing motion).

CAMERA & STABILITY RULES:
- Locked-off tripod stillness from 9.3s onward. No handheld shake, no zoom drift at the end.
- Keep the text safe zone completely clear of bright flashing objects or moving characters after 9.0s.
- Strictly silent-story visual narrative: NO talking, NO lip-sync, NO text, NO letters, NO logos, NO subtitles.
```

### Schritt 4: Video-Prompt für `*-schleife.mp4` (4 Sekunden, nahtloser Loop)
*(Wichtig: End-Keyframe sowohl als **First Frame** als auch als **Last Frame** übergeben!)*

```text
4-second perfectly seamless infinite loop, 30 fps, 100% static locked-off camera (zero camera movement,
zero pan, zero zoom, zero drift). Identical start frame and end frame.

Style & Scene: exact visual match to the final frame of the film — handcrafted 3D miniature felt diorama.
Only gentle, subtle, cyclical ambient motion:
- [z. B. warm fairy lights softly twinkling / candle flame gently flickering / subtle breathing and tiny ear twitch /
  softly drifting snowflakes or petals / gentle swaying grass in a light breeze].
- Keep the [top 45% text zone (portrait) / right 50% text zone (landscape)] completely calm and uncluttered.
- No sudden actions, no characters entering/leaving, no brightness jumps, no text, no watermarks.
```

---

## 8. Technische Nachbearbeitung mit `ffmpeg` (Pflicht-Pipeline!)

Jedes Rohvideo (egal ob aus KI-Videogenerator oder 3D-Renderer) **muss** mit exakt denselben Codec- und Farbparametern wie `tools/card-film/film.sh` kodiert werden, damit WebCodecs/Mediabunny im Browser-MP4-Export sowie Safari/Chrome/iOS fehlerfrei dekodieren.

### Pflicht-Parameter für alle MP4s in `apps/web/public/<vorlage>/`
- Codec: `libx264` (`High` Profile), `-preset slow`, `-crf 26`
- Bildrate: exakt **`30` fps** (`-r 30`)
- Pixelformat & Farbraum: `-pix_fmt yuv420p -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709`
- Web-Streaming: `-movflags +faststart`
- Tonspur: **keine** (`-an`) — Ton liegt ausschließlich in `musik.m4a`!
- Exakte Frame-Anzahl:
  - `*-film.mp4`: exakt **`330` Frames** (`11,000 s`)
  - `*-schleife.mp4`: exakt **`120` Frames** (`4,000 s`)

### A. Hochformat (`960×1280`, 3:4) aus Rohclip erzeugen (inkl. sicherem Cover-Crop z. B. aus 9:16 oder 3:4)
```bash
# Film: exakt 11,0 s (330 Frames bei 30 fps), auf 960x1280 zentriert skaliert/beschnitten
# Tipp: Bei 9:16-Quelle mit viel Himmel oben y-Offset ggf. anpassen (hier zentriert).
ffmpeg -y -i raw_hoch_film.mp4 \
  -vf "fps=30,scale=960:1280:force_original_aspect_ratio=increase,crop=960:1280,scale=out_color_matrix=bt709:out_range=tv" \
  -frames:v 330 -c:v libx264 -preset slow -crf 26 -pix_fmt yuv420p \
  -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -movflags +faststart -an apps/web/public/<vorlage>/hoch-film.mp4

# Schleife: exakt 4,0 s (120 Frames bei 30 fps)
ffmpeg -y -i raw_hoch_schleife.mp4 \
  -vf "fps=30,scale=960:1280:force_original_aspect_ratio=increase,crop=960:1280,scale=out_color_matrix=bt709:out_range=tv" \
  -frames:v 120 -c:v libx264 -preset slow -crf 26 -pix_fmt yuv420p \
  -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -movflags +faststart -an apps/web/public/<vorlage>/hoch-schleife.mp4
```

### B. Querformat (`1600×900`, 16:9) aus Rohclip erzeugen
```bash
ffmpeg -y -i raw_quer_film.mp4 \
  -vf "fps=30,scale=1600:900:force_original_aspect_ratio=increase,crop=1600:900,scale=out_color_matrix=bt709:out_range=tv" \
  -frames:v 330 -c:v libx264 -preset slow -crf 26 -pix_fmt yuv420p \
  -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -movflags +faststart -an apps/web/public/<vorlage>/quer-film.mp4

ffmpeg -y -i raw_quer_schleife.mp4 \
  -vf "fps=30,scale=1600:900:force_original_aspect_ratio=increase,crop=1600:900,scale=out_color_matrix=bt709:out_range=tv" \
  -frames:v 120 -c:v libx264 -preset slow -crf 26 -pix_fmt yuv420p \
  -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -movflags +faststart -an apps/web/public/<vorlage>/quer-schleife.mp4
```

### C. Trick für eine nahtlose 4,0-s-Schleife per Crossfade (falls KI-Rohclip mind. 5,0 s lang ist)
Schneidet eine 0,6-s-Überblendung so ein, dass das Ende weich auf den Anfang (`t = 0,6 s` der Quelle) zurückläuft (optimal für rein atmosphärische Loops mit statischer Kamera; für einen völlig sprungfreien Übergang von `film` zu `schleife` empfiehlt sich primär First-Frame = Last-Frame im Generator):
```bash
# Beispiel für hoch (960x1280); für quer 1600:900 einsetzen. Quelle muss >= 4,6 s lang sein.
ffmpeg -y -i raw_hoch_loop_5s.mp4 \
  -filter_complex "[0:v]fps=30,scale=960:1280:force_original_aspect_ratio=increase,crop=960:1280,split[a][b]; \
    [a]trim=start=0.6:duration=4.0,setpts=PTS-STARTPTS[main]; \
    [b]trim=start=0.0:duration=0.6,setpts=PTS-STARTPTS,format=yuva420p,fade=t=in:st=0:d=0.6:alpha=1,setpts=PTS+3.4/TB[tail]; \
    [main][tail]overlay=eof_action=pass,scale=out_color_matrix=bt709:out_range=tv[v]" \
  -map "[v]" -frames:v 120 -c:v libx264 -preset slow -crf 26 -pix_fmt yuv420p \
  -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -movflags +faststart -an apps/web/public/<vorlage>/hoch-schleife.mp4
```

### Alternativer Haus-Weg: Prozedurale Blender-Szene (`tools/card-film/`)
Alle 19 bisherigen Vorlagen wurden ohne Fremd-Assets rein aus Python-Code in Blender 5.3 (EEVEE, `AgX - High Contrast`, Compositor-Bloom) gerendert. Für diesen Weg:
- Neue Datei `tools/card-film/<vorlage>.py` mit `from bausteine import *` anlegen (`FPS = 30`, `FILM = 330`, `LOOP = 120`, `SIZES = {"wide": (1600, 900), "tall": (960, 1280)}`).
- Vorhandene Bausteine wiederverwenden: `bausteine.py` (Filzfiguren, Fuchs & Hase, Laternen, Tannen, Weihnachtsbaum, Kamera/Render), `weihnachtsfiguren.py`, `feuerwerk.py`.
- Komplettrendern & Kodieren in `apps/web/public/<vorlage>/` über `tools/card-film/film.sh <vorlage>`.

### D. Standbilder (`start` & `ende`) extrahieren
```bash
for fmt in hoch quer; do
  ffmpeg -y -i "apps/web/public/<vorlage>/${fmt}-film.mp4" -frames:v 1 -q:v 4 \
    "apps/web/public/<vorlage>/${fmt}-start.jpg"
  ffmpeg -y -i "apps/web/public/<vorlage>/${fmt}-schleife.mp4" -frames:v 1 -q:v 3 \
    "apps/web/public/<vorlage>/${fmt}-ende.jpg"
done
```

### E. OG-Vorschaubild (`vorschau-<vorlage>.jpg`, `1200×630`)
Auf macOS direkt mit dem vorhandenen Werkzeug `tools/card-film/vorschau.swift`:
```bash
swift tools/card-film/vorschau.swift \
  apps/web/public/<vorlage>/quer-ende.jpg \
  node_modules/@fontsource-variable/alegreya/files/alegreya-latin-wght-normal.woff2 \
  apps/web/public/vorschau-<vorlage>.jpg \
  "Zeile 1" "Zeile 2" "Zeile 3"
```
*(Hinweis: `vorschau.swift` verwendet derzeit einen nachtblauen Verlauf und helle Schrift — bei hellen Tageslicht-Motiven ggf. Farbstufen anpassen oder ein helles Vorschaubild erzeugen.)*

### F. Musik (`musik.m4a`)
- Dauer: **55–76 Sekunden** (mind. 35 s für lange MP4-Exporte).
- Struktur: Einleitung `0,0 – 9,6 s` folgt der Handlung, **Hauptthema setzt exakt bei `9,6 s` ein**.
- Normierung: **`-16 LUFS`**, True Peak `< -1,5 dBFS`, AAC-LC, 48 kHz, Stereo, 160 kbps, `-movflags +faststart`.
- Alternativ wie bei allen 19 bestehenden Karten prozedural in `tools/card-music/<vorlage>.mjs` schreiben und mit `node tools/card-music/musik.mjs <vorlage>` bauen.

---

## 9. Qualitäts- & Integrations-Checkliste

### Vor dem Ablegen in `apps/web/public/<vorlage>/` prüfen (`ffprobe`)
- [ ] `hoch-film.mp4`: `960×1280`, `30/1` fps, `11.000000 s`, `h264`, `yuv420p`, `bt709`, **keine Tonspur**, typ. **2–5 MB**
- [ ] `hoch-schleife.mp4`: `960×1280`, `30/1` fps, `4.000000 s`, `h264`, `yuv420p`, `bt709`, **keine Tonspur**, typ. **0,2–1,2 MB**
- [ ] `quer-film.mp4`: `1600×900`, `30/1` fps, `11.000000 s`, `h264`, `yuv420p`, `bt709`, **keine Tonspur**, typ. **2–7 MB**
- [ ] `quer-schleife.mp4`: `1600×900`, `30/1` fps, `4.000000 s`, `h264`, `yuv420p`, `bt709`, **keine Tonspur**, typ. **0,3–1,3 MB**
- [ ] Übergang `Ende *-film.mp4` → `Start *-schleife.mp4` ist **unsichtbar** (kein Helligkeits-, Positions- oder Farbsprung)
- [ ] Übergang `Ende *-schleife.mp4` → `Start *-schleife.mp4` ist **nahtlos**
- [ ] Im **9:16-Handy-Viewport** (z. B. 360×740): Hauptmotiv vollständig in der unteren Mitte sichtbar, Grußtext oben auf `0–43 %` klar lesbar
- [ ] Im **16:9-Desktop-Viewport**: Hauptmotiv links (~35 %), Grußtext rechts (`50–100 %`) klar lesbar
- [ ] In der **Editor-Kachel** (`hoch-ende.jpg`, 3:2-Beschnitt bei `50% 80%`): Motiv sofort erkennbar
- [ ] **Keinerlei Text, Ziffern oder Wasserzeichen** im Video

### Danach im Code verdrahten (vollständige Liste)
1. `apps/api/src/cards/card-input.ts` → `<vorlage>` in `CARD_TEMPLATES` eintragen
2. `apps/web/src/app/card-template.ts` → `<vorlage>` in `CardTemplate` und `CARD_TEMPLATES` eintragen
3. `apps/web/src/app/card-label.ts` → passende Labels in `TEMPLATE_LABELS` zuordnen
4. `apps/web/src/app/card-tone.ts` → bei Tageslicht-Motiven `<vorlage>: 'day'` eintragen (sonst automatisch `'night'`)
5. `apps/web/src/app/card-overlay.ts` → `'none'` oder `'fireflies'` eintragen, falls kein CSS-Schnee gewünscht ist
6. `apps/web/src/app/i18n/texts/*.ts` (alle 41 Sprachdateien) → `name`, `title`, `description`, `alt` und 5 Textbausteine (`Ruhig`, `Herzlich`, `Kurz`, `Heiter`, `Poetisch`) ergänzen
7. Optional: `tools/card-music/<vorlage>.mjs` + Eintrag in `tools/card-music/musik.mjs`
8. Prüfen mit `npm test`, `npm run build` und einem Browsertest (Editor, Speichern, MP4-Export in Hoch & Quer, Kartenseite auf Desktop & 360×740 Handy)
