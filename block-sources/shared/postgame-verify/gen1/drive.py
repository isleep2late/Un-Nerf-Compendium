from vb import *

YES = bytes([0x98, 0x84, 0x92])


def yesno(e):
    r8 = e.row(8)
    r10 = e.row(10)
    return YES in r8 and bytes([0x8D, 0x8E]) in r10


def arrow(e):
    return e.row(16)[18] == 0xEE


class Rec:
    def __init__(s, e):
        s.e = e
        s.pages = []
        s.last = None
        s.log = []

    def snap(s, tag=""):
        b = s.e.box()
        if b != s.last:
            s.last = b
            if any(c != 0x7F for c in b[0] + b[1]):
                s.pages.append((tag, b))


def run_dialog(e, answers, rec, maxit=6000, battle_key="a", stop_idle=40, on_battle=None):
    answers = list(answers)
    idle = 0
    seen_battle = False
    events = []
    for it in range(maxit):
        e.tick(2)
        inb = e.r("wIsInBattle")
        if inb:
            if not seen_battle:
                seen_battle = True
                events.append(("battle_start", inb, e.fr))
                if on_battle:
                    on_battle(e)
        rec.snap("B" if inb else "O")
        if yesno(e):
            a = answers.pop(0) if answers else "no"
            events.append(("yesno", a))
            e.tick(6)
            if a == "no":
                e.press("down", 3, 6)
                e.press("a", 3, 20)
            elif a == "b":
                e.press("b", 3, 20)
            else:
                e.press("a", 3, 20)
            idle = 0
            continue
        if inb or arrow(e) or e.r("hWY") == 0 or e.r("wJoyIgnore"):
            if inb or arrow(e) or e.r("hWY") == 0:
                e.press(battle_key if inb else "a", 3, 8)
            idle = 0
            continue
        if e.free():
            idle += 1
            if idle > stop_idle:
                break
        else:
            idle = 0
    return events


def squash(pages):
    out = []
    for i, (t, p) in enumerate(pages):
        if i + 1 < len(pages):
            n = pages[i + 1][1]
            a0, a1 = p[0].rstrip(b"\x7f"), p[1].rstrip(b"\x7f")
            if n[0].startswith(a0) and n[1].startswith(a1) and (len(a0) or len(a1)) and n != p:
                continue
        out.append((t, p))
    return out


def ptxt(p):
    return dec(p[0]).rstrip() + " / " + dec(p[1]).rstrip()
