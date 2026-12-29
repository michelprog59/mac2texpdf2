English version below

# mac2texpdf : nouveautés de la version 6 par rapport à la version 5

**Dernière version de développement, décembre 2026**

  * `mac2texpdf6.py` : version française Linux
  * `mac2texpdf6_en.py` : version anglaise Linux
  * `mac2texpdf6-w.py` : version française Windows
  * `mac2texpdf6-w_en.py` : version anglaise Windows

Ce document décrit les changements entre `mac2texpdf5.py` (version 5 originale) et la version 6 (version de test actuelle, Linux et Windows).

## Résumé

| Version | Principales évolutions |
|---|---|
| 6.0 | Messages d'erreur Maxima détaillés, délais maximaux, graphiques manquants signalés, erreurs de calcul lisibles, nettoyage des dossiers temporaires, options « Sans n° » et « Sans intitulés » |

## Version 6 : robustesse

- **Erreurs de Maxima détaillées.** Quand Maxima échoue, la fenêtre d'erreur affiche les 8 dernières lignes de sa sortie (erreur de syntaxe, fonction inconnue, etc.). La sortie était jetée dans la version 5.
- **Délais maximaux.** Maxima est limité à 120 s (`DELAI_MAXIMA`), `pdflatex` à 180 s (`DELAI_LATEX`) et, dans les versions Windows, `make4ht` à 300 s (`DELAI_HTML`). Ces constantes se modifient en haut du fichier, près de `HTML_BASE`. Un dépassement affiche un message au lieu de laisser l'interface bloquée. Un test avec `while true do 1;` sous Linux a confirmé qu'aucun processus ne reste actif après le délai.
- **Windows : arrêt de tous les processus.** `maxima.bat` lance des processus fils que l'arrêt simple d'un programme ne supprimerait pas. Les versions Windows arrêtent donc l'arbre de processus complet (`taskkill /F /T`) quand un délai est dépassé.
- **Graphique non généré.** Si l'image d'un `draw` ou d'un `plot` n'existe pas, le PDF affiche « Graphique non généré (voir la commande). » au lieu de faire échouer LaTeX sur un fichier absent.
- **Commande en erreur.** Le PDF affiche « Erreur Maxima : commande non évaluée. » en rouge, au lieu de `MATH_ERR` écrit en mode mathématique.
- **Dossiers temporaires.** L'ancien dossier est supprimé quand on régénère le PDF ou le HTML, et tous les dossiers restants sont supprimés à la fermeture du programme.
- **Libellés.** Le titre de la fenêtre indique « v6.0 », et le titre du document devient « Résultats Maxima » au lieu de « Résultats Maxima (Yamwi) ».

## Version 6 : titres « Calcul N » et intitulés

La ligne « Options de rendu » comporte deux cases, décochées par défaut :

| Case | Effet |
|---|---|
| Sans n° | Supprime les titres « Calcul N ». |
| Sans intitulés | Supprime les libellés « Commande : », « Résultat : » et « Affichage : ». |

- Les commandes, les résultats, les sorties de `print` et les images sont toujours conservés.
- Les messages d'erreur restent affichés dans tous les cas.
- Les deux options s'appliquent au PDF et au HTML.
- L'espace entre le titre encadré du document et la première commande est corrigé lorsque les titres sont supprimés. Le saut vertical est ajouté après la fermeture du paragraphe du titre (`\par\vspace{3.25ex plus 1ex minus .2ex}`), avec la valeur qu'utilise LaTeX avant un `\subsection*`.
- Le texte « Largeur images (0.1-1.0) : » est raccourci en « Largeur images : » pour que les cases tiennent sur la ligne. La plage reste visible sur le curseur.

## Inchangé depuis la version 5

- Le découpage des commandes, la table des caractères non ASCII dans les listings et la conversion des `plot` et `draw`.
- La génération HTML par `make4ht` et l'appel à MathJax 4 par le CDN.
- Les assistants graphiques (courbe 2D, courbe 2D paramétrique, surface 3D, courbe 3D) et les boutons d'import et d'export `.mac`.

