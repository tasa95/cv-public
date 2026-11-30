# CV — Thierry Allard Saint Albin

CV en ligne : **https://tasa95.github.io/cv-public/**

## Structure

```
commun/
  style.tex              style partagé FR/EN (packages, couleurs, polices, macros)
  logo.png
fr/  (et en/, même structure)
  cv.tex                 assembleur : ne contient que des \input
  Makefile               make → cv.pdf
  sections/
    libelles.tex         langue (babel) et libellés utilisés par le style
    contact.tex  competences.tex  langues.tex          barre latérale, page 1
    accroche.tex  chiffres.tex                          en-tête, page 1
    formation.tex  passions.tex                         barre latérale, page 2
    experiences/         résumé des expériences (pages 1-2)
      guerbet.tex  eridanis.tex  anterieures.tex
    detail/              CV détaillé (pages 3-14), un fichier par employeur
      guerbet.tex  eridanis.tex  orange.tex  consort-nt.tex
      cgi-banque-de-france.tex  fitness-capitaldata.tex
site/
  build.py               génère le site à partir des .tex
  template.html          gabarit HTML/CSS du site
docs/                    site généré, servi par GitHub Pages
```

Pour modifier une expérience, il suffit d'éditer le fichier concerné dans
`sections/`, en FR et en EN.

## Dépendances (Fedora)

```sh
sudo dnf install texlive-luatex texlive-luaotfload texlive-fontspec texlive-babel \
  texlive-babel-french texlive-babel-english texlive-xcolor texlive-enumitem \
  texlive-geometry texlive-hyperref texlive-graphics google-roboto-fonts
```

## Mettre à jour le CV

```sh
# 1. (optionnel) compiler les PDF — ils seront proposés au téléchargement sur le site
make -C fr && make -C en

# 2. régénérer le site
python3 site/build.py

# 3. publier
git add -A && git commit -m "Mise à jour du CV" && git push
```

## GitHub Pages

*Settings → Pages → Build and deployment* : **Deploy from a branch**, branche `main`, dossier `/docs`.
