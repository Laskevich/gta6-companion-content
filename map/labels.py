"""Place names for our Leonida map, positioned in map units (0..1000 wide).

Positions were read off the official 'Visit Leonida' map (PC Gamer, 2026-11-19) in a
1400 px wide view; `to_map` converts them. Writes map/labels.json.
Kinds: county (big caps), city, area (neighborhood / island / landmark), water,
poi (a single place: park, airfield, prison, raceway; shown zoomed in) and route (road number).
MORE are read off the official map poster (Rockstar, 2805x3840) directly in map units.
"""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
SMALL_TO_FULL = 1870 / 1400
FRAME_X, FRAME_Y, FRAME_W = 62, 62, 1746


def to_map(x, y):
    return (round((x * SMALL_TO_FULL - FRAME_X) * 1000 / FRAME_W, 1),
            round((y * SMALL_TO_FULL - FRAME_Y) * 1000 / FRAME_W, 1))


LABELS = [
    # counties
    ("county", "Lummox County", 700, 372), ("county", "Kelly County", 593, 758),
    ("county", "Leonard County", 1000, 715), ("county", "Vice-Dale County", 1000, 1112),
    ("county", "Mariana County", 560, 1420),
    # cities and towns
    ("city", "Vice City", 937, 997), ("city", "Vice Beach", 1193, 938), ("city", "Port Gellhorn", 427, 690),
    ("city", "Ambrosia", 777, 684), ("city", "Belville", 920, 759), ("city", "Hamlet", 785, 1313),
    ("city", "Key Lento", 795, 1596), ("city", "Grassrivers", 631, 1270), ("city", "Capri", 403, 1010),
    ("city", "Watson Bay", 604, 1349), ("city", "Millport", 922, 440), ("city", "Bonanza", 646, 271),
    ("city", "Grayson", 532, 418), ("city", "Draper Island", 344, 573), ("city", "Waning Sands", 1035, 618),
    ("city", "Southwind", 458, 1637), ("city", "Mile Zero Air Station", 386, 1666),
    # Vice City neighborhoods and islands
    ("area", "Downtown", 990, 1040), ("area", "Little Cuba", 915, 1018), ("area", "Balsero", 820, 957),
    ("area", "Rockridge", 905, 960), ("area", "Crosstown", 985, 945), ("area", "La Perle", 952, 890),
    ("area", "Stockyard", 1012, 861), ("area", "Decor District", 1018, 830), ("area", "Salton", 870, 1036),
    ("area", "Tequesta", 943, 1140), ("area", "Peacock Bay", 930, 1225), ("area", "Southside", 873, 1245),
    ("area", "South Vice-Dale", 865, 1298), ("area", "Bayside", 1033, 905),
    ("area", "Starfish Island", 1100, 985), ("area", "Waxman Island", 1080, 1021),
    ("area", "Ocean Beach", 1206, 1000), ("area", "Port Vice City", 1128, 1065),
    ("area", "Gloriana Key", 1115, 1198), ("area", "Catalan Key", 1021, 1231),
    ("area", "Dalton Island", 1210, 1140), ("area", "Washington Beach", 1210, 852),
    ("area", "Leaf Links", 1085, 800),
    # landmarks and nature
    ("area", "VCIA", 793, 1092), ("area", "Mount Kalaga National Park", 697, 433),
    ("area", "Buckskin Swamp", 672, 905), ("area", "Breakwater Quarry", 578, 1116),
    ("area", "Moreau", 722, 318), ("area", "Pelican Valley", 731, 1404), ("area", "Corsair Key", 946, 1414),
    ("area", "Shoeless Keys", 848, 1453), ("area", "Abismo Key", 630, 1709), ("area", "Maroon Key", 630, 1650),
    ("area", "Permit Keys", 511, 1617), ("area", "Riquezas Keys", 304, 1590),
    # water
    ("water", "Lake Leonida", 847, 600), ("water", "Atlantic Ocean", 1225, 610),
    ("water", "Gulf of Leonida", 180, 1225),
]