## Limites connues

- Le HTML ouvert dans le navigateur est supprimé à la fermeture du programme ; utiliser « Exporter dossier » pour le conserver.

---

# mac2texpdf: what's new in version 6 compared with version 5

**Latest development version, December 2026**

  * `mac2texpdf6.py`: French Linux version
  * `mac2texpdf6_en.py`: English Linux version
  * `mac2texpdf6-w.py`: French Windows version
  * `mac2texpdf6-w_en.py`: English Windows version

This document describes the changes between `mac2texpdf5.py` (original version 5) and version 6 (current test version, Linux and Windows).

## Summary

| Version | Main changes |
|---|---|
| 6.0 | Detailed Maxima error messages, maximum run times, missing graphics reported, readable calculation errors, temporary folders cleaned up, "No numbers" and "No labels" options |

## Version 6: robustness

- **Detailed Maxima errors.** When Maxima fails, the error window shows the last 8 lines of its output (syntax error, unknown function, etc.). Version 5 discarded that output.
- **Maximum run times.** Maxima is limited to 120 s (`DELAI_MAXIMA`), `pdflatex` to 180 s (`DELAI_LATEX`) and, in the Windows versions, `make4ht` to 300 s (`DELAI_HTML`). These constants can be changed at the top of the file, near `HTML_BASE`. When a limit is exceeded, a message is shown instead of leaving the interface frozen. A test with `while true do 1;` on Linux confirmed that no process remains active after the time limit.
- **Windows: all processes are stopped.** `maxima.bat` starts child processes that simply stopping one program would not remove. The Windows versions therefore stop the whole process tree (`taskkill /F /T`) when a time limit is exceeded.
- **Graphic not generated.** If the image of a `draw` or `plot` does not exist, the PDF shows a "Graphic not generated (see the command)" message instead of making LaTeX fail on a missing file. In the French versions the message reads "Graphique non généré (voir la commande).".
- **Command in error.** The PDF shows a red "Maxima error: command not evaluated" message (French versions: "Erreur Maxima : commande non évaluée."), instead of `MATH_ERR` typeset in math mode.
- **Temporary folders.** The old folder is deleted when the PDF or HTML is regenerated, and all remaining folders are deleted when the program closes.
- **Labels.** The window title shows "v6.0", and the document title becomes "Maxima Results" ("Résultats Maxima" in the French versions) instead of "Résultats Maxima (Yamwi)".

## Version 6: "Calculation N" headings and labels

The "Rendering options" line ("Options de rendu" in the French versions) has two checkboxes, unchecked by default:

| Checkbox (English / French version) | Effect |
|---|---|
| No numbers / Sans n° | Removes the "Calculation N" headings ("Calcul N" in the French versions). |
| No labels / Sans intitulés | Removes the labels "Command:", "Result:" and "Output:" ("Commande :", "Résultat :" and "Affichage :" in the French versions). |

- Commands, results, `print` outputs and images are always kept.
- Error messages are always displayed.
- Both options apply to the PDF and to the HTML.
- The space between the boxed document title and the first command is corrected when the headings are removed. The vertical skip is added after the title paragraph is closed (`\par\vspace{3.25ex plus 1ex minus .2ex}`), using the value LaTeX applies before a `\subsection*`.
- The text "Largeur images (0.1-1.0) :" is shortened to "Largeur images :" ("Image width:" in the English versions) so that the checkboxes fit on the line. The range remains visible on the slider.

## Unchanged since version 5

- Command splitting, the table of non-ASCII characters in listings, and the conversion of `plot` and `draw`.
- HTML generation with `make4ht` and the MathJax 4 call through the CDN.
- The graphical assistants (2D curve, parametric 2D curve, 3D surface, 3D curve) and the `.mac` import and export buttons.

## Known limitations

- The HTML opened in the browser is deleted when the program closes; use "Export folder" ("Exporter dossier" in the French versions) to keep it.
