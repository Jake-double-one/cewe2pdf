"""Optional reporting from a conversion to the program which started it.

The command line needs nothing from this module: it reads the log.  A caller
with a user interface (see the ``gui`` package) passes a
:class:`ConversionObserver` to ``convertMcf`` so that it can show a progress
bar while pages are rendered and a plain-language result afterwards.

The observer is given facts which the conversion already knows.  It must not
be used to steer rendering.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class ConversionSummary:  # pylint: disable=too-many-instance-attributes
    # A plain record of independent facts; grouping them would only hide them.
    """What one conversion did, described without requiring the log file."""

    output_file_name: str | None    # PDF which the conversion wrote, or tried to write.
    log_file_name: str | None       # Log written beside the album in automatic mode, when available.
    # None means that the conversion stopped before it resolved its resources.
    cewe_folder_found: bool | None
    missing_background_count: int   # Distinct CEWE background images which could not be located.
    # Each entry is 'wanted font/font used instead', as recorded by fonts.manager.
    font_substitutions: tuple[str, ...]
    # Logged ERROR and CRITICAL records about the album itself.  Configuration
    # diagnostics, such as an unusable system font, are not counted.
    error_count: int
    # Distinct CEWE frames (passepartouts) and clipart which could not be
    # located.  One missing frame can affect many photographs.
    missing_passepartout_count: int = 0
    missing_clipart_count: int = 0


class ConversionObserver:
    """Receive progress and the final summary of one conversion.

    Subclass this and override the methods of interest.  Both are called on
    the thread which runs the conversion, so a graphical caller must hand the
    information over to its own user-interface thread.
    """

    def pageProgress(self, pagesDone: int, pageCount: int) -> None:
        """Report that *pagesDone* of *pageCount* page records have been rendered."""

    def conversionFinished(self, summary: ConversionSummary) -> None:
        """Report the summary when the conversion session ends, even after a failure."""
