# mcp-skills-demo

MCP **Skills 확장**(`io.modelcontextprotocol/skills`)을 실제로 서비스하는 최소 예제입니다.
[FastMCP](https://gofastmcp.com) 4.2.6 기준으로 동작을 확인했습니다.

## 구성

```
skills/
└── store-refresh/
    ├── SKILL.md                  # frontmatter(name, description) + 절차
    └── references/
        └── brand-guide.md        # 지원 파일
server.py                       # FastMCP 서버 + SkillsDirectoryProvider
demo_client.py                  # skills/list → skills/get → 리소스 읽기
digest_test.py                  # 다이제스트 불일치 시 거부되는지 확인
```

## 실행

```bash
python3 -m pip install "fastmcp==4.2.6"

# 1) 서버가 스킬을 실제로 광고하는지 CLI로 확인
fastmcp list server.py --skills

# 2) skills/list → skills/get → 파일 읽기
python3 demo_client.py

# 3) 파일을 바꾼 뒤 다이제스트 검증이 거부하는지 확인
python3 digest_test.py
```

## 확인된 동작

- `initialize` 응답의 capabilities 에 `io.modelcontextprotocol/skills` 가 포함됩니다.
- `skills/list` 는 스킬마다 `uri`·`frontmatter`·파일 매니페스트(`digest`, `size`)를 돌려줍니다.
- 파일 본문은 `resources/read` 로 읽을 때만 전송됩니다(목록에는 본문이 없습니다).
- 매니페스트의 `size`·`digest` 와 실제 바이트가 다르면 클라이언트는 그 파일을 사용하지 않습니다.

측정 환경: Ubuntu(WSL2), Python 3.14.4, FastMCP 4.2.6, 2026-12-01.

## 제목용 한 화면 데모 (스킬 + 긴 작업)

`title-demo.mjs` 는 한 번의 실행으로 두 가지를 보여 줍니다.

1. `store-demo` 서버의 스킬을 `skills/list` 로 발견하고, 필요할 때만 `skills/read` 로 본문(389 bytes)을 읽어 다이제스트를 검증합니다.
2. 공식 `@modelcontextprotocol/server-everything` 의 `simulate-research-query` 를 **Tasks 확장**(`io.modelcontextprotocol/tasks`, protocol 2026-07-28)으로 호출해 task 핸들을 받고, `tasks/get` 으로 4단계 상태를 따라갑니다.

```bash
npm i @modelcontextprotocol/client @modelcontextprotocol/ext-tasks
node title-demo.mjs
```

측정 환경: Ubuntu(WSL2), Node 24.22.2, FastMCP 4.2.6, @modelcontextprotocol/client 2.4.0, 2026-12-01.
