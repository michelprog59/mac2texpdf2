# News

*Version française plus bas / French version below.*

---

## English

### Version 5.0 — what's new

**Graphics assistants**
- Four new buttons above the editor: **2D Curve**, **2D Parametric Curve**, **3D Surface** and **3D Curve**.
- Each button opens a form. The Maxima code (`draw2d` or `draw3d`) is rebuilt live at every change, and the **Insert** button puts it into the editor at the cursor position.
- Required fields are marked with `*`. The code is only offered when the form is valid (required values filled in, paired values given together, integers where needed).
- Options include title, frame, curve color and thickness, number of points, grid and axes. The 3D surface assistant adds height coloring and view angles.

**HTML export**
- Three new buttons: **Generate HTML**, **View HTML** and **Export folder (HTML + Images)...**. The last two are disabled until the HTML has been generated.
- The conversion uses `make4ht` (TeX4ht) on a dedicated copy of the LaTeX file. The existing PDF/LaTeX generation is not modified.
- Formulas are displayed with MathJax 4, with automatic line breaking of long formulas. Maxima graphics and accented characters are handled.
- The HTML export has its own export folder, chosen by the user (suggested name: `export_html`).
- An Internet connection is needed to display the formulas, since MathJax is loaded from a CDN.

**Export `.mac`**
- New **Export .mac** button: saves the editor content into a `.mac` file, with the name and folder of your choice.

**Configuration**
- The **Configure** window now also accepts the `make4ht` command or path. This field is optional: the PDF generation works without it, and a missing `make4ht` only affects the HTML export.
- Existing configuration files remain compatible.

**Interface**
- The buttons are now arranged in a grid of three rows and three columns, with aligned columns.

**Bug fixes**
- A user-defined function that draws a plot (for example a function calling `wxplot2d`) now produces its image in the document.
- Function definitions (`:=` and `define`) are no longer mistaken for plot commands.

### Version 4.0 — what's new since 3.0
- New **Configure** button: the paths of Maxima and `pdflatex` can be set in a dialog and are saved in a configuration file. It is no longer necessary to add them to the `PATH`.

### Version 3.0 — what's new since 2.0

**Maxima input**
- **Previous result `%`**: `%` now refers to the result of the previous command (e.g. `(x+1)^2;` then `expand(%);`). Constants such as `%pi`, `%e`, `%i` and strings containing `%` are left untouched.
- **Multi-line commands**: a command can span several lines. It ends at the first `;` or `$` found outside a string or a comment. Several commands on the same line are also supported.
- **Comments**: `/* ... */` comments (including nested and multi-line ones) are ignored. Lines starting with `*`, `%%` or `#` are also treated as comments.
- **`$` terminator**: commands ending with `$` are now accepted. The option `SHOW_RESULT_FOR_DOLLAR` (`AFFICHER_RESULTAT_DOLLAR` in the French version) controls whether their result is displayed.
- **Import `.mac` files**: new **Import .mac** button that loads a Maxima file into the editor (UTF-8, cp1252 and Latin-1 encodings are detected).
- **Select all**: `Ctrl+A` (`Cmd+A` on macOS) now works in the editor.

**Graphics**
- wxMaxima commands are converted automatically: `wxdraw2d`, `wxdraw3d`, `wxdraw`, `wxplot2d`, `wxplot3d`, `wximplicit_plot`, `wxcontour_plot`.
- Support for `implicit_plot` and `contour_plot`, and for `draw` with several scenes.

**PDF / LaTeX output**
- **Colored labels**: *Command* in blue, *Result* in dark red, *Output* in green.
- **Output of `print`, `printf`, `disp`, `display`, `for`, `while`…** is now captured and shown in a dedicated *Output* block (previously lost). The returned value is no longer repeated as a *Result*.
- **Maxima messages** (e.g. errors) are displayed in the *Output* block.
- **Function definitions** (`define`, `:=`) are shown as plain text, without the trailing `;`, and with normal spacing.
- **Long lists** are split into lines of 10 complete elements. This fixes a LaTeX compilation error on elements such as `\frac{5\pi}{6}` produced by Maxima.
- Commands containing backslashes or quotes are displayed correctly.

