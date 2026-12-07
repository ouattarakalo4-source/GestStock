# Design GestStock

| Dossier / fichier | Contenu |
|---|---|
| `PRODUCT.md` | Contexte produit : publics, règles métier, principes, accessibilité |
| `DESIGN.md` | Système de design **retenu (v3)** : couleurs, typographie, espacements, signature |
| `v3-bleu-nuit/` | **Version retenue** : Premium Business Dark, bleu nuit + émeraude, Manrope + Inter |
| `v3-bleu-nuit/canevas/` | 35 planches (`.dc.html`) + `canvas.json` du canevas Claude Design |
| `v3-bleu-nuit/export-figma-svg/` | Les 35 planches en SVG, numérotées par section, à glisser dans un fichier Figma ouvert |
| `v3-bleu-nuit/GestStock-v3-toutes-les-planches.svg` | Toutes les planches en un seul SVG |
| `v3-bleu-nuit/prototype/` | Prototype cliquable avec transitions (ouvrir `index.html` dans un navigateur) |
| `v3-bleu-nuit/direction.md` | Contrat de direction (thèse, signature, risques) |
| `v3-bleu-nuit/generateurs/` | Scripts Python qui produisent les planches |
| `v2-orange/` | Proposition précédente (accent orange), conservée pour référence |
| `assets/logo-geststock.png` | Logo |

## Liens

- Canevas v3 : https://claude.ai/artifact/4Sbn1DGnCpc1gjeexSsaER
- Prototype cliquable : https://claude.ai/artifact/Pxe4Rwpz3pVBZHWxk4dCLU
- Fichier Figma « GestStock » : import SVG de la v3 (calques fixes, sans composants)

## Régénérer les planches v3

```bash
cd design/v3-bleu-nuit/generateurs
python3 gen.py      # écrit les .dc.html dans ../canevas
python3 layout3.py  # écrit ../canevas/canvas.json
python3 proto.py    # écrit ../prototype/index.html
```

## Organisation des planches

1. Fondations · 2. Composants · 3. Authentification · 4. Tableau de bord · 5. Point de vente ·
6. Inventaire · 7. Ventes · 8. Synchronisation · 9. Plus et réglages · 10. Prototypes
