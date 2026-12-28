"""Übergang vom ersten Pokédex über den Rivalen bis zur Rückkehr ins Labor."""

from arenen import settle


def play(g):
    g.go("b", 85)
    g.go("b", 85)
    g.walk(("down", 3))
    g.go(None, 365)
    g.capture("23-lind-anruf", "disaster!", "Katastrophe!")
    settle(g)
    assert not g.read("wSpecialPhoneCallID")
    g.warp("CherrygroveCity", 32, 7)
    g.walk(("right", 2))
    g.go(None, 290)
    g.until("wants to battle!", "will kämpfen!", frames=82)
    g.capture("24-rosalia")
    g.until("Fight", "Flucht", frames=80)
    g.capture("25-rattfratz", "Rattata", "Rattfratz")
    start = g.state()

    # Zuerst eine Niederlage in der vom Skript erlaubten Variante CANLOSE.
    hp = g.addr("wBattleMonHP")
    g.mem[hp:hp + 2] = [0, 1]
    g.until("waste of time.", "Zeitverschwendung.", frames=80, limit=120)
    g.capture("26-niederlage")
    g.until("Trainer Card", "Trainerpass", frames=80)
    g.capture("27-trainerpass-niederlage")
    settle(g)

    # Zweite Variante ab dem identischen Kampfmenü mit verstärktem Kratzer.
    g.restore(start)
    atk = g.addr("wBattleMonAttack")
    for _ in range(150):
        if ("▶Kratzer" if g.de else "▶Scratch") in g.last:
            g.mem[atk:atk + 10] = [3, 231] * 5
        g.go("a", 78)
        if ("deinen Sieg?" if g.de else "happy you won?") in g.last:
            break
    g.capture("28-sieg", "happy you won?", "deinen Sieg?")
    g.until("Trainer Card", "Trainerpass", frames=80)
    g.capture("29-trainerpass-sieg")
    settle(g)
    assert g.read("wCherrygroveCitySceneID") == 2

    g.warp("ElmsLab", 4, 6)
    g.walk(("up", 2))
    g.go(None, 155)
    g.until("Lyra:", "Lyra:", frames=85)
    g.go(None, 55)
    g.capture("30-lyra")
    g.until("get his name?", "wie er heißt?", frames=85)
    g.capture("31-polizei")
    g.until("Rival's name?", "Dein Rivale?", frames=100)
    g.go("right", 30)
    for _ in range(7):
        g.go("a", 75)
    g.capture("32-rivalenname", "Bbbbbbb", "Bbbbbbb")
    g.go("a", 140)
    g.capture("33-bestaetigung", "Bbbbbbb", "Bbbbbbb")
    g.until("Mystery Egg", "Rätsel-Ei.", frames=85)
    g.capture("34-ei-uebergabe")
    g.until("Elm: This?", "Lind: Das hier?", frames=80)
    g.capture("35-lind")
    settle(g)
    assert g.read("wElmsLabSceneID") == 2
    print(f"OK – {g.rom.name} Anruf, beide Kampfausgänge in Rosalia, Polizei, Rivalenname und Ei.", flush=True)
