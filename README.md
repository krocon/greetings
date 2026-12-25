# Winterpost

Portal für personalisierbare digitale Weihnachtskarten mit bewegten Motiven. Im **Winterwald** fliegt die Kamera im Abendlicht über einen verschneiten Wald und gleitet zwischen den Tannen hinab zu einer Lichtung. Im **Alpendorf** sinkt sie über ein Tal mit erleuchteten Chalets durch eine Gasse voller Lichterketten auf den Dorfplatz. Am Ziel sitzen ein Fuchs und ein Hase unter einem gemeinsamen Schal vor dem Weihnachtsbaum, der Baum beginnt zu leuchten, und dein Gruß erscheint. In der **Mondnacht** zieht ein Rentierschlitten vor dem Vollmond vorbei, sein Sternenstaub lässt in einer verschneiten Dorfstraße Laternen und Fenster angehen, und die beiden schauen ihm nach. Im **Schnee-Engel** führt ein Nachtflug den Spuren der beiden nach zu einer Waldkapelle, davor sitzen sie zwischen ihren zwei Schnee-Engeln, auf die das Licht eines Sterns fällt. Der **Heimweg** führt im Abendlicht über Herbsthügel, durch eine Allee mit fallendem Laub und ein Gartentor zu einem kleinen Haus, in dem nacheinander die Lichter angehen, die beiden sitzen davor auf einer Bank. Im **Lichtersalat** steht der Weihnachtsmann nachts auf einer Waldlichtung, heillos in seine Lichterkette verwickelt, bis eines der beiden Rentiere im Schlitten mit der Nase den Schalter drückt und die Kette von den Füßen bis zur Bommel aufleuchtet. In der **Kaminpanne** sinkt die Kamera aus der Mondnacht auf ein verschneites Dach zu zwei entgeisterten Rentieren, dann kommt der Schornstein ins Bild, aus dem nur noch die strampelnden Beine des Weihnachtsmanns ragen. In der **Silvesternacht** führt der Flug in der blauen Stunde über ein verschneites Tal zu einem dunklen Holzhaus, davor sitzen die beiden neben einer Wunderkerze im Schnee, und über dem Dorf am Talende steigt ein buntes Feuerwerk auf. Auf dem **Neujahrsweg** gleitet die Kamera nachts den Fahrspuren nach über einen verschneiten Waldweg, an Laternen und hohen Tannen vorbei, bis zu einem Schneemann am Wegrand, der zum großen rosa-weißen Feuerwerk den Zylinder lüftet. Vor dem **Grandhotel** gleitet die Kamera in der Silvesternacht über nasses Pflaster und einen roten Teppich auf den hell erleuchteten Eingang zu, über dem eine Tafel aus Glühlampen von zehn herunterzählt. Bei null leuchtet dort das neue Jahr auf, Funkenfontänen und Goldkonfetti gehen los, und die beiden schauen vom Teppich aus zu. Beim **Mitternachtskuss** wartet eine Frau auf einer verschneiten Dachterrasse vor einem leuchtenden Glaspavillon, ihr Liebster eilt im letzten Moment herbei, und genau beim Kuss springt die Turmuhr auf zwölf: Die Kamera fährt zurück, über den Dächern der Altstadt beginnt das Feuerwerk. Der **Hase im Schafspelz** ist eine Osterkarte mit kleinem Suchspiel: Die Kamera folgt einer Spur bunter Eier über eine sonnige Schafweide am Meer bis zur Herde, in der sich der Osterhase mit Wollmantel und Schafsmaske versteckt, während ein Küken mit Fernrohr ausgerechnet auf seinem Kopf nach ihm Ausschau hält. Zum Gruß schnellen die Ohren hoch, und die Maske geht zur Seite. In der **Kullerei**, der zweiten Osterkarte, schubst ein Küken ein Ei aus dem Korb. Die Kamera fliegt ihm knapp über dem Rasen hinterher, durch einen hohlen Stamm und über einen Maulwurfshügel, bis es im Nest beim Osterhasen landet. Wo es vorbeirollt, gehen Tulpen, Krokusse und Osterglocken auf, und zum Gruß blüht der Apfelbaum über dem Nest. Die **Lichtblüte** ist eine abstrakte Silvesterkarte ohne Raketen: Ein goldener Lichtfaden zieht wie ein Uhrzeiger kurz vor zwölf einen Bogen in die Nacht, hält inne und blüht zu einer Pusteblume aus Licht auf. Ihre Schirmchen, Blattgold und Lichtperlen treiben an die Bildränder und bleiben dort als atmender Rahmen stehen, die Bildmitte bleibt nachtblau und frei für den Gruß. Die **Wunderkerze** ist als einzige Karte nicht plastisch, sondern flächig gezeichnet wie ein Bilderbuch, mit Papierstruktur: Auf einer verschneiten Holzbrücke über einem Bach steht ein Paar, eine Sternschnuppe zündet die erste Wunderkerze, an ihr entzündet sich die zweite. Die Kamera fährt zurück, im Holzhaus gehen die Fenster an, am Geländer läuft eine Lichterkette entlang, und zum Gruß steigt ein Funke auf und zerspringt über den Bergen zum ersten feinen goldenen Feuerwerk. Das **Schlosshotel** ist eine Silvesterkarte mit einer langen Kamerafahrt: Sie fliegt über die verschneiten Dächer und um den Turm eines Schlosshotels im Park, sinkt in den Hof, die Flügel des Portals schwingen auf, und sie gleitet durch die Vorhalle ins Kaminzimmer. Hinter dem großen Bogenfenster beginnt das Feuerwerk, dann wandert der Blick am Sofa vorbei zum Kamin, vor dem sich zwei Menschen in den Arm nehmen. Die Filme sind eigene 3D-Szenen, der Gruß liegt als HTML-Text darüber.


