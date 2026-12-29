#!/usr/bin/env python3
import sys, os, subprocess, tempfile, shutil, re, json, shlex, webbrowser, atexit
from pathlib import Path
from urllib.parse import quote
import tkinter as tk
from tkinter import filedialog, messagebox, ttk, scrolledtext




# --- CONFIGURATION (chemins maxima / latex / make4ht) ---



def dossier_conf():
    """Windows : %APPDATA%\\mac2texpdf (dossier des applications de l'utilisateur)."""
    base = os.environ.get("APPDATA")
    if not base:
        base = os.path.join(os.path.expanduser("~"), "AppData", "Roaming")
    return os.path.join(base, "mac2texpdf")



CONF_DIR = dossier_conf()
CONF_FILE = os.path.join(CONF_DIR, "mac2texpdf.conf")
CONF_DEFAUT = {
    "maxima": "maxima.bat" if sys.platform == "win32" else "maxima",
    "latex": "pdflatex",
    "make4ht": "make4ht",
}




def charger_conf():
    conf = dict(CONF_DEFAUT)
    try:
        with open(CONF_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
        for k in CONF_DEFAUT:
            if isinstance(data.get(k), str) and data[k].strip():
                conf[k] = data[k].strip()
    except (OSError, ValueError):
        pass
    return conf




def sauver_conf(conf):
    os.makedirs(CONF_DIR, exist_ok=True)       # crée le dossier si besoin
    with open(CONF_FILE, 'w', encoding='utf-8') as f:
        json.dump(conf, f, indent=2, ensure_ascii=False)




def commande_en_liste(texte):
    """Transforme l'entrée de configuration en liste d'arguments.
    Un chemin existant (même avec espaces) est pris tel quel ;
    sinon on découpe : 'maxima.bat --option' -> ['maxima.bat', '--option'].
    Les guillemets entourant un argument sont retirés."""
    texte = texte.strip()
    if os.path.isfile(texte):
        return [texte]
    try:
        morceaux = shlex.split(texte, posix=(os.name != 'nt'))
    except ValueError:
        return [texte]
    return [m[1:-1] if len(m) >= 2 and m[0] == m[-1] and m[0] in '"\'' else m
            for m in morceaux]




def outil_disponible(texte):
    """True si la commande configurée existe (chemin ou présente dans le PATH)."""
    cmd = commande_en_liste(texte)
    if not cmd:
        return False
    return os.path.isfile(cmd[0]) or shutil.which(cmd[0]) is not None




def lancer_avec_delai(cmd, delai, **kw):
    """Lance une commande avec un délai maximal. En cas de dépassement, tout l'arbre de
    processus est arrêté (sous Windows, maxima.bat lance des processus fils que
    subprocess.run(timeout=...) ne tue pas), puis TimeoutExpired est levée."""
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         text=True, encoding='utf-8', errors='replace', **kw)
    try:
        sortie, erreur = p.communicate(timeout=delai)
    except subprocess.TimeoutExpired:
        if sys.platform == "win32":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
        else:
            p.kill()
        try:
            p.communicate(timeout=10)
        except Exception:
            pass
        raise
    return subprocess.CompletedProcess(cmd, p.returncode, sortie, erreur)




# --- CARACTÈRES NON ASCII DANS LES BLOCS lstlisting ---
# Le paquet listings ne gère pas l'UTF-8 multi-octets : chaque caractère
# doit être déclaré (option literate) avec son équivalent LaTeX.


