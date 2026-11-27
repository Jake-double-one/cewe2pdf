"""The desktop window: choose an album, press one button, get a PDF.

The window is for people who do not use a command line.  It only collects the
choices and shows progress and results; the conversion itself and all wording
decisions are in ``gui/conversionRunner.py`` and ``gui/guiTexts.py``.

The conversion runs on a worker thread so that the window stays responsive.
tkinter widgets may only be touched from the thread which created them, so the
worker puts its news into a queue and the window collects it with a timer.
"""

import ctypes
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import tkinter
from tkinter import filedialog, font as tkinterFont, messagebox, ttk

from infrastructure.versionInfo import getVersionInformationText
from infrastructure.windowsIntegration import (
    installWindowsIntegration, isWindowsFrozenExecutable, uninstallWindowsIntegration)

from gui.conversionRunner import (
    ALBUM_FILE_EXTENSIONS, ConversionOutcome, WindowConversionOptions,
    findProblemBeforeConversion, runConversion)
from gui.guiTexts import WindowTexts


# How often the window looks for news from the worker thread.
QUEUE_POLL_MILLISECONDS = 100


class ConverterWindow:
    """All widgets of the window and the reactions to its buttons.

    The many attributes are the widgets and their variables; splitting them
    over several classes would not make this small window easier to follow.
    Its methods are private because tkinter calls them as button reactions.
    The widgets are created in the ``_build...`` methods, which ``__init__``
    calls, rather than all in one very long ``__init__``.
    """
    # pylint: disable=too-many-instance-attributes,too-few-public-methods
    # pylint: disable=attribute-defined-outside-init

    def __init__(self, root: tkinter.Tk, convertMcf, texts: WindowTexts,
                 initialAlbumFileName: str | None = None):
        self.root = root
        self.convert_mcf = convertMcf
        self.texts = texts

        self.worker_thread = None
        # The worker puts ('progress', done, total) and ('finished', outcome)
        # tuples here; _collectWorkerNews reads them on the window's thread.
        self.worker_news = queue.Queue()
        self.outcome = None

        self.album_file_name = tkinter.StringVar(value=initialAlbumFileName or '')
        self.keep_double_pages = tkinter.BooleanVar(value=False)
        self.high_quality = tkinter.BooleanVar(value=False)
        self.select_pages = tkinter.BooleanVar(value=False)
        self.page_selection_text = tkinter.StringVar(value='')
        self.status_text = tkinter.StringVar(value=texts.get('statusReady'))
        self.result_text = tkinter.StringVar(value='')

        root.title(texts.get('windowTitle'))
        root.resizable(False, False)
        root.protocol('WM_DELETE_WINDOW', self._closeWindow)
        # Without this, an error inside a button reaction would vanish: the
        # windowed executable has no console to print it on.
        root.report_callback_exception = self._showUnexpectedError
        _setWindowIcon(root)

        self._buildWidgets()
        self._updatePageEntryState()
        # Wrap long result texts at the width which the widgets above need,
        # so that a result never makes the window wider.  The width is asked
        # for after layout because it depends on the screen's text scaling.
        root.update_idletasks()
        self.result_label.configure(wraplength=self.album_frame.winfo_reqwidth())

    # ---- construction -------------------------------------------------

    def _buildWidgets(self):
        texts = self.texts
        outerFrame = ttk.Frame(self.root, padding=16)
        outerFrame.grid(row=0, column=0, sticky='nsew')

        # Derive the heading from the system's normal window font, so that
        # it matches the rest of the window on every platform.
        headingFont = tkinterFont.nametofont('TkDefaultFont').copy()
        headingFont.configure(size=headingFont.cget('size') + 4, weight='bold')
        ttk.Label(outerFrame, text=texts.get('heading'), font=headingFont).grid(
            row=0, column=0, sticky='w', pady=(0, 12))

        self._buildAlbumFrame(outerFrame)
        self._buildOptionsFrame(outerFrame)
        self._buildConversionArea(outerFrame)
        self._buildFooter(outerFrame)

    def _buildAlbumFrame(self, outerFrame):
        texts = self.texts
        albumFrame = ttk.LabelFrame(outerFrame, text=texts.get('albumFrame'), padding=10)
        albumFrame.grid(row=1, column=0, sticky='ew')
        albumFrame.columnconfigure(0, weight=1)
        self.album_frame = albumFrame
        # Read-only: the path comes from the file dialog, which cannot mistype.
        self.album_entry = ttk.Entry(
            albumFrame, textvariable=self.album_file_name, state='readonly', width=64)
        self.album_entry.grid(row=0, column=0, sticky='ew', padx=(0, 8))
        self.browse_button = ttk.Button(
            albumFrame, text=texts.get('browseButton'), command=self._chooseAlbum)
        self.browse_button.grid(row=0, column=1)
        # The entry gets its final width only when the window is laid out, so
        # scroll to the album's name then as well as after each choice.
        self.album_entry.bind('<Configure>', lambda _event: self._showEndOfAlbumPath())

    def _buildOptionsFrame(self, outerFrame):
        texts = self.texts
        optionsFrame = ttk.LabelFrame(outerFrame, text=texts.get('optionsFrame'), padding=10)
        optionsFrame.grid(row=2, column=0, sticky='ew', pady=(12, 0))
        self.double_pages_check = ttk.Checkbutton(
            optionsFrame, text=texts.get('doublePagesOption'), variable=self.keep_double_pages)
        self.double_pages_check.grid(row=0, column=0, columnspan=2, sticky='w')
        self.high_quality_check = ttk.Checkbutton(
            optionsFrame, text=texts.get('highQualityOption'), variable=self.high_quality)
        self.high_quality_check.grid(row=1, column=0, columnspan=2, sticky='w', pady=(4, 0))
        self.all_pages_radio = ttk.Radiobutton(
            optionsFrame, text=texts.get('allPagesOption'), variable=self.select_pages,
            value=False, command=self._updatePageEntryState)
        self.all_pages_radio.grid(row=2, column=0, columnspan=2, sticky='w', pady=(10, 0))
        self.some_pages_radio = ttk.Radiobutton(
            optionsFrame, text=texts.get('somePagesOption'), variable=self.select_pages,
            value=True, command=self._updatePageEntryState)
        self.some_pages_radio.grid(row=3, column=0, sticky='w', pady=(4, 0))
        self.page_entry = ttk.Entry(
            optionsFrame, textvariable=self.page_selection_text, width=24)
        self.page_entry.grid(row=3, column=1, sticky='w', padx=(8, 0), pady=(4, 0))
        ttk.Label(optionsFrame, text=texts.get('pagesHint'), foreground='#555555').grid(
            row=4, column=0, columnspan=2, sticky='w', padx=(24, 0), pady=(2, 0))

    def _buildConversionArea(self, outerFrame):
        """Create the start button, the progress display and the result buttons."""
        texts = self.texts
        self.convert_button = ttk.Button(
            outerFrame, text=texts.get('convertButton'), command=self._startConversion)
        self.convert_button.grid(row=3, column=0, sticky='ew', pady=(16, 8), ipady=6)

        self.progress_bar = ttk.Progressbar(outerFrame, mode='determinate', maximum=100)
        self.progress_bar.grid(row=4, column=0, sticky='ew')
        ttk.Label(outerFrame, textvariable=self.status_text).grid(
            row=5, column=0, sticky='w', pady=(4, 0))

        self.result_label = ttk.Label(
            outerFrame, textvariable=self.result_text, justify='left')
        self.result_label.grid(row=6, column=0, sticky='w', pady=(10, 0))

        resultButtonFrame = ttk.Frame(outerFrame)
        resultButtonFrame.grid(row=7, column=0, sticky='w', pady=(8, 0))
        self.open_pdf_button = ttk.Button(
            resultButtonFrame, text=texts.get('openPdfButton'), command=self._openPdf,
            state='disabled')
        self.open_pdf_button.grid(row=0, column=0)
        self.open_folder_button = ttk.Button(
            resultButtonFrame, text=texts.get('openFolderButton'), command=self._openFolder,
            state='disabled')
        self.open_folder_button.grid(row=0, column=1, padx=(8, 0))
        self.open_log_button = ttk.Button(
            resultButtonFrame, text=texts.get('openLogButton'), command=self._openLog,
            state='disabled')
        self.open_log_button.grid(row=0, column=2, padx=(8, 0))

    def _buildFooter(self, outerFrame):
        texts = self.texts
        footerFrame = ttk.Frame(outerFrame)
        footerFrame.grid(row=8, column=0, sticky='ew', pady=(16, 0))
        footerFrame.columnconfigure(2, weight=1)
        if isWindowsFrozenExecutable():
            # The right-click menu starts the installed executable, so it can
            # only be offered by the Windows executable itself.
            ttk.Button(
                footerFrame, text=texts.get('explorerInstallButton'),
                command=self._installExplorerMenu).grid(row=0, column=0)
            ttk.Button(
                footerFrame, text=texts.get('explorerUninstallButton'),
                command=self._uninstallExplorerMenu).grid(row=0, column=1, padx=(8, 0))
        ttk.Label(
            footerFrame, text=getVersionInformationText().split(';')[0],
            foreground='#777777').grid(row=0, column=2, sticky='e')

    # ---- choosing the album and options --------------------------------

    def _chooseAlbum(self):
        albumPatterns = ' '.join(f'*{extension}' for extension in ALBUM_FILE_EXTENSIONS)
        currentAlbum = self.album_file_name.get()
        chosenFileName = filedialog.askopenfilename(
            parent=self.root, title=self.texts.get('albumDialogTitle'),
            initialdir=os.path.dirname(currentAlbum) if currentAlbum else None,
            filetypes=[(self.texts.get('albumFileType'), albumPatterns),
                       (self.texts.get('allFilesType'), '*.*')])
        if chosenFileName:
            # The dialog returns forward slashes on Windows too; show the
            # path the way Explorer shows it.
            self.album_file_name.set(os.path.normpath(chosenFileName))
            self._showEndOfAlbumPath()
            self._clearResult()

    def _showEndOfAlbumPath(self):
        """Scroll a long path so that the album's own name stays visible."""
        self.album_entry.xview_moveto(1)

    def _updatePageEntryState(self):
        self.page_entry.configure(state='normal' if self.select_pages.get() else 'disabled')

    def _currentOptions(self) -> WindowConversionOptions:
        return WindowConversionOptions(
            album_file_name=self.album_file_name.get(),
            keep_double_pages=self.keep_double_pages.get(),
            high_quality=self.high_quality.get(),
            select_pages=self.select_pages.get(),
            page_selection_text=self.page_selection_text.get())

    # ---- running the conversion ----------------------------------------

    def _startConversion(self):
        options = self._currentOptions()
        problem = findProblemBeforeConversion(options, self.texts)
        if problem is not None:
            messagebox.showwarning(self.texts.get('windowTitle'), problem, parent=self.root)
            return

        self._clearResult()
        self._setInputsEnabled(False)
        self.status_text.set(self.texts.get('statusPreparing'))
        # Nothing is known about the page count yet, so show activity only.
        self.progress_bar.configure(mode='indeterminate')
        self.progress_bar.start(12)

        # A daemon thread does not keep the program alive if the user closes
        # the window while the conversion runs.
        self.worker_thread = threading.Thread(
            target=self._convertOnWorkerThread, args=(options,), daemon=True)
        self.worker_thread.start()
        self.root.after(QUEUE_POLL_MILLISECONDS, self._collectWorkerNews)

    def _convertOnWorkerThread(self, options: WindowConversionOptions):
        """Runs on the worker thread: no widget may be touched here."""
        def reportProgress(pagesDone, pageTotal):
            self.worker_news.put(('progress', pagesDone, pageTotal))

        outcome = runConversion(self.convert_mcf, options, self.texts, reportProgress)
        self.worker_news.put(('finished', outcome))

    def _collectWorkerNews(self):
        """Runs on the window's thread: apply everything the worker reported."""
        finishedOutcome = None
        while True:
            try:
                news = self.worker_news.get_nowait()
            except queue.Empty:
                break
            if news[0] == 'progress':
                self._showPageProgress(news[1], news[2])
            elif news[0] == 'finished':
                finishedOutcome = news[1]

        if finishedOutcome is not None:
            self._showOutcome(finishedOutcome)
        else:
            self.root.after(QUEUE_POLL_MILLISECONDS, self._collectWorkerNews)

    def _showPageProgress(self, pagesDone: int, pageTotal: int):
        self.progress_bar.stop()
        self.progress_bar.configure(mode='determinate', maximum=max(pageTotal, 1))
        self.progress_bar['value'] = pagesDone
        if pagesDone < pageTotal:
            # pagesDone pages are complete, so the next one is in progress.
            self.status_text.set(self.texts.get(
                'statusPage', done=pagesDone + 1, total=pageTotal))
        else:
            self.status_text.set(self.texts.get('statusSaving'))

    def _showOutcome(self, outcome: ConversionOutcome):
        self.outcome = outcome
        self.worker_thread = None
        self.progress_bar.stop()
        self.progress_bar.configure(mode='determinate', maximum=100)
        self.progress_bar['value'] = 100 if outcome.succeeded else 0
        self.status_text.set(self.texts.get(
            'statusDone' if outcome.succeeded else 'statusFailed'))
        self.result_text.set(outcome.message)
        self._setInputsEnabled(True)
        self.open_pdf_button.configure(state='normal' if outcome.succeeded else 'disabled')
        self.open_folder_button.configure(state='normal' if outcome.succeeded else 'disabled')
        self.open_log_button.configure(
            state='normal' if outcome.log_file_name is not None else 'disabled')

    def _clearResult(self):
        self.outcome = None
        self.result_text.set('')
        self.status_text.set(self.texts.get('statusReady'))
        self.progress_bar['value'] = 0
        for button in (self.open_pdf_button, self.open_folder_button, self.open_log_button):
            button.configure(state='disabled')

    def _setInputsEnabled(self, enabled: bool):
        state = 'normal' if enabled else 'disabled'
        for widget in (self.browse_button, self.double_pages_check, self.high_quality_check,
                       self.all_pages_radio, self.some_pages_radio, self.convert_button):
            widget.configure(state=state)
        if enabled:
            self._updatePageEntryState()
        else:
            self.page_entry.configure(state='disabled')

    # ---- result buttons ------------------------------------------------

    def _openPdf(self):
        if self.outcome is not None and self.outcome.output_file_name is not None:
            self._openWithDefaultProgram(self.outcome.output_file_name)

    def _openLog(self):
        if self.outcome is not None and self.outcome.log_file_name is not None:
            self._openWithDefaultProgram(self.outcome.log_file_name)

    def _openFolder(self):
        if self.outcome is None or self.outcome.output_file_name is None:
            return
        outputFileName = self.outcome.output_file_name
        if os.name == 'nt':
            # Opens the folder with the new PDF already highlighted.  Explorer
            # reports an exit code of 1 even on success, so it is not checked.
            subprocess.run(  # pylint: disable=subprocess-run-check
                ['explorer', f'/select,{os.path.normpath(outputFileName)}'])
        else:
            self._openWithDefaultProgram(os.path.dirname(os.path.abspath(outputFileName)))

    def _openWithDefaultProgram(self, fileName: str):
        """Open a file or folder as a double-click would."""
        try:
            if os.name == 'nt':
                os.startfile(fileName)  # pylint: disable=no-member  # Windows-only function
            elif sys.platform == 'darwin':
                subprocess.run(['open', fileName], check=True)
            else:
                subprocess.run(['xdg-open', fileName], check=True)
        except (OSError, subprocess.CalledProcessError) as exception:
            messagebox.showerror(
                self.texts.get('windowTitle'),
                self.texts.get('openFailed', message=str(exception)), parent=self.root)

    # ---- Windows right-click menu --------------------------------------

    def _installExplorerMenu(self):
        menuText = self.texts.get('explorerMenuText')
        try:
            # No options: Explorer starts this window with the album path as
            # its only argument, ready for the user to press the button.
            installedPath = installWindowsIntegration(
                explorerCommandOptions='', menuText=menuText)
        except OSError as exception:
            messagebox.showerror(
                self.texts.get('windowTitle'),
                self.texts.get('explorerFailed', message=str(exception)), parent=self.root)
            return
        messagebox.showinfo(
            self.texts.get('windowTitle'),
            self.texts.get('explorerInstalled', menuText=menuText, installedPath=installedPath),
            parent=self.root)

    def _uninstallExplorerMenu(self):
        try:
            uninstallWindowsIntegration()
        except OSError as exception:
            messagebox.showerror(
                self.texts.get('windowTitle'),
                self.texts.get('explorerFailed', message=str(exception)), parent=self.root)
            return
        messagebox.showinfo(
            self.texts.get('windowTitle'), self.texts.get('explorerUninstalled'),
            parent=self.root)

    # ---- window housekeeping -------------------------------------------

    def _closeWindow(self):
        if self.worker_thread is not None and self.worker_thread.is_alive():
            if not messagebox.askyesno(
                    self.texts.get('windowTitle'), self.texts.get('closeWhileBusy'),
                    parent=self.root):
                return
        self.root.destroy()

    def _showUnexpectedError(self, exceptionType, exceptionValue, _traceback):
        messagebox.showerror(
            self.texts.get('windowTitle'),
            self.texts.get(
                'unexpectedError', message=f'{exceptionType.__name__}: {exceptionValue}'),
            parent=self.root)