## Voraussetzungen

- Node.js 24.15 oder neuer (alternativ ab 22.22.3 in Version 22) mit npm
- Docker mit Docker Compose, Docker muss laufen

Es werden keine externen Dienste und keine API-Schlüssel gebraucht.

## Lokal starten

Einmalig einrichten:

```bash
cp .env.example .env
npm install
```

Starten:

```bash
npm run db:up        # PostgreSQL starten und warten, bis es bereit ist
npm run db:migrate   # Migrationen anwenden
npm run dev          # Frontend und API gemeinsam starten
```

Danach läuft das Portal unter http://localhost:4200. Die API läuft unter http://localhost:3000/api, der Browser erreicht sie über die Adresse des Frontends.

`npm run db:down` hält die Datenbank an. Die Karten bleiben im Docker-Volume erhalten.

PostgreSQL ist auf Port **5433** erreichbar, damit es nicht mit einer anderen lokalen Datenbank auf 5432 kollidiert. Zum Ändern `POSTGRES_PORT` und den Port in `DATABASE_URL` in der `.env` anpassen.

## Weitere Befehle

| Befehl | Zweck |
| --- | --- |
| `npm test` | Tests für API und Frontend |
| `npm run build` | Beide Anwendungen bauen |
| `npm start` | Gebaute Anwendungen starten, ebenfalls unter http://localhost:4200 |
| `npm run build:static` | Fassung ohne Backend bauen: nur Dateien, Karte als Video, siehe unten |
| `npm run start:static` | Die gebaute statische Fassung unter http://localhost:4201 ausprobieren (`STATIC_PATH=/cards/` davor: in einem Unterordner) |
| `npm run db:migrate:new -- --name <name>` | Neue Migration nach einer Änderung am Prisma-Schema anlegen |

## Aufbau

