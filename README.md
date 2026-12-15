# multi in AltairZ80: daugiazode aritmetika Intel 8080 procesoriui

* **Architektura:** Intel 8080, emuliuojama SIMH AltairZ80.
* **Algoritmas:** *multi*, t. y. *multiple-precision arithmetic*: daugiazode aritmetika.

## 1. Ka daro programa

8080 aritmetikos komandos dirba tik su 8 bitu baitais, o daugybos komandos neturi visai (Intel, 1975). 
Programa atlieka sudeti, atimti ir daugyba su N baitu skaiciais be zenklo
Didelis skaicius laikomas baitu masyvu, t. y. skaiciumi pagrindu b = 256, ir apdorojamas skaiciumi po skaiciaus, kaip rasant stulpeliu.

Igyvendinti Knuth'o (1997, 4.3.1 skyrius) klasikiniai algoritmai:

| Algoritmas  | Paprograma | Rezultatas                                 | 

| A - sudetis | `MPADD`    | SUM = U + V, N+1 baitas 			|
| S - atimtis | `MPSUB`    | DIFF = U - V, N baitu, ir paskolos pozymis |
| M - daugyba | `MPMUL`    | PROD = U * V, 2N baitu 			|

A ir S": Einama nuo jauniausio baito. Komandos `ADC`/`SBB` pacios
prideda arba atima ankstesnio baito pernasa (CY velivele). Indekso ir
skaitiklio keitimui naudojamos `INR`/`DCR`, kurios CY nekeicia, todel
pernasa islieka tarp iteraciju be papildomu komandu.
M Mokykline daugyba stulpeliu: kiekvienam V[j] ir U[i]
`t = U[i]*V[j] + PROD[i+j] + k`, `PROD[i+j] <- t mod 256`, `k <- t div 256`.
Kadangi t <= 255*255 + 255 + 255 = 65535, jis visada telpa i 16 bitu registru pora. 
Baitu sandauga U[i]*V[j] skaiciuoja paprograme `MUL8` algoritmu "pastumk ir pridek". Jei V[j] = 0, vidinis ciklas praleidziamas (Knuth'o zingsnis).
Atminties puslapiai: Kiekvienas masyvas laikomas atskirame 256 baitu puslapyje, todel registre H laikomas puslapis, o L - indeksas. Vienu indeksu L pasiekiami visi masyvai, keiciant tik H.

## 2. Failai

| Failas 		| Paskirtis |

| `src/multi.asm` 	| programa 8080 asembleriu, su komentaru kiekvienai eilutei 				 |
| `tools/asm8080.py` 	| minimalus 8080 asembleris: is `multi.asm` sukuria listinga ir SIMH kodo faila 	 |
| `sim/multi-code.sim` 	| sugeneruotas masininis kodas kaip SIMH `deposit` komandos 				 |
| `build/multi.lst` 	| listingas: adresas, masininis kodas (hex), saltinio eilute 				 |
| `tools/run.py` 	| sugeneruoja SIMH scenariju su ivestimis, paleidzia emuliatoriu ir patikrina rezultatus |
| `Makefile` 		| `make`, `make run`, `make test`, `make time`, `make clean` 				 |
| `docs/make-test.png` 	| `make test` rezultato ekrano nuotrauka 						 |
| `build/` 		| sugeneruoti failai (`run.sim`, `output.txt`, `multi.lst`); i Git neikeliami 		 |

## 3. Reikalavimai

Ubuntu 22.04 / 24.04 LTS, Debian arba Linux Mint;
SIMH emuliatorius, `make` ir Python 3.

Paketas `simh` idiegia programa `altairz80`. Kita emuliatoriaus faila galima nurodyti kintamuoju `SIMH`, pvz. `SIMH=~/simh/BIN/altairz80 make test`.

## 4. Paleidimas

```sh
make	# surenka: build/multi.lst ir sim/multi-code.sim
make run U=123456789ABCDEF0 V=FEDCBA9876543210
make test	# 7 kontroliniai pavyzdziai, tarp ju 127 baitu skaiciai
```

`tools/run.py U V` atlieka siuos zingsnius:
1. N = ilgesniojo skaiciaus ilgis baitais;
2. Sukuria `build/run.sim`: `set cpu 8080`, programos kodas, ivestys, sustojimo taskas ties `HLT` (`break 010C`), `go 0100`, rezultatu perziura (`examine`), `quit`;
3. Paleidzia `altairz80 build/run.sim`, isvesti iraso i `build/output.txt`;
4. Is isvesties nuskaito SUM, DIFF, paskola ir PROD ir palygina juos su Python apskaiciuotomis reiksmemis. Atspausdina `TEISINGA` arba `KLAIDA`.

Rankiniu budu (interaktyviai), pvz. su N = 2, U = 1234, V = 5678:

## 5. Ivesties ir isvesties formatas

Duomenys perduodami per emuliatoriaus atminti. Visi skaiciai saugomi "little-endian" tvarka: jauniausias baitas pirmas.

| Adresas (hex) | Pavadinimas | Turinys |

| 0200 		|      N 	| skaiciu ilgis baitais, 1..127 (ivestis) |
| 0201-0204 	|  J, I, K, VJ  | daugybos darbiniai kintamieji |
| 0300-037E 	|      U 	| pirmasis skaicius, N baitu (ivestis) |
| 0400-047E 	|      V 	| antrasis skaicius, N baitu (ivestis) |
| 0500-057F 	|      SUM 	| U + V, N+1 baitas (isvestis) |
| 0600-067E 	|      DIFF 	| U - V mod 256^N, N baitu (isvestis) |
| 0600+N | - 	| paskola: 1, jei U < V (isvestis) |
| 0700-07FD 	|      PROD 	| U * V, 2N baitu (isvestis) |
| 0100-01D0 	| 	- 	| programos kodas (209 baitai) |
| 08FF zemyn 	| 	- 	| deklas |

Pavyzdys: N = 2, U = 1234h, V = 5678h:
SUM = `AC 68 00` (68AC), DIFF = `BC BB 01` (BBBC, paskola 1, nes U < V),
PROD = `60 00 26 06` (06260060).

`build/output.txt` yra paprastas tekstas, tad specialiu perziuros irankiu nereikia.

Visu testu rezultatas (`make test`):

## 6. Efektyvumas

Taktu (T busenu) skaicius suskaiciuotas pagal Intel (1975) komandu lenteles visoms trims operacijoms kartu:

| N (baitai) | Bitai | Taktai | Laikas 2 MHz Altair'e |

| 	1 	| 8 		| ~ 1 200    | ~ 0,6 ms |
| 	4 	| 32 		| ~ 11 300   | ~ 5,6 ms |
| 	8 	| 64 		| ~ 42 600   | ~ 21 ms  |
| 	16 	| 128 		| ~ 158 000  | ~ 79 ms  |
| 	127 	| 1016 	all FF	| 11 018 380 | ~ 5,5 s  |

Sudetis ir atimtis uztrunka O(N), apie 60 taktu baitui. 
Daugyba uztrunka O(N^2), apie 600-680 taktu kiekvienai baitu porai, todel laika beveik vien lemia daugyba. 
Daugiausia laiko suvartoja `MUL8` (8 iteracijos su `DAD`, `ADD`, `JNC`).

**Kvadratu lentele.** Baitu daugyba `MUL8` butu galima pakeisti lentele ( a*b = floor((a+b)^2/4) - floor((a-b)^2/)). Tam reiketu 1 KB atminties, bet daugyba pagreitetu keleta kartu.
**`MUL8` isvyniojimas** (8 ciklo kopijos be skaitiklio) sutaupytume apie 15 % daugybos laiko, bet kodas padidetu keliasdesimt baitu.
**Kintamieji registruose.** i, j, k laikomi atmintyje (`LDA`/`STA`) uztrunka po 13 taktu), nes 8080 registru neuztenka. Juos laikant dekle (`PUSH`/`POP`) programa butu siek tiek greitesne, bet zymiai painesne.
**Karacubos algoritmas** apsimoketu tik labai dideliems N ir smarkiai padidintu koda (Knuth, 1997).
**Vykdymo laikas emuliatoriuje.** Matavimas su didziausiais skaiciais.

