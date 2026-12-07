"""Run one conversion for the desktop window and describe its result plainly.

Nothing here uses tkinter, so the checks and messages can be tested without a
display.  The window in ``gui/mainWindow.py`` calls these functions and only
shows what they return.
"""

from dataclasses import dataclass
import logging
import os

from ceweInfo import CeweInfo
from conversionObserver import ConversionObserver, ConversionSummary
from infrastructure.extraLoggers import configlogger, mustsee, page_rendering
from pageSelection import parse_page_selection

from gui.guiTexts import WindowTexts


ALBUM_FILE_EXTENSIONS = ('.mcf', '.mcfx')

# The DPI used for both photographs and backgrounds when the user ticks
# "high quality".  Unticked, the conversion keeps its configured resolution,
# which is 150 DPI unless an album's cewe2pdf.ini says otherwise.
HIGH_QUALITY_RESOLUTION = 300

# Only this many replaced font names are listed, so that an album with many
# unusual fonts does not produce an unreadably long note.
MAXIMUM_LISTED_FONTS = 5


@dataclass
class WindowConversionOptions:
    """The choices which the user makes in the window."""

    album_file_name: str = ''
    keep_double_pages: bool = False
    high_quality: bool = False
    # False renders the whole album and ignores page_selection_text.
    select_pages: bool = False
    page_selection_text: str = ''   # Same syntax as the command line's --pages.


@dataclass
class ConversionOutcome:
    """What the window shows after a conversion; all texts are ready to display."""

    succeeded: bool
    output_file_name: str | None
    log_file_name: str | None       # None when no log could be written.
    message: str


class _ErrorMessageCollector(logging.Handler):
    """Remember logged errors so a failed run can quote the last one."""

    def __init__(self):
        super().__init__(level=logging.ERROR)
        self.messages = []

    def emit(self, record):
        self.messages.append(record.getMessage())


class _ProgressObserver(ConversionObserver):
    """Keep the conversion's summary and pass page progress to the window."""

    def __init__(self, progressCallback):
        self.progress_callback = progressCallback
        self.summary = None

    def pageProgress(self, pagesDone, pageCount):
        if self.progress_callback is not None:
            self.progress_callback(pagesDone, pageCount)

    def conversionFinished(self, summary):
        self.summary = summary


def outputFileNameFor(albumFileName: str) -> str:
    """Return the PDF name which the conversion uses for this album."""
    return CeweInfo.getOutputFileName(albumFileName)


def findProblemBeforeConversion(options: WindowConversionOptions,
                                texts: WindowTexts) -> str | None:
    """Return a message for a problem the user can fix first, or ``None``.

    These checks give a clear instruction instead of letting the conversion
    start, fail, and leave the explanation in a log file.
    """
    albumFileName = options.album_file_name.strip()
    if not albumFileName:
        return texts.get('problemNoAlbum')
    if not os.path.isfile(albumFileName):
        return texts.get('problemAlbumMissing', albumFile=albumFileName)
    if not albumFileName.casefold().endswith(ALBUM_FILE_EXTENSIONS):
        return texts.get('problemAlbumType', albumFile=albumFileName)

    if options.select_pages:
        pageSelectionText = options.page_selection_text.strip()
        if not pageSelectionText:
            return texts.get('problemPagesEmpty')
        try:
            parse_page_selection(pageSelectionText)
        except ValueError:
            return texts.get('problemPagesInvalid', pages=pageSelectionText)

    return _findOutputProblem(outputFileNameFor(albumFileName), texts)


def _findOutputProblem(outputFileName: str, texts: WindowTexts) -> str | None:
    """Check that the PDF can be written, without changing an existing PDF."""
    if os.path.isfile(outputFileName):
        try:
            # Append mode proves write access but leaves the content alone.
            # A PDF which is open in Acrobat is locked and fails here.
            with open(outputFileName, 'ab'):
                pass
        except OSError:
            return texts.get('problemOutputLocked', outputFile=outputFileName)
        return None

    outputFolder = os.path.dirname(os.path.abspath(outputFileName))
    if not os.access(outputFolder, os.W_OK):
        return texts.get('problemOutputFolder', outputFolder=outputFolder)
    return None