```
apps/api   NestJS-API, Prisma-Schema und Migrationen
apps/web   Angular mit SSR
  src/app/card-view   Film und Textebene
  src/app/editor      Startseite mit Formular und Live-Vorschau
  src/app/i18n        Texte der Oberfläche, eine Datei je Sprache
  src/app/card-page   Öffentliche Seite /karte/:slug
  src/app/share       Link kopieren und WhatsApp
  src/app/admin       Kartenverwaltung /admin
  src/app/static      Was die Fassung ohne Backend anders macht
  src/server.ts       SSR-Server, reicht /api an NestJS weiter
  public/<vorlage>    Fertige Filme, Standbilder und Musik je Kartenvorlage
tools/card-film       3D-Szenen der Kartenfilme als Blender-Skripte
tools/card-music      Musik der Karten, aus Code erzeugt
tools/static-site     Startseite und Probeserver der Fassung ohne Backend
compose.yaml          PostgreSQL mit dauerhaftem Volume
```

| Endpunkt | Zweck |
| --- | --- |
| `POST /api/cards` | Karte speichern (`recipient`, `message`, `sender`, dazu `template` mit dem Namen der Vorlage, ohne Angabe `winterwald`) |
| `GET /api/cards/:slug` | Karte lesen |
| `POST /api/admin/session` | Am Admin-Bereich anmelden (`password`) |
| `DELETE /api/admin/session` | Abmelden |
| `GET /api/admin/cards` | Alle Karten, neueste zuerst. `q` sucht in Namen und Gruß, `before` holt die nächste Seite |
| `DELETE /api/admin/cards/:id` | Karte endgültig löschen |

## Sprachen, Vorlagen und Labels

- **Sprachen:** 41 europäische Sprachen. Vorgabe ist die Browsersprache, sonst Englisch, eine eigene Wahl merkt sich ein Cookie. Der Kartenlink trägt die Sprache der Person, die die Karte angelegt hat, damit die Link-Vorschau dazu passt. Die Karte selbst wird nicht übersetzt. Eine weitere Sprache braucht eine Datei in `apps/web/src/app/i18n/texts` und einen Eintrag in `languages.ts`. Die Übersetzungen hat noch niemand gegengelesen, der die Sprache als Muttersprache spricht.
- **Vorlagen:** `card-template.ts` legt fest, welche Vorlagen zur Wahl stehen. Ab zwei Einträgen zeigt der Editor eine Motivauswahl. Zu jeder Vorlage gehören ein Ordner in `public/`, `vorschau-<vorlage>.jpg` und in jeder Sprachdatei Titel, Beschreibung und fünf Textbausteine (ruhig, herzlich, kurz, heiter, poetisch).
- **Schnee, Glühwürmchen oder nichts:** `card-overlay.ts` legt je Vorlage fest, was über dem Bild schwebt, auf der Karte und im MP4. Vorlagen ohne Eintrag bekommen Schnee.
- **Labels:** `card-label.ts` enthält alle Labels und ordnet sie den Vorlagen zu. Der Editor bietet nur Labels als Filter an, die die Auswahl eingrenzen. Labels ohne Karte erscheinen also erst, wenn eine Vorlage sie trägt.

## Kartenfilm ändern

