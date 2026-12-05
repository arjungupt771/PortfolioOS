import base64
from typing import Any
import httpx


class GitHubClient:
    """Async GitHub REST API client with pagination and rate-limit awareness."""

    BASE_URL = "https://api.github.com"

    def __init__(self, access_token: str) -> None:
        self._headers = {
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    async def _get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        async with httpx.AsyncClient(base_url=self.BASE_URL, headers=self._headers, timeout=20.0) as client:
            resp = await client.get(path, params=params)
            resp.raise_for_status()
            return resp.json()

    async def _post(self, path: str, json_body: dict[str, Any]) -> Any:
        async with httpx.AsyncClient(base_url=self.BASE_URL, headers=self._headers, timeout=20.0) as client:
            resp = await client.post(path, json=json_body)
            resp.raise_for_status()
            return resp.json()

    async def _put(self, path: str, json_body: dict[str, Any]) -> Any:
        async with httpx.AsyncClient(base_url=self.BASE_URL, headers=self._headers, timeout=20.0) as client:
            resp = await client.put(path, json=json_body)
            resp.raise_for_status()
            return resp.json()

    async def list_repositories(self, per_page: int = 100) -> list[dict[str, Any]]:
        """Fetch all accessible repositories across pages."""
        repos: list[dict[str, Any]] = []
        page = 1
        while True:
            batch = await self._get(
                "/user/repos",
                params={"per_page": per_page, "page": page, "sort": "updated"},
            )
            if not batch:
                break
            repos.extend(batch)
            if len(batch) < per_page:
                break
            page += 1
        return repos

    async def get_repository(self, full_name: str) -> dict[str, Any]:
        return await self._get(f"/repos/{full_name}")

    async def get_languages(self, full_name: str) -> dict[str, int]:
        return await self._get(f"/repos/{full_name}/languages")

    async def get_readme(self, full_name: str) -> str:
        try:
            data = await self._get(f"/repos/{full_name}/readme")
            content = data.get("content", "")
            return base64.b64decode(content).decode("utf-8", errors="replace") if content else ""
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 404:
                return ""
            raise

    async def get_recent_commits(self, full_name: str, per_page: int = 10) -> list[dict[str, Any]]:
        try:
            return await self._get(f"/repos/{full_name}/commits", params={"per_page": per_page})
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 409:  # Empty repository
                return []
            raise

    async def get_tree(self, full_name: str, branch: str = "main") -> list[str]:
        try:
            data = await self._get(
                f"/repos/{full_name}/git/trees/{branch}", params={"recursive": "1"}
            )
            return [item["path"] for item in data.get("tree", []) if item.get("type") == "blob"]
        except httpx.HTTPStatusError:
            return []

    async def get_file_content(self, full_name: str, path: str) -> str:
        try:
            data = await self._get(f"/repos/{full_name}/contents/{path}")
            content = data.get("content", "")
            return base64.b64decode(content).decode("utf-8", errors="replace") if content else ""
        except httpx.HTTPStatusError:
            return ""

    async def create_branch(self, full_name: str, new_branch: str, from_branch: str = "main") -> dict[str, Any]:
        ref_data = await self._get(f"/repos/{full_name}/git/ref/heads/{from_branch}")
        sha = ref_data["object"]["sha"]
        return await self._post(
            f"/repos/{full_name}/git/refs",
            {"ref": f"refs/heads/{new_branch}", "sha": sha},
        )

    async def upsert_file(
        self, full_name: str, path: str, content: str, message: str, branch: str
    ) -> dict[str, Any]:
        sha: str | None = None
        try:
            existing = await self._get(f"/repos/{full_name}/contents/{path}", params={"ref": branch})
            sha = existing.get("sha")
        except httpx.HTTPStatusError:
            sha = None

        payload: dict[str, Any] = {
            "message": message,
            "content": base64.b64encode(content.encode("utf-8")).decode("utf-8"),
            "branch": branch,
        }
        if sha:
            payload["sha"] = sha
        return await self._put(f"/repos/{full_name}/contents/{path}", payload)

    async def create_pull_request(
        self, full_name: str, title: str, body: str, head: str, base: str = "main"
    ) -> dict[str, Any]:
        return await self._post(
            f"/repos/{full_name}/pulls",
            {"title": title, "body": body, "head": head, "base": base},
        )