LETTRES_LATEX = {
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


SYMBOLES_LATEX = {
    "«": r"\guillemotleft{}", "»": r"\guillemotright{}",
    "‘": r"\textquoteleft{}", "’": r"\textquoteright{}",
    "“": r"\textquotedblleft{}", "”": r"\textquotedblright{}",
    "–": r"\textendash{}", "—": r"\textemdash{}",
    "…": r"\ldots{}",
    "€": r"\texteuro{}", "°": r"\textdegree{}", "×": r"\texttimes{}",
    "§": r"\S{}", "£": r"\pounds{}", "©": r"\copyright{}",
}


CARACTERES_LATEX = {**LETTRES_LATEX, **SYMBOLES_LATEX}




def bloc_literate():
    """Construit le bloc \\lstset{literate=...} à partir de la table."""
    lignes = ["% Caractères non ASCII dans les listings",
              r"\lstset{", "  literate="]
    for car, rempl in CARACTERES_LATEX.items():
        lignes.append("    {%s}{{%s}}1" % (car, rempl))
    lignes.append("}")
    return "\n".join(lignes)




def securiser_listing(texte):
    """Remplace par '?' tout caractère non ASCII absent de la table :
    évite l'erreur LaTeX 'Invalid UTF-8 byte sequence' dans lstlisting."""
    return ''.join(c if (ord(c) < 128 or c in CARACTERES_LATEX) else '?'
                   for c in texte)




def erreurs_latex(tmpdir, nom="out.log", maxi=5):
    """Retourne les premières lignes d'erreur ('! ...') du log LaTeX."""
    chemin = os.path.join(tmpdir, nom)
    erreurs = []
    try:
        with open(chemin, 'r', encoding='utf-8', errors='replace') as f:
            for ligne in f:
                if ligne.startswith('!'):
                    erreurs.append(ligne.strip())
                    if len(erreurs) >= maxi:
                        break
    except OSError:
        pass
    return erreurs




# --- PRÉPARATION DE LA COPIE LaTeX POUR TeX4ht (export HTML) ---
# Reprise de preparer_tex4ht.py : travaille sur une copie, jamais sur out.tex


COULEURS = (
    ("couleurresultat", "179,0,0"),
    ("couleuraffichage", "0,102,0"),
)

RE_TITRE = re.compile(
    r"\\noindent\s*"
    r"\\fbox\s*\{\s*"
    r"\\begin\{minipage\}\{\\textwidth\}\s*"
    r"\\centering\s*\\LARGE\s*\\scshape\s*"
    r"(?P<titre>.*?)"
    r"\\end\{minipage\}\s*\}",
    re.DOTALL,
)

RE_DEBUT_DOCUMENT = re.compile(
    r"^[ \t]*\\begin\{document\}",
    re.MULTILINE,
)

RE_BLOC_PROTEGE = re.compile(
    r"(\\begin\{lstlisting\}.*?\\end\{lstlisting\}"
    r"|\\begin\{verbatim\}.*?\\end\{verbatim\})",
    re.DOTALL,
)

RE_MATH = re.compile(
    r"(?<!\\)\$\$.*?(?<!\\)\$\$"
    r"|(?<!\\)\$[^$]*?(?<!\\)\$",
    re.DOTALL,
)




def normaliser_matrices_maxima(contenu):
    """Normalise les matrices Maxima dans les blocs mathematiques.

    Les blocs lstlisting et verbatim sont laisses intacts.
    """
    debut_matrice = (
        r"\ifx\endpmatrix\undefined\pmatrix{"
        r"\else\begin{pmatrix}\fi"
    )
    fin_matrice = (
        r"\ifx\endpmatrix\undefined}"
        r"\else\end{pmatrix}\fi"
    )

    nombre_matrices = 0

    def convertir_math(match):
        nonlocal nombre_matrices

        formule = match.group(0)

        if debut_matrice not in formule:
            return formule

        nombre_debuts = formule.count(debut_matrice)
        nombre_fins = formule.count(fin_matrice)

        if nombre_debuts != nombre_fins:
            raise ValueError(
                "Une formule contient des marqueurs de matrice "
                "Maxima non appariés."
            )

        formule = formule.replace(
            debut_matrice,
            r"\begin{pmatrix}",
        )
        formule = formule.replace(
            fin_matrice,
            r"\end{pmatrix}",
        )

        # Supprime le separateur final pour eviter une ligne vide.
        formule = re.sub(
            r"\\cr\b\s*(?=\\end\{pmatrix\})",
            "",
            formule,
        )

        # Convertit les autres separateurs de lignes.
        formule = re.sub(
            r"\\cr\b",
            lambda m: r"\\",
            formule,
        )

        nombre_matrices += nombre_debuts
        return formule

    morceaux = RE_BLOC_PROTEGE.split(contenu)

    for i in range(0, len(morceaux), 2):
        morceaux[i] = RE_MATH.sub(
            convertir_math,
            morceaux[i],
        )

    return "".join(morceaux), nombre_matrices




def preparer_contenu(contenu):
    """Retourne le LaTeX adapte et le bilan des modifications."""
    debut_document = RE_DEBUT_DOCUMENT.search(contenu)

    if debut_document is None:
        raise ValueError(
            r"Le fichier ne contient pas de ligne \begin{document}."
        )

    preambule = contenu[:debut_document.start()]
    corps = contenu[debut_document.start():]
    bilan = []

    definitions = []

    for nom, rgb in COULEURS:
        motif = (
            r"\\(?:definecolor|providecolor)\s*\{\s*"
            + re.escape(nom)
            + r"\s*\}"
        )

        if not re.search(motif, preambule):
            definitions.append(
                rf"\definecolor{{{nom}}}{{RGB}}{{{rgb}}}"
            )

    if definitions:
        preambule = (
            preambule.rstrip()
            + "\n\n% Couleurs nommees pour la conversion TeX4ht\n"
            + "\n".join(definitions)
            + "\n\n"
        )

    bilan.append(
        f"{len(definitions)} définition(s) de couleur ajoutée(s)"
    )

    # Protege les commandes et sorties textuelles lors des adaptations.
    morceaux = RE_BLOC_PROTEGE.split(corps)

    for ancienne, nouvelle in (
        ("red!70!black", "couleurresultat"),
        ("green!40!black", "couleuraffichage"),
    ):
        motif = r"\{\s*" + re.escape(ancienne) + r"\s*\}"
        nombre_total = 0

        for i in range(0, len(morceaux), 2):
            morceaux[i], nombre = re.subn(
                motif,
                lambda m, nom=nouvelle: "{" + nom + "}",
                morceaux[i],
            )
            nombre_total += nombre

        bilan.append(
            f"{nombre_total} remplacement(s) de "
            f"{ancienne} par {nouvelle}"
        )

    def remplacer_titre(match):
        titre = match.group("titre").strip()

        return (
            "\\begin{center}\n"
            "{\\LARGE " + titre + "}\n"
            "\\end{center}"
        )

    nombre_titres = 0

    for i in range(0, len(morceaux), 2):
        morceaux[i], nombre = RE_TITRE.subn(
            remplacer_titre,
            morceaux[i],
            count=1,
        )
        nombre_titres += nombre

        if nombre_titres:
            break

    corps = "".join(morceaux)

    if nombre_titres:
        bilan.append(
            "titre encadré remplacé par un titre simple"
        )
    else:
        bilan.append(
            "aucun titre encadré au format mac2texpdf trouvé "
            "(titre laissé inchangé)"
        )

    corps, nombre_matrices = normaliser_matrices_maxima(corps)

    bilan.append(
        f"{nombre_matrices} matrice(s) Maxima normalisée(s)"
    )

    return preambule + corps, bilan




# --- EXPORT HTML : conversion TeX4ht + MathJax 4 ---


DELAI_MAXIMA = 120               # secondes : délai maximal pour Maxima
DELAI_LATEX = 180                # secondes : délai maximal pour pdflatex
DELAI_HTML = 300                 # secondes : délai maximal pour make4ht

HTML_BASE = "session"       # nom de travail : session.tex -> session.html / session.css
IMG_EXT = {".png", ".svg", ".jpg", ".jpeg", ".gif"}

MATHJAX4_BLOC = """<script>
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




def appliquer_mathjax4(html_path):
    """Remplace la configuration MathJax 3 produite par TeX4ht par MathJax 4."""
    with open(html_path, 'r', encoding='utf-8') as f:
        html = f.read()
    html = RE_MJ_CONF.sub("", html)
    html = RE_MJ_SRC.sub("", html)
    if "</head>" not in html:
        raise ValueError("Balise </head> introuvable dans le HTML généré.")
    html = html.replace("</head>", MATHJAX4_BLOC + "</head>", 1)
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(html)




def erreurs_make4ht(sortie, maxi=5):
    """Retourne les premières lignes [ERROR] (sans doublons) de la sortie de make4ht."""
    vues = []
    for ligne in sortie.splitlines():
        if '[ERROR]' in ligne:
            texte = ligne.split('[ERROR]', 1)[1].strip()
            if texte not in vues:
                vues.append(texte)
                if len(vues) >= maxi:
                    break
    return vues




# --- LOGIQUE DE TRAITEMENT ---




AFFICHER_RESULTAT_DOLLAR = True   # True : afficher aussi le résultat des commandes finissant par $
MARQUE_NL = "@@NL@@"              # transmet les retours à la ligne dans la ligne CMD:





def lire_commandes_depuis_texte(texte):
    """Découpe le texte en commandes terminées par ; ou $ (hors chaînes et commentaires).
    Retourne une liste de (commande, silencieux). silencieux = terminée par $."""
    cmds = []
    buf = []
    n = len(texte)
    i = 0




    def tampon_vide():
        return not ''.join(buf).strip()




    def terminer(terminateur):
        cmd = ''.join(buf)
        buf.clear()
        lignes = [ln.rstrip() for ln in cmd.split('\n') if ln.strip()]
        if lignes:
            lignes[0] = lignes[0].lstrip()
            silencieux = (terminateur == '$') and not AFFICHER_RESULTAT_DOLLAR
            cmds.append(('\n'.join(lignes), silencieux))




    while i < n:
        c = texte[i]




        # Lignes de commentaire (début de commande uniquement) : *, %%, #
        if (i == 0 or texte[i - 1] == '\n') and tampon_vide():
            fin = texte.find('\n', i)
            fin = n if fin == -1 else fin
            if texte[i:fin].lstrip().startswith(('*', '%%', '#')):
                i = fin
                continue




        if c == '"':                                   # chaîne de caractères
            j = i + 1
            while j < n and texte[j] != '"':
                j += 2 if texte[j] == '\\' else 1
            buf.append(texte[i:j + 1])
            i = j + 1
        elif texte.startswith('/*', i):                # commentaire (imbriquable)
            profondeur, j = 1, i + 2
            while j < n and profondeur:
                if texte.startswith('/*', j):
                    profondeur += 1
                    j += 2
                elif texte.startswith('*/', j):
                    profondeur -= 1
                    j += 2
                else:
                    j += 1
            buf.append(' ')
            i = j
        elif c in ';$':
            terminer(c)
            i += 1
        else:
            buf.append(c)
            i += 1




    terminer(';')          # dernière commande sans terminateur
    return cmds





def remplacer_pourcent(cmd):
    """Remplace le % seul (dernier résultat) par _prev, hors chaînes."""
    morceaux = re.split(r'("(?:[^"\\]|\\.)*")', cmd)
    for k in range(0, len(morceaux), 2):      # indices pairs = hors chaînes
        morceaux[k] = re.sub(r'%(?![A-Za-z0-9_%])', '_prev', morceaux[k])
    return ''.join(morceaux)





# Commandes graphiques wxMaxima -> équivalents Maxima standard
WX_VERS_STD = {
    'wxdraw2d': 'draw2d', 'wxdraw3d': 'draw3d', 'wxdraw': 'draw',
    'wxplot2d': 'plot2d', 'wxplot3d': 'plot3d',
    'wximplicit_plot': 'implicit_plot', 'wxcontour_plot': 'contour_plot',
}
RE_WX = re.compile(r'\b(' + '|'.join(WX_VERS_STD) + r')\s*\(')
RE_DRAW = re.compile(r'\b(draw2d|draw3d|draw)\s*\(')
RE_PLOT = re.compile(r'\b(plot2d|plot3d|implicit_plot|contour_plot)\s*\(')
# Commandes dont on garde l'affichage mais dont on masque le résultat retourné
RE_PRINT = re.compile(r'^\s*(print|printf|disp|display|ldisp|grind|for|while|unless)\b\s*\(?')





def normaliser_wx(cmd):
    """wxdraw2d( -> draw2d(, wxplot2d( -> plot2d(, etc. (hors chaînes)."""
    morceaux = re.split(r'("(?:[^"\\]|\\.)*")', cmd)
    for k in range(0, len(morceaux), 2):
        morceaux[k] = RE_WX.sub(lambda m: WX_VERS_STD[m.group(1)] + '(', morceaux[k])
    return ''.join(morceaux)





def est_definition(cmd):
    """True si la commande définit une fonction (:= ou define), hors chaînes."""
    hors_chaines = re.sub(r'"(?:[^"\\]|\\.)*"', '""', cmd)
    return ':=' in hors_chaines or re.match(r'\s*define\s*\(', hors_chaines) is not None





def generer_script_maxima(cmds, tex_path, tmpdir):
    esc_path = os.path.abspath(tex_path).replace('\\', '/')
    script = [
        'texput(matrix, ["pmatrix"]);',
        'display2d: false;',
        'load(draw);',
        'load(implicit_plot);',
        '_prev : false;',
        f'with_stdout("{esc_path}",'
    ]




    for i, (cmd_orig, silencieux) in enumerate(cmds, 1):
        cmd_esc = (cmd_orig.replace('\\', '\\\\').replace('"', '\\"')
                   .replace('\n', MARQUE_NL))
        cmd = remplacer_pourcent(normaliser_wx(cmd_orig))
        img_name = f"plot_{i}.png"
        img_path = os.path.join(tmpdir, img_name).replace('\\', '/')
        img_base = img_path[:-4]
        script.append(f'  print("---BLOCK---"), print("ID: {i}"), print("CMD: {cmd_esc}"),')




        definition = est_definition(cmd)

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
                # fonctions utilisateur qui tracent : sortie PNG imposée avant l'appel
                script.append(
                    f'  set_plot_option([gnuplot_term, png]), '
                    f'set_plot_option([gnuplot_out_file, "{img_path}"]), '
                    f'set_draw_defaults(terminal=png, file_name="{img_base}"),')
            masquer = silencieux or bool(RE_PRINT.match(cmd))
            script.append(f'  val : errcatch({cmd}),')
            if masquer:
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
\usepackage[french]{babel}
\usepackage{fancyhdr}
\usepackage{lastpage}
\usepackage[useregional]{datetime2}
\usepackage{listings}
\usepackage{xcolor}




% Configuration pour les commandes (avec retour à la ligne automatique)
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




LITERATEBLOC




% Configuration pour permettre les retours à la ligne dans les formules mathématiques
\allowdisplaybreaks




\pagestyle{fancy}
\lhead{} \chead{} \rhead{}
\cfoot{ }
\rfoot{page \thepage}
\lfoot{G\'en\'er\'e le \DTMnow}
\renewcommand{\headrulewidth}{0.0pt}
\renewcommand{\footrulewidth}{0.5pt}
\title{Résultats Maxima}
\author{Généré automatiquement}
\begin{document}
\noindent\fbox{\begin{minipage}{\textwidth}\centering\LARGE\scshape Génération Maxima LaTeX-PDF\end{minipage}}
"""





def decouper_elements(contenu):
    """Découpe une liste TeX aux virgules de premier niveau uniquement.
    Ignore '\\,' (espace fine) et les virgules dans accolades, parenthèses ou crochets internes."""
    parties, courant, profondeur = [], [], 0
    for idx, ch in enumerate(contenu):
        if ch in '[({':
            profondeur += 1
        elif ch in '])}':
            profondeur -= 1
        if ch == ',' and profondeur == 1 and (idx == 0 or contenu[idx - 1] != '\\'):
            courant.append(ch)
            parties.append(''.join(courant))
            courant = []
        else:
            courant.append(ch)
    if courant:
        parties.append(''.join(courant))
    return parties





def ajouter_resultat(body, res_lines, sans_intitules=False):
    """Ajoute à body le bloc LaTeX d'un résultat (lignes accumulées)."""
    if [ln.strip() for ln in res_lines] == ["MATH_ERR"]:
        body.append(r"\textcolor{red}{\textbf{Erreur Maxima : commande non évaluée.}}")
        body.append(r"\medskip")
        return
    # Cas particulier : define / := -> Maxima produit un bloc verbatim (pas une formule)
    m = re.search(r'\\begin\{verbatim\}(.*?)\\end\{verbatim\}',
                  '\n'.join(res_lines), re.DOTALL)
    if m:
        if not sans_intitules:
            body.append(r"\textcolor{red!70!black}{\textbf{Résultat :}}")
        body.append(r"\begin{lstlisting}[style=commandstyle]")
        # Le ';' final de la sortie tex() n'existe pas dans Maxima : on le retire
        body.extend(securiser_listing(ln.strip().rstrip(';'))
                    for ln in m.group(1).strip().split('\n'))
        body.append(r"\end{lstlisting}")
        body.append(r"\medskip")
        return




    res_complet = ' '.join(res_lines)
    if not sans_intitules:
        body.append(r"\textcolor{red!70!black}{\textbf{Résultat :}}")




    if len(res_complet) > 120 and res_complet.startswith('$$') and res_complet.endswith('$$'):
        contenu = res_complet[2:-2].strip()




        if '\\left[' in contenu and '\\right]' in contenu:
            contenu = contenu.replace('\\left', '').replace('\\right', '')




            # Découpage : 10 éléments complets par ligne
            elements = decouper_elements(contenu)
            lignes = [''.join(elements[k:k + 10]).strip()
                      for k in range(0, len(elements), 10)]
            if lignes:
                lignes[-1] = lignes[-1].rstrip(',').strip()




            if len(lignes) > 1:
                body.append(r"\begin{flushleft}")
                body.append("$\\displaystyle \\begin{aligned}")
                for ligne in lignes:
                    body.append(f"&{ligne} \\\\")
                body[-1] = body[-1][:-3]          # enlever le dernier ' \\'
                body.append("\\end{aligned}$")
                body.append(r"\end{flushleft}")
                return




        body.append(r"\begin{flushleft}")
        body.append(f"$\\displaystyle {contenu}$")
        body.append(r"\end{flushleft}")
    else:
        body.append(r"\begin{flushleft}")
        body.append("$\\displaystyle " + res_complet.strip('$') + "$")
        body.append(r"\end{flushleft}")





def finaliser_tex(tmp_tex, font_size, img_width, sans_numero=False, sans_intitules=False):
    if not os.path.exists(tmp_tex):
        return False
    with open(tmp_tex, 'r', encoding='utf-8') as f:
        lines = f.readlines()




    header = (HEADER.replace("FONTSIZE", font_size)
                    .replace("LITERATEBLOC", bloc_literate()))
    body = []
    in_res = False
    in_cmd = False
    res_lines = []
    out_lines = []




    def vider_sortie():
        if out_lines:
            if not sans_intitules:
                body.append(r"\textcolor{green!40!black}{\textbf{Affichage :}}")
            body.append(r"\begin{lstlisting}[style=commandstyle]")
            body.extend(securiser_listing(s) for s in out_lines)
            body.append(r"\end{lstlisting}")
            body.append(r"\medskip")
            out_lines.clear()




    for line in lines:
        l = line.strip()
        if l.startswith("ID:"):
            if sans_numero:
                body.append(r"\par\vspace{3.25ex plus 1ex minus .2ex}")
            else:
                body.append(f"\\subsection*{{Calcul {l.split(':')[-1].strip()}}}")
        elif l.startswith("CMD:"):
            c = l[len("CMD:"):].strip()
            if not sans_intitules:
                body.append(r"\textcolor{blue}{\textbf{Commande :}}")
            body.append(r"\begin{lstlisting}[style=commandstyle]")
            body.extend(securiser_listing(s) for s in c.split(MARQUE_NL))
            body.append(r"\end{lstlisting}")
            body.append(r"\medskip")
            in_cmd = True
            in_res = False
            out_lines.clear()
        elif l.startswith("RES:"):
            vider_sortie()
            in_cmd = False
            in_res = True
            res_lines = []
        elif l.startswith("GFX:"):
            vider_sortie()
            in_cmd = False
            img = l[len("GFX:"):].strip()
            if os.path.exists(os.path.join(os.path.dirname(tmp_tex), img)):
                body.append(f"\\begin{{center}}\\includegraphics[width={img_width}\\textwidth]{{{img}}}\\end{{center}}")
            else:
                body.append(r"\textcolor{red}{\textbf{Graphique non généré (voir la commande).}}")
        elif l.startswith("GFX?:"):
            img = l[len("GFX?:"):].strip()
            if os.path.exists(os.path.join(os.path.dirname(tmp_tex), img)):
                vider_sortie()
                in_cmd = False
                in_res = False
                res_lines = []          # le résultat renvoyé par le tracé n'est pas affiché
                body.append(f"\\begin{{center}}\\includegraphics[width={img_width}\\textwidth]{{{img}}}\\end{{center}}")
        elif l.startswith("---BLOCK---"):
            vider_sortie()
            if in_res and res_lines:
                ajouter_resultat(body, res_lines, sans_intitules)
            in_res = False
            in_cmd = False
            res_lines = []
        elif in_res and l:
            res_lines.append(l)
        elif in_cmd and l:
            out_lines.append(l)




    vider_sortie()
    if in_res and res_lines:
        ajouter_resultat(body, res_lines, sans_intitules)




    with open(tmp_tex, 'w', encoding='utf-8') as f:
        f.write(header + "\n".join(body) + "\n" + r"\end{document}")
    return True





# --- ASSISTANTS GRAPHIQUES (draw2d / draw3d) ---
# Chaque assistant affiche un formulaire ; le code Maxima se met à jour
# à chaque modification et le bouton « Insérer » le place dans l'éditeur.


COULEURS_DRAW = ["black", "blue", "magenta", "brown", "cyan", "green", "yellow", "red"]
EPAISSEURS = ["1", "2", "3", "4", "5", "6"]




def chaine_maxima(texte):
    """Chaîne Maxima entre guillemets (échappe \\ et ")."""
    return '"' + texte.replace('\\', '\\\\').replace('"', '\\"') + '"'




def champ_texte(cle, label, nom, requis=False, defaut="", entier=False, largeur=40):
    return {"type": "texte", "cle": cle, "label": label, "nom": nom,
            "requis": requis, "defaut": defaut, "entier": entier, "largeur": largeur}




def champ_choix(cle, label, options, defaut):
    return {"type": "choix", "cle": cle, "label": label,
            "options": options, "defaut": defaut}




def champ_case(cle, label, defaut=False):
    return {"type": "case", "cle": cle, "label": label, "defaut": defaut}




def assembler(fonction, options, objet):
    """draw2d(\n  option,\n  ...,\n  objet\n);"""
    lignes = ["  " + o for o in options + [objet]]
    return fonction + "(\n" + ",\n".join(lignes) + "\n);"




def options_generales(v):
    """title, grid, xaxis, yaxis (options facultatives)."""
    o = []
    if v.get("title"):
        o.append("title=" + chaine_maxima(v["title"]))
    for cle in ("grid", "xaxis", "yaxis"):
        if v.get(cle):
            o.append(f"{cle}=true")
    return o




def options_trace(v):
    """color, line_width, key, nticks."""
    o = [f"color={v['color']}", f"line_width={v['epaisseur']}"]
    if v.get("key"):
        o.append("key=" + chaine_maxima(v["key"]))
    if v.get("nticks"):
        o.append(f"nticks={v['nticks']}")
    return o




class AssistantGraphique(tk.Toplevel):
    """Fenêtre de saisie générique : formulaire + code Maxima en direct + bouton Insérer."""

    def __init__(self, parent, titre, champs, paires, construire, inserer):
        super().__init__(parent)
        self.title(titre)
        self.transient(parent)
        self.resizable(False, False)
        self.champs = champs
        self.paires = paires            # [(cle1, cle2, libellé)] : les deux ou aucun
        self.construire = construire
        self.inserer = inserer
        self.code = ""
        self.vars = {}

        tk.Label(self, text="* champ obligatoire", fg="gray30").grid(
            row=0, column=0, columnspan=2, sticky="w", padx=10, pady=(8, 2))

        for i, ch in enumerate(champs, start=1):
            if ch["type"] == "texte":
                var = tk.StringVar(value=ch["defaut"])
                prefixe = "* " if ch["requis"] else ""
                tk.Label(self, text=prefixe + ch["label"]).grid(
                    row=i, column=0, sticky="w", padx=(10, 5), pady=2)
                tk.Entry(self, textvariable=var, width=ch["largeur"]).grid(
                    row=i, column=1, sticky="ew", padx=(0, 10), pady=2)
            elif ch["type"] == "choix":
                var = tk.StringVar(value=ch["defaut"])
                tk.Label(self, text=ch["label"]).grid(
                    row=i, column=0, sticky="w", padx=(10, 5), pady=2)
                tk.OptionMenu(self, var, *ch["options"]).grid(
                    row=i, column=1, sticky="w", padx=(0, 10), pady=2)
            else:
                var = tk.BooleanVar(value=ch["defaut"])
                tk.Checkbutton(self, text=ch["label"], variable=var).grid(
                    row=i, column=0, columnspan=2, sticky="w", padx=10)
            var.trace_add("write", lambda *a: self.rafraichir())
            self.vars[ch["cle"]] = var

        r = len(champs) + 1
        tk.Label(self, text="Code Maxima :", font=("Arial", 10, "bold")).grid(
            row=r, column=0, columnspan=2, sticky="w", padx=10, pady=(10, 2))
        self.zone = tk.Text(self, height=10, width=70, font=("Courier", 10),
                            state=tk.DISABLED)
        self.zone.grid(row=r + 1, column=0, columnspan=2, padx=10)
        self.lbl_statut = tk.Label(self, text="", fg="firebrick", justify="left",
                                   wraplength=600, anchor="w")
        self.lbl_statut.grid(row=r + 2, column=0, columnspan=2, sticky="w", padx=10)
        self.btn_inserer = tk.Button(self, text="Insérer", width=14, bg="#d1ffcf",
                                     command=self.on_inserer, state=tk.DISABLED)
        self.btn_inserer.grid(row=r + 3, column=0, columnspan=2, pady=10)

        self.rafraichir()

    def valeurs(self):
        v = {}
        for ch in self.champs:
            val = self.vars[ch["cle"]].get()
            v[ch["cle"]] = val.strip() if isinstance(val, str) else val
        return v

    def rafraichir(self):
        v = self.valeurs()
        erreurs = []
        manquants = [ch["nom"] for ch in self.champs
                     if ch["type"] == "texte" and ch["requis"] and not v[ch["cle"]]]
        if manquants:
            erreurs.append("Champs obligatoires à renseigner : " + ", ".join(manquants))
        for a, b, lib in self.paires:
            if bool(v[a]) != bool(v[b]):
                erreurs.append(f"Renseignez les deux valeurs ({lib}) ou aucune.")
        for ch in self.champs:
            if ch["type"] == "texte" and ch.get("entier") and v[ch["cle"]] \
                    and not v[ch["cle"]].isdigit():
                erreurs.append(f"« {ch['nom']} » doit être un nombre entier.")

        if erreurs:
            self.code = ""
            self.lbl_statut.config(text="\n".join(erreurs))
            self.btn_inserer.config(state=tk.DISABLED)
        else:
            self.code = self.construire(v)
            self.lbl_statut.config(text="")
            self.btn_inserer.config(state=tk.NORMAL)

        self.zone.config(state=tk.NORMAL)
        self.zone.delete("1.0", tk.END)
        self.zone.insert("1.0", self.code)
        self.zone.config(state=tk.DISABLED)

    def on_inserer(self):
        if self.code:
            self.inserer(self.code)
            self.destroy()




def assistant_courbe_2d(parent, inserer):
    champs = [
        champ_texte("title", "Saisir le titre du graphique (optionnel) :", "titre"),
        champ_texte("xmin", "Saisir la valeur de x min du cadre :", "x min du cadre", True),
        champ_texte("xmax", "Saisir la valeur de x max du cadre :", "x max du cadre", True),
        champ_texte("ymin", "Saisir la valeur de y min du cadre :", "y min du cadre", True),
        champ_texte("ymax", "Saisir la valeur de y max du cadre :", "y max du cadre", True),
        champ_texte("fxmin", "Saisir la valeur de x min du tracé de f :", "x min du tracé", True),
        champ_texte("fxmax", "Saisir la valeur de x max du tracé de f :", "x max du tracé", True),
        champ_texte("expr", "Saisir l'expression pour la fonction f(x) =", "expression de f(x)", True),
        champ_texte("key", "Saisir l'étiquette pour la fonction f (optionnel) :", "étiquette"),
        champ_choix("color", "Choisir la couleur de la courbe :", COULEURS_DRAW, "black"),
        champ_choix("epaisseur", "Choisir l'épaisseur pour le tracé de la courbe :", EPAISSEURS, "1"),
        champ_texte("nticks", "Nombre de points du tracé (optionnel) :", "nombre de points",
                    defaut="200", entier=True),
        champ_case("grid", "Tracé du quadrillage"),
        champ_case("xaxis", "Tracé de l'axe des x"),
        champ_case("yaxis", "Tracé de l'axe des y"),
    ]

    def construire(v):
        opts = options_generales(v)
        opts += [f"xrange=[{v['xmin']},{v['xmax']}]",
                 f"yrange=[{v['ymin']},{v['ymax']}]"]
        opts += options_trace(v)
        objet = f"explicit({v['expr']},x,{v['fxmin']},{v['fxmax']})"
        return assembler("draw2d", opts, objet)

    return AssistantGraphique(parent, "Assistant : courbe 2D", champs, [], construire, inserer)




def assistant_courbe_2d_parametrique(parent, inserer):
    champs = [
        champ_texte("title", "Saisir le titre du graphique (optionnel) :", "titre"),
        champ_texte("fx", "Saisir l'expression de x(t) =", "expression de x(t)", True),
        champ_texte("fy", "Saisir l'expression de y(t) =", "expression de y(t)", True),
        champ_texte("tmin", "Saisir la valeur de t min :", "t min", True),
        champ_texte("tmax", "Saisir la valeur de t max :", "t max", True),
        champ_texte("xmin", "Cadre : valeur de x min (optionnel) :", "x min du cadre"),
        champ_texte("xmax", "Cadre : valeur de x max (optionnel) :", "x max du cadre"),
        champ_texte("ymin", "Cadre : valeur de y min (optionnel) :", "y min du cadre"),
        champ_texte("ymax", "Cadre : valeur de y max (optionnel) :", "y max du cadre"),
        champ_texte("key", "Saisir l'étiquette de la courbe (optionnel) :", "étiquette"),
        champ_choix("color", "Choisir la couleur de la courbe :", COULEURS_DRAW, "black"),
        champ_choix("epaisseur", "Choisir l'épaisseur pour le tracé de la courbe :", EPAISSEURS, "1"),
        champ_texte("nticks", "Nombre de points du tracé (optionnel) :", "nombre de points",
                    defaut="200", entier=True),
        champ_case("ortho", "Repère orthonormé (mêmes unités sur les deux axes)"),
        champ_case("grid", "Tracé du quadrillage"),
        champ_case("xaxis", "Tracé de l'axe des x"),
        champ_case("yaxis", "Tracé de l'axe des y"),
    ]
    paires = [("xmin", "xmax", "cadre en x"), ("ymin", "ymax", "cadre en y")]

    def construire(v):
        opts = options_generales(v)
        if v["xmin"] and v["xmax"]:
            opts.append(f"xrange=[{v['xmin']},{v['xmax']}]")
        if v["ymin"] and v["ymax"]:
            opts.append(f"yrange=[{v['ymin']},{v['ymax']}]")
        if v["ortho"]:
            opts.append("proportional_axes=xy")
        opts += options_trace(v)
        objet = f"parametric({v['fx']},{v['fy']},t,{v['tmin']},{v['tmax']})"
        return assembler("draw2d", opts, objet)

    return AssistantGraphique(parent, "Assistant : courbe 2D paramétrique",
                              champs, paires, construire, inserer)




def assistant_surface_3d(parent, inserer):
    champs = [
        champ_texte("title", "Saisir le titre du graphique (optionnel) :", "titre"),
        champ_texte("expr", "Saisir l'expression de z = f(x, y) :", "expression de f(x,y)", True),
        champ_texte("xmin", "Saisir la valeur de x min :", "x min", True),
        champ_texte("xmax", "Saisir la valeur de x max :", "x max", True),
        champ_texte("ymin", "Saisir la valeur de y min :", "y min", True),
        champ_texte("ymax", "Saisir la valeur de y max :", "y max", True),
        champ_texte("zmin", "Limiter l'axe z : valeur de z min (optionnel) :", "z min"),
        champ_texte("zmax", "Limiter l'axe z : valeur de z max (optionnel) :", "z max"),
        champ_choix("color", "Choisir la couleur de la surface :", COULEURS_DRAW, "blue"),
        champ_texte("npts", "Points par direction (optionnel) :", "points par direction",
                    defaut="40", entier=True),
        champ_texte("vue1", "Angle de vue autour de l'axe x (optionnel, 60 par défaut) :", "angle x"),
        champ_texte("vue2", "Angle de vue autour de l'axe z (optionnel, 30 par défaut) :", "angle z"),
        champ_case("enhanced3d", "Coloration selon la hauteur (z)"),
        champ_case("grid", "Tracé du quadrillage"),
    ]
    paires = [("zmin", "zmax", "limites de z"), ("vue1", "vue2", "angles de vue")]

    def construire(v):
        opts = []
        if v["title"]:
            opts.append("title=" + chaine_maxima(v["title"]))
        if v["grid"]:
            opts.append("grid=true")
        if v["enhanced3d"]:
            opts.append("enhanced3d=true")
        opts.append(f"color={v['color']}")
        if v["npts"]:
            opts += [f"xu_grid={v['npts']}", f"yv_grid={v['npts']}"]
        if v["vue1"] and v["vue2"]:
            opts.append(f"view=[{v['vue1']},{v['vue2']}]")
        if v["zmin"] and v["zmax"]:
            opts.append(f"zrange=[{v['zmin']},{v['zmax']}]")
        objet = (f"explicit({v['expr']},x,{v['xmin']},{v['xmax']},"
                 f"y,{v['ymin']},{v['ymax']})")
        return assembler("draw3d", opts, objet)

    return AssistantGraphique(parent, "Assistant : surface 3D", champs, paires, construire, inserer)




def assistant_courbe_3d(parent, inserer):
    champs = [
        champ_texte("title", "Saisir le titre du graphique (optionnel) :", "titre"),
        champ_texte("fx", "Saisir l'expression de x(t) =", "expression de x(t)", True),
        champ_texte("fy", "Saisir l'expression de y(t) =", "expression de y(t)", True),
        champ_texte("fz", "Saisir l'expression de z(t) =", "expression de z(t)", True),
        champ_texte("tmin", "Saisir la valeur de t min :", "t min", True),
        champ_texte("tmax", "Saisir la valeur de t max :", "t max", True),
        champ_texte("key", "Saisir l'étiquette de la courbe (optionnel) :", "étiquette"),
        champ_choix("color", "Choisir la couleur de la courbe :", COULEURS_DRAW, "black"),
        champ_choix("epaisseur", "Choisir l'épaisseur pour le tracé de la courbe :", EPAISSEURS, "1"),
        champ_texte("nticks", "Nombre de points du tracé (optionnel) :", "nombre de points",
                    defaut="200", entier=True),
        champ_texte("vue1", "Angle de vue autour de l'axe x (optionnel, 60 par défaut) :", "angle x"),
        champ_texte("vue2", "Angle de vue autour de l'axe z (optionnel, 30 par défaut) :", "angle z"),
        champ_case("grid", "Tracé du quadrillage"),
    ]
    paires = [("vue1", "vue2", "angles de vue")]

    def construire(v):
        opts = options_generales(v)
        if v["vue1"] and v["vue2"]:
            opts.append(f"view=[{v['vue1']},{v['vue2']}]")
        opts += options_trace(v)
        objet = f"parametric({v['fx']},{v['fy']},{v['fz']},t,{v['tmin']},{v['tmax']})"
        return assembler("draw3d", opts, objet)

    return AssistantGraphique(parent, "Assistant : courbe 3D", champs, paires, construire, inserer)




# --- INTERFACE GRAPHIQUE ---


COULEUR_HTML = "#f8c8dc"          # couleur commune des trois boutons HTML
COULEUR_ASSISTANTS = "#f5deb3"    # couleur commune des quatre boutons d'assistants

ASSISTANTS = [
    ("Courbe 2D", assistant_courbe_2d),
    ("Courbe 2D paramétrique", assistant_courbe_2d_parametrique),
    ("Surface 3D", assistant_surface_3d),
    ("Courbe 3D", assistant_courbe_3d),
]



class YamwiApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Éditeur Maxima vers LaTeX et PDF - v6.0")
        self.root.geometry("720x870")
        self.pdf_generated_path = None
        self.tmp_dir = None
        self.html_generated_path = None
        self.html_dir = None
        self.conf = charger_conf()
        self.sortie_maxima = ""
        self.dossiers_temp = []
        atexit.register(self.nettoyer_temp)




        tk.Label(root, text="Entrez ou collez vos commandes Maxima :",
                 font=("Arial", 10, "bold")).pack(pady=5)

        # Zone éditeur : la ligne des assistants prend exactement la largeur de l'éditeur
        zone_editeur = tk.Frame(root)
        zone_editeur.pack(padx=10, pady=5)

        assist_frame = tk.Frame(zone_editeur)
        assist_frame.pack(fill=tk.X, pady=(0, 4))
        for i, (texte, fabrique) in enumerate(ASSISTANTS):
            assist_frame.columnconfigure(i, weight=1, uniform="assist")
            tk.Button(assist_frame, text=texte, bg=COULEUR_ASSISTANTS,
                      font=("Arial", 9), padx=2,
                      command=lambda f=fabrique: self.ouvrir_assistant(f)
                      ).grid(row=0, column=i, padx=3, sticky="ew")

        self.txt_input = scrolledtext.ScrolledText(zone_editeur, width=70, height=18,
                                                   font=("Courier", 11))
        self.txt_input.pack()




        # Raccourci "Tout sélectionner" (Ctrl+A, et Cmd+A sous macOS)
        for seq in ("<Control-a>", "<Control-A>", "<Command-a>", "<Command-A>"):
            try:
                self.txt_input.bind(seq, self.select_all)
            except tk.TclError:
                pass




        self.txt_input.insert(tk.END, "expand((a+b)^4);\nsolve(x^2 - 5*x + 6 = 0, x);\n"
                                      "draw2d(color=blue, explicit(sin(x), x, 0, 10));")




        opt_frame = tk.LabelFrame(root, text=" Options de rendu ", padx=10, pady=10)
        opt_frame.pack(pady=10, fill=tk.X, padx=10)




        tk.Label(opt_frame, text="Taille police :").grid(row=0, column=0)
        self.font_size = tk.StringVar(value="10pt")
        tk.OptionMenu(opt_frame, self.font_size, "10pt", "11pt", "12pt").grid(row=0, column=1, padx=10)




        tk.Label(opt_frame, text="Largeur images :").grid(row=0, column=2)
        self.img_scale = tk.DoubleVar(value=0.5)
        tk.Scale(opt_frame, from_=0.1, to=1.0, resolution=0.1, orient=tk.HORIZONTAL,
                 variable=self.img_scale).grid(row=0, column=3)

        self.sans_numero = tk.BooleanVar(value=False)
        self.sans_intitules = tk.BooleanVar(value=False)
        tk.Checkbutton(opt_frame, text="Sans n°", variable=self.sans_numero).grid(
            row=0, column=4, padx=(8, 0))
        tk.Checkbutton(opt_frame, text="Sans intitulés", variable=self.sans_intitules).grid(
            row=0, column=5)




        self.btn_gen = tk.Button(root, text="GÉNÉRER LE PDF", command=self.process,
                                 bg="lightblue", font=("Arial", 10, "bold"))
        self.btn_gen.pack(pady=10, ipady=5, fill=tk.X, padx=50)




        # Grille de boutons : 3 lignes x 3 colonnes, colonnes alignées
        grille = tk.Frame(root)
        grille.pack(pady=5)
        opts = dict(padx=5, pady=3, sticky="ew")

        # Ligne 1 : PDF
        self.btn_import = tk.Button(grille, text="Importer .mac",
                                    command=self.import_mac, bg="#fff2b3")
        self.btn_import.grid(row=0, column=0, **opts)
        self.btn_view = tk.Button(grille, text="Visualiser PDF",
                                  command=self.view_pdf, state=tk.DISABLED)
        self.btn_view.grid(row=0, column=1, **opts)
        self.btn_save = tk.Button(grille, text="Exporter dossier (TeX + Images + PDF)...",
                                  command=self.save_all, state=tk.DISABLED, bg="#d1ffcf")
        self.btn_save.grid(row=0, column=2, **opts)

        # Ligne 2 : HTML (même couleur pour les trois boutons)
        self.btn_gen_html = tk.Button(grille, text="Générer HTML",
                                      command=self.generer_html, bg=COULEUR_HTML)
        self.btn_gen_html.grid(row=1, column=0, **opts)
        self.btn_view_html = tk.Button(grille, text="Visualiser HTML",
                                       command=self.view_html, state=tk.DISABLED,
                                       bg=COULEUR_HTML)
        self.btn_view_html.grid(row=1, column=1, **opts)
        self.btn_save_html = tk.Button(grille, text="Exporter dossier (HTML + Images)...",
                                       command=self.save_html, state=tk.DISABLED,
                                       bg=COULEUR_HTML)
        self.btn_save_html.grid(row=1, column=2, **opts)

        # Ligne 3 : Exporter .mac, Configurer, Quitter
        self.btn_export_mac = tk.Button(grille, text="Exporter .mac",
                                        command=self.export_mac, bg="#fff2b3")
        self.btn_export_mac.grid(row=2, column=0, padx=5, pady=(14, 3), sticky="ew")
        tk.Button(grille, text="Configurer", command=self.configurer,
                  bg="#d9d9ff").grid(row=2, column=1, padx=5, pady=(14, 3), sticky="ew")
        tk.Button(grille, text="Quitter", command=root.quit,
                  bg="orange").grid(row=2, column=2, padx=5, pady=(14, 3), sticky="ew")




    def nouveau_dossier_temp(self, ancien=None):
        """Crée un dossier temporaire ; supprime l'ancien s'il est remplacé."""
        if ancien and os.path.isdir(ancien):
            shutil.rmtree(ancien, ignore_errors=True)
            if ancien in self.dossiers_temp:
                self.dossiers_temp.remove(ancien)
        d = tempfile.mkdtemp(prefix="mac2texpdf_")
        self.dossiers_temp.append(d)
        return d

    def nettoyer_temp(self):
        for d in self.dossiers_temp:
            shutil.rmtree(d, ignore_errors=True)
        self.dossiers_temp.clear()

    def detail_maxima(self):
        """Dernières lignes de la sortie de Maxima, pour les messages d'erreur."""
        lignes = [ln for ln in self.sortie_maxima.strip().splitlines() if ln.strip()]
        return ("\n\n" + "\n".join(lignes[-8:])) if lignes else ""

    def ouvrir_assistant(self, fabrique):
        fabrique(self.root, self.inserer_dans_editeur)




    def inserer_dans_editeur(self, code):
        """Insère le code à la position courante du curseur de l'éditeur."""
        ed = self.txt_input
        col = int(ed.index("insert").split(".")[1])
        prefixe = "\n" if col > 0 else ""
        ed.insert("insert", prefixe + code + "\n")
        ed.see("insert")
        ed.focus_set()




    def configurer(self):
        dlg = tk.Toplevel(self.root)
        dlg.title("Configuration")
        dlg.transient(self.root)
        dlg.resizable(False, False)



        var_max = tk.StringVar(value=self.conf["maxima"])
        var_tex = tk.StringVar(value=self.conf["latex"])
        var_h4 = tk.StringVar(value=self.conf["make4ht"])



        def parcourir(var, titre):
            if sys.platform == "win32":
                types = [("Exécutables", "*.exe *.bat *.cmd"), ("Tous les fichiers", "*.*")]
            else:
                types = [("Tous les fichiers", "*")]
            chemin = filedialog.askopenfilename(parent=dlg, title=titre, filetypes=types)
            if chemin:
                var.set(os.path.normpath(chemin))



        lignes = [
            ("Maxima (commande ou chemin) :", var_max, "Choisir l'exécutable maxima (maxima.bat)"),
            ("LaTeX (pdflatex, commande ou chemin) :", var_tex, "Choisir l'exécutable pdflatex"),
            ("make4ht (export HTML, facultatif) :", var_h4, "Choisir l'exécutable make4ht"),
        ]
        for r, (lib, var, titre) in enumerate(lignes):
            tk.Label(dlg, text=lib).grid(row=2*r, column=0, columnspan=3,
                                         sticky="w", padx=10, pady=(10, 0))
            tk.Entry(dlg, textvariable=var, width=55).grid(row=2*r+1, column=0,
                                                          columnspan=2, padx=(10, 5), pady=2)
            tk.Button(dlg, text="Parcourir...",
                      command=lambda v=var, t=titre: parcourir(v, t)
                      ).grid(row=2*r+1, column=2, padx=(0, 10))



        def defaut():
            var_max.set(CONF_DEFAUT["maxima"])
            var_tex.set(CONF_DEFAUT["latex"])
            var_h4.set(CONF_DEFAUT["make4ht"])



        def valider():
            m, t = var_max.get().strip(), var_tex.get().strip()
            h = var_h4.get().strip() or CONF_DEFAUT["make4ht"]   # facultatif
            if not m or not t:
                messagebox.showerror("Erreur", "Les champs Maxima et LaTeX sont obligatoires.",
                                     parent=dlg)
                return
            prog = commande_en_liste(t)[0]
            if os.path.basename(prog).lower() in ("latex", "latex.exe"):
                messagebox.showerror("Erreur",
                                     "Utilisez pdflatex : latex ne produit pas de PDF.",
                                     parent=dlg)
                return
            self.conf = {"maxima": m, "latex": t, "make4ht": h}
            try:
                sauver_conf(self.conf)
            except OSError as e:
                messagebox.showerror("Erreur", f"Enregistrement impossible : {e}", parent=dlg)
                return
            dlg.destroy()



        bf = tk.Frame(dlg)
        bf.grid(row=6, column=0, columnspan=3, pady=15)
        tk.Button(bf, text="Valeurs par défaut", command=defaut).pack(side=tk.LEFT, padx=8)
        tk.Button(bf, text="OK", width=8, command=valider).pack(side=tk.LEFT, padx=8)
        tk.Button(bf, text="Annuler", width=8, command=dlg.destroy).pack(side=tk.LEFT, padx=8)



        dlg.grab_set()
        dlg.wait_window()




    def select_all(self, event=None):
        self.txt_input.tag_add("sel", "1.0", "end-1c")
        self.txt_input.mark_set("insert", "end-1c")
        self.txt_input.see("insert")
        return "break"




    def import_mac(self):
        chemin = filedialog.askopenfilename(
            title="Importer un fichier Maxima",
            filetypes=[("Fichiers Maxima", "*.mac *.wxm *.txt"), ("Tous les fichiers", "*.*")])
        if not chemin:
            return
        contenu = None
        for enc in ("utf-8-sig", "cp1252", "latin-1"):
            try:
                with open(chemin, 'r', encoding=enc) as f:
                    contenu = f.read()
                break
            except UnicodeDecodeError:
                continue
            except Exception as e:
                messagebox.showerror("Erreur", f"Lecture impossible : {e}")
                return
        if contenu is None:
            messagebox.showerror("Erreur", "Encodage du fichier non reconnu.")
            return
        self.txt_input.delete("1.0", tk.END)
        self.txt_input.insert("1.0", contenu.replace('\r\n', '\n'))




    def export_mac(self):
        """Enregistre le contenu de l'éditeur dans un fichier .mac."""
        chemin = filedialog.asksaveasfilename(
            title="Exporter les commandes vers un fichier .mac",
            defaultextension=".mac",
            initialfile="session.mac",
            filetypes=[("Fichiers Maxima", "*.mac"), ("Tous les fichiers", "*.*")])
        if not chemin:
            return
        try:
            with open(chemin, 'w', encoding='utf-8') as f:
                f.write(self.txt_input.get("1.0", "end-1c") + "\n")
            messagebox.showinfo("Exportation", f"Fichier enregistré :\n{chemin}")
        except OSError as e:
            messagebox.showerror("Erreur", f"Enregistrement impossible : {e}")




    def executer_maxima_et_tex(self, cmds, tmpdir):
        """Lance Maxima dans tmpdir et construit out.tex. Retourne False en cas d'échec."""
        # Windows : chemins avec des '/' pour Maxima
        tex_path = os.path.join(tmpdir, "out.tex").replace('\\', '/')
        drv_path = os.path.join(tmpdir, "drv.mac").replace('\\', '/')

        print('mac2texpdf3: tex_path = "%s", drv_path = "%s"' % (tex_path, drv_path))
        print('mac2texpdf3: now attempt to write Maxima script to drv_path.')

        with open(drv_path, 'w', encoding='utf-8') as f:
            f.write(generer_script_maxima(cmds, tex_path, tmpdir))

        maxima_cmd = commande_en_liste(self.conf["maxima"])
        print('mac2texpdf3: now attempt to execute Maxima as: %s' % ' '.join(maxima_cmd))
        res = lancer_avec_delai(maxima_cmd + ['-b', drv_path], DELAI_MAXIMA)
        self.sortie_maxima = (res.stdout or "") + "\n" + (res.stderr or "")

        if os.path.exists(tex_path):
            print('mac2texpdf3: Maxima created TeX output %s' % tex_path)
        else:
            print('mac2texpdf3: hmm, looks like Maxima failed to create TeX output %s' % tex_path)

        return finaliser_tex(tex_path, self.font_size.get(), self.img_scale.get(),
                              self.sans_numero.get(), self.sans_intitules.get())




    def process(self):
        raw_text = self.txt_input.get("1.0", tk.END)
        cmds = lire_commandes_depuis_texte(raw_text)




        if not cmds:
            messagebox.showerror("Erreur", "La zone de texte est vide.")
            return




        self.tmp_dir = self.nouveau_dossier_temp(self.tmp_dir)




        try:
            if self.executer_maxima_et_tex(cmds, self.tmp_dir):
                latex_cmd = commande_en_liste(self.conf["latex"])
                print('mac2texpdf3: now attempt to execute %s.' % ' '.join(latex_cmd))
                lancer_avec_delai(latex_cmd + ['-interaction=nonstopmode', 'out.tex'],
                                  DELAI_LATEX, cwd=self.tmp_dir)
                pdf_path = os.path.join(self.tmp_dir, "out.pdf")
                if os.path.exists(pdf_path):
                    self.pdf_generated_path = pdf_path
                    self.btn_view.config(state=tk.NORMAL)
                    self.btn_save.config(state=tk.NORMAL)
                    erreurs = erreurs_latex(self.tmp_dir)
                    if erreurs:
                        messagebox.showwarning(
                            "Avertissement",
                            "Le PDF a été généré, mais la compilation LaTeX a signalé "
                            "des erreurs ; il peut être incomplet :\n\n"
                            + "\n".join(erreurs))
                    else:
                        messagebox.showinfo("Succès", "Traitement terminé avec succès.")
                else:
                    messagebox.showerror("Erreur", "Erreur lors de la compilation LaTeX.")
            else:
                messagebox.showerror("Erreur", "Maxima n'a pas pu traiter les commandes." + self.detail_maxima())
        except FileNotFoundError as e:
            messagebox.showerror("Erreur",
                                 f"Programme introuvable : {e.filename}\n"
                                 "Utilisez le bouton Configurer pour indiquer le chemin complet.")
        except subprocess.TimeoutExpired:
            messagebox.showerror("Erreur", "Délai dépassé (Maxima : 2 minutes, LaTeX : 3 minutes).")
        except Exception as e:
            messagebox.showerror("Erreur", str(e))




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
            title="Choisir le nom du dossier d'export",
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




                messagebox.showinfo("Exportation",
                                    f"Dossier créé : {export_dir}\nFichiers : PDF, TeX et {count_img} image(s).")
            except Exception as e:
                messagebox.showerror("Erreur", f"Échec de l'exportation : {e}")




    # --- Export HTML ---


    def generer_html(self):
        raw_text = self.txt_input.get("1.0", tk.END)
        cmds = lire_commandes_depuis_texte(raw_text)

        if not cmds:
            messagebox.showerror("Erreur", "La zone de texte est vide.")
            return

        if not outil_disponible(self.conf["make4ht"]):
            messagebox.showwarning(
                "make4ht introuvable",
                "L'export HTML nécessite make4ht (TeX4ht), introuvable sur ce système.\n"
                "Installez-le ou indiquez son chemin avec le bouton Configurer.\n\n"
                "La génération du PDF n'est pas concernée.")
            return

        self.btn_view_html.config(state=tk.DISABLED)
        self.btn_save_html.config(state=tk.DISABLED)
        self.html_generated_path = None
        ancien_html = self.html_dir
        self.html_dir = None

        work = self.nouveau_dossier_temp(ancien_html)
        try:
            if not self.executer_maxima_et_tex(cmds, work):
                messagebox.showerror("Erreur", "Maxima n'a pas pu traiter les commandes." + self.detail_maxima())
                return

            # Copie dédiée du LaTeX pour TeX4ht : out.tex reste inchangé
            with open(os.path.join(work, "out.tex"), 'r', encoding='utf-8') as f:
                contenu, _bilan = preparer_contenu(f.read())
            with open(os.path.join(work, HTML_BASE + ".tex"), 'w',
                      encoding='utf-8', newline="\n") as f:
                f.write(contenu)

            res = lancer_avec_delai(
                commande_en_liste(self.conf["make4ht"]) + ['-u', HTML_BASE + ".tex", 'mathjax'],
                DELAI_HTML, cwd=work)

            html_path = os.path.join(work, HTML_BASE + ".html")
            erreurs = erreurs_make4ht((res.stdout or "") + "\n" + (res.stderr or ""))

            if not os.path.exists(html_path):
                detail = ("\n\n" + "\n".join(erreurs)) if erreurs else ""
                messagebox.showerror("Erreur", "La conversion HTML a échoué." + detail)
                return

            appliquer_mathjax4(html_path)

            self.html_dir = work
            self.html_generated_path = html_path
            self.btn_view_html.config(state=tk.NORMAL)
            self.btn_save_html.config(state=tk.NORMAL)

            if erreurs:
                messagebox.showwarning(
                    "Avertissement",
                    "Le HTML a été généré, mais make4ht a signalé des erreurs ; "
                    "il peut être incomplet :\n\n" + "\n".join(erreurs))
            else:
                messagebox.showinfo(
                    "Succès",
                    "HTML généré.\nLes formules s'affichent avec MathJax : "
                    "une connexion Internet est nécessaire pour ouvrir la page.")
        except FileNotFoundError as e:
            messagebox.showerror("Erreur",
                                 f"Programme introuvable : {e.filename}\n"
                                 "Utilisez le bouton Configurer pour indiquer le chemin complet.")
        except subprocess.TimeoutExpired:
            messagebox.showerror("Erreur", "Délai dépassé (Maxima : 2 minutes, make4ht : 5 minutes).")
        except Exception as e:
            messagebox.showerror("Erreur", str(e))




    def view_html(self):
        if self.html_generated_path and os.path.exists(self.html_generated_path):
            webbrowser.open(Path(self.html_generated_path).resolve().as_uri())




    def save_html(self):
        if not self.html_generated_path or not self.html_dir:
            return

        full_dest_path = filedialog.asksaveasfilename(
            title="Choisir le nom du dossier d'export HTML",
            initialfile="export_html")

        if not full_dest_path:
            return

        export_dir = full_dest_path + "_folder"
        base_name = os.path.basename(full_dest_path)
        try:
            os.makedirs(export_dir, exist_ok=True)

            # Images (graphiques Maxima et éventuelles images TeX4ht)
            count_img = 0
            for fichier in os.listdir(self.html_dir):
                if os.path.splitext(fichier)[1].lower() in IMG_EXT:
                    shutil.copy2(os.path.join(self.html_dir, fichier),
                                 os.path.join(export_dir, fichier))
                    count_img += 1

            # HTML et CSS renommés d'après le nom choisi ; le lien CSS est mis à jour
            with open(self.html_generated_path, 'r', encoding='utf-8') as f:
                html = f.read()
            html = html.replace(HTML_BASE + ".css", quote(base_name) + ".css")
            with open(os.path.join(export_dir, base_name + ".html"), 'w',
                      encoding='utf-8') as f:
                f.write(html)
            shutil.copy2(os.path.join(self.html_dir, HTML_BASE + ".css"),
                         os.path.join(export_dir, base_name + ".css"))

            messagebox.showinfo("Exportation",
                                f"Dossier créé : {export_dir}\n"
                                f"Fichiers : HTML, CSS et {count_img} image(s).\n"
                                "Une connexion Internet est nécessaire pour afficher les formules.")
        except Exception as e:
            messagebox.showerror("Erreur", f"Échec de l'exportation : {e}")





if __name__ == "__main__":
    root = tk.Tk()
    app = YamwiApp(root)
    root.mainloop()