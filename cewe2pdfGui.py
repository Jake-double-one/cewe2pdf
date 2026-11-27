#!/usr/bin/env python3
# -*- coding: utf-8 -*-

'''
Start the cewe2pdf desktop window.

This is the program for people who do not use a command line: choose a CEWE
photo book, press one button, and a PDF appears beside the album.  The
command-line program ``cewe2pdf.py`` is unchanged and offers every option.

The Windows build makes ``cewe2pdf-gui.exe`` from this file as a windowed
program, so that no console window appears.  See
documents/build_a_compiled_version.md.
'''

import os
import sys

# A windowed Windows executable has no console, and Python then sets these
# streams to None.  The converter prints progress and its logging writes to
# stderr, so give both somewhere harmless to write.  This must happen before
# the imports below, which configure logging as they load.
if sys.stdout is None:
    sys.stdout = open(os.devnull, 'w', encoding='utf-8')  # pylint: disable=consider-using-with
if sys.stderr is None:
    sys.stderr = open(os.devnull, 'w', encoding='utf-8')  # pylint: disable=consider-using-with

# pylint: disable=wrong-import-position
import argparse
import traceback


def loadWindowProgram():
    """Import the converter and the window, and return what ``main`` needs.

    The import is deliberately delayed until after the command line has been
    read.  It loads the image and PDF libraries and tkinter; if any of them
    is missing from a build, the smoke test below can then record the reason
    in its result file instead of failing where nobody can see it.
    """
    # pylint: disable=import-outside-toplevel
    from cewe2pdf import convertMcf
    from gui.mainWindow import createWindow, runWindow
    return convertMcf, createWindow, runWindow


def runSmokeTest(resultFileName):
    """Build the window once, without waiting for a user, and record the result.

    The build workflow uses this to prove that the executable contains a
    working converter and tkinter.  A windowed program cannot print, so the
    outcome goes to a file: its first line is ``OK`` or ``FAILED``.
    """
    try:
        convertMcf, createWindow, _ = loadWindowProgram()
        window = createWindow(convertMcf)
        window.root.update()
        window.root.destroy()
    except Exception:  # pylint: disable=broad-exception-caught
        # Every failure must reach the file: an error dialog would block an
        # unattended build until it timed out.
        with open(resultFileName, 'w', encoding='utf-8') as resultFile:
            resultFile.write('FAILED\n')
            resultFile.write(traceback.format_exc())
        return 1
    with open(resultFileName, 'w', encoding='utf-8') as resultFile:
        resultFile.write('OK\n')
    return 0


def main():
    parser = argparse.ArgumentParser(
        description='Open the cewe2pdf window to convert a photo book to PDF.')
    parser.add_argument('albumFile', nargs='?', default=None,
                        help='Optional .mcf or .mcfx album to show in the window when it opens')
    # For the build workflow only, so it is not advertised.
    parser.add_argument('--smoke-test', dest='smokeTestResultFile', default=None,
                        help=argparse.SUPPRESS)
    args = parser.parse_args()

    if args.smokeTestResultFile is not None:
        return runSmokeTest(args.smokeTestResultFile)

    convertMcf, _, runWindow = loadWindowProgram()
    albumFileName = os.path.abspath(args.albumFile) if args.albumFile else None
    runWindow(convertMcf, albumFileName)
    return 0


if __name__ == '__main__':
    sys.exit(main())