def runConversion(convertMcf, options: WindowConversionOptions, texts: WindowTexts,
                  progressCallback=None) -> ConversionOutcome:
    """Convert the chosen album and return an outcome which never raises.

    ``convertMcf`` is passed in, rather than imported, because it lives in the
    program's start module.  ``progressCallback(pagesDone, pageTotal)`` is
    called on the calling thread while pages are rendered.
    """
    albumFileName = options.album_file_name.strip()
    outputFileName = outputFileNameFor(albumFileName)
    pageSelection = None
    if options.select_pages:
        pageSelection = parse_page_selection(options.page_selection_text.strip())
    resolutionOverride = HIGH_QUALITY_RESOLUTION if options.high_quality else None

    observer = _ProgressObserver(progressCallback)
    errorCollector = _ErrorMessageCollector()
    collectingLoggers = _loggersToCollectFrom()
    for logger in collectingLoggers:
        logger.addHandler(errorCollector)

    conversionResult = False
    exceptionMessage = None
    try:
        # automaticWindows makes the conversion find the CEWE installation and
        # the Windows fonts by itself and write a log beside the album.
        conversionResult = convertMcf(
            albumFileName, options.keep_double_pages, pageSelection,
            outputFileName=outputFileName, automaticWindows=True,
            resolutionOverride=resolutionOverride, observer=observer)
    except SystemExit:
        # The converter ends unusable runs with sys.exit after logging why.
        # In a window that must end the conversion, not the program.
        pass
    except Exception as exception:  # pylint: disable=broad-exception-caught
        # Any failure belongs in the window; an unhandled exception in the
        # worker thread would leave the progress bar running for ever.
        logging.exception('The conversion stopped unexpectedly')
        exceptionMessage = f'{type(exception).__name__}: {exception}'
    finally:
        for logger in collectingLoggers:
            logger.removeHandler(errorCollector)

    summary = observer.summary
    logFileName = _existingLogFileName(summary)
    pdfWasWritten = (
        os.path.isfile(outputFileName) and os.path.getsize(outputFileName) > 0)
    if conversionResult and pdfWasWritten:
        message = _successMessage(outputFileName, summary, logFileName, texts)
        return ConversionOutcome(True, outputFileName, logFileName, message)

    technicalMessage = exceptionMessage
    if technicalMessage is None and errorCollector.messages:
        technicalMessage = errorCollector.messages[-1]
    message = _failureMessage(technicalMessage, logFileName, texts)
    return ConversionOutcome(False, None, logFileName, message)


def _loggersToCollectFrom():
    """Return root plus the specialised loggers which do not report to root.

    This mirrors the automatic log file in ``AlbumConversionSession``: with
    loggerconfig.yaml the specialised loggers keep their records, without it
    (as in the standalone executable) root already receives everything.
    """
    loggers = [logging.getLogger()]
    for logger in (configlogger, mustsee, page_rendering):
        if not logger.propagate:
            loggers.append(logger)
    return loggers


def _existingLogFileName(summary: ConversionSummary | None) -> str | None:
    if summary is None or summary.log_file_name is None:
        return None
    if not os.path.isfile(summary.log_file_name):
        return None
    return summary.log_file_name


def describeSummaryNotes(summary: ConversionSummary | None, texts: WindowTexts) -> list[str]:
    """Turn the conversion's facts into notes for someone who never reads logs.

    Ordinary warnings are deliberately not mentioned: most albums produce a
    few, and they would only worry the reader.
    """
    notes = []
    if summary is None:
        return notes
    if summary.cewe_folder_found is False:
        notes.append(texts.get('noteCeweNotFound'))
    if summary.missing_background_count > 0:
        notes.append(texts.get(
            'noteMissingBackgrounds', count=summary.missing_background_count))
    if summary.missing_passepartout_count > 0 or summary.missing_clipart_count > 0:
        notes.append(texts.get(
            'noteMissingDecorations',
            frames=summary.missing_passepartout_count,
            cliparts=summary.missing_clipart_count))
    if summary.font_substitutions:
        notes.append(texts.get(
            'noteFontSubstitutions',
            fonts=_describeReplacedFonts(summary.font_substitutions)))
    if summary.error_count > 0:
        notes.append(texts.get('noteErrors', count=summary.error_count))
    return notes


def _describeReplacedFonts(fontSubstitutions: tuple[str, ...]) -> str:
    """List the fonts the album wanted, from 'wanted/used instead' entries."""
    wantedFonts = []
    for fontSubstitution in fontSubstitutions:
        wantedFont = fontSubstitution.split('/')[0]
        if wantedFont not in wantedFonts:
            wantedFonts.append(wantedFont)
    listedFonts = ', '.join(wantedFonts[:MAXIMUM_LISTED_FONTS])
    if len(wantedFonts) > MAXIMUM_LISTED_FONTS:
        listedFonts += ', …'
    return listedFonts


def _successMessage(outputFileName, summary, logFileName, texts: WindowTexts) -> str:
    lines = [texts.get('resultSuccess', outputFile=outputFileName)]
    notes = describeSummaryNotes(summary, texts)
    if notes:
        lines.append('')
        lines.append(texts.get('resultHintsHeading'))
        lines.extend(f'• {note}' for note in notes)
        if logFileName is not None:
            lines.append(texts.get('logAdvice'))
    return '\n'.join(lines)


def _failureMessage(technicalMessage, logFileName, texts: WindowTexts) -> str:
    lines = [texts.get('resultFailure')]
    if technicalMessage:
        lines.append('')
        lines.append(texts.get('technicalMessage', message=technicalMessage))
    if logFileName is not None:
        lines.append(texts.get('logAdvice'))
    return '\n'.join(lines)
