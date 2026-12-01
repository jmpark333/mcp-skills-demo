// Tasks 확장을 실제 와이어로 확인: 2026-07-28 클라이언트로 tools/call → tasks/get
import { StdioClientTransport } from "@modelcontextprotocol/client/stdio";

const PROTO = "2026-07-28";
const clientInfo = { name: "title-demo", version: "1.0.0" };
const clientCapabilities = {
  elicitation: {},
  extensions: { "io.modelcontextprotocol/tasks": {} },
};

const transport = new StdioClientTransport({
  command: "npx",
  args: ["-y", "@modelcontextprotocol/server-everything"],
});
await transport.start();

let nextId = 0;
const pending = new Map();
transport.onmessage = (msg) => {
  if (msg && msg.id !== undefined && pending.has(msg.id)) {
    const { resolve, reject } = pending.get(msg.id);
    pending.delete(msg.id);
    if (msg.error) reject(new Error(msg.error.message ?? JSON.stringify(msg.error)));
    else resolve(msg.result);
  }
};

function rpc(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = ++nextId;
    pending.set(id, { resolve, reject });
    transport.send({
      jsonrpc: "2.0",
      id,
      method,
      params: {
        ...params,
        _meta: {
          "io.modelcontextprotocol/protocolVersion": PROTO,
          "io.modelcontextprotocol/clientInfo": clientInfo,
          "io.modelcontextprotocol/clientCapabilities": clientCapabilities,
        },
      },
    });
  });
}

const discover = await rpc("server/discover", {});
console.log("discover keys:", Object.keys(discover ?? {}).join(", "));
console.log("protocol:", discover?.protocolVersion ?? discover?.supportedVersions ?? "-");

const call = await rpc("tools/call", {
  name: "simulate-research-query",
  arguments: { topic: "MCP skills and long-running tasks", ambiguous: false },
});
console.log("tools/call resultType:", call?.resultType, "taskId:", call?.taskId, "status:", call?.status);

const taskId = call?.taskId;
const t0 = Date.now();
let last = null;
for (let i = 0; i < 12 && taskId; i++) {
  await new Promise((r) => setTimeout(r, 700));
  const get = await rpc("tasks/get", { taskId });
  const line = `${((Date.now() - t0) / 1000).toFixed(1)}s ${String(get.status).padEnd(14)} ${get.statusMessage ?? ""}`;
  if (line !== last) { console.log("tasks/get →", line); last = line; }
  if (get.status === "completed" || get.status === "failed") {
    const text = (get.result?.content ?? []).filter((c) => c.type === "text").map((c) => c.text).join(" ");
    console.log("결과:", text.replace(/\s+/g, " ").slice(0, 200));
    break;
  }
}

await transport.close();
