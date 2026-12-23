"""Guide pins for the map, read off the official 'Visit Leonida' map (1400 px view coordinates).

Pins with `mu=True` are already in map units (read off our own map / labels.json).
A pin without `r` is an exact spot; with `r` (view px) it is a search area. `n` is an
optional number or letter drawn on the pin (steps of a chain). Writes map/pins.json
(for the preview) and is imported by the guide build to attach `map` to each guide.
"""
import json
import pathlib

from labels import to_map

HERE = pathlib.Path(__file__).resolve().parent
SCALE = 1000 / 1746 * (1870 / 1400)  # view px -> map units

PINS = {
    "tv-tower-easter-egg": [dict(x=790, y=1220, r=18)],
    "skunk-ape-kirk": [dict(x=785, y=1300, r=30)],
    "ufo-encounter": [dict(x=520, y=740, r=55)],
    "dexter-apartment": [dict(x=1163, y=840)],
    "fast-furious-car": [dict(x=1086, y=937)],
    "cool-dog": [dict(x=790, y=1505, r=40)],
    "crab-lab": [dict(x=680, y=1450, r=35)],
    "arthur-morgan-hat": [dict(x=450, y=775, r=25)],
    "shirley-missable": [dict(x=800, y=1575, r=40)],
    "bret-hunting": [dict(x=697, y=450, r=55)],
    "vice-city-portal": [
        dict(x=815, y=1555, r=18, n="S"),
        dict(x=990, y=1035, r=22, n="1"), dict(x=820, y=957, r=22, n="2"), dict(x=785, y=1600, r=22, n="3"),
        dict(x=1195, y=880, r=22, n="4"), dict(x=955, y=870, r=22, n="5"), dict(x=430, y=700, r=22, n="6"),
        dict(x=775, y=1288, r=20, n="7"), dict(x=1115, y=1195, r=22, n="8"), dict(x=740, y=1310, r=20, n="9"),
        dict(x=470, y=712, r=20, n="10"), dict(x=808, y=1322, r=20, n="11"), dict(x=610, y=1110, r=22, n="12"),
        dict(x=883, y=1365, n="★"),
    ],
    "mario-luigi-hats": [dict(x=725, y=345, r=25)],
    "killer-clown-elevator": [dict(x=1142, y=990)],
    "dexter-kill-room": [dict(x=745, y=1640, r=18)],
    "simulation-garage": [dict(x=920, y=772, r=25)],
    "collateral-hitman": [dict(x=1180, y=960, r=40)],
    "satan-hell": [dict(x=427, y=632, r=16)],
    "hyde-island-hunt": [dict(x=803, y=215, r=22)],
    "marbelle-hotel": [dict(x=975, y=962, r=12)],
    "scarface-motel": [dict(x=1200, y=1040, r=12)],
    "mushroom-trip": [dict(x=905, y=405, r=14)],
    "final-flush": [dict(x=946, y=1414, r=14, n="1"), dict(x=943, y=1140, r=16, n="2"), dict(x=790, y=1290, r=22, n="3")],
    "ghost-ship": [dict(x=1083, y=470, r=18)],
    "red-hulk": [dict(x=625, y=655, r=30)],
    "christine-car": [dict(x=850, y=490, r=35)],
    "dom-vamos": [dict(x=385, y=1005, r=16)],
    "ninja-turtles": [dict(x=915, y=422, r=16)],
    "ufo-house": [dict(x=762, y=690, r=14)],
    "michaels-boat": [dict(x=830, y=1540, r=35)],
    "four-horsemen-room": [dict(x=850, y=385, r=22)],
    "undead-nightmare-painting": [dict(x=1075, y=885, r=10)],
    "kalaga-firewatch-shed": [dict(x=640, y=430, r=45)],
    "vault-radio": [dict(x=982, y=1025, r=12)],
    "sniper-la-perle-playlist": [dict(x=951, y=890, r=16, n="1"), dict(x=976, y=950, r=12, n="2")],
    "charred-toros": [dict(x=948, y=872, r=16)],
    "gold-bourbon-windsor": [dict(x=1011, y=861, r=20)],
    "purple-drank-emerus": [dict(x=1079, y=1021, r=18)],
    "infernus-police-garage": [dict(x=952, y=946, r=22)],
    "hellfire-junkyard": [dict(x=790, y=1310, r=35)],
    "pink-growler-garage": [dict(x=1032, y=904, r=14, n="1"), dict(x=930, y=895, r=22, n="2")],
    "gold-rush-tempesta": [dict(x=1205, y=999, r=25)],
    "big-cat-furia": [dict(x=1112, y=984, r=16)],
    "port-gellhorn-drift-car": [dict(x=420, y=690, r=30)],
    "nightlight-schafter": [dict(x=915, y=1018, r=20)],
    # Crowex watches, in map units: 1-4 Rialto Islands / Ocean Beach / port, 5-9 west Vice City,
    # 10-13 outside the city. Radius = how sure we are of the building.
    "crowex-kaleidoscope": [dict(x=816, y=655, r=6, mu=True)],
    "crowex-watches": [
        dict(x=816, y=655, r=6, n="1", mu=True), dict(x=794, y=671, r=6, n="2", mu=True),
        dict(x=882, y=726, r=12, n="3", mu=True), dict(x=827, y=779, r=9, n="4", mu=True),
        dict(x=710.4, y=700.4, r=5, n="5", mu=True), dict(x=664.5, y=743, r=8, n="6", mu=True),
        dict(x=592, y=697, r=9, n="7", mu=True), dict(x=596, y=712, r=9, n="8", mu=True),
        dict(x=582, y=790, r=14, n="9", mu=True), dict(x=292, y=505, r=12, n="10", mu=True),
        dict(x=382, y=962, r=22, n="11", mu=True), dict(x=615, y=258, r=14, n="12", mu=True),
        dict(x=273, y=737, r=14, n="13", mu=True),
    ],
    "alien-rescue": [dict(x=578, y=1012, r=18, mu=True)],
    "presidents-bunker": [
        dict(x=728, y=760, r=8, n="1", mu=True), dict(x=661, y=740, r=8, n="2", mu=True),
        dict(x=772, y=408, r=16, n="3", mu=True), dict(x=380, y=890, r=16, n="4", mu=True),
    ],
    "1010-murals": [
        dict(x=657, y=699, r=8, n="1", mu=True), dict(x=723, y=757, r=6, n="2", mu=True),
        dict(x=716, y=765, r=6, n="3", mu=True), dict(x=718, y=687, r=8, n="4", mu=True),
        dict(x=887, y=729, r=10, n="5", mu=True), dict(x=630, y=771, r=8, n="G", mu=True),
    ],
    "la-llorona": [dict(x=498, y=310, r=18, mu=True)],
    "kitty-litter-labs": [
        dict(x=705, y=645, r=12, n="1", mu=True), dict(x=375, y=300, r=18, n="F", mu=True),
    ],
    "tsunami-zorrusso": [dict(x=676, y=940, r=10, mu=True)],
    "pixel-elegy-container": [dict(x=256, y=764, r=5, mu=True)],
    "royal-ruby-emerus": [dict(x=794, y=676, r=8, mu=True)],
    "bloodbath-phoenix-slator-towing": [dict(x=628, y=792, r=14, mu=True)],
    "mamba-gt-leaf-links": [dict(x=794, y=578, r=9, mu=True)],
    "pegassi-vitello-waning-sands": [dict(x=772, y=436, r=12, mu=True)],
    "piccia-furia-peacock-estates": [dict(x=676, y=930, r=10, mu=True)],
    "pegassi-toros-tequesta": [dict(x=744, y=834, r=9, mu=True)],
    "dom-charger-grayson": [dict(x=377, y=279, r=7, mu=True)],
    "cuban-hermes": [dict(x=226, y=400, r=10, mu=True)],
    "anime-akane-key-lento": [dict(x=586, y=1148, r=12, mu=True)],
    "turbo-ruiner-key-lento": [dict(x=578, y=1174, r=14, mu=True)],
    "gravekeeper-walton": [dict(x=369, y=276, r=10, mu=True)],
    "beer-monster-marshall": [dict(x=478, y=424, r=6, mu=True)],
    "blue-drake-penumbra": [dict(x=537, y=412, r=8, mu=True)],
    "rampant-stallion": [dict(x=752, y=450, r=16, mu=True)],
    "darkling-dominator": [dict(x=290, y=600, r=9, mu=True)],
    "belpoint-yacht-safe": [dict(x=170, y=795, r=8, mu=True)],
    "hamlet-teddy-bear-warehouse": [dict(x=600, y=978, r=16, mu=True)],
    "prison-tunnel-stallion": [dict(x=395, y=626, r=10, n="1", mu=True), dict(x=478, y=478, r=28, n="2", mu=True)],
    "liberty-city-postcard": [dict(x=291, y=495, r=14, mu=True)],
    "gellhorn-missing-tourists": [
        dict(x=294, y=489, r=10, n="S", mu=True), dict(x=302, y=500, r=10, n="1", mu=True),
        dict(x=284, y=470, r=12, n="2", mu=True), dict(x=240, y=532, r=14, n="3", mu=True),
    ],
    "undaunted-cartel-yacht": [dict(x=495, y=1015, r=35, n="1", mu=True), dict(x=268, y=912, r=22, n="2", mu=True)],
    "nancys-crawler": [dict(x=380, y=393, r=16, n="1", mu=True), dict(x=420, y=258, r=24, n="2", mu=True)],
    "cottonmouth-trailer-safe": [dict(x=490, y=1100, r=14, mu=True)],
    "martha-lyle-outlaws": [dict(x=455, y=175, r=14, n="1", mu=True), dict(x=508, y=196, r=18, n="2", mu=True)],
    "selkie-hole-explorers-knife": [dict(x=440, y=587, r=14, mu=True)],
    "griffin-bunker-balsero": [dict(x=590, y=700, r=18, mu=True)],
    "pelican-valley-hunter-cabin": [dict(x=522, y=1030, r=20, mu=True)],
    "electric-fang-secret-tattoo": [dict(x=739, y=623, r=12, mu=True)],
    "manifest-canyon-red-cave": [dict(x=380, y=405, r=20, mu=True)],
    "assassin-nipper-spy-boat": [dict(x=373, y=1218, r=6, mu=True)],
    "kalaga-reservoir-drain": [dict(x=530, y=290, r=35, mu=True)],
    "bluegrass-armory-warehouse": [dict(x=568, y=888, r=18, mu=True)],
    "dslr-camera-tourists": [dict(x=447, y=936, r=18, mu=True, n="1"), dict(x=890, y=735, r=15, mu=True, n="2")],
    "killer-karen-hoa": [dict(x=756, y=452, r=16, mu=True)],
    "older-jason-lucia": [dict(x=291, y=492, r=14, mu=True)],
    "vice-noveltease-dolls": [dict(x=746, y=598, r=10, mu=True)],
    "platypus-iv-millport": [dict(x=690, y=298, r=18, mu=True)],
    "turnt-nipper-paramotor": [dict(x=268, y=826, r=22, mu=True)],
    "grayson-pet-cemetery": [dict(x=372, y=302, r=16, mu=True)],
    "shoeless-keys-merman": [dict(x=598, y=1082, r=26, mu=True)],
    "key-lento-immortal-man": [dict(x=588, y=1156, r=16, mu=True)],
    "braithwaite-manor-doghouse": [dict(x=246, y=738, r=16, mu=True)],
    "gloriana-kraken": [dict(x=848, y=912, r=30, mu=True)],
    "decor-district-painted-tunnel": [dict(x=748, y=606, r=10, mu=True)],
    "driscoll-tower-rooftop": [dict(x=722, y=760, r=10, mu=True)],
    "spongebob-pineapple-stop": [dict(x=588, y=905, r=30, mu=True)],
    "lustrous-toros": [dict(x=816, y=668, r=12, mu=True)],
    "strangers-freaks-trophy": [
        dict(x=785, y=1300, r=30, n="1"), dict(x=300, y=490, r=16, n="2", mu=True),
        dict(x=630, y=757, r=18, n="3", mu=True), dict(x=700, y=450, r=28, n="4", mu=True),
    ],
    "ultimate-edition-rewards": [
        dict(x=590, y=1160, r=12, n="1", mu=True), dict(x=574, y=1188, r=18, n="1", mu=True),
        dict(x=744, y=834, r=10, n="5", mu=True),
    ],
    "kingfishers-w22-fishing-shacks": [dict(x=452, y=1062, r=16, mu=True)],
    "drug-mule-kz59-wreck": [dict(x=212, y=1166, r=20, mu=True)],
    "smuggler-gorse-permit-keys": [dict(x=356, y=1190, r=16, mu=True)],
    "unpacked-comshot-stilt-house": [dict(x=562, y=1176, r=12, mu=True)],
    "gun-nut-sms01-beach-house": [dict(x=592, y=1198, r=12, mu=True)],
    "kingfishers-laird-manatee-motel": [dict(x=532, y=1018, r=16, mu=True)],
    "marabunta-hobo-hamlet-storage": [dict(x=566, y=972, r=10, mu=True)],
    "donnies-hl38-missable": [dict(x=580, y=1202, r=16, mu=True)],
    "hunters-laird-injured-hunter": [dict(x=520, y=955, r=30, mu=True)],
    "cockroach-xtreme-sunrise-motel": [dict(x=688, y=842, r=10, mu=True)],
    "la-polilla-negra-kz59": [dict(x=336, y=918, r=14, mu=True)],
    "couch-potato-mustang": [dict(x=296, y=487, r=12, mu=True)],
    "pilot-pete-hangar-safe": [dict(x=700, y=450, r=28, mu=True)],
    "guardia-brothers-hideouts": [dict(x=632, y=703, r=8, n="1", mu=True), dict(x=652, y=746, r=8, n="2", mu=True), dict(x=673, y=730, r=8, n="3", mu=True)],
    "kalaga-meteorite-camp": [dict(x=525, y=300, r=22, mu=True)],
    "capri-question-mark-hedge": [dict(x=273, y=737, r=26, mu=True)],
    "mandys-backyard-secret": [dict(x=588, y=1150, r=12, mu=True)],
    "psychic-rita-grayson": [dict(x=366, y=290, r=12, mu=True)],
    "russo-brainwashing-program": [dict(x=380, y=890, r=16, mu=True)],
    "freddie-hurricane-bunker": [dict(x=632, y=392, r=22, mu=True)],
    "black-eagle-warehouse-safe": [dict(x=586, y=692, r=10, mu=True)],
    "sos-sendbeer-island": [dict(x=395, y=1010, r=24, mu=True)],
    "pink-gin-tulip-janjaks": [dict(x=684, y=652, r=10, mu=True)],
    "black-moth-kamacho": [dict(x=440, y=988, r=12, mu=True)],
    "mile-zero-rhino-tank": [dict(x=262, y=1246, r=14, mu=True)],
    "gold-rope-infernus": [dict(x=552, y=438, r=18, mu=True)],
    "gilded-dubsta-starfish": [dict(x=798, y=718, r=10, mu=True)],
    "ghosts-exposed-parkland": [dict(x=292, y=738, r=18, mu=True)],
    "burg-underwater-labs": [
        dict(x=213, y=1240, r=16, n="1", mu=True), dict(x=832, y=330, r=20, n="2", mu=True),
        dict(x=185, y=535, r=18, n="3", mu=True), dict(x=258, y=1197, r=16, n="4", mu=True),
        dict(x=617, y=1185, r=16, n="5", mu=True),
    ],
    "andrew-node-thrax": [dict(x=880, y=705, r=30, n="1", mu=True), dict(x=806, y=730, r=10, n="2", mu=True)],
    "firebug-dominator-la-cascara": [dict(x=280, y=482, r=12, mu=True)],
    "capri-cops-by-invitation-only": [dict(x=273, y=737, r=14, mu=True)],
    "furry-chase-furverts": [
        dict(x=718, y=690, r=14, n="1", mu=True), dict(x=715, y=745, r=14, n="2", mu=True),
        dict(x=808, y=711, r=9, n="3", mu=True),
    ],
    "kinetic-anarchist-murica-dominators": [
        dict(x=657, y=699, r=14, n="1", mu=True), dict(x=592, y=697, r=16, n="2", mu=True),
        dict(x=537, y=412, r=14, n="3", mu=True),
    ],
    "capri-pentagram-demon": [dict(x=290, y=720, r=14, mu=True)],
    "washington-beach-ufo-snipers": [dict(x=870, y=588, r=18, mu=True)],
    "spiderweb-coquette-party-house": [dict(x=604, y=1132, r=12, mu=True)],
    "key-lento-talking-parrot": [dict(x=580, y=1186, r=16, mu=True)],
    "scared-shit-coveralls": [dict(x=695, y=690, r=14, mu=True)],
    "christmas-house-rudolph-tao": [dict(x=570, y=1168, r=14, mu=True)],
    "interdimensional-youga-van": [dict(x=432, y=326, r=24, mu=True)],
    "leviathan-skeleton": [dict(x=318, y=965, r=26, mu=True)],
    "dumpster-lawyer-k17": [dict(x=755, y=657, r=14, n="1", mu=True), dict(x=718, y=705, r=14, n="2", mu=True)],
    "hollow-earth-andrew": [dict(x=426, y=574, r=20, n="1", mu=True), dict(x=860, y=640, r=12, n="2", mu=True)],
    "birds-arent-real-shrine": [dict(x=200, y=1200, r=16, mu=True)],
    "tall-grass-voice": [dict(x=655, y=505, r=20, mu=True)],
    "vr-gamer-house": [dict(x=596, y=1138, r=18, mu=True)],
    "jimmy-drunken-sailor-speargun": [dict(x=578, y=1162, r=20, mu=True)],
    "naked-gene-luxury-watch": [dict(x=887, y=729, r=22, mu=True)],
    "sahara-crash-lawsuit": [dict(x=668, y=545, r=16, n="1", mu=True), dict(x=592, y=697, r=18, n="2", mu=True)],
    "thousand-dollar-strangers": [
        dict(x=892, y=700, r=24, n="1", mu=True), dict(x=456, y=581, r=28, n="2", mu=True),
        dict(x=690, y=958, r=20, n="3", mu=True),
    ],
    "bud-satellite-crash": [dict(x=330, y=530, r=30, n="1", mu=True), dict(x=545, y=455, r=26, n="2", mu=True)],
    "mill-station-experimental-drug": [dict(x=425, y=962, r=20, mu=True)],
    "frampton-bunker-3612": [dict(x=645, y=163, r=20, mu=True)],
    "backyard-wrestling-gentrifier": [dict(x=556, y=984, r=12, mu=True)],
    "iguana-shooting-contest": [dict(x=350, y=495, r=30, n="1", mu=True), dict(x=467, y=688, r=24, n="2", mu=True)],
    "exploding-beached-whale": [dict(x=240, y=660, r=26, mu=True)],
    "swamp-witch-cottonmouth": [dict(x=530, y=1080, r=22, mu=True)],
    "corsair-key-stilt-house-stash": [dict(x=716, y=1025, r=20, mu=True)],
    "polar-bear-truck": [
        dict(x=632, y=738, r=18, n="1", mu=True), dict(x=622, y=790, r=18, n="2", mu=True),
        dict(x=756, y=437, r=22, n="3", mu=True),
    ],
    "kingpin-bowling-trophy": [dict(x=292, y=505, r=12, mu=True)],
    "brooks-boatworks-clunker": [dict(x=287, y=464, r=12, mu=True)],
    "meerwunder-shipwreck": [dict(x=385, y=197, r=26, mu=True)],
    "sandbars-hovercraft-wreck": [dict(x=115, y=559, r=26, mu=True)],
    "deserted-home-safe": [dict(x=440, y=612, r=22, mu=True)],
    "messages-in-bottles": [dict(x=572, y=1100, r=45, mu=True)],
    "phils-ammu-nation": [dict(x=615, y=898, r=18, mu=True)],
    "jasons-rainy-day-fund": [dict(x=586, y=1156, r=14, mu=True)],
    "moreau-river-guns": [dict(x=558, y=189, r=20, n="1", mu=True), dict(x=535, y=174, r=20, n="2", mu=True)],
    "shipping-container-guns": [
        dict(x=824, y=772, r=9, n="1", mu=True), dict(x=836, y=766, r=9, n="2", mu=True),
        dict(x=698, y=288, r=16, n="3", mu=True),
    ],
    "sunken-unique-weapons": [
        dict(x=512, y=138, r=20, n="1", mu=True), dict(x=287, y=868, r=18, n="2", mu=True),
        dict(x=262, y=918, r=26, n="3", mu=True),
    ],
    "north-leonida-lost-guns": [
        dict(x=440, y=182, r=20, n="1", mu=True), dict(x=382, y=398, r=24, n="2", mu=True),
        dict(x=566, y=288, r=24, n="3", mu=True),
    ],
    "buntosaurus-candy-suxxx-bats": [
        dict(x=434, y=486, r=18, n="1", mu=True), dict(x=676, y=933, r=14, n="2", mu=True),
        dict(x=377, y=878, r=26, n="3", mu=True),
    ],
    "motel-room-115-low-point": [dict(x=558, y=388, r=18, n="1", mu=True), dict(x=664, y=743, r=12, n="2", mu=True)],
    "belville-laundromat-safe": [dict(x=648, y=532, r=12, mu=True)],
    "gabriella-bancrofts-bracelet": [dict(x=385, y=1055, r=30, mu=True)],
    "mount-hailes-club-safe": [dict(x=672, y=358, r=12, mu=True)],
    "carter-mining-boathouse-safe": [dict(x=472, y=158, r=16, mu=True)],
    "bugstars-burrito-capri": [dict(x=292, y=750, r=14, mu=True)],
    "gang-hideout-safe-codes": [
        dict(x=646, y=525, r=14, n="1", mu=True), dict(x=670, y=518, r=18, n="2", mu=True),
        dict(x=684, y=652, r=10, n="3", mu=True), dict(x=696, y=642, r=12, n="4", mu=True),
        dict(x=596, y=712, r=9, n="5", mu=True), dict(x=790, y=745, r=12, n="6", mu=True),
        dict(x=565, y=962, r=20, n="7", mu=True), dict(x=427, y=997, r=16, n="8", mu=True),
        dict(x=382, y=962, r=22, n="9", mu=True), dict(x=503, y=1078, r=22, n="10", mu=True),
    ],
}


def map_pins():
    out = {}
    for gid, pins in PINS.items():
        conv = []
        for p in pins:
            mu = p.get("mu", False)
            x, y = (p["x"], p["y"]) if mu else to_map(p["x"], p["y"])
            q = {"x": x, "y": y}
            if "r" in p:
                q["r"] = p["r"] if mu else round(p["r"] * SCALE, 1)
            if "n" in p:
                q["n"] = p["n"]
            conv.append(q)
        out[gid] = conv
    return out


if __name__ == "__main__":
    flat = [dict(p, guide=g) for g, ps in map_pins().items() for p in ps]
    (HERE / "pins.json").write_text(json.dumps(flat, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(flat), "pins")
