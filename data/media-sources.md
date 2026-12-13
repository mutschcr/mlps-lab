# Bilder und öffentliche Downloads

Die Website lädt ihre lokalen Bilder aus `docs/assets/media/`. Die übernommenen Lehrstuhl-Bilder liegen dort nach Jahr und Monat sortiert. Die fünf Abbildungen der DEBS Grand Challenge liegen unter `docs/assets/media/debs.org/grand-challenges/2013/`.

`media-sources.json` dokumentiert die 199 übernommenen Bilder und zwei PDFs aus dem früheren WordPress-Export. Die Migration ist abgeschlossen. Die alten Quelladressen bleiben hier als Dokumentation erhalten.

## Übernommener Bestand

Die Migration ist abgeschlossen. Diese Datei dient nur noch als Dokumentation der früheren Quellen. Sie wird für den laufenden Betrieb und für die Generatoren nicht benötigt.

Bilder liegen unter `docs/assets/media/YYYY/MM/` mit ihrem Originalnamen. Publikations-Thumbnails liegen unter `docs/assets/media/publications/` und werden direkt über die TOML-Dateien gepflegt.

## PDFs für den Downloadserver

Für die beiden PDFs ist der Upload noch offen. Die folgende Tabelle ordnet jeder Quelle aus dem Export den vorgesehenen Zielpfad auf dem Downloadserver zu.

| Bisherige Quelle im Export | Vorgesehener Upload und künftiger Link |
|---|---|
| <https://mlps-lab.de/wp-content/uploads/2020/04/NLOS_CNN_ICL__2020_.pdf> | <https://download.cmutschler.de/documents/NLOS_CNN_ICL__2020_.pdf> |
| <https://mlps-lab.de/wp-content/uploads/2020/07/SoSe_2020-Reinforcement_Learning_%E2%80%93_Seminar.pdf> | <https://download.cmutschler.de/documents/SoSe_2020-Reinforcement_Learning_%E2%80%93_Seminar.pdf> |

Zum Veröffentlichen die beiden Originaldateien unter ihrem Dateinamen in `/documents/` auf dem Downloadserver ablegen. Der Dateiname des Seminar-PDFs enthält zwischen den Unterstrichen einen Gedankenstrich (`–`, U+2013).

Die bestehenden externen Kursarchive und Forschungsdatensätze werden weiterhin über ihre bisherigen Adressen angeboten.
