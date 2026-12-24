import json, csv, io, re
from pathlib import Path

ALLOWED = {".txt", ".md", ".json", ".csv"}

class DocumentIngestor:
    def __init__(self, knowledge_manager, max_chars=120000, chunk_chars=1800):
        self.knowledge = knowledge_manager
        self.max_chars = max_chars
        self.chunk_chars = chunk_chars

    def ingest_text(self, filename, content):
        name = Path(str(filename)).name
        suffix = Path(name).suffix.lower()
        if suffix not in ALLOWED:
            raise ValueError("unsupported_file_type; allowed: txt, md, json, csv")
        if not isinstance(content, str) or not content.strip():
            raise ValueError("document_content_empty")
        if len(content) > self.max_chars:
            raise ValueError("document_too_large")
        if suffix == ".json":
            try:
                parsed = json.loads(content)
                content = json.dumps(parsed, ensure_ascii=False, indent=2)
            except json.JSONDecodeError as exc:
                raise ValueError("invalid_json_document") from exc
        elif suffix == ".csv":
            try:
                rows = list(csv.reader(io.StringIO(content)))
                content = "\n".join(" | ".join(cell.strip() for cell in row) for row in rows)
            except csv.Error as exc:
                raise ValueError("invalid_csv_document") from exc
        content = content.replace("\x00", "").strip()
        chunks = []
        while content:
            if len(content) <= self.chunk_chars:
                chunks.append(content); break
            cut = content.rfind("\n", 0, self.chunk_chars)
            if cut < self.chunk_chars // 2:
                cut = self.chunk_chars
            chunks.append(content[:cut].strip())
            content = content[cut:].strip()
        ids = []
        total = len(chunks)
        for i, chunk in enumerate(chunks, 1):
            title = name if total == 1 else f"{name} · بخش {i}/{total}"
            result = self.knowledge.add(title, chunk, "unverified")
            ids.append(result["id"])
        return {"filename":name,"chunks":total,"knowledge_ids":ids,
                "status":"pending_human_review",
                "note":"محتوا ذخیره شد اما تا تأیید انسانی به‌عنوان دانش معتبر استفاده نمی‌شود."}
