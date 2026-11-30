# Entfernt den Akku-Block aus DeepSeeks Platine (Textebene, ohne pcbnew.Remove) und räumt verwaiste Leiterbahnen/Vias/Zonen auf.
import re, sys, json, collections
src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()
def top_blocks(kind):
    out = []
    for m in re.finditer(r'\n\t\(' + kind + r'\b', s):
        a = m.start(); depth = 0; i = a + 1
        while True:
            ch = s[i]
            if ch == '(': depth += 1
            elif ch == ')':
                depth -= 1
                if depth == 0: break
            elif ch == '"':
                i += 1
                while s[i] != '"':
                    i += 2 if s[i] == '\\' else 1
            i += 1
        out.append((a, i + 1))
    return out
DEL = set("BT1 J19 U9 U10 Q7 Q8 Q9 Q10 Q11 Q12 Q13 L8 R2 R3 R6 R7 TH1 SW2 C8".split())
fps = top_blocks('footprint')
pads_by_net = collections.Counter(); del_nets = set(); removed = []
for a, b in fps:
    blk = s[a:b]; ref = re.search(r'\(property "Reference" "([^"]*)"', blk).group(1)
    nets = re.findall(r'\(net "([^"]*)"\)', blk)
    if ref in DEL: del_nets.update(nets); removed.append(ref)
    else: pads_by_net.update(nets)
orphan = {n for n in del_nets if pads_by_net[n] <= 1 and n not in ('GND',)} | {'CHG_ACN'}
cut = [(a, b) for a, b in fps if re.search(r'\(property "Reference" "([^"]*)"', s[a:b]).group(1) in DEL]
nseg = 0
for kind in ('segment', 'via', 'arc', 'zone'):
    for a, b in top_blocks(kind):
        m = re.search(r'\(net "([^"]*)"\)', s[a:b])
        if m and m.group(1) in orphan: cut.append((a, b)); nseg += 1
cut.sort()
out = []; last = 0
for a, b in cut: out.append(s[last:a]); last = b
out.append(s[last:])
open(dst, 'w', encoding='utf-8').write(''.join(out))
print(json.dumps({"entfernt": sorted(removed), "verwaiste_netze": sorted(orphan), "bahnen_vias_zonen_entfernt": nseg}, ensure_ascii=False))
