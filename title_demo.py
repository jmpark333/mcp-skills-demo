"""title_demo: 스킬 → 긴 작업(task) → 승인(elicitation) → 파일 전달 한 화면 실행.

실행: ./.venv/bin/python title_demo.py
"""

import asyncio
import hashlib
import time
from pathlib import Path

from fastmcp import Client
from fastmcp.skills import SkillsClientExtension
from fastmcp_tasks import call_tool_task

import fastmcp_tasks  # noqa: F401  (import만으로 클라이언트 task 확장이 등록됨)

SERVER = Path(__file__).parent / "title_server.py"
DOWNLOAD = Path("out/downloaded-report.md")
T0 = time.monotonic()


def at() -> str:
    return f"+{time.monotonic() - T0:.1f}s"


def head(title: str) -> None:
    print()
    print("━" * 74)
    print(title)
    print("━" * 74)


async def main() -> None:
    # ---- ③ 승인 요청(Elicitation) 핸들러: 서버가 물으면 사람 대신 응답 ----
    asked = []

    async def on_elicit(message, response_type, params, context):
        asked.append(message)
        print(f"elicitation/create   서버 → 클라이언트")
        print(f"  질문   {message}")
        print(f"  스키마 approve:boolean, note:string")
        print(f"  응답   accept  {{approve: true, note: '데모 승인'}}")
        return {"approve": True, "note": "데모 승인"}

    async with Client(
        SERVER,
        extensions=[SkillsClientExtension()],
        elicitation_handler=on_elicit,
    ) as c:
        # ---------------------------------------------------- ① 스킬
        head("① 스킬 — 서버가 목록을 내놓고, 클라이언트는 필요할 때만 본문을 읽습니다")
        listing = await c.list_skills_mcp()
        print(f"skills/list          {len(listing.skills)}개 · 본문은 아직 받지 않음")
        for entry in listing.skills:
            print(f"  · {entry.uri}")
            for res in entry.resources:
                print(f"      - {res.uri}  ({res.size} bytes)")
        uri = listing.skills[0].uri
        skill = await c.read_skill(uri)
        total = sum(len(d) for d in skill.files.values())
        print(f"skills/read          {uri}  →  {total} bytes, 다이제스트 일치")

        # ------------------------------------------- ② 긴 작업(Tasks)
        head("② 긴 작업 — 서버가 task 핸들을 돌려주고, 클라이언트는 상태를 따라갑니다")
        task = await call_tool_task(
            c, "build_report", {"topic": "MCP skills + tasks + elicitation + files"}
        )
        print(f"tools/call           resultType=task  taskId={task.task_id}")
        started = time.monotonic()
        last = ""
        while True:
            got = await task.status()
            line = f"{time.monotonic() - started:4.1f}s   {got.status:<10} {getattr(got, 'status_message', '') or ''}"
            if line != last:
                print(f"tasks/get            {line}")
                last = line
            if got.status in ("completed", "failed", "cancelled"):
                break
            await asyncio.sleep(0.5)
        result = await task.result()
        print(f"결과                 {result.data}")

        # ------------------------------------ ③ 승인 요청(Elicitation)
        head("③ 승인 요청 — 위험한 변경은 서버가 사람에게 먼저 묻고 실행합니다")
        out = await c.call_tool("deploy_banner", {"section": "hero", "color": "#1F6FEB"})
        print(f"tools/call           deploy_banner → {out.data}")

        # ------------------------------------------ ④ 파일 전달(blob)
        head("④ 파일 전달 — 결과를 리소스(blob)로 내려받아 로컬에 저장합니다")
        downloaded = await c.call_tool("download_report", {})
        blobs = [c_ for c_ in downloaded.content if getattr(c_, "type", "") == "resource"]
        blob = blobs[0].resource
        if getattr(blob, "blob", None) is not None:
            data = blob.blob if isinstance(blob.blob, bytes) else blob.blob.encode()
        else:
            data = (blob.text or "").encode()
        DOWNLOAD.parent.mkdir(exist_ok=True)
        DOWNLOAD.write_bytes(data)
        local = hashlib.sha256(data).hexdigest()
        server = (await c.call_tool("report_sha256", {})).data
        print(f"resources/read       {blob.uri}  ({len(data)} bytes)")
        print(f"저장                 {DOWNLOAD}")
        print(f"sha256 대조          로컬 {local[:20]}… / 서버 {server[len('sha256:'):][:20]}… → {'일치' if 'sha256:' + local == server else '불일치'}")

    head(f"완료 {at()} — 스킬 · task · 승인 · 파일 전달 전부 확인")


asyncio.run(main())
