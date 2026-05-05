PAPER = paper

.PHONY: all clean rebuild

all: $(PAPER).pdf

$(PAPER).pdf: $(PAPER).tex refs.bib figures/fig1_cipher.pdf figures/fig2_netsignal_distribution.pdf figures/fig3_cipher_morphemes.pdf
	pdflatex -interaction=nonstopmode $(PAPER).tex
	bibtex $(PAPER)
	pdflatex -interaction=nonstopmode $(PAPER).tex
	pdflatex -interaction=nonstopmode $(PAPER).tex

clean:
	rm -f $(PAPER).aux $(PAPER).bbl $(PAPER).blg $(PAPER).log $(PAPER).out $(PAPER).toc

rebuild: clean all