Zum Starten des Portals wird das nicht gebraucht, die fertigen Filme liegen bei. Jede Vorlage hat ihre Szene in `tools/card-film` (`winterwald.py`, `alpendorf.py`, `mondnacht.py`, `winterbach.py`, `schneeengel.py`, `wichtelfest.py`, `blumenwalzer.py`, `heimweg.py`, `lichtersalat.py`, `kaminpanne.py`, `silvesternacht.py`, `neujahrsweg.py`, `grandhotel.py`, `mitternachtskuss.py`, `neujahrsstaendchen.py`, `schafspelz.py`, `koenigstein.py`, `funkelstart.py`, `kullerei.py`, `lichtbluete.py`, `wunderkerze.py`, `schlosshotel.py`). Gemeinsame Teile wie Tanne, Weihnachtsbaum, Laternen, die beiden Figuren und die Renderausgabe stehen in `bausteine.py`, Weihnachtsmann, Rentier, Schlitten und Geschenkesack in `weihnachtsfiguren.py`, Raketen und Bomben des Feuerwerks in `feuerwerk.py`. Gelände, Häuser, Bäume, Figuren, Licht und Kamerafahrt entstehen vollständig aus Code, ohne fremde Modelle oder Bilder. Nur `koenigstein.py` zeigt einen wirklichen Ort, Königstein im Taunus mit der Villa auf dem Gaisberg, der Altstadt und der Burgruine: frei nachgebaut und kein Aufmaß. `schlosshotel.py` hat ein Schlosshotel im Taunus zum Vorbild (Turm mit Holzgalerie, Treppengiebel, Portal mit Säulen, Fachwerkflügel), Grundriss, Park und Kaminzimmer sind erfunden. Dort führt die Kamera als einzige von außen in ein Haus hinein: Halle und Vorhalle sind als Räume in das Schloss gebaut, durch das Bogenfenster sieht man den wirklichen Hof. `wunderkerze.py` ist flächig gezeichnet: farbige Flächen in Schichten hintereinander wie in einem Papiertheater, ohne Licht und Schatten und mit eigener Ausgabe statt der aus `bausteine.py`, ihr gezeichnetes Feuerwerk braucht `feuerwerk.py` nicht, und sie rendert in wenigen Minuten. Mit Blender 5.3 und ffmpeg rendert dieser Befehl eine Vorlage neu, auf einem M1 Max dauert das je etwa eine Dreiviertelstunde:

```bash
tools/card-film/film.sh alpendorf   # oder winterwald
```

Die Lichtblüte gibt es zusätzlich als eigenes Video ohne Text im Format 9:16 (1080 × 1920, 10 Sekunden), zum Beispiel für Messenger. Die Szene kennt dafür das Format `story`, in dem der Rahmen am Ende rundum geschlossen ist und die Bildmitte ab Sekunde 6 frei bleibt:

```bash
tools/card-film/lichtbluete-story.sh ZIELORDNER   # mit MUSIK=datei.m4a auch mit Tonspur
```

Eine weitere Vorlage braucht eine Szene mit demselben Takt (Film 330 Bilder, Schleife 120 Bilder, Gruß ab 9,6 Sekunden) und demselben Bildaufbau: im Hochformat der Baum in der unteren Bildhälfte, im Querformat der Baum links und rechts Platz für den Gruß. Dazu kommen ihr Name in `CARD_TEMPLATES` der API (`apps/api/src/cards/card-input.ts`) und des Frontends (`card-template.ts`) und das Bild `public/vorschau-<vorlage>.jpg`.

Die Karte „Funkelstart“ gibt es zusätzlich als eigenständigen Film im Format 9:16 (1080 × 1920, 15 Sekunden), zum Verschicken ohne Portal: Ein Funke schreibt „Frohes neues Jahr!“ in den Himmel, danach zeichnet Goldstaub den Rahmen einer leeren Fläche für eine persönliche Nachricht. `tools/card-film/funkelstart.sh` rendert diesen Film mit Musik, eine Fassung ohne Grußschrift, die Grußschrift und die Nachrichtenfläche als Ebenen mit Transparenz (ProRes 4444 und PNG) und das Schlussbild nach `.temp/funkelstart/film`, danach wie gewohnt Film und Schleife für das Portal. Im Portal läuft die Karte ohne eingebrannte Schrift und ohne Rahmen, der Gruß steht dort je nach Bildschirm an anderer Stelle. Die Schreibschrift ist Miama Nueva von Linus Romer (SIL Open Font License), sie liegt in `tools/card-film/schrift`.

```bash
tools/card-film/funkelstart.sh              # beides
NUR=status tools/card-film/funkelstart.sh   # nur den Film im Format 9:16
```

## Jahreszahl auf der Karte