**Rezultatas.** `make time` su didziausiais skaiciais (N = 127 baitai, visi FF): **0,03 s** realaus laiko (0,01 s user + 0,01 s system), iskaitant Python ir SIMH paleidima.

Testavimo aplinka:
Procesorius: AMD Ryzen 7 9800X3D 8-Core Processor (8 branduoliai, x86_64)
Operacine sistema: Ubuntu, paleista per WSL (Windows)
Emuliatorius: SIMH AltairZ80 
Python 3.12.3

**Palyginimas.** Originaliame Altair 8800 (Intel 8080, 2 MHz) tas pats skaiciavimas (~ 11 mln. taktu) truktu apie 5,5 s, o emuliatoriuje 0,03 s, tai apie 180 kartu greiciau, net iskaitant emuliatoriaus paleidima.

SIMH siuolaikiniame kompiuteryje emuliuoja desimtis ar simtus milijonu 8080 komandu per sekunde. Todel 5,5 s originale trunkantis skaiciavimas emuliatoriuje turetu uztrukti desimtasias sekundes dalis. Apibenrinant tai 10x greiciau.

## 7. Saltiniai

Intel Corporation (1975) *Intel 8080 Microcomputer Systems User's
Manual*. Santa Clara: Intel Corporation. 
[ziureta 2026-12-13].
Prieiga: http://bitsavers.org/components/intel/MCS80/98-153B_Intel_8080_Microcomputer_Systems_Users_Manual_197509.pdf

