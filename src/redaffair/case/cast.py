import random

LEGACY = {
    "marcus": {
        "name": "Aiden Adams",
        "characteristics": ["stoic", "bearded", "calm", "philosophical"],
        "curses": ["chem-sucker", "sinkhook", "fucking pig", "federal gangster", "murder jockey"]
    },
    "napoleon": {
        "name": 'Bladovich "Blake" Jughashvili',
        "characteristics": ["short", "intense", "militaristic", "ambitious"],
        "curses": ["synthrot", "neural-plushie", "prescription grade fool", "leakskull", "spiritual hernia"]
    },
    "cleopatra": {
        "name": "Alice Oliverae",
        "characteristics": ["regal", "serpentine", "charismatic", "patient"],
        "curses": ["joy thief", "state ghoul", "cashcop", "moonboot-licker", "chitterlings egg"]
    },
    "thatcher": {
        "name": "Nyx Singénero",
        "characteristics": ["detached", "strong", "unusual", "calculating"],
        "curses": ["state sponsored thug", "gas-cow", "auctioneer of justice", "unbelievably fucking stupid asshole", "viscera venture capitalist"]
    },
    "janitor": {
        "name": "Elliot Luka",
        "characteristics": ["quiet", "observant", "nervous", "diligent"],
        "curses": ["cheese dick", "pig bitch", "evolved yeast infection", "bureaucratic non-entity", "nosey fucking freak"]
    },
    "cook": {
        "name": "Adeline Malovega",
        "characteristics": ["reliable", "frenetic", "avoidant", "unpredictable"],
        "curses": ["Mr. Jerk", "death-jockey", "short-order disappointment", "needle-dick double bitch", "space-pig"]
    },
    "patron": {
        "name": "Alexander Hemlock",
        "characteristics": ["forgetful", "blasé", "lonely", "old-fashioned"],
        "curses": ["pussywillow", "cuck", "achey half-dead punk", "idiot child", "gun sucking piss sniffing shitheel"]
    }
}

EXTENDED = {
    "valerius": {
        "name": "Valerius Kane",
        "characteristics": ["arrogant", "wealthy", "vain", "cowardly"],
        "curses": ["trust fund waste", "silk-wrapped parasite", "neon peacock", "empty suit", "cowardly custard"]
    },
    "seraphina": {
        "name": "Seraphina Vance",
        "characteristics": ["cold", "efficient", "ruthless", "calculating"],
        "curses": ["ice queen", "corporate drone", "soul-sucking lawyer", "clockwork bitch", "cutthroat capitalist"]
    },
    "jax": {
        "name": "Jax Teller",
        "characteristics": ["reckless", "loyal", "brash", "unpredictable"],
        "curses": ["grease monkey", "loose cannon", "redneck rocket", "dumb muscle", "piston-head"]
    },
    "elara": {
        "name": "Elara Quinn",
        "characteristics": ["curious", "nervous", "brilliant", "anxious"],
        "curses": ["jittery nerd", "pencil pusher", "overthinking mess", "fragile egghead", "twitchy lab rat"]
    },
    "silas": {
        "name": "Silas Thorne",
        "characteristics": ["brooding", "mysterious", "quiet", "dangerous"],
        "curses": ["creepy bastard", "shadow lurker", "edgelord", "silent freak", "moody prick"]
    },
    "aria": {
        "name": "Aria Sterling",
        "characteristics": ["vibrant", "loud", "artistic", "temperamental"],
        "curses": ["drama queen", "airhead", "flaky artist", "attention whore", "starving creative"]
    },
    "magnus": {
        "name": "Magnus Stone",
        "characteristics": ["stubborn", "strong", "direct", "loyal"],
        "curses": ["brick wall", "meathead", "stubborn mule", "dense rock", "loyal dog"]
    },
    "lyra": {
        "name": "Lyra Cox",
        "characteristics": ["observant", "sly", "patient", "manipulative"],
        "curses": ["sneaky bitch", "spy", "two-faced snake", "puppet master", "smiling assassin"]
    },
    "orion": {
        "name": "Orion Black",
        "characteristics": ["proud", "noble", "honorable", "rigid"],
        "curses": ["stuck up", "holier-than-thou", "pretentious prick", "knight in rusty armor", "rigid fool"]
    },
    "cassius": {
        "name": "Cassius Clay",
        "characteristics": ["charming", "fast-talking", "smooth", "deceptive"],
        "curses": ["slick salesman", "con artist", "silver tongue", "greaseball", "charming snake"]
    },
    "nova": {
        "name": "Nova Starling",
        "characteristics": ["energetic", "optimistic", "naive", "bright"],
        "curses": ["bubbly idiot", "naive child", "perky pest", "delusional optimist", "sunshine moron"]
    },
    "dr_aris": {
        "name": "Dr. Aris Thorne",
        "characteristics": ["analytical", "detached", "precise", "skeptical"],
        "curses": ["cold fish", "robot", "know-it-all", "clinical bastard", "soulless scientist"]
    },
    "felix": {
        "name": "Felix Vane",
        "characteristics": ["sarcastic", "lazy", "clever", "jaded"],
        "curses": ["lazy bum", "smartass", "slacker", "cynical prick", "wasted potential"]
    }
}

