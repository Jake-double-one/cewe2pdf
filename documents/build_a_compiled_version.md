# Standalone executables

This guide owns executable build instructions and Windows installation behaviour.
For source installation and Cairo setup, use the [README](../README.md#install).
For source provenance, see [version numbering](DEVELOPER_GUIDE.md#version-numbering).

Run commands from the repository root in an activated Python environment.
Build on the target operating system; these instructions are not a cross-compilation
recipe. Ordinary users do not need this guide: the GitHub workflow
[publishes tested Windows executables](#build-validation-and-releases-in-ci).

One build produces two programs from the same converter:

| Program | Source | For |
| --- | --- | --- |
| `cewe2pdf` (`cewe2pdf.exe`) | `cewe2pdf.py` | The command line, with every option. It is a console program. |
| `cewe2pdf-gui` (`cewe2pdf-gui.exe`) | `cewe2pdfGui.py` | People who do not use a command line: a window with a file chooser, a few options and a progress bar. It has no console. |

They are separate executables because Windows decides from the executable itself whether
to open a console. A console program cannot reliably hide its console under Windows 11's
default terminal, and a windowed program cannot print to the shell which started it.

## Windows build

Prepare the [normal source environment](../README.md#install), then install the
Windows-only build overlay:

```powershell
python -m pip install -r requirements-winexe.txt
python -m PyInstaller cewe2pdf.spec --noconfirm --clean
.\dist\cewe2pdf.exe --version
```

The output is `dist/cewe2pdf.exe` and `dist/cewe2pdf-gui.exe`. The checked-in specification includes dynamic imports
needed by indexing, captures build identification, and bundles Cairo with its required
non-system DLLs. Do not replace it with a bare `--onefile cewe2pdf.py` invocation.

Cairo must be available on the build machine. The specification can locate it through
`CEWE2PDF_CAIRO_DLL`, `PATH`, or the standard GTK3 Runtime Win64 installation.
The finished Windows executable does not require its recipient to install Python,
Cairo, GTK, or MSYS2.

Smoke-test the executable itself, not only the Python source:

```powershell
.\dist\cewe2pdf.exe --outFile tests/testEmptyPageOne/executable-smoke.pdf tests\testEmptyPageOne\test_emptyPageOne.mcf
```

Check the process result, confirm the output PDF exists, and inspect it.
The undated smoke PDF is outside the dated regression cleanup pattern; remove it
separately when finished.

The window program cannot print, so its smoke test writes a result file whose first line
is `OK` or `FAILED`, followed by the reason:

```powershell
Start-Process .\dist\cewe2pdf-gui.exe -ArgumentList '--smoke-test','gui-smoke-result.txt' -Wait
Get-Content gui-smoke-result.txt
```

That proves the bundle contains a working converter and tkinter. Also start
`dist\cewe2pdf-gui.exe` normally and convert an album: only a person can judge the window.

## Linux build

Prepare the [Linux source environment](../README.md#install), or follow the
[WSL setup](TestingOnWSL.md) when developing from Windows.
The Linux build workflow currently uses this PyInstaller version:

```bash
python -m pip install pyinstaller==6.22.0
python -m PyInstaller cewe2pdf.spec --noconfirm --clean
./dist/cewe2pdf --version
./dist/cewe2pdf --outFile tests/testEmptyPageOne/executable-smoke-linux.pdf \
  tests/testEmptyPageOne/test_emptyPageOne.mcf
```

The window program needs a display; `xvfb-run -a ./dist/cewe2pdf-gui --smoke-test gui-smoke-result.txt`
checks it on a machine without one.

Check the output and process result. Review library availability on the intended target
system; the Windows DLL-bundling rule is not a claim that Linux output runs on every
distribution. Remove the undated smoke PDF separately when finished.
The [Linux executable workflow](../.github/workflows/build_pyinstaller_release.yml)
is manually triggered. This guide does not define a macOS frozen-build procedure.

## Windows Explorer installation and use

### Desktop window (`cewe2pdf-gui.exe`)

Double-clicking `cewe2pdf-gui.exe` opens the window; nothing is installed. Its
**Set up right-click menu** button copies the EXE to `%LOCALAPPDATA%/cewe2pdf` and adds
a command to the Explorer context menu for `.mcf` and `.mcfx`. That command opens the
window with the album already chosen, so the user can still change the options before
pressing **Create PDF**. Dropping an album on the EXE's icon does the same.
**Remove right-click menu** deletes the entries and leaves the copied EXE in place.

Every conversion from the window uses the automatic mode described below, and reports
missing CEWE software, missing backgrounds, frames and clipart, replaced fonts and rendering errors in plain
language instead of expecting the user to read the log. The German
[Kurzanleitung](ANLEITUNG.md) is the user documentation for the window.

The window and the console program share one context-menu entry: whichever was installed
last owns it.

### Console program (`cewe2pdf.exe`)

A recipient can double-click the Windows executable in Explorer to be offered a
per-user installation. It copies the EXE to `%LOCALAPPDATA%/cewe2pdf` and adds
**Create PDF with cewe2pdf** to the Explorer context menu for `.mcf` and `.mcfx`.
Administrator rights are not required. The editor remains the normal double-click
application for album files.

Right-click an album and select the command. Automatic mode discovers the CEWE
installation from Windows file associations where possible and enables shared
Windows system-font discovery. This deliberately overrides
`loadSystemFonts = False` in either INI file. An explicit, valid `cewe_folder`
still takes precedence over automatic CEWE-folder discovery. Per-user fonts are
also searched unless `IGNORELOCALFONTS` is set. Unless an INI file sets `hpsFolder`,
automatic mode reads downloaded frames, clipart and backgrounds from every account folder
in every known HPS location (`%LOCALAPPDATA%/CEWE/hps` and the older `%PROGRAMDATA%/hps`).
An updated installation can have content in both, and the editor does not always store
downloads under the account number in its `keyaccount.xml`. The resulting PDF and a diagnostic
`<album>.mcf.log` or `<album>.mcfx.log` are written beside the input.
The log is overwritten each run.

An argumentless terminal invocation shows help rather than offering installation.
Use explicit commands when installing or removing the menu:

```powershell
.\dist\cewe2pdf.exe --install
.\dist\cewe2pdf.exe --uninstall
```

Uninstalling removes the menu entries and leaves the copied executable in place.
The console may appear briefly during an Explorer launch.
Locked output files must be closed before conversion can replace them.

## Build validation and releases in CI

The [main workflow](../.github/workflows/pythonapp.yml) runs Linux source tests and
builds/smoke-tests both Windows executables. Canonical build tags are created only after
both jobs succeed. Changes to the dependency files or packaging must continue to pass
both paths.

After both jobs succeed for the repository's default branch, whether the run was started
by a push or by hand, the `publish_windows_release` job publishes the two tested executables as a GitHub release
tagged `release-v<m.n>-<GitHub-run-number>` and marks it as the latest release. The
[quick start](../README.md#quick-start-on-windows-no-installation-no-command-line) and
the Kurzanleitung link to `releases/latest/download/cewe2pdf-gui.exe`, so they always
offer the newest tested build. The release text is
[.github/release_notes.md](../.github/release_notes.md). Runs for other branches build and
test the executables but do not publish them.

GitHub disables workflows in a new fork. Enable them on the fork's **Actions** tab, then
start **Python application** with **Run workflow** to publish the first release.

The executables are not code-signed, so Windows SmartScreen warns on first start. The
user documentation explains how to continue.
