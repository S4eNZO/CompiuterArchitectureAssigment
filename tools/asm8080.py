# asm8080.py minimalus dvieju perejimu Intel 8080 asembleris.

# Palaiko tik siai programai reikalingas komandas ir direktyvas (ORG, EQU, END).
# Sukuria: listinga: adresas, masininis koda (hex), saltinio eilute, SIMH komandu faila su deposit adresais (baitias) eilutems.
# Komandu kodai naudojami is Intel 8080 vadovo.

import re
import sys

REG = {'B': 0, 'C': 1, 'D': 2, 'E': 3, 'H': 4, 'L': 5, 'M': 6, 'A': 7}
RP = {'B': 0, 'D': 1, 'H': 2, 'SP': 3}
# komandos be operandu
IMPLIED = {'HLT': 0x76, 'RET': 0xC9, 'XCHG': 0xEB, 'RAL': 0x17}
# aritmetika/logika su registrais
ALU_R = {'ADD': 0x80, 'ADC': 0x88, 'SUB': 0x90, 'SBB': 0x98,
         'ANA': 0xA0, 'XRA': 0xA8, 'ORA': 0xB0, 'CMP': 0xB8}
ALU_I = {'ADI': 0xC6, 'ACI': 0xCE, 'SUI': 0xD6, 'CPI': 0xFE}
ADDR16 = {'LDA': 0x3A, 'STA': 0x32, 'JMP': 0xC3, 'JNZ': 0xC2, 'JZ': 0xCA,
          'JNC': 0xD2, 'JC': 0xDA, 'CALL': 0xCD, 'LHLD': 0x2A, 'SHLD': 0x22}
SIZE = {**{m: 1 for m in IMPLIED}, **{m: 1 for m in ALU_R}, **{m: 2 for m in ALU_I},
        **{m: 3 for m in ADDR16}, 'MOV': 1, 'MVI': 2, 'LXI': 3, 'INR': 1,
        'DCR': 1, 'INX': 1, 'DCX': 1, 'DAD': 1}

LINE = re.compile(r'^(?:(\w+):?)?\s*(?:(\w+)\s*([^;]*?))?\s*(;.*)?$')


def parse(src):
    out = []
    for n, raw in enumerate(src.splitlines(), 1):
        text = raw.rstrip('\n')
        code = text.split(';', 1)[0]
        if not code.strip():
            out.append((n, text, None, None, None))
            continue
        label = None
        if code[0] not in ' \t':                 # zyme prasideda pirmoje pozicijoje
            label, _, code = re.match(r'(\w+):?(\s*)(.*)', code).groups()
        parts = code.split(None, 1)
        mnem = parts[0].upper() if parts else None
        ops = parts[1].strip() if len(parts) > 1 else ''
        out.append((n, text, label, mnem, ops))
    return out


def evaluate(expr, sym):
    def num(tok):
        tok = tok.strip()
        if re.fullmatch(r'[0-9][0-9A-Fa-f]*[Hh]', tok):
            return int(tok[:-1], 16)
        if re.fullmatch(r'[0-9]+', tok):
            return int(tok)
        if tok.upper() in sym:
            return sym[tok.upper()]
        raise ValueError(f'nezinomas simbolis: {tok}')
    py = re.sub(r'[0-9][0-9A-Fa-f]*[Hh]\b|\b[A-Za-z_]\w*\b|\b[0-9]+\b',
                lambda m: str(num(m.group(0))), expr)
    return int(eval(py, {'__builtins__': {}}))


def assemble(lines):
    sym, pc = {}, 0
    for n, text, label, mnem, ops in lines:      # 1 perejimas zymiu adresas
        if mnem == 'EQU':
            sym[label.upper()] = evaluate(ops, sym)
            continue
        if label:
            sym[label.upper()] = pc
        if mnem == 'ORG':
            pc = evaluate(ops, sym)
        elif mnem in SIZE:
            pc += SIZE[mnem]
        elif mnem not in (None, 'END'):
            raise SystemExit(f'{n} eilute: nezinoma komanda {mnem}')
    result, pc = [], 0
    for n, text, label, mnem, ops in lines:      # 2 perejimas masininis kodas
        b = []
        if mnem == 'ORG':
            pc = evaluate(ops, sym)
        elif mnem in IMPLIED:
            b = [IMPLIED[mnem]]
        elif mnem in ALU_R:
            b = [ALU_R[mnem] | REG[ops.upper()]]
        elif mnem in ALU_I:
            b = [ALU_I[mnem], evaluate(ops, sym) & 0xFF]
        elif mnem in ADDR16:
            v = evaluate(ops, sym)
            b = [ADDR16[mnem], v & 0xFF, v >> 8]
        elif mnem == 'MOV':
            d, s = (x.strip().upper() for x in ops.split(','))
            b = [0x40 | REG[d] << 3 | REG[s]]
        elif mnem == 'MVI':
            d, v = ops.split(',', 1)
            b = [0x06 | REG[d.strip().upper()] << 3, evaluate(v, sym) & 0xFF]
        elif mnem == 'LXI':
            r, v = ops.split(',', 1)
            v = evaluate(v, sym)
            b = [0x01 | RP[r.strip().upper()] << 4, v & 0xFF, v >> 8]
        elif mnem in ('INR', 'DCR'):
            b = [(0x04 if mnem == 'INR' else 0x05) | REG[ops.upper()] << 3]
        elif mnem in ('INX', 'DCX', 'DAD'):
            base = {'INX': 0x03, 'DCX': 0x0B, 'DAD': 0x09}[mnem]
            b = [base | RP[ops.upper()] << 4]
        result.append((pc if b else None, b, text))
        pc += len(b)
    return result, sym


def main(src, lst, simf):
    lines = parse(open(src, encoding='utf-8').read())
    result, sym = assemble(lines)
    with open(lst, 'w', encoding='utf-8') as f:
        f.write(f'; Listingas, sugeneruotas is {src} (tools/asm8080.py)\n')
        f.write('; Adresas  masininis kodas  saltinio eilute\n')
        for addr, b, text in result:
            a = f'{addr:04X}' if addr is not None else '    '
            f.write(f'{a}  {" ".join(f"{x:02X}" for x in b):<9}  {text}\n')
    with open(simf, 'w', encoding='utf-8') as f:
        f.write(f'; SIMH komandos, irasancios {src} masinini koda i atminti\n')
        f.write('; (sugeneruota tools/asm8080.py; adresai ir baitai sesioliktainiai)\n')
        for addr, b, text in result:
            if b:
                f.write(f'; {text.split(";")[0].strip()}\n')
                for i, x in enumerate(b):
                    f.write(f'deposit {addr + i:04X} {x:02X}\n')
    print(f'iejimo taskas START={sym["START"]:04X}, DONE={sym["DONE"]:04X}, '
          f'kodo pabaiga={max(a + len(b) for a, b, _ in result if b):04X}')


if __name__ == '__main__':
    main(*sys.argv[1:4])
