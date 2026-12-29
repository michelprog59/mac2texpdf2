# mac2texpdf : nouveautés de la version 6 par rapport à la version 5
**Version en cours de développement**, encore en test. Seule la version pour Linux est disponible lors des tests. Elle s'appelle mac2texpdf6.py (version python non compilée)

Ce document décrit les changements entre `mac2texpdf5.py` (version 5 originale) et `mac2texpdf6.py` (version de test actuelle). 

## Résumé

| Version | Principales évolutions |
|---|---|
| 6.0 | Messages d'erreur Maxima détaillés, délais maximaux, graphiques manquants signalés, erreurs de calcul lisibles, nettoyage des dossiers temporaires |
| 6.0 | Case à cocher « Sans titres « Calcul N » » ; espace corrigé sous le titre du document |
| 6.0 | Deux cases indépendantes : « Sans n° » et « Sans intitulés » |

## Version 6 : robustesse

- **Erreurs de Maxima détaillées.** Quand Maxima échoue, la fenêtre d'erreur affiche les 8 dernières lignes de sa sortie (erreur de syntaxe, fonction inconnue, etc.). La sortie était jetée dans la version 5.
- **Délais maximaux.** Maxima est limité à 120 s (`DELAI_MAXIMA`) et `pdflatex` à 180 s (`DELAI_LATEX`). Ces constantes se modifient en haut du fichier, près de `HTML_BASE`. Un dépassement affiche un message au lieu de laisser l'interface bloquée. Un test avec `while true do 1;` a confirmé qu'aucun processus ne reste actif après le délai.
- **Graphique non généré.** Si l'image d'un `draw` ou d'un `plot` n'existe pas, le PDF affiche « Graphique non généré (voir la commande). » au lieu de faire échouer LaTeX sur un fichier absent.
- **Commande en erreur.** Le PDF affiche « Erreur Maxima : commande non évaluée. » en rouge, au lieu de `MATH_ERR` écrit en mode mathématique.
- **Dossiers temporaires.** L'ancien dossier est supprimé quand on régénère le PDF ou le HTML, et tous les dossiers restants sont supprimés à la fermeture du programme.
- **Libellés.** Le titre de la fenêtre passe à « v6.0 » (puis 7.0 et 8.0), et le titre du document devient « Résultats Maxima » au lieu de « Résultats Maxima (Yamwi) ».

## Version 6 : titres « Calcul N »

- Ajout d'une case à cocher sur la ligne des options de rendu pour supprimer les titres « Calcul 1 », « Calcul 2 », etc.
- La ligne « Options de rendu » comporte désormais deux cases, décochées par défaut (évolution suite aux tests)  
| Case | Effet |
|---|---|
| Sans n° | Supprime les titres « Calcul N ». |
| Sans intitulés | Supprime les libellés « Commande : », « Résultat : » et « Affichage : ». |

- Correction de l'espace entre le titre encadré du document et la première commande lorsque les titres sont supprimés. Le saut vertical est ajouté après la fermeture du paragraphe du titre (`\par\vspace{3.25ex plus 1ex minus .2ex}`), avec la valeur qu'utilise LaTeX avant un `\subsection*`.

- Les commandes, les résultats, les sorties de `print` et les images sont toujours conservés.
- Les messages d'erreur restent affichés dans tous les cas.
- Les deux options s'appliquent au PDF et au HTML.
- Le texte « Largeur images (0.1-1.0) : » est raccourci en « Largeur images : » pour que les cases tiennent sur la ligne. La plage reste visible sur le curseur.

## Inchangé depuis la version 5

- Le découpage des commandes, la table des caractères non ASCII dans les listings et la conversion des `plot` et `draw`.
- La génération HTML par `make4ht` et l'appel à MathJax 4 par le CDN.
- Les assistants graphiques (courbe 2D, courbe 2D paramétrique, surface 3D, courbe 3D) et les boutons d'import et d'export `.mac`.

## Limites connues

- Le HTML ouvert dans le navigateur est supprimé à la fermeture du programme ; utiliser « Exporter dossier » pour le conserver.
