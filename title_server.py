"""title_server: 한 MCP 서버가 스킬·긴 작업·승인 요청·파일 전달을 모두 맡는 데모.

확장   io.modelcontextprotocol/skills   (SkillsDirectoryProvider)
       SEP-2663 tasks                    (fastmcp-tasks TasksExtension)
표준   Elicitation                       (ctx.elicit)
       Resources(blob)                   (File 반환)
"""

import asyncio
import hashlib
import json
from pathlib import Path

from mcp_types import ElicitRequest, ElicitRequestFormParams, InputRequiredResult
from pydantic import BaseModel

from fastmcp import Context, FastMCP
from fastmcp.skills.provider import SkillsDirectoryProvider
from fastmcp.utilities.types import File
from fastmcp_tasks import TasksExtension

ROOT = Path(__file__).parent
OUT = ROOT / "out"

mcp = FastMCP("store-demo")
mcp.add_provider(SkillsDirectoryProvider(ROOT / "skills"))
mcp.add_extension(TasksExtension())


class Approval(BaseModel):
    """승인 요청 응답 스키마."""

    approve: bool
    note: str | None = None


@mcp.tool(task=True)
async def build_report(topic: str, ctx: Context) -> str:
    """오래 걸리는 리포트 생성을 백그라운드 task로 실행합니다."""
    steps = [
        "Gathering sources...",
        "Analyzing content...",
        "Synthesizing findings...",
        "Generating report...",
    ]
    for i, message in enumerate(steps, start=1):
        await ctx.report_progress(progress=i, total=len(steps), message=message)
        await asyncio.sleep(0.9)

    OUT.mkdir(exist_ok=True)
    body = (
        f"# {topic}\n\n"
        "- MCP 서버가 스킬 목록과 본문을 나눠 서비스합니다.\n"
        "- 긴 작업은 task 핸들로 넘겨 상태를 따라갑니다.\n"
        "- 위험한 변경은 서버가 승인을 요청한 뒤 실행합니다.\n"
        "- 결과 파일은 resources(blob)로 전달합니다.\n"
    )
    (OUT / "report.md").write_text(body, encoding="utf-8")
    return f"Research complete: {topic}"


@mcp.tool
async def deploy_banner(section: str, color: str, ctx: Context):
    """테마 배너를 바꾸기 전에 서버가 사람 승인을 요청합니다.

    2026-07-28 연결에서는 서버→클라이언트 요청 대신 input_required 라운드를
    쓰므로, 1라운드에서 InputRequiredResult(elicitation)를 돌려주고
    응답이 붙은 2라운드에서 실행합니다.
    """
    responses = ctx.input_responses
    if responses is None:
        return InputRequiredResult(
            input_requests={
                "approval": ElicitRequest(
                    method="elicitation/create",
                    params=ElicitRequestFormParams(
                        message=f"테마 '{section}' 배너를 {color}로 바꿔 배포합니다. 승인하시겠습니까?",
                        requested_schema=Approval.model_json_schema(),
                    ),
                )
            },
            request_state=json.dumps({"section": section, "color": color}, ensure_ascii=False),
        )

    answer = responses.get("approval")
    content = (getattr(answer, "content", None) or {}) if answer is not None else {}
    if getattr(answer, "action", None) != "accept" or not content.get("approve"):
        return {"status": "declined", "section": section}

    OUT.mkdir(exist_ok=True)
    record = {"section": section, "color": color, "approved_by": "human", "note": content.get("note")}
    (OUT / "deploy.json").write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
    return {"status": "deployed", **record}


@mcp.tool
async def download_report(ctx: Context) -> File:
    """생성된 리포트 파일을 blob 리소스로 전달합니다."""
    path = OUT / "report.md"
    if not path.exists():
        return File(data=b"# (empty)\n", format="md", name="report.md")
    return File(path, format="md", name="report.md")


@mcp.tool
def report_sha256() -> str:
    """전달 파일의 sha256을 서버 쪽에서 계산해 돌려줍니다(대조용)."""
    path = OUT / "report.md"
    if not path.exists():
        return "-"
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


if __name__ == "__main__":
    mcp.run()
