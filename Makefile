# Makefile : daugiazode aritmetikos programa Intel 8080 / SIMH AltairZ80
#   make : jis surenka programa(listingas ir SIMH kodas)
#   make run U=... V=... : padaro viena paleidima (U ir V yra siosioliktainiai)
#   make test : tai kontroliniai pavyzdžiai
#   make time : vykdymo laiko matavimas su 127 baitu skaiciais
#   make clean : istrina sugeneruotus failus

PYTHON ?= python3
U ?= 123456789ABCDEF0
V ?= FEDCBA9876543210
BIG := $(shell printf 'F%.0s' $$(seq 254))

.PHONY: all run test time clean

all: build/multi.lst

build/multi.lst sim/multi-code.sim: src/multi.asm tools/asm8080.py
	mkdir -p build
	$(PYTHON) tools/asm8080.py src/multi.asm build/multi.lst sim/multi-code.sim

run: all
	$(PYTHON) tools/run.py $(U) $(V)

test: all
	$(PYTHON) tools/run.py 0 0
	$(PYTHON) tools/run.py FF FF
	$(PYTHON) tools/run.py 1 2
	$(PYTHON) tools/run.py FFFF 1
	$(PYTHON) tools/run.py 123456789ABCDEF0 FEDCBA9876543210
	$(PYTHON) tools/run.py FEDCBA9876543210FEDCBA9876543210 123456789ABCDEF
	$(PYTHON) tools/run.py $(BIG) $(BIG)
	@echo "Visi testai praėjo."

time: all
	time $(PYTHON) tools/run.py $(BIG) $(BIG) > /dev/null

clean:
	rm -rf build

