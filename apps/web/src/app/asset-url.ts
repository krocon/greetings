/**
 * Adressen der Dateien aus public/ (Filme, Bilder, Musik). Das Portal mit Backend liegt im Hauptverzeichnis
 * seiner Adresse, deshalb beginnen sie mit "/". Die statische Fassung (static/) darf in jedem Ordner eines
 * Webspace liegen: Sie stellt die Wurzel beim Start leer, dann gelten die Adressen ab dem Ordner der Seite
 * (<base href> in ihrer Startseite).
 */
let root = '/';

/** Nur für die statische Fassung, einmal beim Start. */
export function setAssetRoot(folder: string) {
  root = folder;
}

/** file: Pfad in public/ ohne "/" am Anfang, zum Beispiel "mondnacht/musik.m4a". */
export const assetUrl = (file: string) => root + file;