Die Karte „Grandhotel“ zeigt über dem Hoteleingang eine Jahreszahl, die nicht im Film steht. Eine im Januar angelegte Karte zeigt das laufende Jahr, eine von Februar bis Dezember angelegte das kommende. Das Jahr hängt am Anlegedatum der Karte (`created_at`), eine gespeicherte Karte behält es also für immer. Die Regel steht in `apps/api/src/cards/card-year.ts` und in `apps/web/src/app/card-year.ts`, dort sind auch die Vorlagen mit Jahreszahl eingetragen (`YEAR_SIGNS`).

Der Film lässt die Tafel ab Mitternacht (9,6 Sekunden) dunkel. Die Karte legt vier durchsichtige Bilder darüber, je Stelle eines: `public/grandhotel/jahr/<hoch|quer>-<stelle><ziffer>.webp`. Jedes ist der Unterschied zwischen dem Schlussbild mit dunkler Tafel und demselben Bild mit dieser leuchtenden Ziffer, samt ihrem Schein auf Rahmen und Vordach. Das passt, weil die Kamera von da an stillsteht. Kartenseite, Editor und MP4 nutzen dieselben Bilder (`card-view`, `video-export/render-card.ts`). Nach einer Änderung an der Szene müssen sie neu entstehen:

```bash
tools/card-film/grandhotel-jahr.sh
```

Auch das kleine Bild in der Motivauswahl des Editors trägt die Jahreszahl auf diese Weise.

Das Vorschaubild für Links zeigt dasselbe Jahr wie die Karte. Messenger holen es als fertige Datei ab, deshalb liegt je Jahr eines bereit: `public/vorschau-grandhotel-<jahr>.jpg`, zurzeit für 2027 bis 2040 (`previews` in `YEAR_SIGNS`). Für ein Jahr außerhalb gilt `public/vorschau-grandhotel.jpg` ohne Zahl, dort stehen drei Sterne auf der Tafel. Dieser Befehl baut alle Vorschaubilder neu, er rendert dafür nur zwei Standbilder und legt die Ziffernbilder darüber:

```bash
tools/card-film/grandhotel-vorschau.sh              # 2027 bis 2040
tools/card-film/grandhotel-vorschau.sh 2027 2050    # weitere Jahre, dann auch previews anpassen
```

## Kartenmusik

Jede Vorlage hat ein Musikstück, es liegt als `musik.m4a` in ihrem Ordner `public/<vorlage>`. Browser erlauben Ton erst nach einem Klick. Die Kartenseite zeigt deshalb zuerst das Startbild mit dem Knopf „Karte öffnen“, danach laufen Film und Musik gemeinsam. Der Ton-Knopf neben „Anhalten“ schaltet die Musik aus und wieder ein, im Editor lässt sie sich damit vorhören. Fehlt die Datei, läuft die Karte ohne Knopf und ohne Ton sofort los.

Die Musik wird vollständig berechnet, es gibt keine Aufnahmen und keine fremden Klangbibliotheken. `tools/card-music/synth.mjs` enthält die Instrumente (unter anderem Celesta, Harfe, Gitarre, Streicher, Cello, Flöte, Horn, Klavier, Vibrafon und Kontrabass) und den Hall, daneben steht je Vorlage eine Datei mit den Noten. Drei Stücke setzen gemeinfreie Melodien neu: „Stille Nacht“ (1818) im Alpendorf, Tschaikowskis Blumenwalzer (1892) und das schottische Volkslied „Auld Lang Syne“ (Text von Robert Burns, 1788) in der Silvesternacht. Alle anderen sind eigene Kompositionen. Alle Stücke werden auf dieselbe Lautheit gebracht (-16 LUFS). Mit Node und ffmpeg schreibt dieser Befehl die Dateien in wenigen Sekunden neu:

```bash
node tools/card-music/musik.mjs              # alle Vorlagen
node tools/card-music/musik.mjs winterwald   # nur eine
```

Jedes Stück beginnt mit einer Einleitung, die dem Film folgt, und setzt mit dem Thema ein, wenn bei 9,6 Sekunden der Gruß erscheint. Für eine weitere Vorlage kommt eine Notendatei dazu und ihr Name in `PIECES` in `musik.mjs`. Die Abspiel-Logik steht in `apps/web/src/app/card-view/card-music.ts`.

