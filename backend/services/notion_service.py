import os
import httpx
from typing import Dict, Optional


class NotionService:
    MAX_NOTION_TEXT_LENGTH = 2000

    def __init__(self, token: Optional[str] = None, timeout: float = 30.0):
        self.token = token or os.getenv("NOTION_TOKEN")
        self.timeout = timeout
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
            "Notion-Version": "2022-06-28",
        }
        self.base_url = "https://api.notion.com/v1"

    # internal helpers --------------------------------------------------
    def _ensure_select_option(
        self, database_id: str, property_name: str, option_name: str
    ):
        """Make sure a select property has an option with the given name.
        If the option is missing the database will be patched to add it."""
        if not option_name:
            return
        url = f"{self.base_url}/databases/{database_id}"
        resp = httpx.get(url, headers=self.headers, timeout=self.timeout)
        resp.raise_for_status()
        db = resp.json()
        prop = db.get("properties", {}).get(property_name)
        if not prop:
            return
        property_type = prop.get("type")
        if property_type not in ("select", "multi_select"):
            return
        options = prop[property_type].get("options", [])
        if any(o.get("name") == option_name for o in options):
            return
        # add the new option
        new_option = {"name": option_name}
        patch_payload = {
            "properties": {
                property_name: {property_type: {"options": options + [new_option]}}
            }
        }
        r2 = httpx.patch(
            url, headers=self.headers, json=patch_payload, timeout=self.timeout
        )
        r2.raise_for_status()

    def _ensure_multi_select_options(
        self, database_id: str, property_name: str, option_names: list
    ):
        for name in option_names:
            self._ensure_select_option(database_id, property_name, name)

    def _build_paragraph_children(self, text: str):
        """Split text into paragraph blocks that respect Notion's 2000-char limit."""
        text = text or ""
        if not text:
            return []

        paragraphs = text.splitlines() or [text]
        children = []
        for paragraph in paragraphs:
            if paragraph == "":
                # Preserve blank lines as empty paragraphs.
                children.append(
                    {
                        "object": "block",
                        "type": "paragraph",
                        "paragraph": {"rich_text": []},
                    }
                )
                continue

            start = 0
            while start < len(paragraph):
                chunk = paragraph[start : start + self.MAX_NOTION_TEXT_LENGTH]
                children.append(
                    {
                        "object": "block",
                        "type": "paragraph",
                        "paragraph": {
                            "rich_text": [
                                {
                                    "type": "text",
                                    "text": {"content": chunk},
                                }
                            ]
                        },
                    }
                )
                start += self.MAX_NOTION_TEXT_LENGTH

        return children

    def sync_content(self, database_id: str, content: Dict, metadata: Dict):
        if not self.token:
            return {
                "status": "error",
                "message": "No Notion token provided (Mock mode)",
            }

        # check that the provided ID is actually a database we can write to
        database_schema = {}
        try:
            check = httpx.get(
                f"{self.base_url}/databases/{database_id}",
                headers=self.headers,
                timeout=self.timeout,
            )
            check.raise_for_status()
            database_schema = check.json()
        except httpx.TimeoutException:
            return {"status": "error", "message": "Timeout verifying database ID"}
        except httpx.HTTPStatusError as e:
            try:
                details = e.response.json()
            except Exception:
                details = e.response.text
            return {
                "status": "error",
                "message": "Failed to verify Notion database ID",
                "details": details,
            }

        # ensure database has the necessary select/multi-select options
        ct = content.get("content_type")
        if ct:
            self._ensure_select_option(database_id, "Content Type", ct)
        self._ensure_select_option(database_id, "Status", "Synced")
        tags = metadata.get("tags", []) or []
        if tags:
            self._ensure_multi_select_options(database_id, "Tags", tags)

        # coalesce nulls into defaults
        title_val = content.get("title") or f"Entry {metadata.get('date')}"
        body_val = content.get("content_body") or ""
        status_prop_type = (
            database_schema.get("properties", {}).get("Status", {}).get("type")
        )

        url = f"{self.base_url}/pages"
        children = self._build_paragraph_children(body_val)
        properties = {
            "Title": {"title": [{"text": {"content": title_val}}]},
            "Date": {"date": {"start": metadata.get("date")}},
            "Tags": {"multi_select": [{"name": tag} for tag in tags]},
        }
        if ct:
            properties["Content Type"] = {"select": {"name": ct}}
        if status_prop_type == "status":
            properties["Status"] = {"status": {"name": "Synced"}}
        else:
            properties["Status"] = {"select": {"name": "Synced"}}

        payload = {
            "parent": {"database_id": database_id},
            "properties": properties,
            "children": children,
        }

        try:
            response = httpx.post(
                url, headers=self.headers, json=payload, timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
        except httpx.TimeoutException:
            return {"status": "error", "message": "Notion request timed out"}
        except httpx.HTTPStatusError as e:
            try:
                details = e.response.json()
            except Exception:
                details = e.response.text
            return {
                "status": "error",
                "message": "Notion API returned an error",
                "details": details,
            }
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def create_database(self, page_id: str):
        # Implementation to create 'ThoughtForge Archive' database
        # Simplified for now
        url = f"{self.base_url}/databases"
        payload = {
            "parent": {"type": "page_id", "page_id": page_id},
            "title": [{"type": "text", "text": {"content": "ThoughtForge Archive"}}],
            "properties": {
                "Title": {"title": {}},
                "Content Type": {
                    "select": {
                        "options": [
                            {"name": "LinkedIn Post"},
                            {"name": "Twitter Thread"},
                            {"name": "Blog Article"},
                            {"name": "YouTube Script"},
                        ]
                    }
                },
                "Date": {"date": {}},
                "Status": {
                    "select": {"options": [{"name": "Draft"}, {"name": "Synced"}]}
                },
                "Tags": {"multi_select": {"options": []}},
            },
        }
        try:
            response = httpx.post(
                url, headers=self.headers, json=payload, timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
        except httpx.TimeoutException:
            return {
                "status": "error",
                "message": "Notion request timed out during database creation",
            }
        except httpx.HTTPStatusError as e:
            try:
                details = e.response.json()
            except Exception:
                details = e.response.text
            return {
                "status": "error",
                "message": "Notion API error during database creation",
                "details": details,
            }
        except Exception as e:
            return {"status": "error", "message": str(e)}