**Platforms and languages**
- Linux and Windows versions, each available in **French** and **English**.
- On Windows, `maxima.bat` is used and paths are passed to Maxima with `/`.

### Requirements
- Maxima, gnuplot (for graphics) and a LaTeX distribution providing `pdflatex`.
- Their paths can be given in the **Configure** window if they are not in the `PATH`. TeX Live and MiKTeX normally add themselves to the `PATH` during installation.
- HTML export only: `make4ht` (TeX4ht). It needs to find `latex`, `tex4ht` and `t4ht`, which a standard TeX Live or MiKTeX installation provides.

### Known limitations
- No macOS version is provided for the moment.
- Animation commands (e.g. `wxanimate_draw`, `with_slider_draw`) are not supported, since the output is a PDF/LaTeX file.
- `%o1`, `%i1`, `%th(n)` are not supported; use `%` for the previous result.
- A `for … do wxplot2d(…)` loop keeps only one image per command.

---

## Français

### Version 5.0 — nouveautés

**Assistants graphiques**
- Quatre nouveaux boutons au-dessus de l'éditeur : **Courbe 2D**, **Courbe 2D paramétrique**, **Surface 3D** et **Courbe 3D**.
- Chaque bouton ouvre un formulaire. Le code Maxima (`draw2d` ou `draw3d`) est reconstruit en direct à chaque modification, et le bouton **Insérer** le place dans l'éditeur à la position du curseur.
- Les champs obligatoires sont marqués d'un `*`. Le code n'est proposé que si le formulaire est valide (valeurs obligatoires renseignées, valeurs couplées données ensemble, entiers là où il le faut).
- Les options comprennent le titre, le cadre, la couleur et l'épaisseur de la courbe, le nombre de points, le quadrillage et les axes. L'assistant de surface 3D ajoute la coloration selon la hauteur et les angles de vue.

**Export HTML**
- Trois nouveaux boutons : **Générer HTML**, **Visualiser HTML** et **Exporter dossier (HTML + Images)...**. Les deux derniers sont désactivés tant que le HTML n'a pas été généré.
- La conversion utilise `make4ht` (TeX4ht) sur une copie dédiée du fichier LaTeX. La génération PDF/LaTeX existante n'est pas modifiée.
- Les formules sont affichées avec MathJax 4, avec coupure automatique des longues formules. Les graphiques Maxima et les caractères accentués sont pris en charge.
- L'export HTML a son propre dossier d'export, choisi par l'utilisateur (nom proposé : `export_html`).
- Une connexion Internet est nécessaire pour afficher les formules, MathJax étant chargé depuis un CDN.

**Export `.mac`**
- Nouveau bouton **Exporter .mac** : enregistre le contenu de l'éditeur dans un fichier `.mac`, avec le nom et le dossier de votre choix.

**Configuration**
- La fenêtre **Configurer** accepte aussi la commande ou le chemin de `make4ht`. Ce champ est facultatif : la génération du PDF fonctionne sans lui, et l'absence de `make4ht` n'affecte que l'export HTML.
- Les anciens fichiers de configuration restent compatibles.

**Interface**
- Les boutons sont organisés en grille de trois lignes et trois colonnes, aux colonnes alignées.

**Corrections de bugs**
- Une fonction définie par l'utilisateur qui trace un graphique (par exemple une fonction appelant `wxplot2d`) produit maintenant son image dans le document.
- Les définitions de fonctions (`:=` et `define`) ne sont plus prises pour des commandes de tracé.

### Version 4.0 — nouveautés depuis la 3.0
- Nouveau bouton **Configurer** : les chemins de Maxima et de `pdflatex` se règlent dans une boîte de dialogue et sont enregistrés dans un fichier de configuration. Il n'est plus nécessaire de les ajouter au `PATH`.

