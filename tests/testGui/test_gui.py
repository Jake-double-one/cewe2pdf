"""Test the desktop window's checks, wording and progress without a display.

The tkinter window itself is not created here: these tests cover the parts
which decide what the window says, and the reporting which the conversion
gives it.
"""

import logging
from pathlib import Path
import string
import sys

import pytest

# Keep direct execution as reliable as pytest collection from the repository root.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))
from testutils import configureTestImportPaths
configureTestImportPaths(__file__)

from cewe2pdf import convertMcf
from ceweInfo import CeweInfo
from conversionObserver import ConversionObserver, ConversionSummary
from gui.conversionRunner import (WindowConversionOptions, describeSummaryNotes,
                                  findProblemBeforeConversion, runConversion)
from gui.guiTexts import ENGLISH, GERMAN, TEXTS, WindowTexts, detectLanguage
from infrastructure.extraLoggers import ConversionMessageCounters, configlogger
from infrastructure.windowsIntegration import explorerCommand


ALBUM_FIXTURE = PROJECT_ROOT / 'tests' / 'testEmptyPageOne' / 'test_emptyPageOne.mcf'


def _placeholderNames(template):
    """Return the ``{name}`` placeholders used by a str.format template."""
    return {fieldName for _, fieldName, _, _ in string.Formatter().parse(template)
            if fieldName}


def _summary(**changes):
    values = {
        'output_file_name': 'album.mcf.pdf', 'log_file_name': None,
        'cewe_folder_found': True, 'missing_background_count': 0,
        'font_substitutions': (), 'error_count': 0}
    values.update(changes)
    return ConversionSummary(**values)


def test_bothLanguagesHaveTheSameTextsAndPlaceholders():
    assert TEXTS[GERMAN].keys() == TEXTS[ENGLISH].keys()
    for key, germanText in TEXTS[GERMAN].items():
        assert _placeholderNames(germanText) == _placeholderNames(TEXTS[ENGLISH][key]), key


def test_detectLanguage_usesGermanLocaleOutsideWindows(monkeypatch):
    if sys.platform == 'win32':
        pytest.skip('Windows uses its display language rather than these variables.')
    monkeypatch.delenv('LC_ALL', raising=False)
    monkeypatch.delenv('LC_MESSAGES', raising=False)
    monkeypatch.setenv('LANG', 'de_DE.UTF-8')
    assert detectLanguage() == GERMAN
    monkeypatch.setenv('LANG', 'nb_NO.UTF-8')
    assert detectLanguage() == ENGLISH


def test_findProblemBeforeConversion_reportsFixableProblems(tmp_path):
    texts = WindowTexts(ENGLISH)
    albumFile = tmp_path / 'album.mcfx'
    albumFile.write_text('placeholder')
    otherFile = tmp_path / 'holiday.jpg'
    otherFile.write_text('placeholder')

    assert findProblemBeforeConversion(
        WindowConversionOptions(), texts) == texts.get('problemNoAlbum')
    assert 'not found' in findProblemBeforeConversion(
        WindowConversionOptions(album_file_name=str(tmp_path / 'missing.mcf')), texts)
    assert 'not a CEWE photo book' in findProblemBeforeConversion(
        WindowConversionOptions(album_file_name=str(otherFile)), texts)
    assert findProblemBeforeConversion(
        WindowConversionOptions(album_file_name=str(albumFile), select_pages=True),
        texts) == texts.get('problemPagesEmpty')
    assert 'not understood' in findProblemBeforeConversion(
        WindowConversionOptions(
            album_file_name=str(albumFile), select_pages=True,
            page_selection_text='3-1'),
        texts)


def test_findProblemBeforeConversion_acceptsUsableChoices(tmp_path):
    albumFile = tmp_path / 'album.MCF'
    albumFile.write_text('placeholder')
    existingPdf = tmp_path / 'album.MCF.pdf'
    existingPdf.write_bytes(b'%PDF existing content')

    problem = findProblemBeforeConversion(
        WindowConversionOptions(
            album_file_name=str(albumFile), select_pages=True,
            page_selection_text='cover, 1-12, 15'),
        WindowTexts(ENGLISH))

    assert problem is None
    # The writability check must not damage a PDF from an earlier run.
    assert existingPdf.read_bytes() == b'%PDF existing content'


