"""image loading tests"""

import os
import sys
from datetime import datetime
from pathlib import Path

from pikepdf import Pdf

# Bootstrap the project root so this test can also run directly.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from testutils import configureTestImportPaths, getLatestResultFile

configureTestImportPaths(__file__)

from compare_pdf import ComparePDF, ShowDiffsStyle  # type: ignore
from cewe2pdf import convertMcf  # type: ignore


TEST_DIRECTORY = Path(__file__).parent
ALBUM_FILE = TEST_DIRECTORY / 'testImages.mcf'
EXPECTED_PAGE_COUNT = 28


def buildAndCompareImages(main=False):
    """Create the test PDF and compare it with its approved result."""
    styleId = 'S'
    yyyymmdd = datetime.today().strftime('%Y%m%d')
    outputName = ('testImages.mcf.pdf' if main else
                  f'testImages.mcf.{yyyymmdd}{styleId}.pdf')
    outputFile = TEST_DIRECTORY / outputName
    latestResultFile = getLatestResultFile(TEST_DIRECTORY.name,
                                           f'*{styleId}.pdf')

    if outputFile.exists():
        os.remove(outputFile)

    convertMcf(str(ALBUM_FILE), False, outputFileName=str(outputFile))
    assert outputFile.is_file()

    with Pdf.open(outputFile) as readPdf:
        assert len(readPdf.pages) == EXPECTED_PAGE_COUNT, \
            f'Expected {EXPECTED_PAGE_COUNT} pages, found {len(readPdf.pages)}'

    if latestResultFile is None:
        print('No approved PDF result file to compare with')
        return

    print(f'Compare {outputFile} with {latestResultFile}')
    compare = ComparePDF([str(outputFile), latestResultFile],
                         ShowDiffsStyle.Nothing)
    try:
        assert compare.compare(), 'Pixel comparison failed'
    finally:
        compare.cleanup()


def test_images():
    buildAndCompareImages()


if __name__ == '__main__':
    buildAndCompareImages(main=True)


def test_openSvgImage_usesQtPixelSizeForPhysicalUnits(tmp_path):
    from imageareas import openSvgImage  # pylint: disable=import-outside-toplevel

    # CEWE's renderer counts 90 pixels per inch, so 2 x 1 inches are 180 x 90
    # pixels there.  CairoSVG's default of 96 would give 192 x 96.
    physicalSvg = tmp_path / 'physical.svg'
    physicalSvg.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="2in" height="1in" '
        'viewBox="0 0 20 10"><rect width="20" height="10" fill="red"/></svg>',
        encoding='utf-8')
    assert openSvgImage(str(physicalSvg)).size == (180, 90)

    # A size in pixels does not depend on that setting.
    pixelSvg = tmp_path / 'pixel.svg'
    pixelSvg.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="200" height="100">'
        '<rect width="200" height="100" fill="red"/></svg>',
        encoding='utf-8')
    assert openSvgImage(str(pixelSvg)).size == (200, 100)


def test_applyAsAlphaMaskToFoto_keepsAPicturesOwnTransparency():
    from PIL import Image  # pylint: disable=import-outside-toplevel
    from clipart.clpfile import ClpFile  # pylint: disable=import-outside-toplevel

    # A mask which shows the left half of the picture.
    mask = ClpFile("")
    mask.svgData = (
        b'<svg xmlns="http://www.w3.org/2000/svg" width="40" height="20">'
        b'<rect width="20" height="20" fill="black"/></svg>')
    # The picture's upper half is transparent; its hidden colour is black.
    picture = Image.new('RGBA', (40, 20), (0, 0, 0, 0))
    picture.paste((200, 150, 100, 255), (0, 10, 40, 20))

    masked = mask.applyAsAlphaMaskToFoto(picture)

    assert masked.getpixel((5, 15)) == (200, 150, 100, 255)    # shown by both
    assert masked.getpixel((5, 5))[3] == 0     # transparent in the picture
    assert masked.getpixel((35, 15))[3] == 0   # hidden by the mask

    # An opaque photograph receives exactly the mask, as before.
    photograph = Image.new('RGB', (40, 20), (200, 150, 100))
    maskedPhotograph = mask.applyAsAlphaMaskToFoto(photograph)
    assert maskedPhotograph.getpixel((5, 5))[3] == 255
    assert maskedPhotograph.getpixel((35, 5))[3] == 0
