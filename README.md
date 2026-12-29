**mac2texpdf : a utility for generating a PDF or HTML file from Maxima commands**

**mac2texpdf6 is the version 6.0 of this program**

**Version 6.0 dated 2026-12-29**
Author: Michel Gosse, [michel.gosse@free.fr](mailto:michel.gosse@free.fr)

*What's new in version 6.0 (detailed Maxima errors, maximum run times, missing graphics reported, temporary folders cleaned up, "Sans n°" and "Sans intitulés" options) is described in [v6-news.md](v6-news.md). Version 5.0 is described in [news.md](news.md). Older scripts (versions 3, 4 and 5) are kept in the [archives](archives) folder.*


# Overview

This software is a utility that allows you to enter commands for the
Maxima software (either by typing them or after a copy/paste) which
generates a PDF file containing the entered commands as well as the
results calculated by Maxima. It also allows the export of the LaTeX
file used to produce the PDF as well as the document images to a folder
chosen by the user.

Since version 5.0, the same document can also be generated as an HTML
page (formulas displayed with MathJax), and the commands of the editor
can be saved to a `.mac` file. Four graphics assistants help to write
`draw2d` and `draw3d` commands without knowing their syntax.

## Screenshots

<img width="529" height="739" alt="mac01" src="https://github.com/user-attachments/assets/4789ebb7-e084-42dd-bd8c-1f96739c9001" />
<img width="1287" height="998" alt="mac2texpdf_pdf_html" src="https://github.com/user-attachments/assets/a8765f57-a8fb-481a-9a8e-d95d280d4089" />


## Software Principle

The software sends commands (ended by ; or $) to the Maxima computer algebra system,
which executes them and returns the result in LaTeX. The
software retrieves this data and formats it in a LaTeX document which is
then compiled with pdflatex. For the HTML export, a dedicated copy of this
LaTeX document is converted with make4ht (TeX4ht); the PDF generation is not
affected. It is a Python script, which is also
available as an executable for Windows or Linux.

## Comparison with wxMaxima

This utility is a lightweight and fast tool that allows you to quickly
obtain a high-quality document containing the results calculated by
Maxima from commands entered by the user (in PDF, LaTeX or HTML format). It
does not offer the power of wxMaxima and is not suitable for solving
very complex exercises.

## Prerequisites

To function, the software requires:

1.  Maxima software

2.  Gnuplot software

3.  A LaTeX distribution including the following packages: xcolor,
    listings, datetime2, babel, geometry, fancyhdr, lastpage, graphicx,
    mathtools, amsmath, amsfonts, amssymb

4.  If you wish to use the source version (the Python script), then
    Python3 must also be installed on the computer.

5.  *Optional, for the HTML export only*: the make4ht command (TeX4ht).
    It needs to find latex, tex4ht and t4ht, which a standard TeX Live
    installation provides. Without make4ht, everything else works
    normally.

*The various installations are detailed by operating system below.*

# Installation for Windows

## Step 1: Install Maxima

-> Download and install Maxima (version 5.49.0 or later):

<https://sourceforge.net/projects/maxima/files/Maxima-Windows/5.49.0-Windows/>

*Note*: Gnuplot software is automatically installed at the same time as
Maxima.

Maxima is not added to the PATH by the installer. You have two options:

* **Option A (simplest)**: do not modify the PATH, and give the path of
  `maxima.bat` in the **Configure** window of the software (see
  "Configuration" below).

* **Option B**: add Maxima to the PATH:

1.  Open settings: Windows Key + I

2.  Go to System → About.

3.  Click on Advanced system settings.

4.  In the window that opens, click on the Environment Variables...
    button at the bottom

5.  Choose PATH and modify

6.  Add the two lines at the end of the text (adapt them to the folder
    where Maxima is installed)\
    C:\\maxima-5.49.01\\bin\
    C:\\maxima-5.49.01\\gnuplot\\bin

7.  Validate with OK several times to close all windows

## Step 2: Installation of a LaTeX distribution

If LaTeX is installed, verify that the packages xcolor, listings,
datetime2, babel, geometry, fancyhdr, lastpage, graphicx, mathtools,
amsmath, amsfonts, amssymb are properly installed.

Otherwise, download the Texlive distribution and install it (it
automatically installs all required packages and modifies the PATH
directly):

<https://tug.org/texlive/windows.html>

TeX Live also provides make4ht, needed for the HTML export.

## Step 3 (optional): Python installation

If you wish to use the Python script and not the executable, you must
install Python (the installation also adds it to the PATH
automatically).

<https://www.python.org/downloads/windows/>

## Step 4: Download the mac2texpdf6-w_en.exe software

Download the Windows version
* from the release in github (the zip file contains the python scripts and all the binaries)
* or from the page:

<https://maxima-french-doc.fr/interfaces/>

You just need to unzip the file and double-click on the Windows
executable retrieved (it is called mac2texpdf6-w_en.exe for the English
version and mac2texpdf6-w.exe for the French version).

*Note: the Windows version 6 has been compiled but not yet tested on a Windows
computer. Please report any problem on GitHub.*

Windows issues sometimes a warning indicating that the software is not certified.
To launch it, you must accept to run unknown software...

**Alternative with Python: download the Python script
mac2texpdf6-w_en.py**

Once unzipped, you need to open a command prompt, navigate to the folder
containing the Python file, and type the command: *python3
mac2texpdf6-w_en.py*

# Installation for Linux

## Step 1: Install Maxima

If the software is not installed, you can either install it via your
distribution's package manager, or download it from the page:

<https://sourceforge.net/projects/maxima/files/Maxima-Linux/5.49.0-Linux/>

The PATH is added automatically (unlike Windows).

