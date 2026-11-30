"""WAL-mode SQLite persistence for deduplicated radar items, state, and runs."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from typing import Any

from ai_radar.models import RadarItem, parse_datetime


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class RadarStorage:
    """SQLite storage backing AI Radar deduplication and incremental state."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path), timeout=30.0)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL;")
        self.conn.execute("PRAGMA synchronous=NORMAL;")
        self._init_schema()

    def _init_schema(self) -> None:
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS items (
                item_key TEXT PRIMARY KEY,
                canonical_url TEXT NOT NULL,
                source_id TEXT NOT NULL,
                source_name TEXT NOT NULL,
                section TEXT NOT NULL,
                group_name TEXT NOT NULL DEFAULT '',
                title TEXT NOT NULL,
                url TEXT NOT NULL,
                published_at TEXT,
                summary TEXT NOT NULL DEFAULT '',
                author TEXT NOT NULL DEFAULT '',
                tags_json TEXT NOT NULL DEFAULT '[]',
                extra_json TEXT NOT NULL DEFAULT '{}',
                first_seen_date TEXT NOT NULL,
                first_seen_at TEXT NOT NULL,
                last_seen_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_items_first_seen_date
                ON items (first_seen_date);

            CREATE INDEX IF NOT EXISTS idx_items_canonical_url
                ON items (canonical_url);

            CREATE INDEX IF NOT EXISTS idx_items_source_id
                ON items (source_id);

            CREATE TABLE IF NOT EXISTS source_state (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_date TEXT NOT NULL,
                created_at TEXT NOT NULL,
                summary_json TEXT NOT NULL
            );
            """
        )
        columns = {row["name"] for row in self.conn.execute("PRAGMA table_info(items)")}
        if "briefed_date" not in columns:
            # Migration: rows that existed before this column was added were already delivered.
            self.conn.execute("ALTER TABLE items ADD COLUMN briefed_date TEXT")
            self.conn.execute("UPDATE items SET briefed_date = first_seen_date")
        self.conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_items_briefed_date ON items (briefed_date)"
        )
        self.conn.commit()

    def upsert_items(
        self,
        items: list[RadarItem],
        run_date: str,
        include_seen: bool = False,
    ) -> tuple[list[RadarItem], int]:
        """Insert new items and refresh seen items while preserving first_seen_date.

        Returns (selected_items, newly_inserted_count) where selected_items contains
        items that have not been delivered in a briefing yet (first seen today, or seen
        earlier but never briefed), or all items when include_seen=True.
        """
        now_iso = _utc_now_iso()
        selected_items: list[RadarItem] = []
        newly_inserted = 0
        seen_in_batch: set[str] = set()

        with self.conn:
            for item in items:
                if item.item_key in seen_in_batch:
                    continue
                seen_in_batch.add(item.item_key)

                row = self.conn.execute(
                    "SELECT first_seen_date, briefed_date, summary, extra_json FROM items WHERE item_key = ?",
                    (item.item_key,),
                ).fetchone()

                published_iso = (
                    item.published_at.astimezone(timezone.utc).isoformat()
                    if item.published_at is not None
                    else None
                )
                tags_json = json.dumps(item.tags, ensure_ascii=False)
                extra_json = json.dumps(item.extra, ensure_ascii=False)

                if row is None:
                    self.conn.execute(
                        """
                        INSERT INTO items (
                            item_key, canonical_url, source_id, source_name, section,
                            group_name, title, url, published_at, summary, author,
                            tags_json, extra_json, first_seen_date, first_seen_at, last_seen_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            item.item_key,
                            item.canonical_url,
                            item.source_id,
                            item.source_name,
                            item.section,
                            item.group,
                            item.title,
                            item.url,
                            published_iso,
                            item.summary,
                            item.author,
                            tags_json,
                            extra_json,
                            run_date,
                            now_iso,
                            now_iso,
                        ),
                    )
                    newly_inserted += 1
                    selected_items.append(item)
                else:
                    existing_summary = row["summary"] or ""
                    next_summary = item.summary if item.summary else existing_summary

                    try:
                        existing_extra = json.loads(row["extra_json"] or "{}")
                        if not isinstance(existing_extra, dict):
                            existing_extra = {}
                    except json.JSONDecodeError:
                        existing_extra = {}

                    if item.extra:
                        merged_extra = {**existing_extra, **item.extra}
                    else:
                        merged_extra = existing_extra

                    self.conn.execute(
                        """
                        UPDATE items
                        SET last_seen_at = ?,
                            summary = ?,
                            extra_json = ?,
                            title = CASE WHEN ? != '' THEN ? ELSE title END,
                            author = CASE WHEN ? != '' THEN ? ELSE author END,
                            tags_json = CASE WHEN ? != '[]' THEN ? ELSE tags_json END
                        WHERE item_key = ?
                        """,
                        (
                            now_iso,
                            next_summary,
                            json.dumps(merged_extra, ensure_ascii=False),
                            item.title,
                            item.title,
                            item.author,
                            item.author,
                            tags_json,
                            tags_json,
                            item.item_key,
                        ),
                    )
                    if (
                        include_seen
                        or row["first_seen_date"] == run_date
                        or row["briefed_date"] is None
                        or row["briefed_date"] == run_date
                    ):
                        selected_items.append(item)

        return selected_items, newly_inserted

    def get_items_for_date(
        self,
        run_date: str,
        section: str | None = None,
    ) -> list[RadarItem]:
        """Load stored items whose first_seen_date matches run_date (optionally filtered by section)."""
        if section is not None:
            rows = self.conn.execute(
                "SELECT * FROM items WHERE first_seen_date = ? AND section = ? ORDER BY rowid ASC",
                (run_date, section),
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT * FROM items WHERE first_seen_date = ? ORDER BY rowid ASC",
                (run_date,),
            ).fetchall()

        return [self._row_to_item(row) for row in rows]

    @staticmethod
    def _row_to_item(row: sqlite3.Row) -> RadarItem:
        try:
            tags = json.loads(row["tags_json"] or "[]")
            if not isinstance(tags, list):
                tags = []
        except json.JSONDecodeError:
            tags = []
        try:
            extra = json.loads(row["extra_json"] or "{}")
            if not isinstance(extra, dict):
                extra = {}
        except json.JSONDecodeError:
            extra = {}
        return RadarItem(
            item_key=str(row["item_key"]),
            canonical_url=str(row["canonical_url"]),
            source_id=str(row["source_id"]),
            source_name=str(row["source_name"]),
            section=str(row["section"]),
            group=str(row["group_name"]),
            title=str(row["title"]),
            url=str(row["url"]),
            published_at=parse_datetime(row["published_at"]),
            summary=str(row["summary"] or ""),
            author=str(row["author"] or ""),
            tags=[str(t) for t in tags],
            extra=extra,
        )

    def get_unbriefed_items(
        self,
        since_iso: str,
        exclude_keys: set[str] | None = None,
        run_date: str | None = None,
    ) -> list[RadarItem]:
        """Load items never delivered in a briefing that are still fresh (first seen since since_iso).

        With run_date, items already delivered *today* are included too, so a same-day re-run
        regenerates the full issue even for cursor-based sources that are not re-fetched.

        Covers cursor-based sources (e.g. X) whose items are not re-fetched on the next run,
        so a failed briefing day does not silently drop them.
        """
        rows = self.conn.execute(
            """
            SELECT * FROM items
            WHERE (briefed_date IS NULL OR briefed_date = ?)
              AND first_seen_at >= ?
              AND (published_at IS NULL OR published_at >= ?)
            ORDER BY rowid ASC
            """,
            (run_date or "", since_iso, since_iso),
        ).fetchall()
        skip = exclude_keys or set()
        return [self._row_to_item(row) for row in rows if str(row["item_key"]) not in skip]

    def mark_briefed(self, item_keys: list[str], run_date: str) -> int:
        """Mark items as delivered in the briefing for run_date. Returns rows updated."""
        if not item_keys:
            return 0
        updated = 0
        with self.conn:
            for key in item_keys:
                cur = self.conn.execute(
                    "UPDATE items SET briefed_date = ? WHERE item_key = ? AND briefed_date IS NULL",
                    (run_date, key),
                )
                updated += cur.rowcount
        return updated

    def get_state(self, key: str) -> str | None:
        """Fetch a persisted key-value state entry, or None if absent."""
        row = self.conn.execute(
            "SELECT value FROM source_state WHERE key = ?",
            (key,),
        ).fetchone()
        return str(row["value"]) if row is not None else None

    def set_state(self, key: str, value: str) -> None:
        """Upsert a persisted key-value state entry."""
        now_iso = _utc_now_iso()
        with self.conn:
            self.conn.execute(
                """
                INSERT INTO source_state (key, value, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET
                    value = excluded.value,
                    updated_at = excluded.updated_at
                """,
                (key, value, now_iso),
            )

    def record_run(self, run_date: str, summary_json: str | dict[str, Any] | list[Any]) -> None:
        """Record a run summary entry in the runs table."""
        payload = (
            summary_json
            if isinstance(summary_json, str)
            else json.dumps(summary_json, ensure_ascii=False)
        )
        now_iso = _utc_now_iso()
        with self.conn:
            self.conn.execute(
                "INSERT INTO runs (run_date, created_at, summary_json) VALUES (?, ?, ?)",
                (run_date, now_iso, payload),
            )

    def close(self) -> None:
        """Close the underlying SQLite connection."""
        self.conn.close()

    def __enter__(self) -> RadarStorage:
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.close()
