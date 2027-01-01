"""Data-driven engine for non-classic RedAffair cases.

Classic Diner stays on the original game.py engine untouched. This engine reads
Case objects built in the Workshop (or generated) and honours cast fields such
as role/relation, age windows, examine descriptions, alibi/motive ask items,
dialogue nodes, motive gossip, and walk-on trigger events.
"""
import json
import random
from pathlib import Path

active_case_path = None


def _age_window(age):
    try:
        a = int(age)
    except Exception:
        return ""
    if a <= 0:
        return ""
    low = (a // 5) * 5
    return f"{low}-{low + 5}"


def _load_case(case_id):
    from .case import Case
    from .case.location_sets import LOCATION_SETS, room_display as _room_display
    if case_id in ("verified_workshop", "workshop") or active_case_path:
        path = Path(active_case_path) if active_case_path else None
        if path is None or not path.exists():
            raise ValueError("Verified workshop case file not found")
        case = Case.from_dict(json.loads(path.read_text()))
    else:
        from .case import load_case
        case = load_case(case_id)
    case.rebuild_flat_evidence()
    from .case import Location
    rooms = []
    if case.location_set in LOCATION_SETS:
        rooms = list(LOCATION_SETS[case.location_set]["rooms"])
    if not rooms:
        rooms = list(case.locations.keys()) or ["scene"]
    for room in rooms:
        if room not in case.locations:
            case.locations[room] = Location(desc=f"{_room_display(room).upper()}.")
    first_room = rooms[0]
    for key, sus in case.suspects.items():
        target = (getattr(sus, "room_assignment", "") or "").strip()
        if target in case.locations:
            for rname, loc in case.locations.items():
                if rname != target and key in loc.suspects:
                    loc.suspects.remove(key)
            if key not in case.locations[target].suspects:
                case.locations[target].suspects.append(key)
        elif not any(key in loc.suspects for loc in case.locations.values()):
            case.locations[first_room].suspects.append(key)
    return case


def play_case(case_id):
    case = _load_case(case_id)
    suspects = case.suspects
    locations = case.locations
    items = case.items
    victim_name = case.victim.name if case.victim and case.victim.name else "the victim"

    def first_name(full):
        return (full or "").split()[0] if full else "Someone"

    def resolve_suspect(text):
        t = (text or "").strip().lower()
        if not t:
            return None
        if t in case.suspect_aliases:
            return case.suspect_aliases[t]
        for key, sus in suspects.items():
            if t == key.lower() or t == (sus.name or "").lower():
                return key
            if t == first_name(sus.name).lower():
                return key
        return None

    def age_window(s):
        return _age_window(getattr(s, "age", 0))

    from .case.location_sets import room_display

    def location_list():
        return [room_display(r) for r in locations.keys()]

    current = next(iter(locations.keys()), "scene")
    clues = set()
    fired = set()
    age_chance = {k: random.randint(11, 99) for k in suspects}
    age_room_cache = {}
    hidden_walkons = set()
    for key, sus in suspects.items():
        if getattr(sus, "walk_on", False):
            hidden_walkons.add(key)
            for loc in locations.values():
                if key in loc.suspects:
                    loc.suspects.remove(key)

    def add_clue(item_id):
        if item_id in clues:
            return
        clues.add(item_id)
        item = items.get(item_id)
        label = item.display_name if item else item_id
        print(f"Evidence: {label} ({len(clues)})")
        fire_events("EVIDENCE_FOUND", evidence_id=item_id)

    def fire_events(trigger, room=None, evidence_id=None):
        for ev in case.special_events:
            eid = getattr(ev, "event_id", "")
            if eid in fired:
                continue
            mode = getattr(ev, "trigger_mode", "free") or "free"
            ev_trigger = (getattr(ev, "trigger", "") or "").strip()
            matched = False
            if trigger == "ROOM_ENTRY":
                matched = ev_trigger in ("", "ROOM_ENTRY", room)
            elif trigger == "EVIDENCE_FOUND":
                matched = ev_trigger in ("", "EVIDENCE_FOUND", evidence_id)
            elif trigger == "ACCUSATION":
                matched = ev_trigger in ("", "ACCUSATION") or mode == "free"
            elif trigger == "MINUTE":
                matched = ev_trigger in ("", "MINUTE")
            elif trigger == "MANUAL":
                matched = ev_trigger in ("", "MANUAL")
            if not matched:
                continue
            fired.add(eid)
            if eid.startswith("WALKON-"):
                key = eid[len("WALKON-"):]
                if key in suspects:
                    hidden_walkons.discard(key)
                    home = getattr(suspects[key], "room_assignment", "") or room or current
                    if home not in locations:
                        home = current
                    if key not in locations[home].suspects:
                        locations[home].suspects.append(key)
                    if not getattr(ev, "prose", ""):
                        ev.prose = f"{suspects[key].name} walks in."
            prose = getattr(ev, "prose", "")
            if prose:
                print(f"[EVENT] {prose}")

    def describe():
        loc = locations.get(current)
        if not loc:
            print("An empty, featureless room.")
            return
        print(loc.desc)
        for key in list(loc.suspects):
            if key in hidden_walkons or key not in suspects:
                continue
            sus = suspects[key]
            if not sus.alive or sus.exonerated:
                continue
            line = f"\n{first_name(sus.name)} is here."
            if getattr(sus, "role", ""):
                line += f" Role: {sus.role}."
            print(line)
            if getattr(sus, "description", ""):
                print(sus.description)
            # Age inclusion is rolled once per room and then cached for future visits.
            if getattr(sus, "age", 0):
                cache_key = (current, key)
                if cache_key not in age_room_cache:
                    chance = age_chance.get(key, 50)
                    age_room_cache[cache_key] = (random.random() * 100.0 < chance)
                if age_room_cache[cache_key]:
                    win = age_window(sus)
                    if win:
                        print(f"They look to be about the age of {win}.")

    def relationship_line(sus):
        role = (getattr(sus, "role", "") or "").strip()
        if not role:
            return "I don't have anything to say about that."
        if role == "Relative":
            rel = (getattr(sus, "relation", "") or "relative").lower()
            return f"We're family—I'm {victim_name}'s {rel}."
        lines = {
            "Stranger": "I never met them. Stranger, through and through.",
            "Friend": "We were friends. That's the long and short of it.",
            "Enemy": "We didn't get along. Enemy is the honest word.",
            "Customer": "I'm a customer here. That's the whole relationship.",
            "Contractor": "I do contract work here. Nothing more to it.",
        }
        return lines.get(role, f"I'm {role.lower()} to them.")

    def examine(text):
        sus_key = resolve_suspect(text)
        if sus_key:
            sus = suspects[sus_key]
            desc = (getattr(sus, "description", "") or "").strip()
            print(desc or f"You look over {first_name(sus.name)}. Nothing stands out beyond the obvious.")
            win = age_window(sus)
            if win:
                print(f"They look to be about the age of {win}.")
            return
        t = (text or "").strip().lower()
        for iid, item in items.items():
            if t in (iid.lower(), (item.display_name or "").lower()):
                print(item.prose or item.display_name)
                return
        print("You give it a good look over. Nothing more to learn from that.")

    def talk(text):
        key = resolve_suspect(text)
        if not key or key not in suspects:
            print("Who did you want to talk to?")
            return
        sus = suspects[key]
        if current not in locations or key not in locations[current].suspects or key in hidden_walkons:
            print(f"{first_name(sus.name)} isn't here.")
            return
        who = first_name(sus.name)
        board = getattr(case, "dialogue_boilerplate", None)
        bp = board.get(key, {}) if isinstance(board, dict) else {}
        if not isinstance(bp, dict):
            bp = {}
        others = bp.get("about_others") if isinstance(bp.get("about_others"), dict) else {}

        def ask_alibi():
            for iid, item in items.items():
                if getattr(item, "acquisition", "") != "ask" or getattr(item, "item_type", "") != "alibi":
                    continue
                room = (getattr(item, "room", "") or "").strip().lower()
                if room in (key.lower(), (sus.name or "").lower(), who.lower()):
                    print(f"{who}: {item.prose}")
                    add_clue(item.item_id)
                    return
            print(f"{who} doesn't have anything to add about that.")

        def ask_motive():
            for iid, item in items.items():
                if getattr(item, "acquisition", "") != "ask" or getattr(item, "item_type", "") != "motive":
                    continue
                room = (getattr(item, "room", "") or "").strip().lower()
                if room in (key.lower(), (sus.name or "").lower(), who.lower()):
                    print(f"{who}: {item.prose}")
                    add_clue(item.item_id)
                    return
            print(f"{who} doesn't have anything to add about that.")

        def ask_victim():
            line = (bp.get("about_victim") or "").strip()
            print(f"{who}: {line}" if line else f"{who} doesn't have anything to add about that.")

        def ask_others():
            targets = []
            for b in (getattr(sus, "bonds", []) or []):
                t = (b.get("target") or "").strip()
                if t in suspects and t != key and t not in targets:
                    targets.append(t)
            for t in others.keys():
                if t in suspects and t != key and t not in targets:
                    targets.append(t)
            gossip = getattr(case, "MOTIVE_GOSSIP", {}) or {}
            if key in gossip:
                t = gossip[key][0]
                if t in suspects and t != key and t not in targets:
                    targets.append(t)
            if not targets:
                print(f"{who} doesn't have anything to add about that.")
                return
            while True:
                print("0. Back")
                for i, t in enumerate(targets, 1):
                    print(f"{i}. About {first_name(suspects[t].name)}")
                c = input("> ").strip()
                if c == "0" or not c:
                    return
                if not c.isdigit() or not (1 <= int(c) <= len(targets)):
                    print("That doesn't work.")
                    continue
                t = targets[int(c) - 1]
                line = (others.get(t) or "").strip()
                clue = ""
                if not line and key in gossip and gossip[key][0] == t:
                    line = (gossip[key][1] or "").strip()
                    clue = (gossip[key][2] or "").strip()
                if line:
                    print(f"{who}: {line}")
                    if clue:
                        add_clue(clue)
                else:
                    print(f"{who} doesn't have anything to add about that.")
                return

        def ask_menu():
            while True:
                print("0. Back")
                print("1. About Others")
                print("2. About Alibi")
                print("3. About Motive")
                print("4. About Victim")
                c = input("> ").strip()
                if c == "0" or not c:
                    return
                if c == "1":
                    ask_others()
                elif c == "2":
                    ask_alibi()
                elif c == "3":
                    ask_motive()
                elif c == "4":
                    ask_victim()
                else:
                    print("That doesn't work.")

        print(f"\nYou approach {who}.")
        while True:
            opts = []
            labels = []
            if getattr(sus, "role", ""):
                opts.append(("relationship", None))
                labels.append("Relationship w/ Victim")
            if (bp.get("introduction") or "").strip():
                opts.append(("line", bp.get("introduction")))
                labels.append("Introduction")
            if (bp.get("seen_anything") or "").strip():
                opts.append(("line", bp.get("seen_anything")))
                labels.append("Seen Anything")
            opts.append(("ask", None))
            labels.append("Ask")
            for node in case.dialogue_nodes:
                sp = (node.speaker or "").strip().lower()
                if sp in (key.lower(), (sus.name or "").lower(), who.lower()):
                    opts.append(("node", node))
                    labels.append(f"{node.category} ({node.node_id})")
            print("0. Step away")
            for i, label in enumerate(labels, 1):
                print(f"{i}. {label}")
            choice = input("> ").strip()
            if choice == "0" or not choice:
                break
            if not choice.isdigit() or not (1 <= int(choice) <= len(opts)):
                print("That doesn't work.")
                continue
            kind, payload = opts[int(choice) - 1]
            if kind == "relationship":
                print(f"{who}: \"{relationship_line(sus)}\"")
            elif kind == "line":
                print(f"{who}: {payload}")
            elif kind == "node":
                print(f"{who}: {payload.text}")
            elif kind == "ask":
                ask_menu()

    def look():
        print("##CLEARSCREEN##")
        describe()
        fire_events("ROOM_ENTRY", room=current)

    def go(room):
        nonlocal current
        if not room:
            print("Where do you want to go? " + ", ".join(location_list()))
            return
        target = None
        low = room.strip().lower()
        for r in locations:
            if r.lower() == low or room_display(r).lower() == low or room_display(r).lower().removeprefix("the ") == low:
                target = r
                break
        if target is None:
            print("Not a room. Try: " + ", ".join(location_list()))
            return
        current = target
        print("##CLEARSCREEN##")
        describe()
        fire_events("ROOM_ENTRY", room=current)

    def accuse(text):
        key = resolve_suspect(text)
        if not key:
            print("Invalid suspect.")
            return
        fire_events("ACCUSATION")
        if key == case.killer_key:
            print(f"You accuse {first_name(suspects[key].name)}. The room goes still. Case closed.")
        else:
            print(f"You accuse {first_name(suspects[key].name)}. It doesn't hold. The real killer walks.")
        raise KeyboardInterrupt

    print(f"{case.title}\n")
    print("Commands: look/l, go <room>/g, examine <target>/x, talk <suspect>/t, inventory/i, help/h, accuse <suspect>/a, quit/q")
    describe()
    fire_events("ROOM_ENTRY", room=current)
    while True:
        try:
            raw = input("> ").strip()
        except EOFError:
            break
        if not raw:
            continue
        parts = raw.split()
        verb = parts[0].lower()
        rest = " ".join(parts[1:])
        if verb in ("look", "l"):
            look()
        elif verb in ("go", "g"):
            go(rest)
        elif verb in ("examine", "x", "e"):
            examine(rest)
        elif verb in ("talk", "t"):
            talk(rest)
        elif verb in ("inventory", "i"):
            print(f"Evidence: {len(clues)}")
            for iid in sorted(clues):
                it = items.get(iid)
                print(f" - {it.display_name if it else iid}")
        elif verb in ("help", "h", "?"):
            print("look, go <room>, examine <suspect/item>, talk <suspect>, inventory, accuse <suspect>, quit")
        elif verb in ("accuse", "a"):
            accuse(rest)
        elif verb in ("quit", "q"):
            print("You step away from the case.")
            break
        else:
            print("Unrecognized command. Type help.")