def test_describeSummaryNotes_isSilentForACleanRun():
    assert describeSummaryNotes(_summary(), WindowTexts(GERMAN)) == []
    assert describeSummaryNotes(None, WindowTexts(GERMAN)) == []


def test_describeSummaryNotes_explainsEachProblem():
    summary = _summary(
        cewe_folder_found=False, missing_background_count=2,
        font_substitutions=('CEWE Head/Helvetica', 'CEWE Head/Helvetica-Bold', 'Bodoni/Helvetica'),
        error_count=3)

    notes = describeSummaryNotes(summary, WindowTexts(ENGLISH))

    assert len(notes) == 4
    assert 'CEWE software was not found' in notes[0]
    assert notes[1].startswith('2 background')
    # Each wanted font is named once, whatever replaced it.
    assert 'CEWE Head, Bodoni.' in notes[2]
    assert 'Errors during the conversion: 3' in notes[3]


def test_runConversion_reportsSuccessAndPassesTheChoices(tmp_path):
    albumFile = tmp_path / 'album.mcf'
    albumFile.write_text('placeholder')
    receivedArguments = {}

    def fakeConvertMcf(albumName, keepDoublePages, pageNumbers, **keywordArguments):
        receivedArguments.update(
            keywordArguments, albumName=albumName, keepDoublePages=keepDoublePages,
            pageNumbers=pageNumbers)
        Path(keywordArguments['outputFileName']).write_bytes(b'%PDF')
        keywordArguments['observer'].pageProgress(1, 1)
        keywordArguments['observer'].conversionFinished(
            _summary(cewe_folder_found=False))
        return True

    progressReports = []
    outcome = runConversion(
        fakeConvertMcf,
        WindowConversionOptions(
            album_file_name=str(albumFile), keep_double_pages=True, high_quality=True,
            select_pages=True, page_selection_text='cover,2-3'),
        WindowTexts(ENGLISH),
        lambda pagesDone, pageTotal: progressReports.append((pagesDone, pageTotal)))

    assert outcome.succeeded
    assert outcome.output_file_name == str(albumFile) + '.pdf'
    assert 'CEWE software was not found' in outcome.message
    assert progressReports == [(1, 1)]
    assert receivedArguments['keepDoublePages'] is True
    assert receivedArguments['resolutionOverride'] == 300
    assert receivedArguments['automaticWindows'] is True
    assert receivedArguments['pageNumbers'].include_cover
    assert receivedArguments['pageNumbers'].page_numbers == frozenset({2, 3})


def test_runConversion_quotesTheLoggedReasonWhenTheConverterExits(tmp_path):
    albumFile = tmp_path / 'album.mcf'
    albumFile.write_text('placeholder')

    def exitingConvertMcf(*_arguments, **_keywordArguments):
        logging.error('album is an old version')
        sys.exit(1)

    outcome = runConversion(
        exitingConvertMcf, WindowConversionOptions(album_file_name=str(albumFile)),
        WindowTexts(ENGLISH))

    assert not outcome.succeeded
    assert outcome.output_file_name is None
    assert 'could not be created' in outcome.message
    assert 'album is an old version' in outcome.message


def test_runConversion_survivesAnUnexpectedException(tmp_path):
    albumFile = tmp_path / 'album.mcf'
    albumFile.write_text('placeholder')

    def failingConvertMcf(*_arguments, **_keywordArguments):
        raise RuntimeError('unexpected album content')

    outcome = runConversion(
        failingConvertMcf, WindowConversionOptions(album_file_name=str(albumFile)),
        WindowTexts(ENGLISH))

    assert not outcome.succeeded
    assert 'RuntimeError: unexpected album content' in outcome.message


def test_countOutsideConfiguration_ignoresConfigurationRecords():
    """Machine-specific font diagnostics must not be reported as album errors."""
    originalPropagation = configlogger.propagate
    try:
        for propagation in (False, True):
            configlogger.propagate = propagation
            counters = ConversionMessageCounters()
            try:
                configlogger.error('a system font could not be registered')
                logging.error('a page could not be rendered')
                assert counters.countOutsideConfiguration('ERROR') == 1, propagation
            finally:
                counters.close()
    finally:
        configlogger.propagate = originalPropagation


