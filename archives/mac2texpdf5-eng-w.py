#!/usr/bin/env python3
import sys, os, subprocess, tempfile, shutil, re, json, shlex, webbrowser
from pathlib import Path
from urllib.parse import quote
import tkinter as tk
from tkinter import filedialog, messagebox, ttk, scrolledtext




# --- CONFIGURATION (maxima / latex / make4ht paths) ---



def conf_dir_path():
    """Windows: %APPDATA%\\mac2texpdf (the user's application data folder)."""
    base = os.environ.get("APPDATA")
    if not base:
        base = os.path.join(os.path.expanduser("~"), "AppData", "Roaming")
    return os.path.join(base, "mac2texpdf")



CONF_DIR = conf_dir_path()
CONF_FILE = os.path.join(CONF_DIR, "mac2texpdf.conf")
CONF_DEFAULT = {
    "maxima": "maxima.bat" if sys.platform == "win32" else "maxima",
    "latex": "pdflatex",
    "make4ht": "make4ht",
}




def load_conf():
    conf = dict(CONF_DEFAULT)
    try:
        with open(CONF_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
        for k in CONF_DEFAULT:
            if isinstance(data.get(k), str) and data[k].strip():
                conf[k] = data[k].strip()
    except (OSError, ValueError):
        pass
    return conf




def save_conf(conf):
    os.makedirs(CONF_DIR, exist_ok=True)       # creates the folder if needed
    with open(CONF_FILE, 'w', encoding='utf-8') as f:
        json.dump(conf, f, indent=2, ensure_ascii=False)




def command_to_list(text):
    """Turn a configuration entry into an argument list.
    An existing file path (even with spaces) is used as is;
    otherwise the text is split: 'maxima.bat --option' -> ['maxima.bat', '--option'].
    Quotes surrounding an argument are removed."""
    text = text.strip()
    if os.path.isfile(text):
        return [text]
    try:
        parts = shlex.split(text, posix=(os.name != 'nt'))
    except ValueError:
        return [text]
    return [p[1:-1] if len(p) >= 2 and p[0] == p[-1] and p[0] in '"\'' else p
            for p in parts]




def tool_available(text):
    """True if the configured command exists (path or found in PATH)."""
    cmd = command_to_list(text)
    if not cmd:
        return False
    return os.path.isfile(cmd[0]) or shutil.which(cmd[0]) is not None




# --- NON-ASCII CHARACTERS IN lstlisting BLOCKS ---
# The listings package does not handle multi-byte UTF-8: each character
# must be declared (literate option) with its LaTeX equivalent.


LATIN_LETTERS = {
    "à": r"\`{a}",  "á": r"\'{a}",  "â": r"\^{a}",  "ã": r"\~{a}",
    "ä": r'\"{a}',  "å": r"\aa{}",  "æ": r"\ae{}",  "ç": r"\c{c}",
    "è": r"\`{e}",  "é": r"\'{e}",  "ê": r"\^{e}",  "ë": r'\"{e}',
    "ì": r"\`{\i}", "í": r"\'{\i}", "î": r"\^{\i}", "ï": r'\"{\i}',
    "ñ": r"\~{n}",
    "ò": r"\`{o}",  "ó": r"\'{o}",  "ô": r"\^{o}",  "õ": r"\~{o}",
    "ö": r'\"{o}',  "ø": r"\o{}",   "œ": r"\oe{}",
    "ù": r"\`{u}",  "ú": r"\'{u}",  "û": r"\^{u}",  "ü": r'\"{u}',
    "ý": r"\'{y}",  "ÿ": r'\"{y}',  "ß": r"\ss{}",
    "À": r"\`{A}",  "Á": r"\'{A}",  "Â": r"\^{A}",  "Ã": r"\~{A}",
    "Ä": r'\"{A}',  "Å": r"\AA{}",  "Æ": r"\AE{}",  "Ç": r"\c{C}",
    "È": r"\`{E}",  "É": r"\'{E}",  "Ê": r"\^{E}",  "Ë": r'\"{E}',
    "Ì": r"\`{I}",  "Í": r"\'{I}",  "Î": r"\^{I}",  "Ï": r'\"{I}',
    "Ñ": r"\~{N}",
    "Ò": r"\`{O}",  "Ó": r"\'{O}",  "Ô": r"\^{O}",  "Õ": r"\~{O}",
    "Ö": r'\"{O}',  "Ø": r"\O{}",   "Œ": r"\OE{}",
    "Ù": r"\`{U}",  "Ú": r"\'{U}",  "Û": r"\^{U}",  "Ü": r'\"{U}',
    "Ý": r"\'{Y}",
}


SYMBOLS = {
    "«": r"\guillemotleft{}", "»": r"\guillemotright{}",
    "‘": r"\textquoteleft{}", "’": r"\textquoteright{}",
    "“": r"\textquotedblleft{}", "”": r"\textquotedblright{}",
    "–": r"\textendash{}", "—": r"\textemdash{}",
    "…": r"\ldots{}",
    "€": r"\texteuro{}", "°": r"\textdegree{}", "×": r"\texttimes{}",
    "§": r"\S{}", "£": r"\pounds{}", "©": r"\copyright{}",
}


LATEX_CHARS = {**LATIN_LETTERS, **SYMBOLS}




def literate_block():
    """Build the \\lstset{literate=...} block from the table."""
    lines = ["% Non-ASCII characters in listings",
             r"\lstset{", "  literate="]
    for char, repl in LATEX_CHARS.items():
        lines.append("    {%s}{{%s}}1" % (char, repl))
    lines.append("}")
    return "\n".join(lines)




def secure_listing(text):
    """Replace by '?' any non-ASCII character missing from the table:
    avoids the LaTeX error 'Invalid UTF-8 byte sequence' in lstlisting."""
    return ''.join(c if (ord(c) < 128 or c in LATEX_CHARS) else '?'
                   for c in text)




def latex_errors(tmpdir, name="out.log", limit=5):
    """Return the first error lines ('! ...') of the LaTeX log."""
    path = os.path.join(tmpdir, name)
    errors = []
    try:
        with open(path, 'r', encoding='utf-8', errors='replace') as f:
            for line in f:
                if line.startswith('!'):
                    errors.append(line.strip())
                    if len(errors) >= limit:
                        break
    except OSError:
        pass
    return errors




# --- LaTeX COPY PREPARATION FOR TeX4ht (HTML export) ---
# Taken from preparer_tex4ht.py: works on a copy, never on out.tex


COLORS = (
    ("resultcolor", "179,0,0"),
    ("outputcolor", "0,102,0"),
)

RE_TITLE = re.compile(
    r"\\noindent\s*"
    r"\\fbox\s*\{\s*"
    r"\\begin\{minipage\}\{\\textwidth\}\s*"
    r"\\centering\s*\\LARGE\s*\\scshape\s*"
    r"(?P<title>.*?)"
    r"\\end\{minipage\}\s*\}",
    re.DOTALL,
)

RE_BEGIN_DOCUMENT = re.compile(
    r"^[ \t]*\\begin\{document\}",
    re.MULTILINE,
)

RE_PROTECTED_BLOCK = re.compile(
    r"(\\begin\{lstlisting\}.*?\\end\{lstlisting\}"
    r"|\\begin\{verbatim\}.*?\\end\{verbatim\})",
    re.DOTALL,
)

RE_MATH = re.compile(
    r"(?<!\\)\$\$.*?(?<!\\)\$\$"
    r"|(?<!\\)\$[^$]*?(?<!\\)\$",
    re.DOTALL,
)




def normalize_maxima_matrices(content):
    """Normalize Maxima matrices inside math blocks.

    lstlisting and verbatim blocks are left untouched.
    """
    matrix_start = (
        r"\ifx\endpmatrix\undefined\pmatrix{"
        r"\else\begin{pmatrix}\fi"
    )
    matrix_end = (
        r"\ifx\endpmatrix\undefined}"
        r"\else\end{pmatrix}\fi"
    )

    matrix_count = 0

    def convert_math(match):
        nonlocal matrix_count

        formula = match.group(0)

        if matrix_start not in formula:
            return formula

        starts = formula.count(matrix_start)
        ends = formula.count(matrix_end)

        if starts != ends:
            raise ValueError(
                "A formula contains unmatched Maxima matrix markers."
            )

        formula = formula.replace(
            matrix_start,
            r"\begin{pmatrix}",
        )
        formula = formula.replace(
            matrix_end,
            r"\end{pmatrix}",
        )

        # Remove the final separator to avoid an empty row.
        formula = re.sub(
            r"\\cr\b\s*(?=\\end\{pmatrix\})",
            "",
            formula,
        )

        # Convert the other row separators.
        formula = re.sub(
            r"\\cr\b",
            lambda m: r"\\",
            formula,
        )

        matrix_count += starts
        return formula

    pieces = RE_PROTECTED_BLOCK.split(content)

    for i in range(0, len(pieces), 2):
        pieces[i] = RE_MATH.sub(
            convert_math,
            pieces[i],
        )

    return "".join(pieces), matrix_count




def prepare_content(content):
    """Return the TeX4ht-ready LaTeX and the list of changes."""
    begin_doc = RE_BEGIN_DOCUMENT.search(content)

    if begin_doc is None:
        raise ValueError(
            r"The file does not contain a \begin{document} line."
        )

    preamble = content[:begin_doc.start()]
    body = content[begin_doc.start():]
    report = []

    definitions = []

    for name, rgb in COLORS:
        pattern = (
            r"\\(?:definecolor|providecolor)\s*\{\s*"
            + re.escape(name)
            + r"\s*\}"
        )

        if not re.search(pattern, preamble):
            definitions.append(
                rf"\definecolor{{{name}}}{{RGB}}{{{rgb}}}"
            )

    if definitions:
        preamble = (
            preamble.rstrip()
            + "\n\n% Named colors for the TeX4ht conversion\n"
            + "\n".join(definitions)
            + "\n\n"
        )

    report.append(f"{len(definitions)} color definition(s) added")

    # Protect commands and text outputs during the replacements.
    pieces = RE_PROTECTED_BLOCK.split(body)

    for old, new in (
        ("red!70!black", "resultcolor"),
        ("green!40!black", "outputcolor"),
    ):
        pattern = r"\{\s*" + re.escape(old) + r"\s*\}"
        total = 0

        for i in range(0, len(pieces), 2):
            pieces[i], count = re.subn(
                pattern,
                lambda m, nm=new: "{" + nm + "}",
                pieces[i],
            )
            total += count

        report.append(f"{total} replacement(s) of {old} by {new}")

    def replace_title(match):
        title = match.group("title").strip()

        return (
            "\\begin{center}\n"
            "{\\LARGE " + title + "}\n"
            "\\end{center}"
        )

    title_count = 0

    for i in range(0, len(pieces), 2):
        pieces[i], count = RE_TITLE.subn(
            replace_title,
            pieces[i],
            count=1,
        )
        title_count += count

        if title_count:
            break

    body = "".join(pieces)

    if title_count:
        report.append("framed title replaced by a plain title")
    else:
        report.append("no framed title found (title left unchanged)")

    body, matrix_count = normalize_maxima_matrices(body)

    report.append(f"{matrix_count} Maxima matrix(ces) normalized")

    return preamble + body, report




# --- HTML EXPORT: TeX4ht conversion + MathJax 4 ---


HTML_BASE = "session"       # working name: session.tex -> session.html / session.css
IMG_EXT = {".png", ".svg", ".jpg", ".jpeg", ".gif"}

MATHJAX4_BLOCK = """<script>
window.MathJax = {
    tex: {
        tags: "ams"
    },
    output: {
        displayOverflow: "linebreak",
        linebreaks: {
            inline: true,
            width: "100%",
            lineleading: 0.2
        }
    }
};
</script>
<script defer id="MathJax-script" src="https://cdn.jsdelivr.net/npm/mathjax@4/tex-chtml.js"></script>
"""

RE_MJ_CONF = re.compile(r"<script>\s*window\.MathJax\s*=.*?</script>\s*", re.DOTALL)
RE_MJ_SRC = re.compile(r"<script[^>]*id=['\"]MathJax-script['\"][^>]*>\s*</script>\s*",
                       re.DOTALL)




def apply_mathjax4(html_path):
    """Replace the MathJax 3 configuration written by TeX4ht with MathJax 4."""
    with open(html_path, 'r', encoding='utf-8') as f:
        html = f.read()
    html = RE_MJ_CONF.sub("", html)
    html = RE_MJ_SRC.sub("", html)
    if "</head>" not in html:
        raise ValueError("No </head> tag found in the generated HTML.")
    html = html.replace("</head>", MATHJAX4_BLOCK + "</head>", 1)
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(html)




def make4ht_errors(output, limit=5):
    """Return the first [ERROR] lines (without duplicates) of the make4ht output."""
    seen = []
    for line in output.splitlines():
        if '[ERROR]' in line:
            text = line.split('[ERROR]', 1)[1].strip()
            if text not in seen:
                seen.append(text)
                if len(seen) >= limit:
                    break
    return seen




# --- PROCESSING LOGIC ---




SHOW_RESULT_FOR_DOLLAR = True   # True: also show the result of commands ending with $
NL_MARK = "@@NL@@"              # carries line breaks through the CMD: line





def read_commands_from_text(text):
    """Split the text into commands ending with ; or $ (outside strings and comments).
    Returns a list of (command, silent). silent = ended with $."""
    cmds = []
    buf = []
    n = len(text)
    i = 0




    def buffer_empty():
        return not ''.join(buf).strip()




    def finish(terminator):
        cmd = ''.join(buf)
        buf.clear()
        lines = [ln.rstrip() for ln in cmd.split('\n') if ln.strip()]
        if lines:
            lines[0] = lines[0].lstrip()
            silent = (terminator == '$') and not SHOW_RESULT_FOR_DOLLAR
            cmds.append(('\n'.join(lines), silent))




    while i < n:
        c = text[i]




        # Comment lines (only at the start of a command): *, %%, #
        if (i == 0 or text[i - 1] == '\n') and buffer_empty():
            end = text.find('\n', i)
            end = n if end == -1 else end
            if text[i:end].lstrip().startswith(('*', '%%', '#')):
                i = end
                continue




        if c == '"':                                   # string literal
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == '\\' else 1
            buf.append(text[i:j + 1])
            i = j + 1
        elif text.startswith('/*', i):                 # comment (can be nested)
            depth, j = 1, i + 2
            while j < n and depth:
                if text.startswith('/*', j):
                    depth += 1
                    j += 2
                elif text.startswith('*/', j):
                    depth -= 1
                    j += 2
                else:
                    j += 1
            buf.append(' ')
            i = j
        elif c in ';$':
            finish(c)
            i += 1
        else:
            buf.append(c)
            i += 1




    finish(';')          # last command without terminator
    return cmds





def replace_percent(cmd):
    """Replace the lone % (previous result) by _prev, outside strings."""
    parts = re.split(r'("(?:[^"\\]|\\.)*")', cmd)
    for k in range(0, len(parts), 2):      # even indices = outside strings
        parts[k] = re.sub(r'%(?![A-Za-z0-9_%])', '_prev', parts[k])
    return ''.join(parts)





# wxMaxima graphics commands -> standard Maxima equivalents
WX_TO_STD = {
    'wxdraw2d': 'draw2d', 'wxdraw3d': 'draw3d', 'wxdraw': 'draw',
    'wxplot2d': 'plot2d', 'wxplot3d': 'plot3d',
    'wximplicit_plot': 'implicit_plot', 'wxcontour_plot': 'contour_plot',
}
RE_WX = re.compile(r'\b(' + '|'.join(WX_TO_STD) + r')\s*\(')
RE_DRAW = re.compile(r'\b(draw2d|draw3d|draw)\s*\(')
RE_PLOT = re.compile(r'\b(plot2d|plot3d|implicit_plot|contour_plot)\s*\(')
# Commands whose output is kept but whose returned value is hidden
RE_PRINT = re.compile(r'^\s*(print|printf|disp|display|ldisp|grind|for|while|unless)\b\s*\(?')





def normalize_wx(cmd):
    """wxdraw2d( -> draw2d(, wxplot2d( -> plot2d(, etc. (outside strings)."""
    parts = re.split(r'("(?:[^"\\]|\\.)*")', cmd)
    for k in range(0, len(parts), 2):
        parts[k] = RE_WX.sub(lambda m: WX_TO_STD[m.group(1)] + '(', parts[k])
    return ''.join(parts)





def is_definition(cmd):
    """True if the command defines a function (:= or define), outside strings."""
    outside_strings = re.sub(r'"(?:[^"\\]|\\.)*"', '""', cmd)
    return ':=' in outside_strings or re.match(r'\s*define\s*\(', outside_strings) is not None





def generate_maxima_script(cmds, tex_path, tmpdir):
    esc_path = os.path.abspath(tex_path).replace('\\', '/')
    script = [
        'texput(matrix, ["pmatrix"]);',
        'display2d: false;',
        'load(draw);',
        'load(implicit_plot);',
        '_prev : false;',
        f'with_stdout("{esc_path}",'
    ]




    for i, (cmd_orig, silent) in enumerate(cmds, 1):
        cmd_esc = (cmd_orig.replace('\\', '\\\\').replace('"', '\\"')
                   .replace('\n', NL_MARK))
        cmd = replace_percent(normalize_wx(cmd_orig))
        img_name = f"plot_{i}.png"
        img_path = os.path.join(tmpdir, img_name).replace('\\', '/')
        img_base = img_path[:-4]
        script.append(f'  print("---BLOCK---"), print("ID: {i}"), print("CMD: {cmd_esc}"),')




        definition = is_definition(cmd)

        if not definition and RE_DRAW.search(cmd):
            gfx_cmd = RE_DRAW.sub(
                lambda m: f'{m.group(1)}(terminal=png, file_name="{img_base}", ',
                cmd, count=1)
            script.append(f'  errcatch({gfx_cmd}), print("GFX: {img_name}"),')
        elif not definition and RE_PLOT.search(cmd):
            gfx_cmd = re.sub(r'\)\s*$', f', [png_file, "{img_path}"])', cmd)
            script.append(f'  errcatch({gfx_cmd}), print("GFX: {img_name}"),')
        else:
            if not definition:
                # user functions that plot: force PNG output before the call
                script.append(
                    f'  set_plot_option([gnuplot_term, png]), '
                    f'set_plot_option([gnuplot_out_file, "{img_path}"]), '
                    f'set_draw_defaults(terminal=png, file_name="{img_base}"),')
            hide = silent or bool(RE_PRINT.match(cmd))
            script.append(f'  val : errcatch({cmd}),')
            if hide:
                script.append('  if val = [] then print("RES: MATH_ERR") '
                              'else (_prev : val[1]),')
            else:
                script.append('  if val = [] then print("RES: MATH_ERR") '
                              'else (_prev : val[1], print("RES:"), tex(_prev, true)),')
            if not definition:
                script.append(f'  print("GFX?: {img_name}"),')




    script[-1] = script[-1].rstrip(',')
    script.append('); quit();')
    return '\n'.join(script)





HEADER = r"""\documentclass[FONTSIZE]{article}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage{amsmath,amsfonts,amssymb,mathtools}
\usepackage{graphicx}
\usepackage[left=1.5cm, right=1.5cm, top=1.5cm, bottom=2cm]{geometry}
\usepackage[english]{babel}
\usepackage{fancyhdr}
\usepackage{lastpage}
\usepackage[useregional]{datetime2}
\usepackage{listings}
\usepackage{xcolor}




% Style for commands (with automatic line wrapping)
\lstdefinestyle{commandstyle}{
basicstyle=\ttfamily\small,
breaklines=true,
breakatwhitespace=false,
columns=flexible,
keepspaces=true,
showstringspaces=false,
frame=none,
xleftmargin=0pt,
xrightmargin=0pt
}




LITERATEBLOCK




% Allow line breaks inside math formulas
\allowdisplaybreaks




\pagestyle{fancy}
\lhead{} \chead{} \rhead{}
\cfoot{ }
\rfoot{page \thepage}
\lfoot{Generated on \DTMnow}
\renewcommand{\headrulewidth}{0.0pt}
\renewcommand{\footrulewidth}{0.5pt}
\title{Maxima Results (Yamwi)}
\author{Automatically generated}
\begin{document}
\noindent\fbox{\begin{minipage}{\textwidth}\centering\LARGE\scshape Maxima LaTeX-PDF Generation\end{minipage}}
"""





def split_top_level(content):
    """Split a TeX list at top-level commas only.
    Ignores '\\,' (thin space) and commas inside braces, parentheses or inner brackets."""
    parts, current, depth = [], [], 0
    for idx, ch in enumerate(content):
        if ch in '[({':
            depth += 1
        elif ch in '])}':
            depth -= 1
        if ch == ',' and depth == 1 and (idx == 0 or content[idx - 1] != '\\'):
            current.append(ch)
            parts.append(''.join(current))
            current = []
        else:
            current.append(ch)
    if current:
        parts.append(''.join(current))
    return parts





def add_result(body, res_lines):
    """Append the LaTeX block of a result (accumulated lines) to body."""
    # Special case: define / := -> Maxima outputs a verbatim block (not a formula)
    m = re.search(r'\\begin\{verbatim\}(.*?)\\end\{verbatim\}',
                  '\n'.join(res_lines), re.DOTALL)
    if m:
        body.append(r"\textcolor{red!70!black}{\textbf{Result:}}")
        body.append(r"\begin{lstlisting}[style=commandstyle]")
        # The trailing ';' added by tex() does not exist in Maxima: remove it
        body.extend(secure_listing(ln.strip().rstrip(';'))
                    for ln in m.group(1).strip().split('\n'))
        body.append(r"\end{lstlisting}")
        body.append(r"\medskip")
        return




    full_res = ' '.join(res_lines)
    body.append(r"\textcolor{red!70!black}{\textbf{Result:}}")




    if len(full_res) > 120 and full_res.startswith('$$') and full_res.endswith('$$'):
        content = full_res[2:-2].strip()




        if '\\left[' in content and '\\right]' in content:
            content = content.replace('\\left', '').replace('\\right', '')




            # Split: 10 complete elements per line
            elements = split_top_level(content)
            lines = [''.join(elements[k:k + 10]).strip()
                     for k in range(0, len(elements), 10)]
            if lines:
                lines[-1] = lines[-1].rstrip(',').strip()




            if len(lines) > 1:
                body.append(r"\begin{flushleft}")
                body.append("$\\displaystyle \\begin{aligned}")
                for ln in lines:
                    body.append(f"&{ln} \\\\")
                body[-1] = body[-1][:-3]          # remove the last ' \\'
                body.append("\\end{aligned}$")
                body.append(r"\end{flushleft}")
                return




        body.append(r"\begin{flushleft}")
        body.append(f"$\\displaystyle {content}$")
        body.append(r"\end{flushleft}")
    else:
        body.append(r"\begin{flushleft}")
        body.append("$\\displaystyle " + full_res.strip('$') + "$")
        body.append(r"\end{flushleft}")





def finalize_tex(tmp_tex, font_size, img_width):
    if not os.path.exists(tmp_tex):
        return False
    with open(tmp_tex, 'r', encoding='utf-8') as f:
        lines = f.readlines()




    header = (HEADER.replace("FONTSIZE", font_size)
                    .replace("LITERATEBLOCK", literate_block()))
    body = []
    in_res = False
    in_cmd = False
    res_lines = []
    out_lines = []




    def flush_output():
        if out_lines:
            body.append(r"\textcolor{green!40!black}{\textbf{Output:}}")
            body.append(r"\begin{lstlisting}[style=commandstyle]")
            body.extend(secure_listing(s) for s in out_lines)
            body.append(r"\end{lstlisting}")
            body.append(r"\medskip")
            out_lines.clear()




    for line in lines:
        l = line.strip()
        if l.startswith("ID:"):
            body.append(f"\\subsection*{{Computation {l.split(':')[-1].strip()}}}")
        elif l.startswith("CMD:"):
            c = l[len("CMD:"):].strip()
            body.append(r"\textcolor{blue}{\textbf{Command:}}")
            body.append(r"\begin{lstlisting}[style=commandstyle]")
            body.extend(secure_listing(s) for s in c.split(NL_MARK))
            body.append(r"\end{lstlisting}")
            body.append(r"\medskip")
            in_cmd = True
            in_res = False
            out_lines.clear()
        elif l.startswith("RES:"):
            flush_output()
            in_cmd = False
            in_res = True
            res_lines = []
        elif l.startswith("GFX:"):
            flush_output()
            in_cmd = False
            img = l[len("GFX:"):].strip()
            body.append(f"\\begin{{center}}\\includegraphics[width={img_width}\\textwidth]{{{img}}}\\end{{center}}")
        elif l.startswith("GFX?:"):
            img = l[len("GFX?:"):].strip()
            if os.path.exists(os.path.join(os.path.dirname(tmp_tex), img)):
                flush_output()
                in_cmd = False
                in_res = False
                res_lines = []          # the value returned by the plot is not shown
                body.append(f"\\begin{{center}}\\includegraphics[width={img_width}\\textwidth]{{{img}}}\\end{{center}}")
        elif l.startswith("---BLOCK---"):
            flush_output()
            if in_res and res_lines:
                add_result(body, res_lines)
            in_res = False
            in_cmd = False
            res_lines = []
        elif in_res and l:
            res_lines.append(l)
        elif in_cmd and l:
            out_lines.append(l)




    flush_output()
    if in_res and res_lines:
        add_result(body, res_lines)




    with open(tmp_tex, 'w', encoding='utf-8') as f:
        f.write(header + "\n".join(body) + "\n" + r"\end{document}")
    return True





# --- GRAPHICS ASSISTANTS (draw2d / draw3d) ---
# Each assistant shows a form; the Maxima code is refreshed on every change
# and the "Insert" button puts it into the editor.


DRAW_COLORS = ["black", "blue", "magenta", "brown", "cyan", "green", "yellow", "red"]
THICKNESSES = ["1", "2", "3", "4", "5", "6"]



def maxima_string(text):
    """Maxima string between double quotes (escapes \\ and ")."""
    return '"' + text.replace('\\', '\\\\').replace('"', '\\"') + '"'



def text_field(key, label, name, required=False, default="", integer=False, width=40):
    return {"type": "text", "key": key, "label": label, "name": name,
            "required": required, "default": default, "integer": integer, "width": width}



def choice_field(key, label, options, default):
    return {"type": "choice", "key": key, "label": label,
            "options": options, "default": default}



def check_field(key, label, default=False):
    return {"type": "check", "key": key, "label": label, "default": default}



def assemble(function, options, obj):
    """draw2d(\n  option,\n  ...,\n  object\n);"""
    lines = ["  " + o for o in options + [obj]]
    return function + "(\n" + ",\n".join(lines) + "\n);"



def general_options(v):
    """title, grid, xaxis, yaxis (all optional)."""
    o = []
    if v.get("title"):
        o.append("title=" + maxima_string(v["title"]))
    for key in ("grid", "xaxis", "yaxis"):
        if v.get(key):
            o.append(f"{key}=true")
    return o



def plot_options(v):
    """color, line_width, key, nticks."""
    o = [f"color={v['color']}", f"line_width={v['thickness']}"]
    if v.get("key"):
        o.append("key=" + maxima_string(v["key"]))
    if v.get("nticks"):
        o.append(f"nticks={v['nticks']}")
    return o



class GraphicsAssistant(tk.Toplevel):
    """Generic input window: form + live Maxima code + Insert button."""

    def __init__(self, parent, title, fields, pairs, build, insert):
        super().__init__(parent)
        self.title(title)
        self.transient(parent)
        self.resizable(False, False)
        self.fields = fields
        self.pairs = pairs              # [(key1, key2, label)]: both or none
        self.build = build
        self.insert = insert
        self.code = ""
        self.vars = {}

        tk.Label(self, text="* required field", fg="gray30").grid(
            row=0, column=0, columnspan=2, sticky="w", padx=10, pady=(8, 2))

        for i, fd in enumerate(fields, start=1):
            if fd["type"] == "text":
                var = tk.StringVar(value=fd["default"])
                prefix = "* " if fd["required"] else ""
                tk.Label(self, text=prefix + fd["label"]).grid(
                    row=i, column=0, sticky="w", padx=(10, 5), pady=2)
                tk.Entry(self, textvariable=var, width=fd["width"]).grid(
                    row=i, column=1, sticky="ew", padx=(0, 10), pady=2)
            elif fd["type"] == "choice":
                var = tk.StringVar(value=fd["default"])
                tk.Label(self, text=fd["label"]).grid(
                    row=i, column=0, sticky="w", padx=(10, 5), pady=2)
                tk.OptionMenu(self, var, *fd["options"]).grid(
                    row=i, column=1, sticky="w", padx=(0, 10), pady=2)
            else:
                var = tk.BooleanVar(value=fd["default"])
                tk.Checkbutton(self, text=fd["label"], variable=var).grid(
                    row=i, column=0, columnspan=2, sticky="w", padx=10)
            var.trace_add("write", lambda *a: self.refresh())
            self.vars[fd["key"]] = var

        r = len(fields) + 1
        tk.Label(self, text="Maxima code:", font=("Arial", 10, "bold")).grid(
            row=r, column=0, columnspan=2, sticky="w", padx=10, pady=(10, 2))
        self.area = tk.Text(self, height=10, width=70, font=("Courier", 10),
                            state=tk.DISABLED)
        self.area.grid(row=r + 1, column=0, columnspan=2, padx=10)
        self.lbl_status = tk.Label(self, text="", fg="firebrick", justify="left",
                                   wraplength=600, anchor="w")
        self.lbl_status.grid(row=r + 2, column=0, columnspan=2, sticky="w", padx=10)
        self.btn_insert = tk.Button(self, text="Insert", width=14, bg="#d1ffcf",
                                    command=self.on_insert, state=tk.DISABLED)
        self.btn_insert.grid(row=r + 3, column=0, columnspan=2, pady=10)

        self.refresh()

    def values(self):
        v = {}
        for fd in self.fields:
            val = self.vars[fd["key"]].get()
            v[fd["key"]] = val.strip() if isinstance(val, str) else val
        return v

    def refresh(self):
        v = self.values()
        errors = []
        missing = [fd["name"] for fd in self.fields
                   if fd["type"] == "text" and fd["required"] and not v[fd["key"]]]
        if missing:
            errors.append("Required fields to fill in: " + ", ".join(missing))
        for a, b, lab in self.pairs:
            if bool(v[a]) != bool(v[b]):
                errors.append(f"Fill in both values ({lab}) or leave both empty.")
        for fd in self.fields:
            if fd["type"] == "text" and fd.get("integer") and v[fd["key"]] \
                    and not v[fd["key"]].isdigit():
                errors.append(f"\"{fd['name']}\" must be an integer.")

        if errors:
            self.code = ""
            self.lbl_status.config(text="\n".join(errors))
            self.btn_insert.config(state=tk.DISABLED)
        else:
            self.code = self.build(v)
            self.lbl_status.config(text="")
            self.btn_insert.config(state=tk.NORMAL)

        self.area.config(state=tk.NORMAL)
        self.area.delete("1.0", tk.END)
        self.area.insert("1.0", self.code)
        self.area.config(state=tk.DISABLED)

    def on_insert(self):
        if self.code:
            self.insert(self.code)
            self.destroy()



def assistant_curve_2d(parent, insert):
    fields = [
        text_field("title", "Enter the graph title (optional):", "title"),
        text_field("xmin", "Enter the x min value of the frame:", "frame x min", True),
        text_field("xmax", "Enter the x max value of the frame:", "frame x max", True),
        text_field("ymin", "Enter the y min value of the frame:", "frame y min", True),
        text_field("ymax", "Enter the y max value of the frame:", "frame y max", True),
        text_field("fxmin", "Enter the x min value for plotting f:", "plot x min", True),
        text_field("fxmax", "Enter the x max value for plotting f:", "plot x max", True),
        text_field("expr", "Enter the expression for the function f(x) =", "expression of f(x)", True),
        text_field("key", "Enter the label for the function f (optional):", "label"),
        choice_field("color", "Choose the curve color:", DRAW_COLORS, "black"),
        choice_field("thickness", "Choose the line thickness of the curve:", THICKNESSES, "1"),
        text_field("nticks", "Number of plot points (optional):", "number of points",
                   default="200", integer=True),
        check_field("grid", "Draw the grid"),
        check_field("xaxis", "Draw the x axis"),
        check_field("yaxis", "Draw the y axis"),
    ]

    def build(v):
        opts = general_options(v)
        opts += [f"xrange=[{v['xmin']},{v['xmax']}]",
                 f"yrange=[{v['ymin']},{v['ymax']}]"]
        opts += plot_options(v)
        obj = f"explicit({v['expr']},x,{v['fxmin']},{v['fxmax']})"
        return assemble("draw2d", opts, obj)

    return GraphicsAssistant(parent, "Assistant: 2D curve", fields, [], build, insert)



def assistant_curve_2d_parametric(parent, insert):
    fields = [
        text_field("title", "Enter the graph title (optional):", "title"),
        text_field("fx", "Enter the expression for x(t) =", "expression of x(t)", True),
        text_field("fy", "Enter the expression for y(t) =", "expression of y(t)", True),
        text_field("tmin", "Enter the t min value:", "t min", True),
        text_field("tmax", "Enter the t max value:", "t max", True),
        text_field("xmin", "Frame: x min value (optional):", "frame x min"),
        text_field("xmax", "Frame: x max value (optional):", "frame x max"),
        text_field("ymin", "Frame: y min value (optional):", "frame y min"),
        text_field("ymax", "Frame: y max value (optional):", "frame y max"),
        text_field("key", "Enter the label of the curve (optional):", "label"),
        choice_field("color", "Choose the curve color:", DRAW_COLORS, "black"),
        choice_field("thickness", "Choose the line thickness of the curve:", THICKNESSES, "1"),
        text_field("nticks", "Number of plot points (optional):", "number of points",
                   default="200", integer=True),
        check_field("ortho", "Orthonormal frame (same unit on both axes)"),
        check_field("grid", "Draw the grid"),
        check_field("xaxis", "Draw the x axis"),
        check_field("yaxis", "Draw the y axis"),
    ]
    pairs = [("xmin", "xmax", "frame x"), ("ymin", "ymax", "frame y")]

    def build(v):
        opts = general_options(v)
        if v["xmin"] and v["xmax"]:
            opts.append(f"xrange=[{v['xmin']},{v['xmax']}]")
        if v["ymin"] and v["ymax"]:
            opts.append(f"yrange=[{v['ymin']},{v['ymax']}]")
        if v["ortho"]:
            opts.append("proportional_axes=xy")
        opts += plot_options(v)
        obj = f"parametric({v['fx']},{v['fy']},t,{v['tmin']},{v['tmax']})"
        return assemble("draw2d", opts, obj)

    return GraphicsAssistant(parent, "Assistant: 2D parametric curve",
                             fields, pairs, build, insert)



def assistant_surface_3d(parent, insert):
    fields = [
        text_field("title", "Enter the graph title (optional):", "title"),
        text_field("expr", "Enter the expression for z = f(x, y):", "expression of f(x,y)", True),
        text_field("xmin", "Enter the x min value:", "x min", True),
        text_field("xmax", "Enter the x max value:", "x max", True),
        text_field("ymin", "Enter the y min value:", "y min", True),
        text_field("ymax", "Enter the y max value:", "y max", True),
        text_field("zmin", "Limit the z axis: z min value (optional):", "z min"),
        text_field("zmax", "Limit the z axis: z max value (optional):", "z max"),
        choice_field("color", "Choose the surface color:", DRAW_COLORS, "blue"),
        text_field("npts", "Points per direction (optional):", "points per direction",
                   default="40", integer=True),
        text_field("view1", "View angle around the x axis (optional, default 60):", "x angle"),
        text_field("view2", "View angle around the z axis (optional, default 30):", "z angle"),
        check_field("enhanced3d", "Color by height (z)"),
        check_field("grid", "Draw the grid"),
    ]
    pairs = [("zmin", "zmax", "z limits"), ("view1", "view2", "view angles")]

    def build(v):
        opts = []
        if v["title"]:
            opts.append("title=" + maxima_string(v["title"]))
        if v["grid"]:
            opts.append("grid=true")
        if v["enhanced3d"]:
            opts.append("enhanced3d=true")
        opts.append(f"color={v['color']}")
        if v["npts"]:
            opts += [f"xu_grid={v['npts']}", f"yv_grid={v['npts']}"]
        if v["view1"] and v["view2"]:
            opts.append(f"view=[{v['view1']},{v['view2']}]")
        if v["zmin"] and v["zmax"]:
            opts.append(f"zrange=[{v['zmin']},{v['zmax']}]")
        obj = (f"explicit({v['expr']},x,{v['xmin']},{v['xmax']},"
               f"y,{v['ymin']},{v['ymax']})")
        return assemble("draw3d", opts, obj)

    return GraphicsAssistant(parent, "Assistant: 3D surface", fields, pairs, build, insert)



def assistant_curve_3d(parent, insert):
    fields = [
        text_field("title", "Enter the graph title (optional):", "title"),
        text_field("fx", "Enter the expression for x(t) =", "expression of x(t)", True),
        text_field("fy", "Enter the expression for y(t) =", "expression of y(t)", True),
        text_field("fz", "Enter the expression for z(t) =", "expression of z(t)", True),
        text_field("tmin", "Enter the t min value:", "t min", True),
        text_field("tmax", "Enter the t max value:", "t max", True),
        text_field("key", "Enter the label of the curve (optional):", "label"),
        choice_field("color", "Choose the curve color:", DRAW_COLORS, "black"),
        choice_field("thickness", "Choose the line thickness of the curve:", THICKNESSES, "1"),
        text_field("nticks", "Number of plot points (optional):", "number of points",
                   default="200", integer=True),
        text_field("view1", "View angle around the x axis (optional, default 60):", "x angle"),
        text_field("view2", "View angle around the z axis (optional, default 30):", "z angle"),
        check_field("grid", "Draw the grid"),
    ]
    pairs = [("view1", "view2", "view angles")]

    def build(v):
        opts = general_options(v)
        if v["view1"] and v["view2"]:
            opts.append(f"view=[{v['view1']},{v['view2']}]")
        opts += plot_options(v)
        obj = f"parametric({v['fx']},{v['fy']},{v['fz']},t,{v['tmin']},{v['tmax']})"
        return assemble("draw3d", opts, obj)

    return GraphicsAssistant(parent, "Assistant: 3D curve", fields, pairs, build, insert)



# --- GRAPHICAL INTERFACE ---


COLOR_HTML = "#f8c8dc"          # common color of the three HTML buttons
COLOR_ASSISTANTS = "#f5deb3"    # common color of the four assistant buttons

ASSISTANTS = [
    ("2D Curve", assistant_curve_2d),
    ("2D Parametric Curve", assistant_curve_2d_parametric),
    ("3D Surface", assistant_surface_3d),
    ("3D Curve", assistant_curve_3d),
]


class YamwiApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Maxima to LaTeX and PDF Editor - v5.0")
        self.root.geometry("720x870")
        self.pdf_generated_path = None
        self.tmp_dir = None
        self.html_generated_path = None
        self.html_dir = None
        self.conf = load_conf()



        tk.Label(root, text="Enter or paste your Maxima commands:",
                 font=("Arial", 10, "bold")).pack(pady=5)

        # Editor area: the assistants row takes exactly the editor's width
        editor_zone = tk.Frame(root)
        editor_zone.pack(padx=10, pady=5)

        assist_frame = tk.Frame(editor_zone)
        assist_frame.pack(fill=tk.X, pady=(0, 4))
        for i, (text, factory) in enumerate(ASSISTANTS):
            assist_frame.columnconfigure(i, weight=1, uniform="assist")
            tk.Button(assist_frame, text=text, bg=COLOR_ASSISTANTS,
                      font=("Arial", 9), padx=2,
                      command=lambda f=factory: self.open_assistant(f)
                      ).grid(row=0, column=i, padx=3, sticky="ew")

        self.txt_input = scrolledtext.ScrolledText(editor_zone, width=70, height=18,
                                                   font=("Courier", 11))
        self.txt_input.pack()



        # "Select all" shortcut (Ctrl+A, and Cmd+A on macOS)
        for seq in ("<Control-a>", "<Control-A>", "<Command-a>", "<Command-A>"):
            try:
                self.txt_input.bind(seq, self.select_all)
            except tk.TclError:
                pass



        self.txt_input.insert(tk.END, "expand((a+b)^4);\nsolve(x^2 - 5*x + 6 = 0, x);\n"
                                      "draw2d(color=blue, explicit(sin(x), x, 0, 10));")



        opt_frame = tk.LabelFrame(root, text=" Rendering options ", padx=10, pady=10)
        opt_frame.pack(pady=10, fill=tk.X, padx=10)



        tk.Label(opt_frame, text="Font size:").grid(row=0, column=0)
        self.font_size = tk.StringVar(value="10pt")
        tk.OptionMenu(opt_frame, self.font_size, "10pt", "11pt", "12pt").grid(row=0, column=1, padx=10)



        tk.Label(opt_frame, text="Image width (0.1-1.0):").grid(row=0, column=2)
        self.img_scale = tk.DoubleVar(value=0.5)
        tk.Scale(opt_frame, from_=0.1, to=1.0, resolution=0.1, orient=tk.HORIZONTAL,
                 variable=self.img_scale).grid(row=0, column=3)



        self.btn_gen = tk.Button(root, text="GENERATE PDF", command=self.process,
                                 bg="lightblue", font=("Arial", 10, "bold"))
        self.btn_gen.pack(pady=10, ipady=5, fill=tk.X, padx=50)



        # Button grid: 3 rows x 3 columns, aligned columns
        grid = tk.Frame(root)
        grid.pack(pady=5)
        opts = dict(padx=5, pady=3, sticky="ew")

        # Row 1: PDF
        self.btn_import = tk.Button(grid, text="Import .mac",
                                    command=self.import_mac, bg="#fff2b3")
        self.btn_import.grid(row=0, column=0, **opts)
        self.btn_view = tk.Button(grid, text="View PDF",
                                  command=self.view_pdf, state=tk.DISABLED)
        self.btn_view.grid(row=0, column=1, **opts)
        self.btn_save = tk.Button(grid, text="Export folder (TeX + Images + PDF)...",
                                  command=self.save_all, state=tk.DISABLED, bg="#d1ffcf")
        self.btn_save.grid(row=0, column=2, **opts)

        # Row 2: HTML (same color for the three buttons)
        self.btn_gen_html = tk.Button(grid, text="Generate HTML",
                                      command=self.generate_html, bg=COLOR_HTML)
        self.btn_gen_html.grid(row=1, column=0, **opts)
        self.btn_view_html = tk.Button(grid, text="View HTML",
                                       command=self.view_html, state=tk.DISABLED,
                                       bg=COLOR_HTML)
        self.btn_view_html.grid(row=1, column=1, **opts)
        self.btn_save_html = tk.Button(grid, text="Export folder (HTML + Images)...",
                                       command=self.save_html, state=tk.DISABLED,
                                       bg=COLOR_HTML)
        self.btn_save_html.grid(row=1, column=2, **opts)

        # Row 3: Export .mac, Configure, Quit
        self.btn_export_mac = tk.Button(grid, text="Export .mac",
                                        command=self.export_mac, bg="#fff2b3")
        self.btn_export_mac.grid(row=2, column=0, padx=5, pady=(14, 3), sticky="ew")
        tk.Button(grid, text="Configure", command=self.configure,
                  bg="#d9d9ff").grid(row=2, column=1, padx=5, pady=(14, 3), sticky="ew")
        tk.Button(grid, text="Quit", command=root.quit,
                  bg="orange").grid(row=2, column=2, padx=5, pady=(14, 3), sticky="ew")



    def open_assistant(self, factory):
        factory(self.root, self.insert_in_editor)



    def insert_in_editor(self, code):
        """Insert the code at the current cursor position of the editor."""
        ed = self.txt_input
        col = int(ed.index("insert").split(".")[1])
        prefix = "\n" if col > 0 else ""
        ed.insert("insert", prefix + code + "\n")
        ed.see("insert")
        ed.focus_set()



    def configure(self):
        dlg = tk.Toplevel(self.root)
        dlg.title("Configuration")
        dlg.transient(self.root)
        dlg.resizable(False, False)


        var_max = tk.StringVar(value=self.conf["maxima"])
        var_tex = tk.StringVar(value=self.conf["latex"])
        var_h4 = tk.StringVar(value=self.conf["make4ht"])


        def browse(var, title):
            if sys.platform == "win32":
                types = [("Executables", "*.exe *.bat *.cmd"), ("All files", "*.*")]
            else:
                types = [("All files", "*")]
            path = filedialog.askopenfilename(parent=dlg, title=title, filetypes=types)
            if path:
                var.set(os.path.normpath(path))


        rows = [
            ("Maxima (command or path):", var_max, "Select the maxima executable (maxima.bat)"),
            ("LaTeX (pdflatex, command or path):", var_tex, "Select the pdflatex executable"),
            ("make4ht (HTML export, optional):", var_h4, "Select the make4ht executable"),
        ]
        for r, (label, var, title) in enumerate(rows):
            tk.Label(dlg, text=label).grid(row=2*r, column=0, columnspan=3,
                                           sticky="w", padx=10, pady=(10, 0))
            tk.Entry(dlg, textvariable=var, width=55).grid(row=2*r+1, column=0,
                                                          columnspan=2, padx=(10, 5), pady=2)
            tk.Button(dlg, text="Browse...",
                      command=lambda v=var, t=title: browse(v, t)
                      ).grid(row=2*r+1, column=2, padx=(0, 10))


        def set_defaults():
            var_max.set(CONF_DEFAULT["maxima"])
            var_tex.set(CONF_DEFAULT["latex"])
            var_h4.set(CONF_DEFAULT["make4ht"])


        def validate():
            m, t = var_max.get().strip(), var_tex.get().strip()
            h = var_h4.get().strip() or CONF_DEFAULT["make4ht"]   # optional
            if not m or not t:
                messagebox.showerror("Error", "The Maxima and LaTeX fields are required.",
                                     parent=dlg)
                return
            prog = command_to_list(t)[0]
            if os.path.basename(prog).lower() in ("latex", "latex.exe"):
                messagebox.showerror("Error",
                                     "Use pdflatex: latex does not produce a PDF.",
                                     parent=dlg)
                return
            self.conf = {"maxima": m, "latex": t, "make4ht": h}
            try:
                save_conf(self.conf)
            except OSError as e:
                messagebox.showerror("Error", f"Unable to save configuration: {e}", parent=dlg)
                return
            dlg.destroy()


        bf = tk.Frame(dlg)
        bf.grid(row=6, column=0, columnspan=3, pady=15)
        tk.Button(bf, text="Defaults", command=set_defaults).pack(side=tk.LEFT, padx=8)
        tk.Button(bf, text="OK", width=8, command=validate).pack(side=tk.LEFT, padx=8)
        tk.Button(bf, text="Cancel", width=8, command=dlg.destroy).pack(side=tk.LEFT, padx=8)


        dlg.grab_set()
        dlg.wait_window()



    def select_all(self, event=None):
        self.txt_input.tag_add("sel", "1.0", "end-1c")
        self.txt_input.mark_set("insert", "end-1c")
        self.txt_input.see("insert")
        return "break"



    def import_mac(self):
        path = filedialog.askopenfilename(
            title="Import a Maxima file",
            filetypes=[("Maxima files", "*.mac *.wxm *.txt"), ("All files", "*.*")])
        if not path:
            return
        content = None
        for enc in ("utf-8-sig", "cp1252", "latin-1"):
            try:
                with open(path, 'r', encoding=enc) as f:
                    content = f.read()
                break
            except UnicodeDecodeError:
                continue
            except Exception as e:
                messagebox.showerror("Error", f"Unable to read file: {e}")
                return
        if content is None:
            messagebox.showerror("Error", "File encoding not recognized.")
            return
        self.txt_input.delete("1.0", tk.END)
        self.txt_input.insert("1.0", content.replace('\r\n', '\n'))



    def export_mac(self):
        """Save the editor content to a .mac file."""
        path = filedialog.asksaveasfilename(
            title="Export the commands to a .mac file",
            defaultextension=".mac",
            initialfile="session.mac",
            filetypes=[("Maxima files", "*.mac"), ("All files", "*.*")])
        if not path:
            return
        try:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(self.txt_input.get("1.0", "end-1c") + "\n")
            messagebox.showinfo("Export", f"File saved:\n{path}")
        except OSError as e:
            messagebox.showerror("Error", f"Unable to save file: {e}")



    def run_maxima_and_tex(self, cmds, tmpdir):
        """Run Maxima in tmpdir and build out.tex. Returns False on failure."""
        # Windows: use '/' in paths passed to Maxima
        tex_path = os.path.join(tmpdir, "out.tex").replace('\\', '/')
        drv_path = os.path.join(tmpdir, "drv.mac").replace('\\', '/')

        print('mac2texpdf3: tex_path = "%s", drv_path = "%s"' % (tex_path, drv_path))
        print('mac2texpdf3: now attempt to write Maxima script to drv_path.')

        with open(drv_path, 'w', encoding='utf-8') as f:
            f.write(generate_maxima_script(cmds, tex_path, tmpdir))

        maxima_cmd = command_to_list(self.conf["maxima"])
        print('mac2texpdf3: now attempt to execute Maxima as: %s' % ' '.join(maxima_cmd))
        subprocess.run(maxima_cmd + ['-b', drv_path], capture_output=True)

        if os.path.exists(tex_path):
            print('mac2texpdf3: Maxima created TeX output %s' % tex_path)
        else:
            print('mac2texpdf3: hmm, looks like Maxima failed to create TeX output %s' % tex_path)

        return finalize_tex(tex_path, self.font_size.get(), self.img_scale.get())



    def process(self):
        raw_text = self.txt_input.get("1.0", tk.END)
        cmds = read_commands_from_text(raw_text)



        if not cmds:
            messagebox.showerror("Error", "The text area is empty.")
            return



        self.tmp_dir = tempfile.mkdtemp()



        try:
            if self.run_maxima_and_tex(cmds, self.tmp_dir):
                latex_cmd = command_to_list(self.conf["latex"])
                print('mac2texpdf3: now attempt to execute %s.' % ' '.join(latex_cmd))
                subprocess.run(latex_cmd + ['-interaction=nonstopmode', 'out.tex'],
                               cwd=self.tmp_dir, capture_output=True)
                pdf_path = os.path.join(self.tmp_dir, "out.pdf")
                if os.path.exists(pdf_path):
                    self.pdf_generated_path = pdf_path
                    self.btn_view.config(state=tk.NORMAL)
                    self.btn_save.config(state=tk.NORMAL)
                    errors = latex_errors(self.tmp_dir)
                    if errors:
                        messagebox.showwarning(
                            "Warning",
                            "The PDF was generated, but the LaTeX compilation reported "
                            "errors; it may be incomplete:\n\n"
                            + "\n".join(errors))
                    else:
                        messagebox.showinfo("Success", "Processing completed successfully.")
                else:
                    messagebox.showerror("Error", "LaTeX compilation error.")
            else:
                messagebox.showerror("Error", "Maxima could not process the commands.")
        except FileNotFoundError as e:
            messagebox.showerror("Error",
                                 f"Program not found: {e.filename}\n"
                                 "Use the Configure button to give the full path.")
        except Exception as e:
            messagebox.showerror("Error", str(e))



    def view_pdf(self):
        if self.pdf_generated_path:
            if sys.platform == "win32":
                os.startfile(self.pdf_generated_path)
            elif sys.platform == "darwin":
                subprocess.run(['open', self.pdf_generated_path])
            else:
                subprocess.run(['xdg-open', self.pdf_generated_path])



    def save_all(self):
        if not self.pdf_generated_path or not self.tmp_dir:
            return



        full_dest_path = filedialog.asksaveasfilename(
            title="Choose the export folder name",
            initialfile="export_session")



        if full_dest_path:
            export_dir = full_dest_path + "_folder"
            try:
                if not os.path.exists(export_dir):
                    os.makedirs(export_dir)



                base_name = os.path.basename(full_dest_path)
                shutil.copy2(self.pdf_generated_path, os.path.join(export_dir, base_name + ".pdf"))
                shutil.copy2(os.path.join(self.tmp_dir, "out.tex"),
                             os.path.join(export_dir, base_name + ".tex"))



                count_img = 0
                for file in os.listdir(self.tmp_dir):
                    if file.endswith(".png"):
                        shutil.copy2(os.path.join(self.tmp_dir, file), os.path.join(export_dir, file))
                        count_img += 1



                messagebox.showinfo("Export",
                                    f"Folder created: {export_dir}\nFiles: PDF, TeX and {count_img} image(s).")
            except Exception as e:
                messagebox.showerror("Error", f"Export failed: {e}")



    # --- HTML export ---


    def generate_html(self):
        raw_text = self.txt_input.get("1.0", tk.END)
        cmds = read_commands_from_text(raw_text)

        if not cmds:
            messagebox.showerror("Error", "The text area is empty.")
            return

        if not tool_available(self.conf["make4ht"]):
            messagebox.showwarning(
                "make4ht not found",
                "The HTML export needs make4ht (TeX4ht), which was not found on this system.\n"
                "Install it or give its path with the Configure button.\n\n"
                "PDF generation is not affected.")
            return

        self.btn_view_html.config(state=tk.DISABLED)
        self.btn_save_html.config(state=tk.DISABLED)
        self.html_generated_path = None
        self.html_dir = None

        work = tempfile.mkdtemp()
        try:
            if not self.run_maxima_and_tex(cmds, work):
                messagebox.showerror("Error", "Maxima could not process the commands.")
                return

            # Dedicated LaTeX copy for TeX4ht: out.tex stays unchanged
            with open(os.path.join(work, "out.tex"), 'r', encoding='utf-8') as f:
                content, _report = prepare_content(f.read())
            with open(os.path.join(work, HTML_BASE + ".tex"), 'w',
                      encoding='utf-8', newline="\n") as f:
                f.write(content)

            res = subprocess.run(
                command_to_list(self.conf["make4ht"]) + ['-u', HTML_BASE + ".tex", 'mathjax'],
                cwd=work, capture_output=True, text=True,
                encoding='utf-8', errors='replace', timeout=300)

            html_path = os.path.join(work, HTML_BASE + ".html")
            errors = make4ht_errors((res.stdout or "") + "\n" + (res.stderr or ""))

            if not os.path.exists(html_path):
                detail = ("\n\n" + "\n".join(errors)) if errors else ""
                messagebox.showerror("Error", "The HTML conversion failed." + detail)
                return

            apply_mathjax4(html_path)

            self.html_dir = work
            self.html_generated_path = html_path
            self.btn_view_html.config(state=tk.NORMAL)
            self.btn_save_html.config(state=tk.NORMAL)

            if errors:
                messagebox.showwarning(
                    "Warning",
                    "The HTML was generated, but make4ht reported errors; "
                    "it may be incomplete:\n\n" + "\n".join(errors))
            else:
                messagebox.showinfo(
                    "Success",
                    "HTML generated.\nFormulas are displayed with MathJax: "
                    "an Internet connection is needed to open the page.")
        except FileNotFoundError as e:
            messagebox.showerror("Error",
                                 f"Program not found: {e.filename}\n"
                                 "Use the Configure button to give the full path.")
        except subprocess.TimeoutExpired:
            messagebox.showerror("Error", "The HTML conversion exceeded the 5-minute time limit.")
        except Exception as e:
            messagebox.showerror("Error", str(e))



    def view_html(self):
        if self.html_generated_path and os.path.exists(self.html_generated_path):
            webbrowser.open(Path(self.html_generated_path).resolve().as_uri())



    def save_html(self):
        if not self.html_generated_path or not self.html_dir:
            return

        full_dest_path = filedialog.asksaveasfilename(
            title="Choose the HTML export folder name",
            initialfile="export_html")

        if not full_dest_path:
            return

        export_dir = full_dest_path + "_folder"
        base_name = os.path.basename(full_dest_path)
        try:
            os.makedirs(export_dir, exist_ok=True)

            # Images (Maxima plots and any TeX4ht images)
            count_img = 0
            for file in os.listdir(self.html_dir):
                if os.path.splitext(file)[1].lower() in IMG_EXT:
                    shutil.copy2(os.path.join(self.html_dir, file),
                                 os.path.join(export_dir, file))
                    count_img += 1

            # HTML and CSS renamed after the chosen name; the CSS link is updated
            with open(self.html_generated_path, 'r', encoding='utf-8') as f:
                html = f.read()
            html = html.replace(HTML_BASE + ".css", quote(base_name) + ".css")
            with open(os.path.join(export_dir, base_name + ".html"), 'w',
                      encoding='utf-8') as f:
                f.write(html)
            shutil.copy2(os.path.join(self.html_dir, HTML_BASE + ".css"),
                         os.path.join(export_dir, base_name + ".css"))

            messagebox.showinfo("Export",
                                f"Folder created: {export_dir}\n"
                                f"Files: HTML, CSS and {count_img} image(s).\n"
                                "An Internet connection is needed to display the formulas.")
        except Exception as e:
            messagebox.showerror("Error", f"Export failed: {e}")




if __name__ == "__main__":
    root = tk.Tk()
    app = YamwiApp(root)
    root.mainloop()
