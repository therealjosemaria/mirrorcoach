// Local HTTPS stand-in for the public PT Plus site, used by
// scripts/replay_pt_plus_browser.py. Serves a built public bundle, runs its
// gateway Function and the Cloudflare Worker relay in-process, and forwards to
// a loopback Pi workout process. Each relayed request waits a simulated
// one-way delay in each direction. Development use only.
import fs from "node:fs";
import https from "node:https";
import path from "node:path";
import {pathToFileURL} from "node:url";

const [buildDir, relayPath, piPort, listenPort, certDir, oneWayMs, jitterMs, seedArg] = process.argv.slice(2);
const key = process.env.PT_PLUS_FORWARD_KEY;
const origin = `https://pt-plus.test:${listenPort}`;
const {gateway} = await import(pathToFileURL(path.join(buildDir, "api", "pt-plus-gateway.mjs")));
const worker = (await import(pathToFileURL(relayPath))).default;
const vercel = JSON.parse(fs.readFileSync(path.join(buildDir, "vercel.json"), "utf8"));
const types = {".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css",
  ".mp3": "audio/mpeg", ".json": "application/json"};
let seed = Number(seedArg || 1);
const random = () => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed / 2147483648; };
const gauss = () => Math.sqrt(-2 * Math.log(random() || 1e-9)) * Math.cos(2 * Math.PI * random());
const oneWay = () => Math.max(1, Number(oneWayMs) + Number(jitterMs) * gauss());
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
const gatewayEnv = {PT_PLUS_PUBLIC_ORIGIN: origin, PT_PLUS_GATEWAY_ORIGIN: "https://relay.pt-plus.test",
  PT_PLUS_FORWARD_KEY: key};
const workerEnv = {PT_PLUS_FORWARD_KEY: key, PT_PLUS_INTERNAL_ORIGIN: `http://127.0.0.1:${piPort}`,
  PT_PLUS_SERVICE: {fetch: request => fetch(request)}};

async function forward(url, {cache, ...options}) {
  await sleep(oneWay());
  const response = await worker.fetch(new Request(url, options), workerEnv);
  const bytes = new Uint8Array(await response.arrayBuffer());
  await sleep(oneWay());
  return new Response(bytes, {status: response.status, headers: response.headers});
}

function staticHeaders(pathname) {
  const headers = {};
  for (const rule of vercel.headers) {
    if (rule.source === "/(.*)" || rule.source === pathname) {
      for (const {key: name, value} of rule.headers) headers[name] = value;
    }
  }
  return headers;
}

const tls = {key: fs.readFileSync(path.join(certDir, "key.pem")), cert: fs.readFileSync(path.join(certDir, "cert.pem"))};
const server = https.createServer(tls, async (req, res) => {
  const url = new URL(req.url, origin);
  try {
    if (url.pathname.startsWith("/api/pt-plus/")) {
      const chunks = [];
      for await (const chunk of req) chunks.push(chunk);
      const headers = new Headers();
      for (const [name, value] of Object.entries(req.headers)) {
        if (!["host", "connection", "keep-alive"].includes(name)) headers.set(name, String(value));
      }
      headers.set("x-forwarded-for", req.socket.remoteAddress.replace(/^::ffff:/, ""));
      const request = new Request(url, {method: req.method, headers,
        body: req.method === "POST" ? Buffer.concat(chunks) : undefined});
      const response = await gateway(request, gatewayEnv, forward);
      const out = {};
      response.headers.forEach((value, name) => { if (name !== "set-cookie") out[name] = value; });
      const cookies = response.headers.getSetCookie();
      if (cookies.length) out["set-cookie"] = cookies;
      res.writeHead(response.status, out);
      res.end(Buffer.from(await response.arrayBuffer()));
      return;
    }
    const file = path.join(buildDir, path.normalize(url.pathname === "/" ? "index.html" : url.pathname.slice(1)));
    if (!file.startsWith(buildDir + path.sep) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) {
      res.writeHead(404, {"content-type": "text/plain"});
      res.end("not found");
      return;
    }
    res.writeHead(200, {...staticHeaders(url.pathname),
      "content-type": types[path.extname(file)] || "application/octet-stream"});
    res.end(fs.readFileSync(file));
  } catch (error) {
    res.writeHead(500, {"content-type": "text/plain"});
    res.end(String(error));
  }
});
server.listen(Number(listenPort), "127.0.0.1", () => console.log(JSON.stringify({origin})));
