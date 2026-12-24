"""PNP must be exactly 7% (nearest whole NPC) for every seed and crowd size."""
import ast, math, random
from pathlib import Path
tree = ast.parse((Path(__file__).parent / 'npc_logic_proof.py').read_text(encoding='utf-8'))
keep = [n for n in tree.body if (isinstance(n, ast.FunctionDef) and n.name == 'make_types') or (isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'PNP_SHARE')]
ns = {'random': random, 'math': math}; exec(compile(ast.Module(keep, []), 'npc', 'exec'), ns)
for n in (0, 1, 7, 50, 100, 200, 333):
    for seed in range(300):
        t = ns['make_types'](n, random.Random(seed)); assert len(t) == n; assert t.count('PNP') == math.floor(.07 * n + .5), (n, seed, t.count('PNP'))
print('PASS: PNP quota exact in 2100 runs')
