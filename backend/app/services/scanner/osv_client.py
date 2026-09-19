"""Thin client for the real OSV.dev API. No local vulnerability database --
this is the sole source of truth for known vulnerabilities, per the MVP
scope (see docs/security-model.md and the project plan)."""
import httpx

from app.services.scanner.manifest_parser import ParsedDependency

# OSV.dev caps querybatch at 1000 queries per request.
BATCH_CHUNK_SIZE = 500


class OSVClient:
    def __init__(self, base_url: str = "https://api.osv.dev"):
        self._base_url = base_url.rstrip("/")

    async def find_vulnerabilities(self, deps: list[ParsedDependency]) -> dict[int, list[dict]]:
        """Returns {dependency_index: [full OSV vulnerability records]}."""
        if not deps:
            return {}

        vuln_ids_by_index = await self._query_batch(deps)
        unique_ids = {vid for ids in vuln_ids_by_index.values() for vid in ids}
        vulns_by_id = await self._fetch_vulnerabilities(unique_ids)

        return {
            index: [vulns_by_id[vid] for vid in ids if vid in vulns_by_id]
            for index, ids in vuln_ids_by_index.items()
        }

    async def _query_batch(self, deps: list[ParsedDependency]) -> dict[int, list[str]]:
        results: dict[int, list[str]] = {}
        async with httpx.AsyncClient(timeout=30) as client:
            for chunk_start in range(0, len(deps), BATCH_CHUNK_SIZE):
                chunk = deps[chunk_start : chunk_start + BATCH_CHUNK_SIZE]
                queries = [
                    {"package": {"name": dep.name, "ecosystem": dep.ecosystem}, "version": dep.version}
                    for dep in chunk
                ]
                response = await client.post(f"{self._base_url}/v1/querybatch", json={"queries": queries})
                response.raise_for_status()
                for offset, result in enumerate(response.json().get("results", [])):
                    vulns = result.get("vulns", [])
                    if vulns:
                        results[chunk_start + offset] = [v["id"] for v in vulns]
        return results

    async def _fetch_vulnerabilities(self, vuln_ids: set[str]) -> dict[str, dict]:
        vulns: dict[str, dict] = {}
        async with httpx.AsyncClient(timeout=30) as client:
            for vuln_id in vuln_ids:
                response = await client.get(f"{self._base_url}/v1/vulns/{vuln_id}")
                response.raise_for_status()
                vulns[vuln_id] = response.json()
        return vulns
