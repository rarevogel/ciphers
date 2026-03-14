import tkinter as tk
import string

ALPHABET = string.ascii_uppercase

# ── Logica ────────────────────────────────────────────────────────────────────
def build_table(keys):
    rows = []
    for key in keys:
        key_upper = key.upper()
        seen = []
        for ch in key_upper:
            if ch in ALPHABET and ch not in seen:
                seen.append(ch)
        rest = [c for c in ALPHABET if c not in seen]
        row = "".join(seen + rest)
        rows.append((key_upper, row))
    return rows


def encrypt_steps(plaintext, masterkey, table):
    if not table or not masterkey:
        return []
    masterkey_upper = masterkey.upper()
    steps = []
    key_idx = 0
    for ch in plaintext.upper():
        if ch not in ALPHABET:
            steps.append({"plain_ch": ch, "enc_ch": ch, "alpha": False})
            continue
        mk_char   = masterkey_upper[key_idx % len(masterkey_upper)]
        row_index = key_idx % len(table)
        key_idx  += 1
        col_index = ord(ch) - ord('A')
        _, row    = table[row_index]
        enc_ch    = row[col_index]
        steps.append({
            "alpha":     True,
            "plain_ch":  ch,
            "mk_char":   mk_char,
            "row_index": row_index,
            "col_index": col_index,
            "enc_ch":    enc_ch,
        })
    return steps


# ── Kleuren ───────────────────────────────────────────────────────────────────
BG        = "#0d0d0d"
BG2       = "#141414"
BG3       = "#1c1c1c"
ACCENT    = "#00ff99"
ACCENT2   = "#00ccff"
DIM       = "#f0f0f0"
TEXT      = "#cccccc"
HIGHLIGHT = "#1a3a2a"
GRID_HEAD = "#002211"
HL_ROW    = "#7a3200"
HL_COL    = "#7a6600"
HL_CELL   = "#cc0055"
MAP_PLAIN = "#00ccff"
MAP_ENC   = "#00ff99"
MAP_KEY   = "#ff9900"
CURSOR_BG = "#2a0033"


class VigenereApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Vigenère Cipher")
        self.configure(bg=BG)
        self.resizable(True, True)
        self.geometry("1280x840")

        self.keys           = []
        self.table          = []
        self._cell_labels   = {}   # (row_idx, col_idx) -> Label; row -1 = header
        self._hl_cells      = set()
        self._steps         = []
        self._selected_step = None
        self._map_rows      = []
        self._vtable_rows   = []   # list of (key_label, frame) for confirmed rows
        self._preview_frame = None # preview rij widget
        self._key_col_width = 10   # huidige breedte (in tekens) van de key-labelkolom

        self._build_ui()
        self._refresh_table()

    # ─────────────────────────────────────────────────────────────────────────
    def _build_ui(self):
        tk.Label(self, text="VIGENÈRE CIPHER", font=("Courier New", 17, "bold"),
                 bg=BG, fg=ACCENT).pack(pady=(14, 0))
        tk.Label(self, text="custom key-based substitution  ·  live highlight",
                 font=("Courier New", 9), bg=BG, fg=DIM).pack(pady=(0, 10))

        main = tk.Frame(self, bg=BG)
        main.pack(fill="both", expand=True, padx=14, pady=2)

        left = tk.Frame(main, bg=BG, width=250)
        left.pack(side="left", fill="y", padx=(0, 12))
        left.pack_propagate(False)

        mid = tk.Frame(main, bg=BG)
        mid.pack(side="left", fill="both", expand=True)

        right = tk.Frame(main, bg=BG, width=290)
        right.pack(side="left", fill="y", padx=(12, 0))
        right.pack_propagate(False)

        self._build_left(left)
        self._build_mid(mid)
        self._build_right(right)

        bottom = tk.Frame(self, bg=BG2)
        bottom.pack(fill="x", padx=14, pady=(6, 14))
        self._build_bottom(bottom)

    # ── Links: keys + plaintext ───────────────────────────────────────────────
    def _build_left(self, parent):
        tk.Label(parent, text="CIPHER KEYS", font=("Courier New", 10, "bold"),
                 bg=BG, fg=ACCENT2).pack(anchor="w", pady=(0, 4))
        tk.Label(parent,
                 text="Add a customkey:",
                 font=("Courier New", 8), bg=BG, fg=DIM,
                 justify="left", wraplength=240).pack(anchor="w", pady=(0, 8))

        ef = tk.Frame(parent, bg=BG)
        ef.pack(fill="x", pady=(0, 4))
        self.key_entry = tk.Entry(ef, font=("Courier New", 12), bg=BG3,
                                  fg=ACCENT, insertbackground=ACCENT,
                                  relief="flat", bd=4)
        self.key_entry.pack(side="left", fill="x", expand=True)
        self.key_entry.bind("<Return>",     lambda e: self._add_key())
        self.key_entry.bind("<KeyRelease>", lambda e: self._update_preview_row())
        tk.Button(ef, text="+", font=("Courier New", 12, "bold"),
                  bg=ACCENT, fg=BG, relief="flat", bd=0, padx=8,
                  command=self._add_key, cursor="hand2").pack(side="left", padx=(4, 0))

        tk.Label(parent, text="ADDED KEYS", font=("Courier New", 8),
                 bg=BG, fg=DIM).pack(anchor="w", pady=(10, 2))
        self.keys_frame = tk.Frame(parent, bg=BG)
        self.keys_frame.pack(fill="x")
        tk.Button(parent, text="wis alle keys", font=("Courier New", 8),
                  bg=BG3, fg=DIM, relief="flat", bd=0, cursor="hand2",
                  command=self._clear_keys).pack(anchor="w", pady=(8, 0))

        tk.Frame(parent, bg=DIM, height=1).pack(fill="x", pady=12)

        tk.Label(parent, text="PLAIN TEXT", font=("Courier New", 10, "bold"),
                 bg=BG, fg=ACCENT2).pack(anchor="w", pady=(0, 4))
        self.plaintext_entry = tk.Text(parent, font=("Courier New", 11),
                                       bg=BG3, fg=TEXT, insertbackground=TEXT,
                                       relief="flat", bd=4, height=5, wrap="word")
        self.plaintext_entry.pack(fill="x")
        self.plaintext_entry.bind("<KeyRelease>", lambda e: self._update_output())

    # ── Midden: vigenère-tabel ────────────────────────────────────────────────
    def _build_mid(self, parent):
        tk.Label(parent, text="VIGENÈRE TABLE", font=("Courier New", 10, "bold"),
                 bg=BG, fg=ACCENT2).pack(anchor="w", pady=(0, 4))
        cf = tk.Frame(parent, bg=BG)
        cf.pack(fill="both", expand=True)
        self.vtable_canvas = tk.Canvas(cf, bg=BG2, highlightthickness=0)
        vsb = tk.Scrollbar(cf, orient="vertical",   command=self.vtable_canvas.yview)
        hsb = tk.Scrollbar(cf, orient="horizontal", command=self.vtable_canvas.xview)
        self.vtable_canvas.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        vsb.pack(side="right",  fill="y")
        hsb.pack(side="bottom", fill="x")
        self.vtable_canvas.pack(fill="both", expand=True)
        self.vtable_frame = tk.Frame(self.vtable_canvas, bg=BG2)
        self.vtable_canvas.create_window((0, 0), window=self.vtable_frame, anchor="nw")
        self.vtable_frame.bind("<Configure>",
                               lambda e: self.vtable_canvas.configure(
                                   scrollregion=self.vtable_canvas.bbox("all")))

    # ── Rechts: encryptie-stappen ─────────────────────────────────────────────
    def _build_right(self, parent):
        tk.Label(parent, text="ENCRYPTION STEPS", font=("Courier New", 10, "bold"),
                 bg=BG, fg=ACCENT2).pack(anchor="w", pady=(0, 2))
        tk.Label(parent, text="Click a row - highlights in table",
                 font=("Courier New", 8), bg=BG, fg=DIM).pack(anchor="w", pady=(0, 6))

        hdr = tk.Frame(parent, bg=GRID_HEAD)
        hdr.pack(fill="x")
        for txt, w in [("#", 3), ("PT", 4), ("MK", 4), ("RIJ", 4), ("KOL", 4), ("→", 3), ("CT", 4)]:
            tk.Label(hdr, text=txt, font=("Courier New", 9, "bold"),
                     bg=GRID_HEAD, fg=ACCENT2, width=w, anchor="center").pack(side="left")

        cf = tk.Frame(parent, bg=BG)
        cf.pack(fill="both", expand=True)
        self.map_canvas = tk.Canvas(cf, bg=BG2, highlightthickness=0)
        vsb = tk.Scrollbar(cf, orient="vertical", command=self.map_canvas.yview)
        self.map_canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self.map_canvas.pack(fill="both", expand=True)
        self.map_frame = tk.Frame(self.map_canvas, bg=BG2)
        self.map_canvas.create_window((0, 0), window=self.map_frame, anchor="nw")
        self.map_frame.bind("<Configure>",
                            lambda e: self.map_canvas.configure(
                                scrollregion=self.map_canvas.bbox("all")))

    # ── Onderste balk ─────────────────────────────────────────────────────────
    def _build_bottom(self, parent):
        inner = tk.Frame(parent, bg=BG2)
        inner.pack(fill="x", padx=12, pady=10)
        tk.Label(inner, text="MASTER KEY", font=("Courier New", 10, "bold"),
                 bg=BG2, fg=ACCENT).grid(row=0, column=0, sticky="w", pady=(0, 4))
        tk.Label(inner, text="ENCRYPTED MESSAGE", font=("Courier New", 10, "bold"),
                 bg=BG2, fg=ACCENT).grid(row=0, column=1, sticky="w",
                                         pady=(0, 4), padx=(28, 0))
        self.masterkey_entry = tk.Entry(inner, font=("Courier New", 13),
                                        bg=BG3, fg=ACCENT, insertbackground=ACCENT,
                                        relief="flat", bd=4, width=28)
        self.masterkey_entry.grid(row=1, column=0, sticky="ew")
        self.masterkey_entry.bind("<KeyRelease>", lambda e: self._update_output())
        self.output_var = tk.StringVar()
        tk.Entry(inner, textvariable=self.output_var,
                 font=("Courier New", 13), bg=BG3, fg=BG,
                 relief="flat", bd=4, state="readonly").grid(
            row=1, column=1, sticky="ew", padx=(28, 0))
        inner.columnconfigure(1, weight=1)

    # ── Key beheer ────────────────────────────────────────────────────────────
    def _add_key(self):
        key = self.key_entry.get().strip().upper()
        if key and key not in self.keys:
            self.keys.append(key)
            self.key_entry.delete(0, "end")
            self._refresh_table()
            self._update_output()

    def _remove_key(self, key):
        self.keys = [k for k in self.keys if k != key]
        self._refresh_table()
        self._update_output()

    def _clear_keys(self):
        self.keys = []
        self._refresh_table()
        self._update_output()

    def _refresh_keys_list(self):
        for w in self.keys_frame.winfo_children():
            w.destroy()
        for key in self.keys:
            row = tk.Frame(self.keys_frame, bg=HIGHLIGHT)
            row.pack(fill="x", pady=1)
            tk.Label(row, text=key, font=("Courier New", 10, "bold"),
                     bg=HIGHLIGHT, fg=ACCENT, padx=6, pady=2).pack(side="left")
            tk.Button(row, text="×", font=("Courier New", 9),
                      bg=HIGHLIGHT, fg=DIM, relief="flat", bd=0, cursor="hand2",
                      command=lambda k=key: self._remove_key(k)).pack(side="right", padx=4)

    # ── Vigenère-tabel: één rij aanmaken ─────────────────────────────────────
    def _make_vtable_row(self, row_idx, key_label, row_str, is_preview_row=False):
        CELL_W  = 2
        FONT    = ("Courier New", 9)
        base_bg = "#1a1a00" if is_preview_row else ("#101a14" if row_idx % 2 == 0 else BG2)

        rf = tk.Frame(self.vtable_frame, bg=base_bg)
        rf.pack(fill="x")

        key_color = "#888800" if is_preview_row else ACCENT
        tk.Label(rf, text=f"{key_label:<{self._key_col_width}}", font=("Courier New", 9, "bold"),
                 bg=base_bg, fg=key_color, padx=4, width=self._key_col_width).pack(side="left")

        for col_idx, ch in enumerate(row_str):
            in_key = ch in key_label
            fg_col = ACCENT if in_key else TEXT
            bg_col = HIGHLIGHT if in_key else base_bg
            lbl = tk.Label(rf, text=ch, font=FONT,
                           bg=bg_col, fg=fg_col, width=CELL_W)
            lbl.pack(side="left")
            lbl._base_bg = bg_col
            lbl._base_fg = fg_col
            self._cell_labels[(row_idx, col_idx)] = lbl

        return rf

    # ── Vigenère-tabel: volledig herbouwen (alleen bij key-wijziging) ─────────
    def _refresh_table(self, *_):
        self.table = build_table(self.keys)
        # Bereken benodigde breedte op basis van langste confirmed key
        self._key_col_width = max((len(k) for k in self.keys), default=10)
        self._key_col_width = max(self._key_col_width, 10)  # minimaal 10

        for w in self.vtable_frame.winfo_children():
            w.destroy()
        self._cell_labels.clear()
        self._hl_cells.clear()
        self._vtable_rows   = []
        self._preview_frame = None

        if not self.table:
            tk.Label(self.vtable_frame,
                     text="Add a custom key to see a table.",
                     font=("Courier New", 10), bg=BG2, fg=DIM,
                     padx=12, pady=12).pack()
            self._refresh_keys_list()
            self._update_output()
            return

        # Header – één keer gebouwd, nooit meer herbouwd
        hdr = tk.Frame(self.vtable_frame, bg=GRID_HEAD)
        hdr.pack(fill="x")
        tk.Label(hdr, text=f"{'KEY':<{self._key_col_width}}", font=("Courier New", 9, "bold"),
                 bg=GRID_HEAD, fg=ACCENT2, padx=4, width=self._key_col_width).pack(side="left")
        for col_idx, ch in enumerate(ALPHABET):
            lbl = tk.Label(hdr, text=ch, font=("Courier New", 9, "bold"),
                           bg=GRID_HEAD, fg=DIM, width=2)
            lbl.pack(side="left")
            lbl._base_bg = GRID_HEAD
            lbl._base_fg = DIM
            self._cell_labels[(-1, col_idx)] = lbl

        # Vaste rijen voor confirmed keys
        for row_idx, (key_label, row_str) in enumerate(self.table):
            rf = self._make_vtable_row(row_idx, key_label, row_str, is_preview_row=False)
            self._vtable_rows.append((key_label, rf))

        self._refresh_keys_list()
        self._update_preview_row()
        self._update_output()

    # ── Vigenère-tabel: alleen preview-rij bijwerken (bij typen in key-veld) ──
    def _update_preview_row(self):
        preview = self.key_entry.get().strip().upper()

        # Als de preview langer is dan de huidige kolombreedteen herbouw alles
        if preview and len(preview) > self._key_col_width:
            self._key_col_width = len(preview)
            # Herbouw de hele tabel met de nieuwe breedte
            for w in self.vtable_frame.winfo_children():
                w.destroy()
            self._cell_labels.clear()
            self._hl_cells.clear()
            self._vtable_rows   = []
            self._preview_frame = None

            hdr = tk.Frame(self.vtable_frame, bg=GRID_HEAD)
            hdr.pack(fill="x")
            tk.Label(hdr, text=f"{'KEY':<{self._key_col_width}}", font=("Courier New", 9, "bold"),
                     bg=GRID_HEAD, fg=ACCENT2, padx=4, width=self._key_col_width).pack(side="left")
            for col_idx, ch in enumerate(ALPHABET):
                lbl = tk.Label(hdr, text=ch, font=("Courier New", 9, "bold"),
                               bg=GRID_HEAD, fg=DIM, width=2)
                lbl.pack(side="left")
                lbl._base_bg = GRID_HEAD
                lbl._base_fg = DIM
                self._cell_labels[(-1, col_idx)] = lbl

            for row_idx, (key_label, row_str) in enumerate(self.table):
                rf = self._make_vtable_row(row_idx, key_label, row_str, is_preview_row=False)
                self._vtable_rows.append((key_label, rf))

        # Verwijder bestaande preview-rij
        if self._preview_frame is not None:
            row_idx = len(self._vtable_rows)
            for col_idx in range(26):
                self._cell_labels.pop((row_idx, col_idx), None)
            self._preview_frame.destroy()
            self._preview_frame = None

        # Nieuwe preview-rij toevoegen als nog niet confirmed
        if preview and preview not in self.keys:
            row_idx = len(self._vtable_rows)
            _, row_str = build_table([preview])[0]
            self._preview_frame = self._make_vtable_row(
                row_idx, preview, row_str, is_preview_row=True)

        self._update_output()

    # ── Highlight ─────────────────────────────────────────────────────────────
    def _clear_highlights(self):
        for (r, c) in list(self._hl_cells):
            lbl = self._cell_labels.get((r, c))
            if lbl:
                lbl.configure(bg=lbl._base_bg, fg=lbl._base_fg)
        self._hl_cells.clear()

    def _apply_highlight(self, row_index, col_index):
        self._clear_highlights()
        if row_index is None or col_index is None:
            return
        if row_index >= len(self.table):
            return

        # Kolom-header
        lbl = self._cell_labels.get((-1, col_index))
        if lbl:
            lbl.configure(bg=HL_COL, fg="#ffffff")
            self._hl_cells.add((-1, col_index))

        # Gehele rij
        for c in range(26):
            lbl = self._cell_labels.get((row_index, c))
            if lbl:
                if c == col_index:
                    lbl.configure(bg=HL_CELL, fg="#ffffff")
                else:
                    lbl.configure(bg=HL_ROW, fg="#ffcc88")
                self._hl_cells.add((row_index, c))

        # Scroll naar rij
        try:
            lbl = self._cell_labels.get((row_index, col_index))
            if lbl:
                lbl.update_idletasks()
                frame_h = self.vtable_frame.winfo_height()
                if frame_h > 0:
                    self.vtable_canvas.yview_moveto(lbl.winfo_y() / frame_h)
        except Exception:
            pass

    # ── Eén map-rij aanmaken ─────────────────────────────────────────────────
    def _make_map_row(self, step_idx, step, alpha_idx):
        row_bg = "#101a14" if alpha_idx % 2 == 0 else BG2

        rf = tk.Frame(self.map_frame, bg=row_bg, cursor="hand2")
        rf.pack(fill="x")
        rf._step     = step
        rf._step_idx = step_idx
        rf._base_bg  = row_bg

        def on_enter(e, f=rf):
            if f._step_idx != self._selected_step:
                bg = "#1a2a1a"
                f.configure(bg=bg)
                for ch in f.winfo_children():
                    ch.configure(bg=bg)

        def on_leave(e, f=rf):
            if f._step_idx != self._selected_step:
                f.configure(bg=f._base_bg)
                for ch in f.winfo_children():
                    ch.configure(bg=f._base_bg)

        def on_click(e, f=rf):
            self._select_step(f._step_idx, f._step)

        rf.bind("<Enter>",    on_enter)
        rf.bind("<Leave>",    on_leave)
        rf.bind("<Button-1>", on_click)

        def cell(parent, txt, fg, w):
            l = tk.Label(parent, text=txt, font=("Courier New", 9),
                         bg=parent["bg"], fg=fg, width=w, anchor="center")
            l.pack(side="left")
            l.bind("<Button-1>", lambda e, f=rf: on_click(e, f))

        cell(rf, str(alpha_idx + 1),       DIM,       3)
        cell(rf, step["plain_ch"],          MAP_PLAIN, 4)
        cell(rf, step["mk_char"],           MAP_KEY,   4)
        cell(rf, str(step["row_index"]),    DIM,       4)
        cell(rf, str(step["col_index"]),    DIM,       4)
        cell(rf, "→",                       DIM,       3)
        cell(rf, step["enc_ch"],            MAP_ENC,   4)

        return rf

    # ── Mapping-tabel: incrementeel bijwerken ─────────────────────────────────
    def _update_map_incremental(self, new_steps):
        """
        Vergelijkt new_steps met de huidige _map_rows.
        - Gemeenschappelijk prefix dat ongewijzigd is: niets doen.
        - Rijen die verdwenen zijn (bericht ingekort): destroy() van achteren.
        - Nieuwe rijen (bericht verlengd): alleen die toevoegen.
        - Als een stap in het midden gewijzigd is (andere masterkey bijv.):
          alles vanaf die positie opnieuw opbouwen.
        """
        # Bouw lijst van alleen alpha-steps met hun step_idx
        new_alpha = [(i, s) for i, s in enumerate(new_steps) if s.get("alpha")]
        old_alpha = self._map_rows  # list of (step_idx, rf, step)

        # Zoek eerste afwijkende positie
        common = 0
        for a, b in zip(new_alpha, old_alpha):
            new_i, new_s = a
            old_i, old_rf, old_s = b
            if (new_s["plain_ch"]  == old_s["plain_ch"]  and
                    new_s["mk_char"]   == old_s["mk_char"]   and
                    new_s["enc_ch"]    == old_s["enc_ch"]    and
                    new_s["row_index"] == old_s["row_index"] and
                    new_s["col_index"] == old_s["col_index"]):
                common += 1
            else:
                break

        # Verwijder rijen vanaf 'common' die niet meer kloppen
        for _, rf, _ in old_alpha[common:]:
            rf.destroy()
        self._map_rows = old_alpha[:common]

        # Verwijder placeholder-label als die er nog is
        for w in self.map_frame.winfo_children():
            if isinstance(w, tk.Label):
                w.destroy()

        # Voeg nieuwe rijen toe; update ook rf._step voor hergebruikte rijen
        for alpha_idx, (step_idx, step) in enumerate(new_alpha):
            if alpha_idx < common:
                # Rij bestaat al — update de step-referentie voor correcte highlights
                old_step_idx, old_rf, _ = self._map_rows[alpha_idx]
                old_rf._step     = step
                old_rf._step_idx = step_idx
                self._map_rows[alpha_idx] = (step_idx, old_rf, step)
                continue
            rf = self._make_map_row(step_idx, step, alpha_idx)
            self._map_rows.append((step_idx, rf, step))

        # Lege tabel: placeholder tonen
        if not self._map_rows:
            tk.Label(self.map_frame, text="(no data)",
                     font=("Courier New", 9), bg=BG2, fg=DIM,
                     padx=8, pady=8).pack()

    def _select_step(self, step_idx, step):
        for si, rf, _ in self._map_rows:
            bg = CURSOR_BG if si == step_idx else rf._base_bg
            rf.configure(bg=bg)
            for ch in rf.winfo_children():
                ch.configure(bg=bg)
        self._selected_step = step_idx
        self._apply_highlight(step["row_index"], step["col_index"])

    # ── Output ────────────────────────────────────────────────────────────────
    def _update_output(self, *_):
        plaintext = self.plaintext_entry.get("1.0", "end-1c")
        masterkey = self.masterkey_entry.get().strip()

        if self.table and masterkey and plaintext.strip():
            new_steps = encrypt_steps(plaintext, masterkey, self.table)
            encrypted = "".join(s["enc_ch"] for s in new_steps)
        else:
            new_steps = []
            encrypted = ""

        self.output_var.set(encrypted)

        # Incrementeel bijwerken — alleen diff verwerken
        self._update_map_incremental(new_steps)
        self._steps = new_steps

        # Highlight automatisch de laatste stap
        alpha_steps = [(i, s) for i, s in enumerate(self._steps) if s.get("alpha")]
        if alpha_steps:
            last_i, last_s = alpha_steps[-1]
            self._selected_step = None   # forceer re-select
            self._select_step(last_i, last_s)
        else:
            self._selected_step = None
            self._clear_highlights()


if __name__ == "__main__":
    app = VigenereApp()
    app.mainloop()
