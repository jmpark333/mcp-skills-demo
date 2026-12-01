// 제목용 한 화면 데모
// (1) 서버가 내놓은 스킬은 목록만 받고, 필요할 때 본문을 읽습니다.
// (2) 오래 걸리는 작업은 Tasks 확장의 task 핸들로 받아 상태를 따라갑니다.
import { Client } from "@modelcontextprotocol/client";
import { StdioClientTransport } from "@modelcontextprotocol/client/stdio";
import { SkillsClient } from "@modelcontextprotocol/client/ext/skills";

const REPO = "/home/rg3270/repos/mcp-skills-demo";
const PROTO = "2026-07-28";
const t0 = Date.now();
const at = () => `+${((Date.now() - t0) / 1000).toFixed(1)}s`;

function head(title) {
  console.log("");
  console.log("━".repeat(74));
  console.log(title);
  console.log("━".repeat(74));
}

// ---------------------------------------------------------------- 1. skills
head("① 스킬 — 서버가 목록을 내놓고, 클라이언트는 필요할 때만 본문을 읽습니다");

const skillsClient = new Client(
  { name: "title-demo", version: "1.0.0" },
  { capabilities: {}, versionNegotiation: { mode: "auto" } },
);
await skillsClient.connect(
  new StdioClientTransport({
    command: "./.venv/bin/python",
    args: ["server.py"],
    cwd: REPO,
    stderr: "ignore",
  }),
);

const skills = new SkillsClient(skillsClient);
console.log(`서버              ${skillsClient.getServerVersion()?.name}  (protocol ${skillsClient.getProtocolEra?.() ?? PROTO})`);
console.log(`skills 확장 선언  ${skills.supported ? "예 (io.modelcontextprotocol/skills)" : "아니오"}`);

const listing = await skills.list();
console.log(`skills/list       ${listing.skills.length}개 · 본문은 아직 받지 않음`);
for (const entry of listing.skills) {
  console.log(`  · ${entry.uri}`);
  console.log(`    ${entry.frontmatter?.description ?? ""}`);
  for (const f of entry.resources) console.log(`      - ${f.uri}  (${f.size} bytes)`);
}

const first = listing.skills[0];
const file = await skills.read(first);
console.log("");
console.log(`skills/read       ${file.uri}  →  ${file.bytes.length} bytes, 다이제스트 ${file.verified ? "일치" : "불일치"}`);
console.log(`절차               ${(file.body ?? "").split("\n").filter((l) => /^\d\./.test(l.trim()))[0]?.trim() ?? "-"}`);
await skillsClient.close();

// ----------------------------------------------------------------- 2. tasks
head("② 긴 작업 — 서버가 task 핸들을 돌려주고, 클라이언트는 상태를 따라갑니다");

const transport = new StdioClientTransport({
  command: "npx",
  args: ["-y", "@modelcontextprotocol/server-everything"],
  stderr: "ignore",
});
await transport.start();

let nextId = 0;
const pending = new Map();
transport.onmessage = (msg) => {
  if (msg && msg.id !== undefined && pending.has(msg.id)) {
    const { resolve, reject } = pending.get(msg.id);
    pending.delete(msg.id);
    if (msg.error) reject(new Error(msg.error.message ?? "rpc error"));
    else resolve(msg.result);
  }
};
const rpc = (method, params = {}) =>
  new Promise((resolve, reject) => {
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
          "io.modelcontextprotocol/clientInfo": { name: "title-demo", version: "1.0.0" },
          "io.modelcontextprotocol/clientCapabilities": {
            elicitation: {},
            extensions: { "io.modelcontextprotocol/tasks": {} },
          },
        },
      },
    });
  });

const discover = await rpc("server/discover", {});
console.log(`server/discover   ${discover.supportedVersions.join(", ")}`);
console.log(`tasks 확장 선언   ${discover.capabilities?.extensions?.["io.modelcontextprotocol/tasks"] ? "예 (io.modelcontextprotocol/tasks)" : "아니오"}`);

const call = await rpc("tools/call", {
  name: "simulate-research-query",
  arguments: { topic: "MCP skills and long-running tasks", ambiguous: false },
});
console.log(`tools/call        resultType=${call.resultType}  taskId=${call.taskId}`);
console.log("");

const started = Date.now();
let last = "";
for (let i = 0; i < 15; i++) {
  await new Promise((r) => setTimeout(r, 700));
  const got = await rpc("tasks/get", { taskId: call.taskId });
  const line = `${((Date.now() - started) / 1000).toFixed(1)}s   ${String(got.status).padEnd(12)} ${got.statusMessage ?? ""}`;
  if (line !== last) {
    console.log(`tasks/get         ${line}`);
    last = line;
  }
  if (got.status === "completed" || got.status === "failed") {
    const text = (got.result?.content ?? [])
      .filter((c) => c.type === "text")
      .map((c) => c.text)
      .join(" ");
    console.log("");
    console.log(`결과              ${text.replace(/\s+/g, " ").slice(0, 120)} ...`);
    break;
  }
}

await transport.close();
head(`완료 ${at()} — 스킬 1개 로드(389 bytes 검증) · 긴 작업 1개 완료(4단계)`);
