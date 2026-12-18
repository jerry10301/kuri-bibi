"""
Shared state for boards shown inside the chat as an MCP App.

A board published as a Claude artifact keeps the user's picks, the AI's groups and the
rest in the artifact's own database. A board shown by an MCP Apps host (ChatGPT,
claude.ai) has no such database: the page and the model can only reach this server, so
the server keeps that state here, as documents under the same paths the artifact uses
(boards/<board>, boards/<board>/picks/n3, watchlist/<id>, ...). Both sides read and write
them through tools, and the page polls for changes.

Each board's documents are saved in its folder (state.json) so a restart loses nothing.
The watch list outlives boards, so it is kept per owner: a random id the page keeps in
its own storage, since the server has no account to hang it on. A board remembers the
owner whose page last opened it, which is how the model reaches that owner's list.
"""

import json
import re
import secrets
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

# Board ids and owner ids end up in file paths, so only a plain token is accepted.
_ID = re.compile(r"^[A-Za-z0-9_-]{4,64}$")
# Document paths: segments of letters, digits, CJK, _ and -, no "..", at most 6 deep.
_SEGMENT = re.compile(r"^[\w-]{1,80}$")
MAX_DOC_BYTES = 200_000


def new_board_id() -> str:
    """Return a board id that cannot be guessed, since anyone with it can read the board."""
    return "b" + datetime.now().strftime("%Y%m%d") + secrets.token_urlsafe(9).replace("-", "x").replace("_", "y")


def valid_id(value: str) -> bool:
    """Return whether value can name a board or an owner."""
    return bool(_ID.match(value or ""))


def _split(path: str) -> list[str]:
    parts = [p for p in (path or "").strip("/").split("/") if p]
    if not parts or len(parts) > 6 or not all(_SEGMENT.match(p) for p in parts):
        raise ValueError(f"bad document path: {path!r}")
    return parts


@dataclass
class _Board:
    board: str
    folder: Path
    query: str
    owner: str = ""
    docs: dict[str, Any] = field(default_factory=dict)


class BoardStore:
    """Boards' documents, kept in memory and saved under root."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self._boards: dict[str, _Board] = {}
        self._owners: dict[str, dict[str, Any]] = {}
        self.version = 0

    # Where things live on disk -------------------------------------------------------

    def folder_for(self, board: str) -> Path:
        """Return the folder a board's files are written to."""
        if not valid_id(board):
            raise ValueError(f"bad board id: {board!r}")
        return self.root / "app-boards" / board

    def _owner_file(self, owner: str) -> Path:
        return self.root / "app-owners" / f"{owner}.json"

    # Boards --------------------------------------------------------------------------

    def add(self, board: str, query: str) -> None:
        """Register a board whose files were just written to folder_for(board)."""
        self._boards[board] = _Board(board, self.folder_for(board), query)
        self._save(self._boards[board])
        self.version += 1

    def get(self, board: str) -> _Board:
        """Return a board, loading it from disk after a restart."""
        if board in self._boards:
            return self._boards[board]
        folder = self.folder_for(board)
        if not (folder / "items.json").is_file():
            raise KeyError(f"no board {board!r}: it may have expired; search again with browse_products")
        state = {}
        if (folder / "state.json").is_file():
            state = json.loads((folder / "state.json").read_text(encoding="utf-8"))
        items = json.loads((folder / "items.json").read_text(encoding="utf-8"))
        b = _Board(board, folder, items.get("query", ""), state.get("owner", ""), state.get("docs", {}))
        self._boards[board] = b
        return b

    def items(self, board: str) -> dict:
        """Return the board's items.json payload."""
        return json.loads((self.get(board).folder / "items.json").read_text(encoding="utf-8"))

    def image(self, board: str, name: str) -> bytes:
        """Return one of the board's sprite images."""
        if not re.match(r"^(board|more)-\d{1,3}\.jpg$", name):
            raise ValueError(f"bad image name: {name!r}")
        return (self.get(board).folder / name).read_bytes()

    def _save(self, b: _Board) -> None:
        b.folder.mkdir(parents=True, exist_ok=True)
        state = {"owner": b.owner, "docs": b.docs}
        (b.folder / "state.json").write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")

    # Owners (the watch list) ---------------------------------------------------------

    def _watchlist(self, owner: str) -> dict[str, Any]:
        if owner not in self._owners:
            path = self._owner_file(owner)
            self._owners[owner] = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        return self._owners[owner]

    def _save_owner(self, owner: str) -> None:
        path = self._owner_file(owner)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self._owners[owner], ensure_ascii=False), encoding="utf-8")

    def claim(self, board: str, owner: str) -> None:
        """Record which owner's page has the board open, so the model reaches their watch list."""
        if not valid_id(owner):
            raise ValueError(f"bad owner id: {owner!r}")
        b = self.get(board)
        if b.owner != owner:
            b.owner = owner
            self._save(b)

    # Documents -----------------------------------------------------------------------

    def documents(self, board: str) -> dict[str, Any]:
        """Return every document the board's page reads: the board's own and its owner's watch list."""
        b = self.get(board)
        docs = dict(b.docs)
        if b.owner:
            docs.update({f"watchlist/{k}": v for k, v in self._watchlist(b.owner).items()})
        return docs

    def write(self, board: str, path: str, data: dict[str, Any] | None, merge: bool = False) -> None:
        """
        Set, merge into or (data None) delete one document.

        Paths are those of the artifact database: "boards/<board>..." for this board's
        documents, "watchlist/<id>" for the watch list of the owner who has it open.
        """
        b = self.get(board)
        parts = _split(path)
        if data is not None and not isinstance(data, dict):
            raise ValueError("a document must be a JSON object")
        if data is not None and len(json.dumps(data, ensure_ascii=False).encode()) > MAX_DOC_BYTES:
            raise ValueError("document too large")
        if parts[0] == "watchlist" and len(parts) == 2:
            if not b.owner:
                raise ValueError("the board has not been opened yet, so there is no watch list to write")
            store, key = self._watchlist(b.owner), parts[1]
        elif parts[:2] == ["boards", board]:
            store, key = b.docs, "/".join(parts)
        else:
            raise ValueError(f"path must start with boards/{board}/ or watchlist/: {path!r}")
        if data is None:
            store.pop(key, None)
        elif merge and isinstance(store.get(key), dict):
            store[key] = {**store[key], **data}
        else:
            store[key] = data
        if store is b.docs:
            self._save(b)
        else:
            self._save_owner(b.owner)
        self.version += 1
