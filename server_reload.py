"""store-demo: Skills 확장을 실제로 서비스하는 최소 MCP 서버 (FastMCP 4.2.6)."""

from pathlib import Path

from fastmcp import FastMCP
from fastmcp.skills.provider import SkillsDirectoryProvider

mcp = FastMCP("store-demo")
mcp.add_provider(SkillsDirectoryProvider(Path(__file__).parent / "skills", reload=True))


@mcp.tool
def get_brand() -> dict:
    """브랜드 색상과 로고를 돌려줍니다."""
    return {"primary": "#1F6FEB", "logo": "https://shop.example.com/logo.svg"}


@mcp.tool
def update_theme(section: str, color: str) -> dict:
    """테마의 한 섹션만 갱신하고 미리보기 링크를 돌려줍니다."""
    return {"section": section, "color": color, "preview": "https://shop.example.com/preview/1"}


if __name__ == "__main__":
    mcp.run()
