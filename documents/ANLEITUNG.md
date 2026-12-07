# CEWE-Fotobuch als PDF speichern – Kurzanleitung für Windows

Diese Anleitung ist für alle, die einfach nur ein PDF von ihrem Fotobuch haben
möchten. Es muss nichts installiert werden, und es sind keine
Computerkenntnisse nötig.

## In drei Schritten zum PDF

### 1. Programm herunterladen

[**cewe2pdf-gui.exe herunterladen**](https://github.com/Jake-double-one/cewe2pdf/releases/latest/download/cewe2pdf-gui.exe)

Die Datei landet im Ordner „Downloads“. Sie können sie dort lassen oder zum
Beispiel auf den Desktop verschieben.

### 2. Programm starten

Doppelklicken Sie auf `cewe2pdf-gui.exe`.

Beim allerersten Start zeigt Windows möglicherweise ein blaues Fenster mit dem
Text „Der Computer wurde durch Windows geschützt“. Das ist normal: Das Programm
ist kostenlos und deshalb nicht mit einem gekauften Zertifikat signiert.
Klicken Sie auf **Weitere Informationen** und dann auf **Trotzdem ausführen**.

Der Start dauert einige Sekunden.

### 3. Fotobuch auswählen und PDF erstellen

1. Klicken Sie auf **Durchsuchen …** und wählen Sie Ihr Fotobuch aus.
   Fotobuch-Dateien enden auf `.mcf` oder `.mcfx`.
2. Klicken Sie auf **PDF erstellen**.
3. Warten Sie, bis der Balken durchgelaufen ist. Bei einem großen Fotobuch kann
   das einige Minuten dauern.
4. Klicken Sie auf **PDF öffnen**.

Das PDF liegt im selben Ordner wie das Fotobuch und heißt wie das Fotobuch mit
`.pdf` am Ende, zum Beispiel `Urlaub 2026.mcfx.pdf`.

## Wo finde ich meine Fotobuch-Datei?

Die CEWE-Software fragt beim ersten Speichern eines Fotobuchs, wohin es
gespeichert werden soll. Häufig ist das der Ordner „Dokumente“ oder „Bilder“.
Wenn Sie nicht sicher sind, suchen Sie im Windows-Explorer nach `*.mcfx`
beziehungsweise `*.mcf`.

Zu einem Fotobuch mit der Endung `.mcf` gehört ein Ordner mit den Bildern, der
direkt daneben liegt. Lassen Sie beide zusammen.

## Die Einstellungen

Sie können alle Einstellungen so lassen, wie sie sind.

| Einstellung | Bedeutung |
| --- | --- |
| Doppelseiten nebeneinander zeigen | Linke und rechte Seite stehen zusammen auf einer PDF-Seite, wie im aufgeschlagenen Buch. Ohne Häkchen ist jede Buchseite eine eigene PDF-Seite. |
| Hohe Bildqualität | Die Bilder werden mit 300 dpi statt 150 dpi gespeichert. Das PDF wird deutlich größer und die Umwandlung dauert länger. Sinnvoll, wenn Sie das PDF drucken möchten. |
| Nur diese Seiten | Es werden nur die angegebenen Seiten umgewandelt, zum Beispiel `1-12,15`. Das Wort `cover` steht für den Umschlag. |

## Noch bequemer: Rechtsklick auf das Fotobuch

Klicken Sie im Programm unten auf **Rechtsklick-Menü einrichten**. Danach
genügt ein Rechtsklick auf ein Fotobuch und **PDF erstellen mit cewe2pdf**.
Unter Windows 11 steht der Eintrag unter **Weitere Optionen anzeigen**.

Das Programm kopiert sich dafür in Ihren persönlichen Programmordner.
Administratorrechte sind nicht nötig. Mit **Rechtsklick-Menü entfernen** wird
der Eintrag wieder gelöscht.

## Wenn etwas nicht klappt

| Meldung oder Beobachtung | Was Sie tun können |
| --- | --- |
| „Das PDF ist noch in einem anderen Programm geöffnet“ | Schließen Sie das PDF (zum Beispiel im Adobe Reader oder im Browser) und klicken Sie erneut auf **PDF erstellen**. |
| „Die CEWE-Software wurde auf diesem Computer nicht gefunden“ | Das PDF wird trotzdem erstellt, aber Hintergründe, Cliparts und Rahmen von CEWE können fehlen. Wandeln Sie das Fotobuch auf dem Computer um, auf dem die CEWE-Software installiert ist. |
| „… Rahmen/Masken und … Cliparts wurden auf diesem Computer nicht gefunden“ | CEWE lädt viele Rahmen und Cliparts erst beim Gestalten herunter. Fehlen sie auf diesem Computer, erscheinen Fotos ohne Rahmen oder Ausschnitt und Cliparts fehlen. Wandeln Sie das Fotobuch auf dem Computer und mit dem Windows-Benutzer um, mit dem es gestaltet wurde. Es kann auch helfen, das Fotobuch dort einmal in der CEWE-Software zu öffnen und alle Seiten durchzublättern. |
| „Diese Schriftart(en) fehlen auf diesem Computer“ | Der Text wurde mit einer anderen Schrift geschrieben und kann etwas anders aussehen. Auf dem Computer, auf dem das Fotobuch gestaltet wurde, tritt das normalerweise nicht auf. |
| „Das PDF konnte nicht erstellt werden“ bei einem alten Fotobuch | Öffnen Sie das Fotobuch in der aktuellen CEWE-Software, speichern Sie es unter einem neuen Namen und versuchen Sie es mit dieser Kopie erneut. |
| Etwas anderes | Klicken Sie auf **Protokoll anzeigen**. Die Datei liegt neben dem Fotobuch und endet auf `.log`. Mit ihr können die Entwickler das Problem nachvollziehen. |

## Gut zu wissen

- Das PDF sieht dem Fotobuch sehr ähnlich, ist aber keine exakte Kopie des
  Drucks. Das Programm stammt nicht von CEWE. Die
  [englische Beschreibung](../README.md#feature-implementations) nennt, was
  unterstützt wird.
- Ihr Fotobuch wird nicht verändert. Es werden nur das PDF und die
  Protokolldatei daneben gespeichert.
- Das Programm arbeitet vollständig auf Ihrem Computer. Es werden keine Bilder
  oder Daten ins Internet übertragen.
- Fotobücher werden am besten unterstützt. Kalender funktionieren
  eingeschränkt; Karten und andere Produkte meist nicht.
