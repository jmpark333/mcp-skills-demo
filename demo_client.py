"""Skills 확장을 실제로 호출하는 최소 클라이언트 (FastMCP 4.2.6)."""

import asyncio
import json

from fastmcp import Client
from fastmcp.skills import SkillsClientExtension


def dump(label: str, obj) -> None:
    print(f"=== {label} ===")
    print(json.dumps(obj.model_dump(mode="json", exclude_none=True), ensure_ascii=False, indent=2))


async def main() -> None:
    async with Client("server.py", extensions=[SkillsClientExtension()]) as c:
        caps = getattr(c, "server_capabilities", None)
        if caps is not None:
            dump("server capabilities", caps)

        listing = await c.list_skills_mcp()
        dump("skills/list", listing)

        uri = listing.skills[0].uri
        entry = await c.get_skill(uri)
        dump("skills/get", entry)

        skill = await c.read_skill(uri)
        sizes = {name: len(data) for name, data in skill.files.items()}
        print("=== read_skill (다이제스트 검증) ===")
        print("name:", skill.name)
        print("files:", sizes)
        print("frontmatter:", json.dumps(skill.frontmatter.root, ensure_ascii=False))


asyncio.run(main())