### Version 3.0 — nouveautés depuis la 2.0

**Saisie Maxima**
- **Résultat précédent `%`** : `%` désigne désormais le résultat de la commande précédente (par ex. `(x+1)^2;` puis `expand(%);`). Les constantes `%pi`, `%e`, `%i` et les chaînes contenant `%` ne sont pas modifiées.
- **Commandes sur plusieurs lignes** : une commande peut s'étendre sur plusieurs lignes ; elle se termine au premier `;` ou `$` situé hors d'une chaîne ou d'un commentaire. Plusieurs commandes sur la même ligne sont aussi acceptées.
- **Commentaires** : les commentaires `/* ... */` (y compris imbriqués ou sur plusieurs lignes) sont ignorés. Les lignes commençant par `*`, `%%` ou `#` sont aussi des commentaires.
- **Terminateur `$`** : les commandes terminées par `$` sont acceptées. L'option `AFFICHER_RESULTAT_DOLLAR` indique si leur résultat est affiché.
- **Import de fichiers `.mac`** : nouveau bouton **Importer .mac** qui charge un fichier Maxima dans l'éditeur (encodages UTF-8, cp1252 et Latin-1 détectés).
- **Tout sélectionner** : `Ctrl+A` (`Cmd+A` sous macOS) fonctionne dans l'éditeur.

**Graphiques**
- Les commandes wxMaxima sont converties automatiquement : `wxdraw2d`, `wxdraw3d`, `wxdraw`, `wxplot2d`, `wxplot3d`, `wximplicit_plot`, `wxcontour_plot`.
- Prise en charge de `implicit_plot`, `contour_plot` et de `draw` avec plusieurs scènes.

**Sortie PDF / LaTeX**
- **Libellés en couleur** : *Commande* en bleu, *Résultat* en rouge sombre, *Affichage* en vert.
- **Sortie de `print`, `printf`, `disp`, `display`, `for`, `while`…** : elle est maintenant récupérée et affichée dans un bloc *Affichage* (elle était perdue auparavant). La valeur retournée n'est plus répétée comme *Résultat*.
- **Messages de Maxima** (erreurs, par exemple) : affichés dans le bloc *Affichage*.
- **Définitions de fonctions** (`define`, `:=`) : affichées en texte brut, sans le `;` final, avec un espacement normal.
- **Longues listes** : découpées en lignes de 10 éléments complets. Cela corrige une erreur de compilation LaTeX sur des éléments comme `\frac{5\pi}{6}` produits par Maxima.
- Les commandes contenant des barres obliques inverses ou des guillemets s'affichent correctement.

**Plateformes et langues**
- Versions Linux et Windows, chacune disponible en **français** et en **anglais**.
- Sous Windows, `maxima.bat` est utilisé et les chemins transmis à Maxima utilisent `/`.

### Prérequis
- Maxima, gnuplot (pour les graphiques) et une distribution LaTeX fournissant `pdflatex`.
- Leurs chemins peuvent être donnés dans la fenêtre **Configurer** s'ils ne sont pas dans le `PATH`. TeX Live et MiKTeX s'ajoutent normalement au `PATH` lors de l'installation.
- Export HTML uniquement : `make4ht` (TeX4ht). Il doit pouvoir trouver `latex`, `tex4ht` et `t4ht`, que fournit une installation standard de TeX Live ou de MiKTeX.

### Limitations connues
- Aucune version macOS n'est fournie pour le moment.
- Les commandes d'animation (par ex. `wxanimate_draw`, `with_slider_draw`) ne sont pas prises en charge, la sortie étant un fichier PDF/LaTeX.
- `%o1`, `%i1`, `%th(n)` ne sont pas pris en charge ; utilisez `%` pour le résultat précédent.
- Une boucle `for … do wxplot2d(…)` ne conserve qu'une image par commande.