## Step 2: Install LaTeX

To be done with your distribution's package manager. A complete
installation should be performed to have all required packages.
Otherwise, they are contained in the texlive-latex-extra package.

For the HTML export, check that the make4ht command is available
(`make4ht --help`). It is provided by TeX Live; depending on your
distribution, it may be in a separate package.

## Step 3 (optional): Python installation
If you wish to use the Python script and not the binary, install Python
via your distribution's package manager.

## Step 4: Download the mac2texpdf6_en.bin software

Download the Linux version either
* from the releases in github (the zip file contain all the scripts and all the binaries)
* or from the page:

<https://maxima-french-doc.fr/interfaces/>

You just need to unzip the file and double-click on the Linux binary
retrieved (it is called mac2texpdf6_en.bin for the English version and
mac2texpdf6.bin for the French version).

**Alternative with Python: download the Python script
mac2texpdf6_en.py**

Once unzipped, you need to open a terminal, navigate to the folder
containing the Python file, and type the command: *python3
mac2texpdf6_en.py*

*macOS: no version is provided for the moment. A first test met
configuration problems (notably with the Maxima installation) and could
not be continued for lack of testers. Contributions are welcome.*

# Using mac2texpdf6

The operation is very simple:

-   Enter a series of Maxima commands in the text area. Each command must end with ; or $

-   Choose the font size for the PDF that will be generated. If there
    are graphics, choose the scale for the graphics (between 0.1 and 1.0).

-   Optionally, in the rendering options line, tick **Sans n°** (removes the
    "Calcul N" headings) and/or **Sans intitulés** (removes the "Commande :",
    "Résultat :" and "Affichage :" labels). Both are unticked by default and
    apply to the PDF and to the HTML. Commands, results, outputs and images
    are always kept.

-   Click on **GENERATE PDF**

-   Click on **View PDF**.

-   If you want to retrieve the PDF and the corresponding LaTeX file
    (with the document images), click on the **Export folder (TeX + Images + PDF)** button.

## The buttons

| Row | Buttons |
|---|---|
| 1 (PDF) | **Import .mac**, **View PDF**, **Export folder (TeX + Images + PDF)...** |
| 2 (HTML) | **Generate HTML**, **View HTML**, **Export folder (HTML + Images)...** |
| 3 | **Export .mac**, **Configure**, **Quit** |

-   **Import .mac** lets you choose a `.mac` file from Maxima. All the
    commands of the file are copied in the editor.

-   **Export .mac** saves the content of the editor in a `.mac` file, with
    the name and folder of your choice.

-   **Generate HTML** builds an HTML version of the document. **View HTML**
    and **Export folder (HTML + Images)...** are enabled once the HTML is
    generated. Formulas are displayed with MathJax, so an Internet
    connection is needed to display them. The HTML export needs make4ht.

## Graphics assistants

Four buttons above the editor help to write graphics commands:
**2D Curve**, **2D Parametric Curve**, **3D Surface** and **3D Curve**.

Each one opens a form (required fields are marked with `*`). The Maxima
code (`draw2d` or `draw3d`) is built live while you fill in the form, and
the **Insert** button puts it into the editor at the cursor position.

## Configuration

The **Configure** button opens a window where you can give the command or
the full path of Maxima, pdflatex and make4ht (optional). This is useful
when one of them is not in the PATH. The settings are saved in:

-   Linux: `~/.mac2texpdf/mac2texpdf.conf`
-   Windows: `%APPDATA%\mac2texpdf\mac2texpdf.conf`

Note that make4ht launches other programs (latex, tex4ht, t4ht), which
must be reachable through the PATH: with TeX Live or MiKTeX, this is
normally done by the installation.

## One point of attention

-   Since Maxima input/output is not numbered by mac2texpdf software,
    you cannot use %On to designate the result of the input n (%In).
    Therefore, % is recognized by mac2texpdf and is the last result of the computation.
    For example, this commands works:

        solve(a*x^2-1=0,x);
        subst(5,a,%);

-   A loop such as `for ... do wxplot2d(...)` keeps only one image per
    command.

-   Maxima is limited to 120 s and pdflatex to 180 s (constants `DELAI_MAXIMA`
    and `DELAI_LATEX` at the top of the script). When a limit is exceeded, a
    message is displayed instead of freezing the interface.

-   If Maxima fails, the error window shows the last lines of its output. A
    graphic that could not be generated is reported in the PDF instead of
    making LaTeX fail.

# The files of the project

- mac2texpdf6.py : the python script for Linux in french
- mac2texpdf6_en.py : the python script for Linux in english
- mac2texpdf6-w.py : the python script for windows in french
- mac2texpdf6-w_en.py : the python script for windows in english
- mac2texpdf6.bin : the Linux binary in french
- mac2texpdf6_en.bin : the Linux binary in english
- mac2texpdf6-w.exe : the Windows binary in french
- mac2texpdf6-w_en.exe : the Windows binary in english
- archives/v3, archives/v4 and archives/v5 : the scripts of the previous versions
- v6-news.md : what's new in version 6
- news.md : what's new in version 5
- LICENSE : the MIT license

# Links and references

## Maxima documentation

<https://maxima-french-doc.fr/documentation/>

## mac2texpdf6 software page

<https://maxima-french-doc.fr/interfaces/>

## mac2texpdf6 software development site

The software is under development in a GitHub repository:

<https://github.com/michelprog59/mac2texpdf2>

## License and contact

The software is distributed under the MIT License (see the LICENSE file)
and can be used, modified and redistributed freely.

For any development requests or bug reports, you can either do so
directly on GitHub, or send me an email at [michel.gosse@free.fr](mailto:michel.gosse@free.fr)
