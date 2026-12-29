import sys
a, b = ([l.split() for l in open(p)] for p in sys.argv[1:3])
bad = [(x, y) for x, y in zip(a, b) if x[:2] != y[:2] or x[-1] != y[-1] or any(abs(float(p) - float(q)) > 2e-5 for p, q in zip(x, y))]
print('satır', len(a), len(b), 'fark', len(bad), bad[:2])
sys.exit(bool(bad) or len(a) != len(b))
