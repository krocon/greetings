import { assetUrl, setAssetRoot } from './asset-url';
import { previewPicture, yearPicture } from './card-year';
import { musicUrl } from './video-export/formats';

describe('Adressen der Dateien aus public/', () => {
  afterEach(() => setAssetRoot('/'));

  it('beginnen im Hauptverzeichnis, solange nichts anderes eingestellt ist', () => {
    expect(assetUrl('mondnacht/hoch-film.mp4')).toBe('/mondnacht/hoch-film.mp4');
  });

  it('gelten mit leerer Wurzel ab dem Ordner, in dem die Seite liegt', () => {
    setAssetRoot('');
    expect(assetUrl('mondnacht/hoch-film.mp4')).toBe('mondnacht/hoch-film.mp4');
    expect(yearPicture('grandhotel', 'hoch', 3, '7')).toBe('grandhotel/jahr/hoch-37.webp');
    expect(previewPicture('grandhotel', 2027)).toBe('vorschau-grandhotel-2027.jpg');
    expect(previewPicture('winterwald')).toBe('vorschau-winterwald.jpg');
    expect(musicUrl('winterwald')).toBe('winterwald/musik.m4a');
  });
});
