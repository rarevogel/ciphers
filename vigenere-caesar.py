import tkinter as tk
from tkinter import ttk

ALPHA = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'

def clean(s):
    return s.upper().replace(' ', '').translate(
        str.maketrans('', '', ''.join(c for c in s.upper() if c not in ALPHA + ' '))
    )

def clean_alpha(s):
    return ''.join(c for c in s.upper() if c in ALPHA)

def process(phrase, keyword, encrypt=True):
    p = clean_alpha(phrase)
    k = clean_alpha(keyword)
    if not p or not k:
        return '', []
    out = ''
    pairs = []
    for i, ch in enumerate(p):
        pi = ALPHA.index(ch)
        ki = ALPHA.index(k[i % len(k)])
        ri = (pi + ki) % 26 if encrypt else (pi - ki + 26) % 26
        out += ALPHA[ri]
        pairs.append((ch, k[i % len(k)], pi, ki, ri, ALPHA[ri]))
    return out, pairs


class VigenereApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Vigenère Cipher')
        self.resizable(True, True)
        self.configure(bg='#f9f9f7')
        self.minsize(820, 600)

        self.mode = tk.StringVar(value='encrypt')
        self._build_ui()
        self._update()

    def _build_ui(self):
        pad = dict(padx=16, pady=8)

        # Mode toggle
        top = tk.Frame(self, bg='#f9f9f7')
        top.pack(fill='x', **pad)
        tk.Label(top, text='Modus:', bg='#f9f9f7', font=('Helvetica', 11)).pack(side='left')
        for label, val in [('Versleutelen', 'encrypt'), ('Ontsleutelen', 'decrypt')]:
            tk.Radiobutton(
                top, text=label, variable=self.mode, value=val,
                bg='#f9f9f7', font=('Helvetica', 11),
                command=self._update
            ).pack(side='left', padx=8)

        # Inputs
        inp = tk.Frame(self, bg='#f9f9f7')
        inp.pack(fill='x', **pad)

        tk.Label(inp, text='Tekst:', bg='#f9f9f7', font=('Helvetica', 11), width=10, anchor='w').grid(row=0, column=0, sticky='w', pady=4)
        self.phrase_var = tk.StringVar()
        self.phrase_var.trace_add('write', lambda *_: self._update())
        tk.Entry(inp, textvariable=self.phrase_var, font=('Courier', 12), width=40).grid(row=0, column=1, sticky='ew', padx=8)

        tk.Label(inp, text='Sleutelwoord:', bg='#f9f9f7', font=('Helvetica', 11), width=10, anchor='w').grid(row=1, column=0, sticky='w', pady=4)
        self.key_var = tk.StringVar()
        self.key_var.trace_add('write', lambda *_: self._update())
        tk.Entry(inp, textvariable=self.key_var, font=('Courier', 12), width=40).grid(row=1, column=1, sticky='ew', padx=8)
        inp.columnconfigure(1, weight=1)

        # Result
        res = tk.Frame(self, bg='#eef3fb', bd=0, highlightbackground='#c0d4f0', highlightthickness=1)
        res.pack(fill='x', padx=16, pady=4)
        self.result_label = tk.Label(res, text='Versleutelde tekst:', bg='#eef3fb', font=('Helvetica', 10), fg='#4a6a9a', anchor='w')
        self.result_label.pack(anchor='w', padx=12, pady=(8, 2))
        self.result_var = tk.StringVar(value='—')
        tk.Label(res, textvariable=self.result_var, bg='#eef3fb', font=('Courier', 16, 'bold'), fg='#1a3a6a', anchor='w').pack(anchor='w', padx=12, pady=(0, 8))

        # Step table
        step_frame = tk.LabelFrame(self, text='Stap voor stap', bg='#f9f9f7', font=('Helvetica', 10))
        step_frame.pack(fill='x', **pad)

        cols = ('origineel', 'sleutel', 'orig_pos', 'sleutel_pos', 'berekening', 'resultaat')
        headers = ('Origineel', 'Sleutel', 'Orig. pos', 'Sleutel pos', 'Berekening', 'Resultaat')
        self.step_tree = ttk.Treeview(step_frame, columns=cols, show='headings', height=6)
        for col, hdr in zip(cols, headers):
            self.step_tree.heading(col, text=hdr)
            self.step_tree.column(col, width=100, anchor='center')
        vsb = ttk.Scrollbar(step_frame, orient='vertical', command=self.step_tree.yview)
        self.step_tree.configure(yscrollcommand=vsb.set)
        self.step_tree.pack(side='left', fill='both', expand=True)
        vsb.pack(side='right', fill='y')

        # Vigenère square
        sq_frame = tk.LabelFrame(self, text='Vigenère vierkant', bg='#f9f9f7', font=('Helvetica', 10))
        sq_frame.pack(fill='both', expand=True, **pad)

        canvas_wrap = tk.Frame(sq_frame, bg='#f9f9f7')
        canvas_wrap.pack(fill='both', expand=True)

        self.sq_canvas = tk.Canvas(canvas_wrap, bg='white', highlightthickness=0)
        hbar = tk.Scrollbar(canvas_wrap, orient='horizontal', command=self.sq_canvas.xview)
        vbar = tk.Scrollbar(canvas_wrap, orient='vertical', command=self.sq_canvas.yview)
        self.sq_canvas.configure(xscrollcommand=hbar.set, yscrollcommand=vbar.set)
        hbar.pack(side='bottom', fill='x')
        vbar.pack(side='right', fill='y')
        self.sq_canvas.pack(side='left', fill='both', expand=True)

        self._draw_square([])

    def _draw_square(self, pairs):
        c = self.sq_canvas
        c.delete('all')
        cell = 22
        offset = cell + 2
        active = set((p[3], p[2]) for p in pairs)  # (row=ki, col=pi)

        for col in range(26):
            x = offset + col * cell + cell // 2
            c.create_text(x, cell // 2 + 2, text=ALPHA[col], font=('Courier', 9, 'bold'), fill='#666')
        for row in range(26):
            y = offset + row * cell + cell // 2
            c.create_text(cell // 2 + 2, y, text=ALPHA[row], font=('Courier', 9, 'bold'), fill='#666')

        for row in range(26):
            for col in range(26):
                x1 = offset + col * cell
                y1 = offset + row * cell
                x2 = x1 + cell
                y2 = y1 + cell
                letter = ALPHA[(row + col) % 26]
                if (row, col) in active:
                    c.create_rectangle(x1, y1, x2, y2, fill='#c8dcf8', outline='#aac4f0')
                    c.create_text(x1 + cell // 2, y1 + cell // 2, text=letter, font=('Courier', 9, 'bold'), fill='#1a3a6a')
                else:
                    c.create_rectangle(x1, y1, x2, y2, fill='white', outline='#e0e0e0')
                    c.create_text(x1 + cell // 2, y1 + cell // 2, text=letter, font=('Courier', 9), fill='#333')

        total = offset + 26 * cell
        c.configure(scrollregion=(0, 0, total, total))

    def _update(self):
        phrase = self.phrase_var.get()
        keyword = self.key_var.get()
        encrypt = self.mode.get() == 'encrypt'

        self.result_label.config(
            text='Versleutelde tekst:' if encrypt else 'Ontsleutelde tekst:'
        )

        out, pairs = process(phrase, keyword, encrypt)
        self.result_var.set(out if out else '—')

        # Update step table
        for row in self.step_tree.get_children():
            self.step_tree.delete(row)

        op = '+' if encrypt else '-'
        for orig, key, pi, ki, ri, res in pairs:
            calc = f'{pi} {op} {ki} = {ri}'
            self.step_tree.insert('', 'end', values=(orig, key, pi, ki, calc, res))

        self._draw_square(pairs)


if __name__ == '__main__':
    app = VigenereApp()
    app.mainloop()
