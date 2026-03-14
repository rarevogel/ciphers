from textual.app import App, ComposeResult
from textual.widgets import Input, DataTable, Label, RadioSet, RadioButton, Static
from textual.containers import Horizontal, Vertical, ScrollableContainer
from textual.reactive import reactive
from textual import on

ALPHA = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'


def clean(s: str) -> str:
    return ''.join(c for c in s.upper() if c in ALPHA)


def process(phrase: str, keyword: str, encrypt: bool) -> tuple[str, list]:
    p, k = clean(phrase), clean(keyword)
    if not p or not k:
        return '', []
    out, pairs = '', []
    for i, ch in enumerate(p):
        pi = ALPHA.index(ch)
        ki = ALPHA.index(k[i % len(k)])
        ri = (pi + ki) % 26 if encrypt else (pi - ki + 26) % 26
        out += ALPHA[ri]
        pairs.append((ch, k[i % len(k)], pi, ki, ri, ALPHA[ri]))
    return out, pairs


SQUARE_CSS = """
Screen {
    background: $surface;
}

#layout {
    height: 1fr;
}

#left {
    width: 1fr;
    min-width: 36;
    padding: 1 2;
}

#right {
    width: 44;
    padding: 1 2;
    border-left: tall $primary-darken-2;
}

.section-title {
    text-style: bold;
    color: $primary;
    margin-bottom: 1;
}

#mode-row {
    height: 3;
    margin-bottom: 1;
}

.input-label {
    color: $text-muted;
    margin-top: 1;
}

#result-box {
    background: $primary-darken-3;
    color: $primary-lighten-2;
    border: tall $primary;
    padding: 0 2;
    height: 3;
    margin: 1 0;
    content-align: left middle;
}

#step-table {
    height: 1fr;
    margin-top: 1;
}

#square-title {
    text-style: bold;
    color: $primary;
    margin-bottom: 1;
}

#square-scroll {
    height: 1fr;
}

#square-static {
    width: auto;
}
"""


class VigenereApp(App):
    CSS = SQUARE_CSS
    TITLE = "Vigenère Cipher"

    phrase: reactive[str] = reactive('')
    keyword: reactive[str] = reactive('')
    encrypt: reactive[bool] = reactive(True)

    def compose(self) -> ComposeResult:
        with Horizontal(id='layout'):
            with Vertical(id='left'):
                yield Label('Vigenère Cipher', classes='section-title')

                with Horizontal(id='mode-row'):
                    with RadioSet(id='mode'):
                        yield RadioButton('Versleutelen', value=True, id='rb-enc')
                        yield RadioButton('Ontsleutelen', id='rb-dec')

                yield Label('Tekst', classes='input-label')
                yield Input(placeholder='bijv. HELLOWORLD', id='phrase-input')

                yield Label('Sleutelwoord', classes='input-label')
                yield Input(placeholder='bijv. KEY', id='key-input')

                yield Static('—', id='result-box')

                yield Label('Stap voor stap', classes='section-title')
                table = DataTable(id='step-table', cursor_type='row')
                table.add_columns(
                    'Orig.', 'Sleutel', 'Pos. orig.',
                    'Pos. sleutel', 'Berekening', 'Resultaat'
                )
                yield table

            with Vertical(id='right'):
                yield Label('Vigenère vierkant', id='square-title')
                with ScrollableContainer(id='square-scroll'):
                    yield Static(self._build_square([]), id='square-static')

    def _build_square(self, pairs: list) -> str:
        active = {(p[3], p[2]) for p in pairs}
        lines = []
        header = '  ' + ' '.join(ALPHA)
        lines.append(header)
        for row in range(26):
            cells = [ALPHA[row] + ' ']
            for col in range(26):
                letter = ALPHA[(row + col) % 26]
                if (row, col) in active:
                    cells.append(f'[bold reverse]{letter}[/]')
                else:
                    cells.append(letter)
            lines.append(' '.join(cells))
        return '\n'.join(lines)

    def _refresh(self):
        phrase = self.phrase
        keyword = self.keyword
        encrypt = self.encrypt

        out, pairs = process(phrase, keyword, encrypt)

        result_box = self.query_one('#result-box', Static)
        label = 'Versleuteld' if encrypt else 'Ontsleuteld'
        result_box.update(f'{label}: [bold]{out or "—"}[/bold]')

        table = self.query_one('#step-table', DataTable)
        table.clear()
        op = '+' if encrypt else '-'
        for orig, key, pi, ki, ri, res in pairs:
            table.add_row(orig, key, str(pi), str(ki), f'{pi} {op} {ki} = {ri}', f'[bold]{res}[/bold]')

        square = self.query_one('#square-static', Static)
        square.update(self._build_square(pairs))

    @on(Input.Changed, '#phrase-input')
    def on_phrase_changed(self, event: Input.Changed):
        self.phrase = event.value
        self._refresh()

    @on(Input.Changed, '#key-input')
    def on_key_changed(self, event: Input.Changed):
        self.keyword = event.value
        self._refresh()

    @on(RadioSet.Changed, '#mode')
    def on_mode_changed(self, event: RadioSet.Changed):
        self.encrypt = (event.index == 0)
        self._refresh()


if __name__ == '__main__':
    VigenereApp().run()
