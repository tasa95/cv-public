# CV — Thierry Allard Saint Albin

Développeur Full Stack · IoT. CV en ligne : **https://tasa95.github.io/cv-public/**

## Structure

| Chemin | Rôle |
|---|---|
| `fr/cv.tex`, `en/cv.tex` | Sources LaTeX du CV (FR / EN) — **seule source à modifier** |
| `site/build.py` | Génère le site statique à partir des `.tex` |
| `site/template.html` | Gabarit HTML/CSS du site |
| `docs/` | Site généré, servi par GitHub Pages |

## Mettre à jour le CV

```sh
# 1. (optionnel) compiler les PDF — ils seront proposés au téléchargement sur le site
(cd fr && lualatex cv.tex) && (cd en && lualatex cv.tex)

# 2. régénérer le site
python3 site/build.py

# 3. publier
git add -A && git commit -m "Mise à jour du CV" && git push
```

## GitHub Pages

*Settings → Pages → Build and deployment* : **Deploy from a branch**, branche `main`, dossier `/docs`.