# Already in map units.
MORE = [
    # islands, districts and areas
    ("area", "Zephyr Islands", 232, 338), ("area", "Hyde Island", 556, 133),
    ("area", "Saint Attaway Islands", 515, 158), ("area", "Featherstone Islands", 370, 193),
    ("area", "Frampton Islands", 655, 180), ("area", "East Lummox County", 642, 222),
    ("area", "South West Lummox County", 375, 315), ("area", "North Leonard County", 606, 333),
    ("area", "Little Hardin Island", 782, 328), ("area", "Wild Hog Point", 225, 535),
    ("area", "Sandbars", 115, 559), ("area", "Crude Islands", 165, 606), ("area", "Gellhorn", 341, 620),
    ("area", "North Kelly County", 490, 374), ("area", "Manifest Canyon", 380, 393),
    ("area", "Frogswater", 434, 469), ("area", "Emerald Springs", 456, 581),
    ("area", "South Leonard County", 612, 606), ("area", "Richard Barebone State Park", 730, 357),
    ("area", "Vinewood Beach", 790, 455), ("area", "Washington Island", 853, 597),
    ("area", "Penmarch Isle", 818, 613), ("area", "Oldby Island", 860, 640),
    ("area", "Rialto Islands", 785, 651), ("area", "Casanova Island", 816, 660),
    ("area", "Catalan Island", 764, 671), ("area", "Vespucci Island", 794, 676),
    ("area", "Flam", 720, 702), ("area", "Belpoint", 147, 769), ("area", "Bobcat Key", 316, 906),
    ("area", "South Kelly County", 376, 707), ("area", "West Vice-Dale County", 450, 750),
    ("area", "Big Pine", 377, 878), ("area", "Bluegrass", 556, 893), ("area", "Gullet Marsh", 500, 1008),
    ("area", "Tequesta Retreat", 744, 834), ("area", "Goose Key", 262, 1206),
    # single places
    ("poi", "MacAlister Gold Mine", 456, 213), ("poi", "Tallaloko Lakeside Resort", 605, 225),
    ("poi", "Wild Hog Airfield", 249, 517), ("poi", "Gellhorn Raceway", 288, 603),
    ("poi", "Father Scrumpy's Red Apple Orchard", 335, 393), ("poi", "Ambrosia Raceway Park", 537, 412),
    ("poi", "Thrillbilly Mud Club", 478, 424), ("poi", "Ambrosia Rodeo Association", 534, 448),
    ("poi", "Allied Crystal", 550, 513), ("poi", "Chateau Cellerica", 643, 523),
    ("poi", "Howe Dairy", 420, 517), ("poi", "Tucker's Citrus Farms", 470, 525),
    ("poi", "Leonida State Prison", 395, 640), ("poi", "Fleeca Field", 650, 683),
    ("poi", "Mount Hailes Country Club", 672, 365), ("poi", "Sabal Palms", 712, 438),
    ("poi", "Evergreen Mall of Waning Sands", 712, 471), ("poi", "Salton Memorial Island", 800, 693),
    ("poi", "Sahara Arena", 718, 718), ("poi", "Sahara Network Data Center", 447, 877),
    ("poi", "Henry J Edwards Airport", 360, 925), ("poi", "Hamlet Correctional Institution", 558, 950),
    ("poi", "Paradise RV Park", 469, 960), ("poi", "Boone Speedway", 548, 989),
    ("poi", "T.H. Power Station", 633, 1010), ("poi", "Vice City Oceanarium", 742, 864),
    ("poi", "Courtland Park", 718, 885), ("poi", "Peacock Estates", 676, 933),
    # water
    ("water", "San Malo Bay", 318, 279), ("water", "Okchiloha Bay", 432, 153),
    ("water", "Partridge Bay", 620, 135), ("water", "Moreau River", 565, 177),
    ("water", "Lake Tallaloko", 642, 260), ("water", "Millport Basin", 725, 296),
    ("water", "Draper Bay", 237, 470), ("water", "Borrachero Sound", 207, 566),
    ("water", "Capri Sound", 197, 706), ("water", "Tortoise Lake", 299, 728),
    ("water", "Bobcat Bight", 261, 835), ("water", "Nehrling River", 370, 778),
    ("water", "Three Toe Lake", 477, 780), ("water", "Pelican River", 462, 990),
    ("water", "Peregrine Bay", 645, 1043), ("water", "Catalan Bay", 826, 805),
    ("water", "Leonida Bay", 363, 1081), ("water", "Wetman Bay", 452, 1065),
    ("water", "Cottonmouth Lake", 510, 1088), ("water", "Gambit Bay", 563, 1119),
    ("water", "Leonida Straits", 284, 1341),
    # road numbers (interstates 297, 404, 97, 397; US 35, 183, 82; state 628, 1A; county 62)
    ("route", "628", 590, 210), ("route", "628", 408, 291), ("route", "297", 412, 361),
    ("route", "297", 568, 355), ("route", "35", 560, 393), ("route", "35", 553, 541),
    ("route", "35", 553, 715), ("route", "35", 622, 936), ("route", "62", 338, 568),
    ("route", "62", 594, 559), ("route", "183", 412, 623), ("route", "183", 302, 749),
    ("route", "404", 317, 517), ("route", "404", 317, 685), ("route", "404", 502, 727),
    ("route", "97", 735, 383), ("route", "97", 765, 520), ("route", "97", 690, 672),
    ("route", "397", 710, 770), ("route", "82", 393, 857), ("route", "1A", 706, 980),
    ("route", "1A", 627, 1112), ("route", "1A", 494, 1238), ("route", "1A", 369, 1240),
]
# Better positions for a few of the first labels, read off the poster.
MOVE = {"Breakwater Quarry": (428, 820), "Southside": (622, 917), "Buckskin Swamp": (467, 659),
        "Lake Leonida": (630, 415), "VCIA": (578, 800)}


def main():
    out = []
    for kind, name, x, y in LABELS:
        mx, my = MOVE.get(name) or to_map(x, y)
        out.append({"kind": kind, "name": name, "x": mx, "y": my})
    for kind, name, x, y in MORE:
        out.append({"kind": kind, "name": name, "x": x, "y": y})
    (HERE / "labels.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(out), "labels")


if __name__ == "__main__":
    main()
