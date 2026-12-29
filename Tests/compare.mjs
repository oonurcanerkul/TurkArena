// compare.py ile aynı denetim; Windows'ta Python gerekmesin diye node ile.
import { readFileSync } from "node:fs";
const [a, b] = process.argv.slice(2).map(file => readFileSync(file, "utf8").trim().split(/\r?\n/).map(line => line.split(/\s+/)));
const same = (x, y) => y && x[0] === y[0] && x[1] === y[1] && x.at(-1) === y.at(-1) && x.every((v, i) => !(Math.abs(Number(v) - Number(y[i])) > 2e-5));
const bad = a.filter((x, i) => !same(x, b[i]));
console.log("satir", a.length, b.length, "fark", bad.length, bad.slice(0, 2).join(" | "));
process.exit(bad.length || a.length !== b.length ? 1 : 0);