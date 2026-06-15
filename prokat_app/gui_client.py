"""Tkinter desktop client for Prokat App."""

from __future__ import annotations

import json
import tkinter as tk
from tkinter import messagebox, ttk

from .http_client import APIClient
from .repositories import TABLE_FIELDS


class ProkatGUI(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Prokat App")
        self.geometry("980x640")
        self.client = APIClient()
        self.resource = tk.StringVar(value="clients")
        self.mode = tk.StringVar(value="sql")
        self.filter_text = tk.StringVar()
        self.status = tk.StringVar(value="Not authorized")
        self._build()

    def _build(self) -> None:
        top = ttk.Frame(self, padding=10)
        top.pack(fill=tk.X)

        self.username = tk.StringVar(value="admin")
        self.password = tk.StringVar(value="admin123")
        ttk.Label(top, text="User").pack(side=tk.LEFT)
        ttk.Entry(top, textvariable=self.username, width=14).pack(side=tk.LEFT, padx=4)
        ttk.Label(top, text="Password").pack(side=tk.LEFT)
        ttk.Entry(top, textvariable=self.password, show="*", width=14).pack(side=tk.LEFT, padx=4)
        ttk.Button(top, text="Login", command=self.login).pack(side=tk.LEFT, padx=6)
        ttk.Label(top, textvariable=self.status).pack(side=tk.LEFT, padx=12)

        controls = ttk.Frame(self, padding=(10, 0, 10, 10))
        controls.pack(fill=tk.X)
        ttk.Combobox(controls, textvariable=self.resource, values=list(TABLE_FIELDS), width=18, state="readonly").pack(
            side=tk.LEFT
        )
        ttk.Combobox(controls, textvariable=self.mode, values=["sql", "orm"], width=8, state="readonly").pack(
            side=tk.LEFT, padx=6
        )
        ttk.Entry(controls, textvariable=self.filter_text, width=36).pack(side=tk.LEFT)
        ttk.Button(controls, text="Refresh", command=self.refresh).pack(side=tk.LEFT, padx=6)
        ttk.Button(controls, text="Delete selected", command=self.delete_selected).pack(side=tk.LEFT)

        body = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        body.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        table_frame = ttk.Frame(body)
        self.tree = ttk.Treeview(table_frame, show="headings")
        self.tree.pack(fill=tk.BOTH, expand=True)
        body.add(table_frame, weight=3)

        form = ttk.Frame(body, padding=10)
        ttk.Label(form, text="JSON fields").pack(anchor=tk.W)
        self.editor = tk.Text(form, height=16, width=36)
        self.editor.pack(fill=tk.BOTH, expand=True, pady=6)
        ttk.Button(form, text="Create", command=self.create_item).pack(fill=tk.X)
        ttk.Button(form, text="Update selected", command=self.update_selected).pack(fill=tk.X, pady=4)
        body.add(form, weight=1)

    def login(self) -> None:
        try:
            user = self.client.login(self.username.get(), self.password.get())["user"]
            self.status.set(f"Authorized: {user['username']} ({user['role']})")
            self.refresh()
        except Exception as exc:
            messagebox.showerror("Login failed", str(exc))

    def refresh(self) -> None:
        try:
            filters = self._filters()
            rows = self.client.list(self.resource.get(), self.mode.get(), **filters)
            self._fill_table(rows)
        except Exception as exc:
            messagebox.showerror("Refresh failed", str(exc))

    def create_item(self) -> None:
        try:
            self.client.create(self.resource.get(), self._editor_json(), self.mode.get())
            self.refresh()
        except Exception as exc:
            messagebox.showerror("Create failed", str(exc))

    def update_selected(self) -> None:
        selected_id = self._selected_id()
        if selected_id is None:
            return
        try:
            self.client.update(self.resource.get(), selected_id, self._editor_json(), self.mode.get())
            self.refresh()
        except Exception as exc:
            messagebox.showerror("Update failed", str(exc))

    def delete_selected(self) -> None:
        selected_id = self._selected_id()
        if selected_id is None:
            return
        try:
            self.client.delete(self.resource.get(), selected_id, self.mode.get())
            self.refresh()
        except Exception as exc:
            messagebox.showerror("Delete failed", str(exc))

    def _fill_table(self, rows: list[dict]) -> None:
        columns = list(rows[0].keys()) if rows else ["id", *TABLE_FIELDS[self.resource.get()]]
        self.tree.configure(columns=columns)
        for column in columns:
            self.tree.heading(column, text=column)
            self.tree.column(column, width=120, stretch=True)
        self.tree.delete(*self.tree.get_children())
        for row in rows:
            self.tree.insert("", tk.END, values=[row.get(column, "") for column in columns])

    def _filters(self) -> dict[str, str]:
        raw = self.filter_text.get().strip()
        if not raw:
            return {}
        if "=" not in raw:
            return {"full_name" if self.resource.get() == "clients" else "name": raw}
        key, value = raw.split("=", 1)
        return {key.strip(): value.strip()}

    def _editor_json(self) -> dict:
        raw = self.editor.get("1.0", tk.END).strip()
        if not raw:
            return {}
        return json.loads(raw)

    def _selected_id(self) -> int | None:
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Selection required", "Select a row first")
            return None
        values = self.tree.item(selected[0], "values")
        columns = self.tree["columns"]
        return int(values[list(columns).index("id")])


def main() -> None:
    app = ProkatGUI()
    app.mainloop()


if __name__ == "__main__":
    main()