def test_explorerCommand_startsTheWindowWithoutOptions():
    assert explorerCommand(r'C:\apps\cewe2pdf-gui.exe', '') == (
        r'"C:\apps\cewe2pdf-gui.exe" "%1"')
    assert explorerCommand(r'C:\apps\cewe2pdf.exe', '--automatic') == (
        r'"C:\apps\cewe2pdf.exe" --automatic "%1"')


def test_convertMcf_reportsEveryPageAndASummaryToItsObserver(tmp_path):
    """A real conversion tells its observer how far it is and how it ended."""
    class RecordingObserver(ConversionObserver):
        def __init__(self):
            self.progress = []
            self.summary = None

        def pageProgress(self, pagesDone, pageCount):
            self.progress.append((pagesDone, pageCount))

        def conversionFinished(self, summary):
            self.summary = summary

    observer = RecordingObserver()
    outputFile = tmp_path / 'observed.pdf'

    assert convertMcf(str(ALBUM_FIXTURE), False, outputFileName=str(outputFile),
                      observer=observer)

    pageTotal = observer.progress[-1][1]
    assert pageTotal > 1
    assert observer.progress == [
        (pagesDone, pageTotal) for pagesDone in range(1, pageTotal + 1)]
    assert observer.summary.output_file_name == str(outputFile)
    # Not an automatic Windows run, so no log is written beside the album.
    assert observer.summary.log_file_name is None
    assert observer.summary.cewe_folder_found is not None
    assert outputFile.stat().st_size > 0


if __name__ == '__main__':
    raise SystemExit(pytest.main([__file__, '-q']))


def test_describeSummaryNotes_reportsMissingFramesAndClipart():
    notes = describeSummaryNotes(
        _summary(missing_passepartout_count=3, missing_clipart_count=7), WindowTexts(GERMAN))

    assert len(notes) == 1
    assert '3 verschiedene Rahmen' in notes[0]
    assert '7 verschiedene Cliparts' in notes[0]


def test_getOtherKeyAccountDataFolders_findsTheAccountInEveryHpsLocation(tmp_path, monkeypatch):
    # An updated Windows installation keeps older downloads in PROGRAMDATA
    # while the current editor uses LOCALAPPDATA.
    localAppData = tmp_path / 'local'
    programData = tmp_path / 'programdata'
    usedFolder = localAppData / 'CEWE' / 'hps' / '1234'
    olderFolder = programData / 'hps' / '1234'
    otherAccountFolder = localAppData / 'CEWE' / 'hps' / '77'
    (usedFolder / 'photofun').mkdir(parents=True)
    (olderFolder / 'addons').mkdir(parents=True)
    (otherAccountFolder / 'photofun').mkdir(parents=True)
    # Not an account folder: it has no downloaded content folders.
    (localAppData / 'CEWE' / 'hps' / 'projectBackups').mkdir()
    monkeypatch.setenv('LOCALAPPDATA', str(localAppData))
    monkeypatch.setenv('PROGRAMDATA', str(programData))
    monkeypatch.setenv('HOME', str(tmp_path / 'home'))
    monkeypatch.setenv('USERPROFILE', str(tmp_path / 'home'))

    otherFolders = CeweInfo.getOtherKeyAccountDataFolders('1234', str(usedFolder))

    # The same account number comes first, then other accounts.
    assert [Path(folder) for folder in otherFolders] == [olderFolder, otherAccountFolder]
    assert len(CeweInfo.getOtherKeyAccountDataFolders('1234', None)) == 3


def test_describeDownloadedResourceFolders_summarisesEachAccountFolder(tmp_path, monkeypatch):
    localAppData = tmp_path / 'local'
    decorationFolder = localAppData / 'CEWE' / 'hps' / '1234' / 'photofun' / 'decorations' / '55'
    decorationFolder.mkdir(parents=True)
    (decorationFolder / 'frame.xml').write_text('<decorations/>', encoding='utf-8')
    monkeypatch.setenv('LOCALAPPDATA', str(localAppData))
    monkeypatch.setenv('PROGRAMDATA', str(tmp_path / 'absent'))
    monkeypatch.setenv('HOME', str(tmp_path / 'home'))
    monkeypatch.setenv('USERPROFILE', str(tmp_path / 'home'))

    lines = CeweInfo.describeDownloadedResourceFolders()

    assert any(line.endswith('does not exist') for line in lines)
    decorationLines = [line for line in lines if 'decorations' in line]
    assert len(decorationLines) == 1
    assert decorationLines[0].endswith('1 folders, 1 files in total')
