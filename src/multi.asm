; multi.asm - daugiazode (didelio tikslumo) aritmetika Intel 8080 procesoriui (SIMH AltairZ80 emuliatorius)
; Ka daro programa: Atlieka sudeti, atimti ir daugyba su dideliais sveikaisiais
; skaiciais, kuriu ilgis yra N baitu (iki 1016 bitu).
; 8080 aritmetikos komandos dirba tik su 8 bitu baitais todel kiekvienas didelis skaicius laikomas baitu masyvu ir apdorojamas baitas po baito.
;
;   Igyvendinti D. Knutho klasikinis algoritmas:
;     A (sudetis):   W = U + V,      N+1 baitas
;     S (atimtis):   W = U - V,      N baitu + paskolos (borrow) baitas
;     M (daugyba):   W = U * V,      2N baitu
;
; Algoritmu esme:
;   A ir S: einama nuo jauniausio baito; 8080 komandos ADC/SBB automatiskai prideda/atima ankstesnio baito pernasa (CY),todel pernasa "keliauja" per visa skaiciu kaip rasant stulpeliu.
;   M: mokykline daugyba stulpeliu: kiekvienam daugiklio baitui V[j] ir kiekvienam dauginamojo baitui U[i] skaiciuojama t = U[i]*V[j] + W[i+j] + k;  W[i+j] <- t mod 256;  k <- t div 256. 8080 neturi daugybos komandos, todel baitu sandauga U[i]*V[j]
;           skaiciuojama paprograme MUL8 ("pastumk ir pridek").
;
; Igyvendinimo ypatumai: Kiekvienas masyvas laikomas atskirame 256 baitu atminties puslapyje, todel i-tojo elemento adresas = (puslapis, i): registre H laikomas puslapis, registre L - indeksas. Taip vienu indeksu L pasiekiami visi trys masyvai, keiciant tik H. MVI, INR, DCR nekeicia CY veliaveles, todel pernasa islieka tarp ciklo iteraciju be jokiu papildomu komandu. Skaiciai saugomi "little-endian": jauniausias baitas pirmas.
;
; Atminties isdestymas:
;   0200        N      skaiciu ilgis baitais
;   0201-0204   J, I, K, VJ daugybos kintamieji
;   0300-037E   U      pirmasis skaicius
;   0400-047E   V      antrasis skaicius
;   0500-057F   SUM    U + V ( N+1 baitas)
;   0600-067F   DIFF   U - V ( N baitu) ir paskola DIFF[N] (1, jei U < V; tada DIFF = U - V + 256^N)
;   0700-07FD   PROD   U * V ( 2N baitu)
;   08FF zemyn  deklas (CALL/RET grizimo adresai)
;
; Programa prasideda adresu 0100 ir baigiasi komanda HLT (zyme DONE).

N       EQU     0200H           ; skaiciu ilgis baitais
J       EQU     0201H           ; daugybos isorinio ciklo indeksas j
I       EQU     0202H           ; daugybos vidinio ciklo indeksas i
K       EQU     0203H           ; daugybos pernasa k
VJ      EQU     0204H           ; einamasis daugiklio baitas V[j]
UPG     EQU     03H             ; U puslapis
VPG     EQU     04H             ; V puslapis
SPG     EQU     05H             ; SUM puslapis
DPG     EQU     06H             ; DIFF puslapis
PPG     EQU     07H             ; PROD puslapis
STACK   EQU     0900H           ; deklo virsune

        ORG     0100H           ; programos pradzia

; Pagrindine programa
START:  LXI     SP,STACK        ; deklas reikalingas CALL/RET
        CALL    MPADD           ; SUM  = U + V
        CALL    MPSUB           ; DIFF = U - V
        CALL    MPMUL           ; PROD = U * V
DONE:   HLT                     ; pabaiga, rezultatai atmintyje

; MPADD: SUM = U + V (algoritmas A)
MPADD:  LDA     N               ; baitu skaicius
        MOV     B,A             ; B - ciklo skaitiklis
        MVI     L,0             ; pradedame nuo jauniausio baito
        XRA     A               ; pradine pernasa CY = 0
ADDLP:  MVI     H,UPG           ; rodome i U[i]
        MOV     A,M             ; A = U[i]
        MVI     H,VPG           ; rodome i V[i]
        ADC     M               ; A = U[i] + V[i] + pernasa
        MVI     H,SPG           ; rodome i SUM[i]
        MOV     M,A             ; issaugome baito suma
        INR     L               ; kitas baitas (CY islieka)
        DCR     B               ; liko vienu baitu maziau
        JNZ     ADDLP           ; kartojame N kartu
        MVI     A,0             ; A = 0, CY nepakinta
        RAL                     ; A = paskutine pernasa
        MOV     M,A             ; SUM[N] = paskutine pernasa
        RET                     ; grizimas

