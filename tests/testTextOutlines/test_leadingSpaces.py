# Leading spaces indent a line in the CEWE editor and must do so in the PDF.

import sys
from pathlib import Path

from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase.pdfmetrics import stringWidth

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from testutils import configureTestImportPaths  # noqa: E402

configureTestImportPaths(__file__)

from texts.outlines import TextEffectsParagraph, preserveLeadingSpaces  # noqa: E402 # pylint: disable=wrong-import-position


def _firstLineWidth(paragraphText):
    style = ParagraphStyle('test', fontName='Helvetica', fontSize=10)
    paragraph = TextEffectsParagraph(paragraphText, style)
    paragraph.wrap(500, 100)
    return paragraph.getActualLineWidths0()[0]


def test_preserveLeadingSpaces_onlyChangesTheStartOfTheParagraph():
    assert (preserveLeadingSpaces('<para autoLeading="max"><font name="Helvetica" size=10><b>  a b</b></font></para>')
            == '<para autoLeading="max"><font name="Helvetica" size=10><b>&nbsp;&nbsp;a b</b></font></para>')
    assert preserveLeadingSpaces('<para>a  b</para>') == '<para>a  b</para>'
    # A space after a closed run belongs between two words.
    unchanged = '<para><font size=10>a</font> b</para>'
    assert preserveLeadingSpaces(unchanged) == unchanged


def test_leadingSpacesIndentTheRenderedLine():
    plainWidth = _firstLineWidth('<para><font name="Helvetica" size=10>word</font></para>')
    indentedWidth = _firstLineWidth('<para><font name="Helvetica" size=10>    word</font></para>')

    spaceWidth = stringWidth(' ', 'Helvetica', 10)
    assert abs((indentedWidth - plainWidth) - 4 * spaceWidth) < 0.01
