# make : compile cv.pdf        make clean : supprime les fichiers temporaires
cv.pdf: cv.tex sections/*.tex sections/*/*.tex ../commun/style.tex ../commun/logo.png
	lualatex -interaction=nonstopmode -halt-on-error cv.tex

clean:
	rm -f cv.aux cv.log cv.out

.PHONY: clean
