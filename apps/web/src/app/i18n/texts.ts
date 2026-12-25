import { CardLabel } from '../card-label';
import { CardTemplate } from '../card-template';

/** Text vor und nach dem Namen, zum Beispiel ['Für ', ''] oder ['', ' részére']. */
export type NamePattern = readonly [before: string, after: string];

export interface TemplateTexts {
  name: string;
  title: string;
  description: string;
  /** Beschreibt das Bild für Screenreader und Link-Vorschau. */
  alt: string;
  /** Textbausteine in der Reihenfolge von Texts.tones. */
  messages: readonly [string, string, string, string, string];
}

/** Alle Texte der Oberfläche. Jede Datei in texts/ füllt sie für eine Sprache. */
export interface Texts {
  language: string;
  to: NamePattern;
  from: NamePattern;
  recipientLabel: string;
  messageLabel: string;
  senderLabel: string;
  suggestions: string;
  tones: readonly [string, string, string, string, string];
  ownText: string;
  save: string;
  saving: string;
  saved: string;
  saveFailed: string;
  view: string;
  create: string;
  reload: string;
  link: string;
  copy: string;
  copied: string;
  copyFailed: string;
  whatsApp: string;
  whatsAppText: string;
  pause: string;
  resume: string;
  replay: string;
  open: string;
  soundOff: string;
  soundOn: string;
  withMusic: string;
  video: string;
  portrait: string;
  landscape: string;
  download: string;
  cancel: string;
  saveFile: string;
  shareVideo: string;
  shareReady: string;
  /** Danach folgt der Link saveFile. */
  shareFailed: string;
  rendering: string;
  videoDone: string;
  videoFailed: string;
  videoUnsupported: string;
  siteTitle: string;
  cardTitle: string;
  cardDescription: string;
  missingTitle: string;
  missingText: string;
  errorTitle: string;
  errorText: string;
  sceneLabel: string;
  /** Erster Eintrag der Anlassliste: zeigt alle Karten */
  allScenes: string;
  labels: Record<CardLabel, string>;
  templates: Record<CardTemplate, TemplateTexts>;
}
