// Acik editorde Python calistirir: node kos.mjs <dosya.py> [en cok karakter]
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
const [file, limit] = process.argv.slice(2);
const here = path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1'));
const args = path.join(here, `_kos_${process.pid}.json`);
const text = fs.readFileSync(file, 'utf8').replace(/^\uFEFF/, '').replace(/[\u0080-\uffff]/g, c => '\\u' + c.charCodeAt(0).toString(16).padStart(4, '0'));
fs.writeFileSync(args, JSON.stringify({ script: { content: text, language: 'Python' } }));
let out = '';
try { out = execFileSync('node', [path.join(here, 'mcp.mjs'), 'call', 'editor_toolset.toolsets.python_scripting.PythonScriptingTools', 'execute_python', args], { encoding: 'utf8', maxBuffer: 1 << 26, timeout: 570000 }); }
catch (e) { out = 'HATA ' + (e.stdout || '') + (e.stderr || e.message); }
finally { fs.unlinkSync(args); }
const n = Number(limit || 3000);
console.log(out.length > n ? out.slice(0, n) + ` ...[${out.length}]` : out);