Intel Corporation (1981) *8080/8085 Assembly Language Programming
Manual*. Santa Clara: Intel Corporation.
[ziureta 2026-12-13]. 
Prieiga: http://bitsavers.org/components/intel/MCS80/9800301D_8080_8085_Assembly_Language_Programming_Manual_May81.pdf

Knuth, D. E. (1997) *The Art of Computer Programming, Volume 2:
Seminumerical Algorithms*. 3rd edn. Reading, MA: Addison-Wesley,
4.3.1 sk. "The Classical Algorithms". Page 278.
[ziureta 2026-12-13].
Prieiga: https://seriouscomputerist.atariverse.com/media/pdf/book/Art%20of%20Computer%20Programming%20-%20Volume%202%20(Seminumerical%20Algorithms).pdf

Schorn, P. (2008) *AltairZ80 Simulator Usage*.
[ziureta 2026-12-14].
Prieiga: https://sources.debian.org/data/main/s/simh/3.8.1-6.1/DOCS/altairz80_doc.pdf

Wikipedia (2024a) *Arbitrary-precision arithmetic*.
[ziureta 2026-12-14].
Prieiga: https://en.wikipedia.org/wiki/Arbitrary-precision_arithmetic

Wikipedia (2024b) *Intel 8080*.
[ziureta 2026-12-14].
Prieiga: https://en.wikipedia.org/wiki/Intel_8080 

University of Wolverhampton (2022) *Harvard referencing (Cite them right): the basics*. 2nd edn.
[ziureta 2026-12-15].
Prieiga: https://xerte.nottingham.ac.uk/USER-FILES/50158-zalzps-site/media/Citation/LS134-Harvard-Quick-Guide.pdf

Anthropic (2026) *Claude* (Claude Opus 5.5). 
[ziureta 2026-12-13 iki 2026-12-14].
Prieiga: https://claude.ai 
Klausimai: 
1. "Ekrano nuotraukos su SSH ir git push klaidomis "
2. "Okey kaip sukompiliuoti rankiniu budu failus per ubuntu ?"
3. „Kaip per ubuntu prideti nuotrauka jei ji yra scrennshotuose ???“
4. "Gali padeti su MakeFile nesuprantu, kodel nepasileidzia testukai ????"