; MPSUB: DIFF = U - V (algoritmas S)
MPSUB:  LDA     N               ; baitu skaicius
        MOV     B,A             ; B - ciklo skaitiklis
        MVI     L,0             ; pradedame nuo jauniausio baito
        XRA     A               ; pradine paskola CY = 0
SUBLP:  MVI     H,UPG           ; rodome i U[i]
        MOV     A,M             ; A = U[i]
        MVI     H,VPG           ; rodome i V[i]
        SBB     M               ; A = U[i] - V[i] - paskola
        MVI     H,DPG           ; rodome i DIFF[i]
        MOV     M,A             ; issaugome baito skirtuma
        INR     L               ; kitas baitas (CY islieka)
        DCR     B               ; liko vienu baitu maziau
        JNZ     SUBLP           ; kartojame N kartu
        MVI     A,0             ; A = 0, CY nepakinta
        RAL                     ; A = galutine paskola
        MOV     M,A             ; DIFF[N] = 1, jei U < V
        RET                     ; grizimas

; MPMUL: PROD = U * V (algoritmas M)
MPMUL:  LDA     N               ; baitu skaicius
        ADD     A               ; sandaugos ilgis 2N
        MOV     B,A             ; valymo ciklo skaitiklis
        LXI     H,PPG*256       ; rodome i PROD[0]
        XRA     A               ; A = 0
CLRLP:  MOV     M,A             ; PROD isvalomas nuliais (M1)
        INX     H               ; kitas baitas
        DCR     B               ; liko maziau
        JNZ     CLRLP           ; kartojame 2N kartu
        STA     J               ; j = 0
MJLOOP: LDA     J               ; isorinis ciklas per V baitus
        MOV     L,A             ; L = j
        MVI     H,VPG           ; rodome i V[j]
        MOV     A,M             ; A = V[j]
        STA     VJ              ; issaugome vidiniam ciklui
        ORA     A               ; ar V[j] = 0?
        JZ      MJNEXT          ; jei 0, si eilute praleidziame (M2)
        XRA     A               ; A = 0
        STA     K               ; pernasa k = 0
        STA     I               ; i = 0
MILOOP: LDA     I               ; vidinis ciklas per U baitus
        MOV     L,A             ; L = i
        MVI     H,UPG           ; rodome i U[i]
        MOV     E,M             ; E = U[i]
        LDA     VJ              ; A = V[j]
        CALL    MUL8            ; HL = U[i] * V[j]
        LDA     K               ; pernasa is ankstesnio zingsnio
        MOV     E,A             ; DE = k
        MVI     D,0             ; (vyresnysis baitas 0)
        DAD     D               ; HL = U[i]*V[j] + k
        XCHG                    ; DE = t
        LDA     I               ; skaiciuojame i + j
        MOV     C,A             ; C = i
        LDA     J               ; A = j
        ADD     C               ; A = i + j
        MOV     L,A             ; L = i + j
        MVI     H,PPG           ; rodome i PROD[i+j]
        MOV     A,M             ; A = PROD[i+j]
        ADD     E               ; pridedame jaunesniji t baita
        MOV     M,A             ; PROD[i+j] = t mod 256 (M4)
        MOV     A,D             ; vyresnysis t baitas
        ACI     0               ; + pernasa is sudeties
        STA     K               ; nauja pernasa k
        LDA     I               ; A = i
        INR     A               ; A = i + 1
        STA     I               ; i = i + 1
        MOV     C,A             ; C = i
        LDA     N               ; A = N
        CMP     C               ; ar i < N?
        JNZ     MILOOP          ; taip - kartojame vidini cikla (M5)
        LDA     J               ; skaiciuojame j + N
        MOV     C,A             ; C = j
        LDA     N               ; A = N
        ADD     C               ; A = j + N
        MOV     L,A             ; L = j + N
        MVI     H,PPG           ; rodome i PROD[j+N]
        LDA     K               ; paskutine pernasa
        MOV     M,A             ; PROD[j+N] = k
MJNEXT: LDA     J               ; A = j
        INR     A               ; A = j + 1
        STA     J               ; j = j + 1
        MOV     C,A             ; C = j
        LDA     N               ; A = N
        CMP     C               ; ar j < N?
        JNZ     MJLOOP          ; taip - kartojame isorini cikla (M6)
        RET                     ; grizimas

; MUL8: HL = A * E (8 x 8 = 16 bitu), "pastumk ir pridek"
MUL8:   LXI     H,0             ; sandauga = 0
        MVI     D,0             ; DE = dauginamasis E
        MVI     B,8             ; 8 daugiklio bitai
M8LOOP: DAD     H               ; sandauga pastumiama i kaire
        ADD     A               ; vyriausias daugiklio bitas -> CY
        JNC     M8SKIP          ; bitas 0 - nepridedame
        DAD     D               ; bitas 1 - pridedame dauginamaji
M8SKIP: DCR     B               ; liko maziau bitu
        JNZ     M8LOOP          ; kartojame 8 kartus
        RET                     ; rezultatas HL

        END     START           ; programos pabaiga