def _setWindowIcon(root: tkinter.Tk):
    """Use the program icon for the title bar and task bar where possible."""
    # PyInstaller unpacks bundled data files below sys._MEIPASS; a source
    # checkout has them beside the program.
    resourceFolder = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent.parent))
    try:
        if os.name == 'nt':
            root.iconbitmap(str(resourceFolder / 'assets' / 'cewe2pdf-icon.ico'))
        else:
            iconImage = tkinter.PhotoImage(
                file=str(resourceFolder / 'assets' / 'cewe2pdf-icon.png'))
            root.iconphoto(True, iconImage)
    except tkinter.TclError:
        # A missing or unreadable icon must not stop the program.
        pass


def _useSharpTextOnWindows():
    """Ask Windows not to blur the window on high-resolution screens."""
    if os.name != 'nt':
        return
    try:
        # 1 = system DPI aware.  Older Windows versions lack this library.
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass


def createWindow(convertMcf, initialAlbumFileName: str | None = None,
                 language: str | None = None) -> ConverterWindow:
    """Create the window without starting its event loop."""
    _useSharpTextOnWindows()
    root = tkinter.Tk()
    return ConverterWindow(root, convertMcf, WindowTexts(language), initialAlbumFileName)


def runWindow(convertMcf, initialAlbumFileName: str | None = None) -> None:
    """Show the window and return when the user closes it."""
    window = createWindow(convertMcf, initialAlbumFileName)
    window.root.mainloop()
