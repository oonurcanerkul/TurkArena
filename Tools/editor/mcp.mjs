// Acik Unreal editorunun yerel MCP sunucusuna istek yollar (yalnizca 127.0.0.1).
// node mcp.mjs toolsets | describe <Toolset...> | schema <Toolset.Tool...> | call <Toolset|-> <Tool> [args.json|satir ici json]
import fs from 'node:fs';
const url = 'http://127.0.0.1:8000/mcp';
const head = { 'Content-Type': 'application/json', Accept: 'application/json, text/event-stream' };
let id = 0;
async function rpc(method, params, notify) {
  const body = notify ? { jsonrpc: '2.0', method, params } : { jsonrpc: '2.0', id: ++id, method, params };
  const res = await fetch(url, { method: 'POST', headers: head, body: JSON.stringify(body), signal: AbortSignal.timeout(560000) });
  const sid = res.headers.get('mcp-session-id');
  if (sid) head['Mcp-Session-Id'] = sid;
  const text = await res.text();
  if (notify || !text) return null;
  const line = text.trimStart().startsWith('{') ? text : text.split(/\r?\n/).filter(l => l.startsWith('data:')).map(l => l.slice(5)).join('');
  const out = JSON.parse(line);
  if (out.error) throw new Error(JSON.stringify(out.error));
  return out.result;
}
async function tool(name, args) {
  const r = await rpc('tools/call', { name, arguments: args });
  return (r.content || []).map(c => c.type === 'text' ? c.text : `[${c.type} ${c.mimeType || ''} ${(c.data || '').length}]`).join('\n') + (r.isError ? '\nHATA' : '');
}
const [cmd, ...rest] = process.argv.slice(2);
await rpc('initialize', { protocolVersion: '2025-06-18', capabilities: {}, clientInfo: { name: 'claude-code', version: '1.0' } });
await rpc('notifications/initialized', {}, true);
if (cmd === 'toolsets') console.log(await tool('list_toolsets', {}));
else if (cmd === 'describe') console.log(await tool('describe_toolsets', { toolset_names: rest }));
else if (cmd === 'schema') console.log(await tool('describe_tools', { tool_names: rest }));
else if (cmd === 'call') {
  const [set, name, raw] = rest;
  const args = !raw ? {} : JSON.parse(fs.existsSync(raw) ? fs.readFileSync(raw, 'utf8') : raw);
  const body = { tool_name: name, arguments: args };
  if (set !== '-') body.toolset_name = set;
  console.log(await tool('call_tool', body));
}
