"""German and English wording for the desktop window.

All text which a user reads in the window lives here, so that it can be
reviewed and corrected in one place.  German is used when the operating
system's display language is German; every other language gets English.
"""

import ctypes
import os


GERMAN = 'de'
ENGLISH = 'en'

# Each entry is a ``str.format`` template.  Both languages must have the same
# keys; tests/testGui checks that.
TEXTS = {
    GERMAN: {
        'windowTitle': 'cewe2pdf – Fotobuch als PDF speichern',
        'heading': 'CEWE-Fotobuch als PDF speichern',
        'albumFrame': '1. Fotobuch auswählen',
        'albumPlaceholder': 'Noch kein Fotobuch ausgewählt',
        'browseButton': 'Durchsuchen …',
        'albumDialogTitle': 'Fotobuch auswählen',
        'albumFileType': 'CEWE-Fotobuch',
        'allFilesType': 'Alle Dateien',
        'optionsFrame': '2. Einstellungen (können so bleiben)',
        'doublePagesOption': 'Doppelseiten nebeneinander zeigen, wie im aufgeschlagenen Buch',
        'highQualityOption': 'Hohe Bildqualität (300 dpi – größere Datei, dauert länger)',
        'allPagesOption': 'Alle Seiten',
        'somePagesOption': 'Nur diese Seiten:',
        'pagesHint': 'Beispiel: 1-12,15   („cover“ steht für den Umschlag)',
        'convertButton': 'PDF erstellen',
        'statusReady': 'Bereit.',
        'statusPreparing': 'Fotobuch wird vorbereitet (Schriften und Bilder laden) …',
        'statusPage': 'Seite {done} von {total} wird erstellt …',
        'statusSaving': 'PDF wird gespeichert …',
        'statusDone': 'Fertig.',
        'statusFailed': 'Nicht erfolgreich.',
        'openPdfButton': 'PDF öffnen',
        'openFolderButton': 'Ordner öffnen',
        'openLogButton': 'Protokoll anzeigen',
        'resultSuccess': 'Das PDF wurde erstellt:\n{outputFile}',
        'resultHintsHeading': 'Hinweise:',
        'resultFailure': 'Das PDF konnte nicht erstellt werden.',
        'technicalMessage': 'Technische Meldung: {message}',
        'logAdvice': 'Weitere Einzelheiten stehen im Protokoll.',
        'noteCeweNotFound': (
            'Die CEWE-Software wurde auf diesem Computer nicht gefunden. Hintergründe, '
            'Cliparts und Rahmen von CEWE können deshalb im PDF fehlen. Am besten '
            'wandeln Sie das Fotobuch auf dem Computer um, auf dem es gestaltet wurde.'),
        'noteMissingBackgrounds': (
            '{count} Hintergrundbild(er) wurde(n) nicht gefunden und fehlen im PDF.'),
        'noteMissingDecorations': (
            '{frames} verschiedene Rahmen/Masken und {cliparts} verschiedene Cliparts '
            'wurden auf diesem Computer nicht gefunden. Fotos erscheinen dann ohne Rahmen '
            'oder Ausschnitt, Cliparts fehlen. CEWE lädt diese Elemente beim Gestalten '
            'herunter. Es kann helfen, das Fotobuch einmal in der CEWE-Software auf diesem '
            'Computer zu öffnen, alle Seiten durchzublättern und es danach erneut umzuwandeln.'),
        'noteFontSubstitutions': (
            'Diese Schriftart(en) fehlen auf diesem Computer und wurden ersetzt: {fonts}. '
            'Der Text kann dadurch etwas anders aussehen als im Fotobuch.'),
        'noteErrors': (
            'Fehler während der Umwandlung: {count}. An diesen Stellen kann im PDF etwas fehlen.'),
        'problemNoAlbum': 'Bitte wählen Sie zuerst ein Fotobuch aus.',
        'problemAlbumMissing': 'Die Datei wurde nicht gefunden:\n{albumFile}',
        'problemAlbumType': (
            'Diese Datei ist kein CEWE-Fotobuch. Fotobücher enden auf .mcf oder .mcfx:\n{albumFile}'),
        'problemPagesEmpty': 'Bitte geben Sie die gewünschten Seiten ein oder wählen Sie „Alle Seiten“.',
        'problemPagesInvalid': (
            'Die Seitenangabe „{pages}“ ist nicht verständlich.\n'
            'Beispiel für eine gültige Angabe: 1-12,15'),
        'problemOutputLocked': (
            'Das PDF ist noch in einem anderen Programm geöffnet. Bitte schließen Sie es '
            'dort und versuchen Sie es erneut:\n{outputFile}'),
        'problemOutputFolder': (
            'In diesem Ordner darf keine Datei gespeichert werden:\n{outputFolder}\n'
            'Kopieren Sie das Fotobuch in einen anderen Ordner, zum Beispiel „Dokumente“.'),
        'closeWhileBusy': 'Die Umwandlung läuft noch. Wirklich abbrechen und schließen?',
        'explorerInstallButton': 'Rechtsklick-Menü einrichten',
        'explorerUninstallButton': 'Rechtsklick-Menü entfernen',
        'explorerMenuText': 'PDF erstellen mit cewe2pdf',
        'explorerInstalled': (
            'Eingerichtet. Ab jetzt genügt ein Rechtsklick auf ein Fotobuch (.mcf oder .mcfx) '
            'und „{menuText}“.\n\nUnter Windows 11 steht der Eintrag unter '
            '„Weitere Optionen anzeigen“.\n\nDas Programm liegt jetzt hier:\n{installedPath}'),
        'explorerUninstalled': 'Das Rechtsklick-Menü wurde entfernt.',
        'explorerFailed': 'Das Rechtsklick-Menü konnte nicht geändert werden:\n{message}',
        'unexpectedError': 'Unerwarteter Fehler:\n{message}',
        'openFailed': 'Die Datei konnte nicht geöffnet werden:\n{message}',
    },
    ENGLISH: {
        'windowTitle': 'cewe2pdf – save a photo book as PDF',
        'heading': 'Save a CEWE photo book as PDF',
        'albumFrame': '1. Choose the photo book',
        'albumPlaceholder': 'No photo book chosen yet',
        'browseButton': 'Browse …',
        'albumDialogTitle': 'Choose the photo book',
        'albumFileType': 'CEWE photo book',
        'allFilesType': 'All files',
        'optionsFrame': '2. Settings (the defaults are fine)',
        'doublePagesOption': 'Show double pages side by side, like the open book',
        'highQualityOption': 'High image quality (300 dpi – larger file, takes longer)',
        'allPagesOption': 'All pages',
        'somePagesOption': 'Only these pages:',
        'pagesHint': 'Example: 1-12,15   ("cover" means the outer cover)',
        'convertButton': 'Create PDF',
        'statusReady': 'Ready.',
        'statusPreparing': 'Preparing the photo book (loading fonts and pictures) …',
        'statusPage': 'Creating page {done} of {total} …',
        'statusSaving': 'Saving the PDF …',
        'statusDone': 'Finished.',
        'statusFailed': 'Not successful.',
        'openPdfButton': 'Open PDF',
        'openFolderButton': 'Open folder',
        'openLogButton': 'Show log',
        'resultSuccess': 'The PDF was created:\n{outputFile}',
        'resultHintsHeading': 'Notes:',
        'resultFailure': 'The PDF could not be created.',
        'technicalMessage': 'Technical message: {message}',
        'logAdvice': 'The log has further details.',
        'noteCeweNotFound': (
            'The CEWE software was not found on this computer. CEWE backgrounds, clip art '
            'and frames may therefore be missing from the PDF. It is best to convert the '
            'photo book on the computer where it was designed.'),
        'noteMissingBackgrounds': (
            '{count} background picture(s) could not be found and are missing from the PDF.'),
        'noteMissingDecorations': (
            '{frames} different frames/masks and {cliparts} different clip art items were '
            'not found on this computer. Photos then appear without their frame or cut-out, '
            'and clip art is missing. CEWE downloads these items while a book is designed. '
            'It may help to open the photo book once in the CEWE software on this computer, '
            'leaf through all pages, and then convert it again.'),
        'noteFontSubstitutions': (
            'These font(s) are missing on this computer and were replaced: {fonts}. '
            'Text may therefore look slightly different from the photo book.'),
        'noteErrors': (
            'Errors during the conversion: {count}. Something may be missing from the PDF there.'),
        'problemNoAlbum': 'Please choose a photo book first.',
        'problemAlbumMissing': 'The file was not found:\n{albumFile}',
        'problemAlbumType': (
            'This file is not a CEWE photo book. Photo books end in .mcf or .mcfx:\n{albumFile}'),
        'problemPagesEmpty': 'Please enter the pages you want, or choose "All pages".',
        'problemPagesInvalid': (
            'The page selection "{pages}" was not understood.\n'
            'Example of a valid selection: 1-12,15'),
        'problemOutputLocked': (
            'The PDF is still open in another program. Please close it there and try again:\n'
            '{outputFile}'),
        'problemOutputFolder': (
            'Files cannot be saved in this folder:\n{outputFolder}\n'
            'Copy the photo book to another folder, for example "Documents".'),
        'closeWhileBusy': 'The conversion is still running. Really cancel and close?',
        'explorerInstallButton': 'Set up right-click menu',
        'explorerUninstallButton': 'Remove right-click menu',
        'explorerMenuText': 'Create PDF with cewe2pdf',
        'explorerInstalled': (
            'Done. From now on, right-click a photo book (.mcf or .mcfx) and choose '
            '"{menuText}".\n\nOn Windows 11 the entry is under "Show more options".\n\n'
            'The program is now stored here:\n{installedPath}'),
        'explorerUninstalled': 'The right-click menu was removed.',
        'explorerFailed': 'The right-click menu could not be changed:\n{message}',
        'unexpectedError': 'Unexpected error:\n{message}',
        'openFailed': 'The file could not be opened:\n{message}',
    },
}


def detectLanguage() -> str:
    """Return ``'de'`` for a German operating-system display language, else ``'en'``."""
    if os.name == 'nt':
        # The low ten bits of a Windows language identifier are the primary
        # language; 0x07 is German, whichever country variant is selected.
        languageIdentifier = ctypes.windll.kernel32.GetUserDefaultUILanguage()
        primaryLanguage = languageIdentifier & 0x3FF
        return GERMAN if primaryLanguage == 0x07 else ENGLISH

    # Linux and macOS: the first of these variables which is set decides.
    for variableName in ('LC_ALL', 'LC_MESSAGES', 'LANG'):
        value = os.environ.get(variableName, '')
        if value:
            return GERMAN if value.casefold().startswith('de') else ENGLISH
    return ENGLISH


class WindowTexts:  # pylint: disable=too-few-public-methods
    """Look up window wording in one language.

    A class, although it has one method, so that the chosen language is
    decided once and then passed around with the lookup.
    """

    def __init__(self, language: str | None = None):
        self.language = language if language in TEXTS else detectLanguage()

    def get(self, key: str, **values) -> str:
        """Return the text for *key*, with ``{name}`` placeholders filled in."""
        return TEXTS[self.language][key].format(**values)