RETIRED_AS_KILLER = {
    "thatcher": ["classic"]
}

# Canonical metadata for pre-made cast members, from
# /sdcard/AIDS/RACF/AGERELATIONS.md. Ages stay locked in the Workshop;
# roles/relations are defaults.
CANONICAL = {
    # Legacy (Diner)
    "marcus":    {"age": 27, "role": "", "relation": "", "bonds": []},
    "napoleon":  {"age": 32, "role": "", "relation": "", "bonds": []},
    "cleopatra": {"age": 30, "role": "", "relation": "", "bonds": []},
    "thatcher":  {"age": 43, "role": "", "relation": "", "bonds": []},
    "janitor":   {"age": 46, "role": "", "relation": "", "bonds": []},
    "cook":      {"age": 22, "role": "", "relation": "", "bonds": []},
    "patron":    {"age": 83, "role": "", "relation": "", "bonds": []},
    # Extended
    "valerius":  {"age": 33, "role": "Stranger", "relation": "", "bonds": [
        {"target": "seraphina", "label": "Brother of Seraphina"},
        {"target": "aria", "label": "Aria's boyfriend"},
    ]},
    "seraphina": {"age": 30, "role": "Stranger", "relation": "", "bonds": [
        {"target": "valerius", "label": "Sister to Valerius"},
    ]},
    "jax":       {"age": 25, "role": "Friend", "relation": "", "bonds": [
        {"target": "cook", "label": "Adeline's boyfriend"},
    ]},
    "elara":     {"age": 20, "role": "Friend", "relation": "", "bonds": [
        {"target": "cook", "label": "Adeline's roommate"},
    ]},
    "silas":     {"age": 36, "role": "Stranger", "relation": "", "bonds": []},
    "aria":      {"age": 31, "role": "Friend", "relation": "", "bonds": [
        {"target": "valerius", "label": "Valerius's girlfriend"},
    ]},
    "magnus":    {"age": 38, "role": "Relative", "relation": "Sibling", "bonds": [
        {"target": "nova", "label": "Nova's older brother"},
        {"target": "victim", "label": "Marsha Stone's brother"},
    ]},
    "lyra":      {"age": 24, "role": "Friend", "relation": "", "bonds": [
        {"target": "orion", "label": "Orion's friend"},
    ]},
    "orion":     {"age": 25, "role": "Friend", "relation": "", "bonds": [
        {"target": "lyra", "label": "Friend of Lyra"},
        {"target": "cassius", "label": "Boyfriend to Cassius"},
    ]},
    "cassius":   {"age": 22, "role": "Friend", "relation": "", "bonds": [
        {"target": "orion", "label": "Orion's boyfriend"},
    ]},
    "nova":      {"age": 19, "role": "Stranger", "relation": "", "bonds": [
        {"target": "silas", "label": "Unknown acquaintance with Silas"},
    ]},
    "dr_aris":   {"age": 42, "role": "Stranger", "relation": "", "bonds": [
        {"target": "nova", "label": "Nova's mother"},
    ]},
    "felix":     {"age": 23, "role": "Friend", "relation": "", "bonds": [
        {"target": "nova", "label": "Nova's boyfriend"},
    ]},
}

for _k, _meta in CANONICAL.items():
    if _k in LEGACY:
        LEGACY[_k].update(_meta)
    if _k in EXTENDED:
        EXTENDED[_k].update(_meta)

MILD_CURSES = [
    "jerk", "creep", "idiot", "clown", "bore", "liar", "bully", "cheat", "snob",
    "snoop", "mooch", "coward", "dimwit", "fool", "oaf", "lout", "brute",
    "shrew", "gossip", "hack", "dork", "weasel", "twit", "lummox",
    "windbag", "busybody", "killjoy", "scrooge", "simpleton", "noodle",
]

PROFANE_TRAITS = {
    "short", "intense", "militaristic", "ambitious", "serpentine", "detached",
    "strong", "unusual", "calculating", "nervous", "frenetic", "unpredictable",
    "arrogant", "vain", "cold", "ruthless", "reckless", "brash", "brooding",
    "mysterious", "dangerous", "loud", "temperamental", "stubborn",
    "manipulative", "rigid", "fast-talking", "deceptive", "sarcastic",
    "jaded", "sly", "direct", "proud", "brutish", "violent",
}


def _curse_pool(band):
    if band == "profane":
        pool = sorted({c for entry in list(LEGACY.values()) + list(EXTENDED.values())
                       for c in entry.get("curses", [])})
        if pool:
            return list(pool)
    return list(MILD_CURSES)


def draw_curses(traits, rng=None, n=5):
    rng = rng or random
    clean = [str(t).strip().lower() for t in (traits or []) if str(t).strip()]
    if clean:
        harsh = sum(1 for t in clean if t in PROFANE_TRAITS)
        band = "profane" if harsh * 2 >= len(clean) else "mild"
    else:
        band = "mild"
    main = _curse_pool(band)
    picks = []
    if band == "profane":
        picks.extend(rng.sample(main, min(4, len(main))))
        soft = [m for m in MILD_CURSES if m not in picks]
        if soft:
            picks.append(rng.choice(soft))
    else:
        picks.extend(rng.sample(main, min(n, len(main))))
    return picks[:n]