## Karte als MP4

Der Knopf „Als MP4 herunterladen“ steht nach dem Speichern im Editor und unter jeder Karte. Der Browser rechnet Gruß, Namen und Schnee oder Glühwürmchen selbst in den Film der Vorlage ein (WebCodecs, Bibliothek [Mediabunny](https://mediabunny.dev)). Der Server liefert nur die fertigen Filme aus `public/<vorlage>`, der Kartentext wird dafür nicht hochgeladen.

- Hochformat 960 × 1280, Querformat 1600 × 900. Je nach Länge des Grußes 19 bis 31 Sekunden.
- Die Musik der Vorlage kommt als Tonspur (AAC) mit und klingt am Ende des Videos aus. Über „Mit Musik“ lässt sie sich abwählen. Kann der Browser keinen Ton schreiben, entsteht das Video stumm.
- WebCodecs gibt es nur über HTTPS oder auf `localhost`. Fehlt die Unterstützung, zeigt die Seite einen Hinweis und den Link.
- Der Code liegt in `apps/web/src/app/video-export`. Ändern sich Filmgröße oder der Zeitpunkt des Grußes, müssen `formats.ts` und `render-card.ts` angepasst werden.

## Admin-Bereich

Unter http://localhost:4200/admin liegt die Kartenverwaltung. Sie zeigt alle gespeicherten Karten mit Datum, Vorlage und Text, neueste zuerst, und sucht in Namen und Grüßen. Jede Karte lässt sich öffnen, ihr Link kopieren und nach einer Rückfrage löschen.

- **Passwort:** `ADMIN_PASSWORD` in der `.env`, mindestens 12 Zeichen. Ohne diesen Eintrag bleibt der Admin-Bereich geschlossen, auch seine API antwortet dann nur mit 503. Nach einer Änderung die API neu starten.
- **Anmeldung:** Sie gilt acht Stunden und liegt in einem Cookie, das Skripte nicht lesen können. Nach fünf falschen Passwörtern ist die Anmeldung fünf Minuten gesperrt. Abmelden löscht das Cookie.
- **Löschen ist endgültig.** Der Link der Karte zeigt danach „Diese Karte gibt es nicht“.
- **Schutz der API:** Alles unter `/api/admin/cards` verlangt die Anmeldung und den Header `X-Greetings-Admin`, den nur die eigene Seite setzen kann. Der Code liegt in `apps/api/src/admin` und `apps/web/src/app/admin`.
- Die Seite gibt es nur auf Deutsch. Sie wird erst im Browser aufgebaut, der Server rendert keine Karteninhalte hinein.

## Ohne Backend: die statische Fassung

Neben der Fassung mit API und Datenbank gibt es eine, die nur aus Dateien besteht (HTML, CSS, JavaScript, Filme). Sie braucht weder Node noch PostgreSQL und läuft auf jedem Webspace.

```bash
npm run build:static   # baut nach apps/web/dist/static
npm run start:static   # zum Ausprobieren: http://localhost:4201
```

Zum Veröffentlichen genügt es, den Inhalt von `apps/web/dist/static` auf einen Webspace zu laden: ins Hauptverzeichnis einer Domain oder in einen beliebigen Unterordner, zum Beispiel `https://karten.example/cards/`. Der Ordner muss beim Bauen nicht feststehen. Die Startseite sucht alles neben sich (`<base href="./">`), derselbe Build läuft deshalb an jedem Ort und lässt sich später verschieben. `STATIC_PATH=/cards/ npm run start:static` zeigt die Fassung zum Ausprobieren wie auf dem Webspace unter http://localhost:4201/cards/. `npm run dev`, `npm run build` und `npm start` bleiben die Fassung mit Backend.

**Was sie kann.** Sie besteht aus dem Editor mit Live-Vorschau. Die Karte gibt es dort als Video: „Karte als Video“ steht von Anfang an unter den Eingaben, „Als MP4 herunterladen“ und „Teilen …“ erstellen das Video aus dem Text, der gerade in der Vorschau steht. Wer danach weiterschreibt, bekommt beim nächsten Klick ein neues Video.

**Was anders ist als mit Backend:**

- Es gibt keinen Link zur Karte: kein „Karte speichern“, kein „Link kopieren“, kein „Mit WhatsApp teilen“ und keine Kartenseite. Verschickt wird das Video.
- Es gibt keinen Admin-Bereich. Gespeichert wird nichts, die Texte verlassen den Browser nicht. Der Editor merkt sich den Stand wie bisher im Browser.
- Die Sprache wählt der Browser statt des Servers: eigene Auswahl, dann Browsersprache.
- Es gibt nur die Startseite. Manche Webspaces liefern bei unbekannten Adressen `404.html` aus, dann führt auch jede andere Adresse zum Editor, sonst erscheint die Fehlerseite des Webspace. `404.html` erscheint unter fremden Adressen und muss den Ordner des Portals deshalb kennen: Er kommt aus `PUBLIC_BASE_URL`, ohne Angabe gilt das Hauptverzeichnis.
- Das Video entsteht im Browser und braucht WebCodecs, also HTTPS oder `localhost` (siehe „Karte als MP4“).
- Titel, Beschreibung und Vorschaubild des Portals stehen fest in der Startseite. Für das Vorschaubild verlangen WhatsApp und andere eine vollständige Adresse, sie kommt beim Bauen aus `PUBLIC_BASE_URL`, samt Ordner: `PUBLIC_BASE_URL=https://karten.example/cards/ npm run build:static`. Ein Eintrag in `.env` gälte auch für die Fassung mit Backend. Zum Laufen braucht die Fassung die Adresse nicht.

Der Code liegt in `apps/web/src/app/static` (Einstieg `src/main.static.ts`, Build-Ziel `build-static` in `angular.json`). Der Editor ist derselbe wie mit Backend, `SAVES_CARDS` in `card-api.ts` schaltet dort Speichern und Link ab. Die Adressen von Filmen, Bildern und Musik baut `asset-url.ts`: mit Backend ab `/`, in der statischen Fassung ab dem eigenen Ordner. `tools/static-site/pages.mjs` schreibt nach dem Angular-Build die Kopfangaben in die Startseite und legt `404.html` an, `serve.mjs` ist der kleine Dateiserver zum Ausprobieren. Während `npm run dev` läuft, keinen zweiten `ng serve` im selben Ordner starten: Beide teilen sich einen Zwischenspeicher.

## Gut zu wissen

- **Grenzen:** Empfänger und Absender haben höchstens 80 Zeichen, der Gruß höchstens 400. Leere Felder sind erlaubt und bleiben auf der Karte leer. Die Werte stehen in `apps/api/src/cards/card-input.ts`, `apps/web/src/app/card.ts` und im Prisma-Schema.
- **Kartenkennung:** 128 Bit aus dem kryptografischen Zufallsgenerator. Wer den Link kennt, kann die Karte lesen.
- **Link-Vorschau:** Titel und Beschreibung sind für alle Karten gleich, das Bild hängt nur an der Vorlage und beim Grandhotel zusätzlich am Jahr der Karte. Der persönliche Text steht nie darin. Hinter einem Proxy `PUBLIC_BASE_URL` setzen und den Hostnamen in `apps/web/angular.json` unter `security.allowedHosts` eintragen.
- **Links im lokalen Betrieb:** Ein Link mit `localhost` funktioniert nur auf diesem Rechner. Andere Personen und die WhatsApp-Vorschau erreichen ihn erst nach einer Veröffentlichung.
- **Vor einer Veröffentlichung** fehlt noch eine Begrenzung der Anfragen pro Person. Karten löschen kann bisher nur der Admin-Bereich, nicht die Person, die sie angelegt hat.
