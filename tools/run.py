"""run.py paleidzia daugiazodes aritmetikos programa SIMH AltairZ80 emuliatoriuje.

Naudojimas:  python3 tools/run.py U V
  U, V: sveikieji skaiciai be zenklo, sesioliktainiai, ilgis (iki 127 baitu = 254 hex skaitmenu), pvz: 123456789ABCDEF0 FEDCBA9876543210
Aplinkos kintamasis SIMH nurodo emuliatoriaus programą (numatytoji: altairz80).

Zingsniai:
  1. sugeneruoja build/run.sim: kodas is sim/multi-code.sim, ivestys, sustojimo taskas ties DONE, paleidimas, rezultatu perziura;
  2. paleidzia emuliatoriu, isvesti iraso i build/output.txt;
  3. is isvesties nuskaito rezultatus ir palygina juos su Python apskaiciuotomis reiksmemis.
"""
import os
import re
import subprocess
import sys

N_ADDR, U_PG, V_PG, S_PG, D_PG, P_PG = 0x0200, 0x03, 0x04, 0x05, 0x06, 0x07
START, DONE = 0x0100, 0x010C


def main(u_hex, v_hex):
    u, v = int(u_hex, 16), int(v_hex, 16)
    n = max(1, (max(u.bit_length(), v.bit_length()) + 7) // 8)
    if n > 127:
        sys.exit('Skaiciai per ilgi: daugiausia 127 baitai (254 hex skaitmenys).')

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    os.chdir(root)
    os.makedirs('build', exist_ok=True)
    lines = [f'; Sugeneruota tools/run.py: N={n}, U={u:X}, V={v:X}',
             'set cpu 8080'] # emuliuojame 8080
    lines += open('sim/multi-code.sim', encoding='utf-8').read().splitlines()
    lines.append('; Įvestys (little-endian: jauniausias baitas pirmas)')
    lines.append(f'deposit {N_ADDR:04X} {n:02X}')
    for pg, x in ((U_PG, u), (V_PG, v)):
        for i, b in enumerate(x.to_bytes(n, 'little')):
            lines.append(f'deposit {pg:02X}{i:02X} {b:02X}')
    lines += [f'break {DONE:04X}', # sustojame ties HLT
              f'go {START:04X}',
              f'examine {S_PG:02X}00-{S_PG:02X}{n:02X}',# SUM: N+1 baitas
              f'examine {D_PG:02X}00-{D_PG:02X}{n:02X}', # DIFF + paskola
              f'examine {P_PG:02X}00-{P_PG:02X}{2 * n - 1:02X}',  # PROD: 2N baitu
              'quit']
    with open('build/run.sim', 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')

    simh = os.environ.get('SIMH', 'altairz80')
    out = subprocess.run([simh, 'build/run.sim'], stdin=subprocess.DEVNULL,
                         capture_output=True, text=True).stdout
    with open('build/output.txt', 'w', encoding='utf-8') as f:
        f.write(out)

    # Isvesties eilutes ADRESAS: reiksme to atminties zemelapis
    mem = {}
    for line in out.splitlines():
        m = re.match(r'\s*([0-9A-Fa-f]+):\s*((?:[0-9A-Fa-f]+\s*)+)$', line)
        if m:
            addr = int(m.group(1), 16)
            for k, val in enumerate(m.group(2).split()):
                mem[addr + k] = int(val, 16)

    def number(pg, length):
        return int.from_bytes(bytes(mem[pg * 256 + i] for i in range(length)), 'little')

    print(f'N = {n} baitų')
    print(f'U = {u:X}')
    print(f'V = {v:X}')
    try:
        s, d, borrow, p = (number(S_PG, n + 1), number(D_PG, n),
                           mem[D_PG * 256 + n], number(P_PG, 2 * n))
    except KeyError:
        print('Nepavyko nuskaityti rezultatu is emuliatoriaus isvesties;')
        sys.exit(1)
    checks = [('U + V', s, u + v),
              ('U - V', d, (u - v) % 256 ** n),
              ('paskola', borrow, int(u < v)),
              ('U * V', p, u * v)]
    ok = True
    for name, got, want in checks:
        good = got == want
        ok &= good
        print(f'{name:8} = {got:X}  {"TEISINGA" if good else f"KLAIDA, tiketas: {want:X}"}')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
