"""Gezielte Testaufrufe der Textbox über MapTextbox mit vorbereiteten Puffern."""

from reise import Game


def encoded(name):
    for letter in name:
        if letter.isupper():
            yield ord(letter) - ord("A") + 0x80
        elif letter.islower():
            yield ord(letter) - ord("a") + 0xa0
        else:
            yield {" ": 0x7f, "¯": 0x5e, "-": 0xbc, ".": 0x9c}[letter]
    yield 0x53


def run(rom, out, german, state):
    g = Game(rom, out, german)
    try:
        g.restore(state)
        g.warp("Route35GoldenrodGate", 2, 4)
        g.go("left", 25)
        before = g.state()
        for i, (label, a, b) in enumerate([
            ("_PutAwayTheDecoText", "Pikachu", ""),
            ("_SetUpTheDecoText", "Pikachu", ""),
            ("_PutAwayAndSetUpText", "Pikachu", "Lapras"),
            ("ElmPhoneEvoText_Location", "Magneton", "Magnettunnel" if german else "Magnet¯Tunnel"),
            ("LyraPhoneLandmarkText", "", "Radioturm¯Lavandia" if german else "Lav.Radio¯Tower"),
        ], 1):
            g.restore(before)
            waits = []
            called = []

            def prepare(_):
                if called:
                    return
                called.append(label)
                bank, addr = g.symbols[label]
                reg = g.p.register_file
                reg.B, reg.HL = bank, addr
                for field, value in [("wStringBuffer3", a), ("wStringBuffer4", b)]:
                    k = g.addr(field)
                    data = list(encoded(value))
                    assert len(data) <= 19
                    g.mem[k:k + len(data)] = data

            g.p.hook_register(*g.symbols["MapTextbox"], prepare, None)
            g.p.hook_register(*g.symbols["PromptText"], lambda _: waits.append(True), None)
            try:
                for _ in range(10):
                    g.go("a", 115)
                    if waits:
                        break
                assert waits == [True] and called == [label], (label, waits, called, g.last)
                g.go(None, 150)
                name = (b or a).replace("¯", " ")
                g.capture(f"{i:02}-{label.lstrip('_')}", name, name)
            finally:
                g.p.hook_deregister(*g.symbols["PromptText"])
                g.p.hook_deregister(*g.symbols["MapTextbox"])
        print(f"OK – {rom.name} fünf Textpausen einschließlich 18-stelliger Ortsangabe im Deutschen.",
              flush=True)
    finally:
        g.p.stop(save=False)
