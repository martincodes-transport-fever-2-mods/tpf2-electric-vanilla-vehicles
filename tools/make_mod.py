"""Generates the mod's models, icons, texts and image from the game files.
Usage: TPF2_RES=".../Transport Fever 2/res" python3 tools/make_mod.py"""
import math, os, re, struct, zipfile
from pathlib import Path

RES = Path(os.environ["TPF2_RES"])
MOD = Path(__file__).resolve().parent.parent / "elektro_fahrzeuge_1"

# price, upkeep: purchase price as for the same vehicle in the capacity mod, upkeep 20 % below. The game's automatic
# value counts seats, speed and power and came to nine times as much for the bus. Trucks automatically cost as much as the original.
# noise: noise when idle and per speed. The game's automatic value (-1) only takes off 5 points for electric.
# badge: lightning sign outside, each (front x, height z, diameter) in metres; x < 0 faces backwards
# capacity: for road vehicles the game shows half of it (160 -> 80), for the railbus 90 instead of 120.
# Bus and railbus have the same values as in the capacity mod 1937343296. topSpeed in km/h, kW, kN, tonnes
VEHICLES = [
    dict(src="vehicle/bus/usa/twin_coach_v2", dst="vehicle/bus/twin_coach_elektro", key="EF_BUS",
         capacity=160, badge=[(5.30, 1.15, 0.5)], price=211823, upkeep=28243, noise=(52, 0.5), speed=80, power=180, effort=30, year=1990),
    dict(src="vehicle/truck/40_tons_universal_v2", dst="vehicle/truck/planen_lkw_elektro", key="EF_TRUCK",
         capacity=100, badge=[(6.61, 1.55, 0.5)], noise=(56, 0.6), speed=100, power=560, effort=90, year=1990),
    # Trains of type ELECTRIC need a catenary in the game. There is no battery type,
    # so for the game the railbus stays DIESEL, but with electric sound.
    dict(src="vehicle/train/schienenbus_v2", dst="vehicle/train/schienenbus_akku", key="EF_RAIL",
         capacity=120, badge=[(6.42, 1.55, 0.55), (-6.42, 1.55, 0.55)], price=1146516, upkeep=152869, noise=(56, 0.5), speed=100, power=250, effort=35, year=1990, engine="DIESEL", sound="train_electric_modern"),
    dict(src="vehicle/truck/40_tons_stake_v2", dst="vehicle/truck/rungen_lkw_elektro", key="EF_STAKE",
         capacity=120, badge=[(6.61, 1.55, 0.5)], noise=(56, 0.6), speed=100, power=560, effort=90, year=1990),
    dict(src="vehicle/truck/40_tons_tanker_v2", dst="vehicle/truck/tank_lkw_elektro", key="EF_TANK",
         capacity=120, badge=[(6.61, 1.55, 0.5)], noise=(56, 0.6), speed=100, power=560, effort=90, year=1990),
    dict(src="vehicle/bus/volvo_5000_v2", dst="vehicle/bus/volvo_5000_elektro", key="EF_VOLVO",
         capacity=160, badge=[(5.76, 0.85, 0.42)], price=522052, upkeep=69607, noise=(52, .5), speed=100, power=250, effort=35, year=1997),
    dict(src="vehicle/bus/benz_o6600_v2", dst="vehicle/bus/o6600_elektro", key="EF_COACH",
         capacity=140, badge=[(4.89, 1.3, 0.42)], price=296873, upkeep=39583, noise=(52, .5), speed=100, power=200, effort=30, year=1990),
]

# Name and description, in the order of KEYS
TEXTS = {
    "de": ("Elektro-Fahrzeuge", "Zusätzliche Elektrofahrzeuge ab 1990: drei Busse, drei Lkw und ein Schienenbus mit Akku.",
           "Twin Coach Elektro", "Umgebauter Klassiker mit Elektroantrieb: beschleunigt zügig und fährt bis zu 80 km/h.",
           "Elektro-Planen-Lkw", "Sattelzug mit Elektroantrieb. Zieht kräftig an und befördert viele Güterarten.",
           "Akku-Schienenbus", "Schienenbus mit Akku-Antrieb: fährt ohne Oberleitung, beschleunigt zügig und erreicht 100 km/h.",
           "Elektro-Rungen-Lkw", "Sattelzug mit Elektroantrieb und Rungenauflieger für Stückgut wie Holz und Stahl.",
           "Elektro-Tank-Lkw", "Sattelzug mit Elektroantrieb und Tankauflieger für flüssige Güter.",
           "Volvo 5000 Elektro", "Moderner Niederflurbus mit Elektroantrieb: leise, beschleunigt zügig und fährt bis zu 100 km/h.",
           "Mercedes O 6600 Elektro", "Umgebauter Oldtimer mit Elektroantrieb für Überlandstrecken: leise und bis zu 100 km/h schnell."),
    "en": ("Electric Vehicles", "Additional electric vehicles from 1990: three buses, three trucks and a battery railbus.",
           "Twin Coach Electric", "A converted classic with electric drive: accelerates quickly and reaches 80 km/h.",
           "Electric curtain-side truck", "Articulated truck with electric drive. Strong acceleration, carries many cargo types.",
           "Battery railbus", "Railbus with battery drive: needs no overhead line, accelerates quickly and reaches 100 km/h.",
           "Electric stake truck", "Articulated electric truck with a stake trailer for goods such as logs and steel.",
           "Electric tank truck", "Articulated electric truck with a tank trailer for liquid goods.",
           "Volvo 5000 Electric", "Modern low-floor bus with electric drive: quiet, accelerates quickly and reaches 100 km/h.",
           "Mercedes O 6600 Electric", "A converted classic coach with electric drive for intercity routes: quiet and reaches 100 km/h."),
    "es": ("Vehículos eléctricos", "Vehículos eléctricos adicionales desde 1990: tres autobuses, tres camiones y un ferrobús de batería.",
           "Twin Coach eléctrico", "Un clásico convertido a tracción eléctrica: acelera con rapidez y alcanza 80 km/h.",
           "Camión de lona eléctrico", "Camión articulado eléctrico. Gran aceleración, transporta muchos tipos de carga.",
           "Ferrobús de batería", "Ferrobús con batería: no necesita catenaria, acelera con rapidez y alcanza 100 km/h.",
           "Camión de teleros eléctrico", "Camión articulado eléctrico con remolque de teleros para troncos, acero y similares.",
           "Camión cisterna eléctrico", "Camión articulado eléctrico con cisterna para mercancías líquidas.",
           "Volvo 5000 eléctrico", "Autobús moderno de piso bajo con tracción eléctrica: silencioso, acelera con rapidez y alcanza 100 km/h.",
           "Mercedes O 6600 eléctrico", "Un autocar clásico convertido a tracción eléctrica para rutas interurbanas: silencioso y alcanza 100 km/h."),
    "fr": ("Véhicules électriques", "Véhicules électriques supplémentaires dès 1990 : trois bus, trois camions et un autorail à batterie.",
           "Twin Coach électrique", "Un classique converti à l'électrique : accélère vite et atteint 80 km/h.",
           "Camion bâché électrique", "Semi-remorque électrique. Forte accélération, transporte de nombreuses marchandises.",
           "Autorail à batterie", "Autorail à batterie : roule sans caténaire, accélère vite et atteint 100 km/h.",
           "Camion à ranchers électrique", "Semi-remorque électrique à ranchers pour le bois, l'acier et autres.",
           "Camion-citerne électrique", "Semi-remorque électrique avec citerne pour les marchandises liquides.",
           "Volvo 5000 électrique", "Bus moderne à plancher bas et à propulsion électrique : silencieux, accélère vite et atteint 100 km/h.",
           "Mercedes O 6600 électrique", "Un autocar classique converti à l'électrique pour les lignes interurbaines : silencieux, il atteint 100 km/h."),
    "it": ("Veicoli elettrici", "Veicoli elettrici aggiuntivi dal 1990: tre autobus, tre camion e un'automotrice a batteria.",
           "Twin Coach elettrico", "Un classico convertito all'elettrico: accelera rapidamente e raggiunge 80 km/h.",
           "Camion telonato elettrico", "Autoarticolato elettrico. Forte accelerazione, trasporta molti tipi di merci.",
           "Automotrice a batteria", "Automotrice a batteria: non richiede catenaria, accelera rapidamente e raggiunge 100 km/h.",
           "Camion a stanti elettrico", "Autoarticolato elettrico con rimorchio a stanti per tronchi, acciaio e simili.",
           "Autocisterna elettrica", "Autoarticolato elettrico con cisterna per merci liquide.",
           "Volvo 5000 elettrico", "Autobus moderno a pianale ribassato con trazione elettrica: silenzioso, accelera rapidamente e raggiunge 100 km/h.",
           "Mercedes O 6600 elettrico", "Un pullman classico convertito all'elettrico per le linee extraurbane: silenzioso, raggiunge 100 km/h."),
    "nl": ("Elektrische voertuigen", "Extra elektrische voertuigen vanaf 1990: drie bussen, drie vrachtwagens en een railbus met accu.",
           "Twin Coach elektrisch", "Een omgebouwde klassieker met elektrische aandrijving: trekt snel op en haalt 80 km/u.",
           "Elektrische huifvrachtwagen", "Elektrische trekker met oplegger. Trekt krachtig op en vervoert veel soorten vracht.",
           "Accu-railbus", "Railbus met accu: rijdt zonder bovenleiding, trekt snel op en haalt 100 km/u.",
           "Elektrische rongenvrachtwagen", "Elektrische trekker met rongenoplegger voor onder meer hout en staal.",
           "Elektrische tankwagen", "Elektrische trekker met tankoplegger voor vloeibare goederen.",
           "Volvo 5000 elektrisch", "Moderne lagevloerbus met elektrische aandrijving: stil, trekt snel op en haalt 100 km/u.",
           "Mercedes O 6600 elektrisch", "Een omgebouwde klassieke touringcar met elektrische aandrijving voor streekritten: stil en haalt 100 km/u."),
    "pl": ("Pojazdy elektryczne", "Dodatkowe pojazdy elektryczne od 1990 roku: trzy autobusy, trzy ciężarówki i akumulatorowy autobus szynowy.",
           "Twin Coach elektryczny", "Klasyk przerobiony na napęd elektryczny: szybko przyspiesza i osiąga 80 km/h.",
           "Elektryczna ciężarówka z plandeką", "Elektryczny ciągnik z naczepą. Mocno przyspiesza i przewozi wiele rodzajów towarów.",
           "Akumulatorowy autobus szynowy", "Autobus szynowy na baterie: nie potrzebuje sieci trakcyjnej, szybko przyspiesza i osiąga 100 km/h.",
           "Elektryczna ciężarówka kłonicowa", "Elektryczny ciągnik z naczepą kłonicową do przewozu drewna, stali i podobnych towarów.",
           "Elektryczna cysterna", "Elektryczny ciągnik z cysterną do przewozu towarów płynnych.",
           "Volvo 5000 elektryczne", "Nowoczesny autobus niskopodłogowy z napędem elektrycznym: cichy, szybko przyspiesza i osiąga 100 km/h.",
           "Mercedes O 6600 elektryczny", "Klasyczny autokar przerobiony na napęd elektryczny na trasy międzymiastowe: cichy, osiąga 100 km/h."),
    "pt_BR": ("Veículos elétricos", "Veículos elétricos adicionais a partir de 1990: três ônibus, três caminhões e uma automotriz a bateria.",
              "Twin Coach elétrico", "Um clássico convertido para tração elétrica: acelera rápido e chega a 80 km/h.",
              "Caminhão com lona elétrico", "Caminhão articulado elétrico. Forte aceleração, transporta muitos tipos de carga.",
              "Automotriz a bateria", "Automotriz a bateria: dispensa catenária, acelera rápido e chega a 100 km/h.",
              "Caminhão com fueiros elétrico", "Caminhão articulado elétrico com fueiros para toras, aço e similares.",
              "Caminhão-tanque elétrico", "Caminhão articulado elétrico com tanque para cargas líquidas.",
              "Volvo 5000 elétrico", "Ônibus moderno de piso baixo com tração elétrica: silencioso, acelera rápido e chega a 100 km/h.",
              "Mercedes O 6600 elétrico", "Um ônibus rodoviário clássico convertido para tração elétrica, para rotas intermunicipais: silencioso, chega a 100 km/h."),
    "ru": ("Электротранспорт", "Дополнительный электротранспорт с 1990 года: три автобуса, три грузовика и аккумуляторный рельсовый автобус.",
           "Twin Coach (электро)", "Классический автобус с электроприводом: быстро разгоняется, скорость до 80 км/ч.",
           "Электрический тентованный грузовик", "Электрический автопоезд. Мощный разгон, перевозит многие виды грузов.",
           "Аккумуляторный рельсовый автобус", "Рельсовый автобус на аккумуляторах: не требует контактной сети, быстро разгоняется, скорость до 100 км/ч.",
           "Электрический грузовик с кониками", "Электрический автопоезд с кониками для перевозки брёвен, стали и подобных грузов.",
           "Электрическая автоцистерна", "Электрический автопоезд с цистерной для жидких грузов.",
           "Volvo 5000 (электро)", "Современный низкопольный автобус с электроприводом: тихий, быстро разгоняется, скорость до 100 км/ч.",
           "Mercedes O 6600 (электро)", "Классический автобус с электроприводом для междугородних маршрутов: тихий, скорость до 100 км/ч."),
    "ja": ("電気自動車", "1990年から使える電動車両を追加します:バス3種、トラック3種、蓄電池レールバス。",
           "Twin Coach 電動", "電動に改造されたクラシックバス。加速が良く、最高時速は80kmです。",
           "電動幌トラック", "電動のセミトレーラー。力強く加速し、多くの種類の貨物を運びます。",
           "蓄電池レールバス", "蓄電池で走るレールバス。架線は不要で、加速が良く、最高時速は100kmです。",
           "電動ステークトラック", "丸太や鋼材などを運ぶ、ステーク付きの電動セミトレーラー。",
           "電動タンクローリー", "液体貨物を運ぶ、電動のタンクセミトレーラー。",
           "Volvo 5000 電動", "電動の近代的な低床バス。静かで加速が良く、最高時速は100kmです。",
           "Mercedes O 6600 電動", "都市間路線向けに電動化されたクラシックバス。静かで、最高時速は100kmです。"),
    "ko": ("전기 차량", "1990년부터 사용할 수 있는 전기 차량을 추가합니다: 버스 세 대, 트럭 세 대, 배터리 레일버스.",
           "Twin Coach 전기", "전기 구동으로 개조한 클래식 버스. 가속이 빠르고 최고 속도는 80km/h입니다.",
           "전기 덮개 트럭", "전기 구동 세미트레일러. 가속이 강하고 여러 종류의 화물을 운송합니다.",
           "배터리 레일버스", "배터리로 달리는 레일버스. 전차선이 필요 없고 가속이 빠르며 최고 속도는 100km/h입니다.",
           "전기 스테이크 트럭", "통나무와 강철 등을 운송하는 전기 스테이크 세미트레일러.",
           "전기 탱크 트럭", "액체 화물을 운송하는 전기 탱크 세미트레일러.",
           "Volvo 5000 전기", "전기 구동 최신 저상버스. 조용하고 가속이 빠르며 최고 속도는 100km/h입니다.",
           "Mercedes O 6600 전기", "도시 간 노선을 위해 전기 구동으로 개조한 클래식 버스. 조용하고 최고 속도는 100km/h입니다."),
    "zh_CN": ("电动车辆", "新增1990年起可用的电动车辆:三款客车、三款卡车和电池轨道巴士。",
              "Twin Coach 电动版", "改装为电力驱动的经典客车:加速迅速,最高时速80公里。",
              "电动篷布卡车", "电动半挂卡车。加速有力,可运输多种货物。",
              "电池轨道巴士", "电池驱动的轨道巴士:无需接触网,加速迅速,最高时速100公里。",
              "电动立柱卡车", "带立柱挂车的电动半挂卡车,可运输原木、钢材等货物。",
              "电动油罐车", "带罐式挂车的电动半挂卡车,可运输液体货物。",
              "Volvo 5000 电动版", "电力驱动的现代低地板客车:安静、加速迅速,最高时速100公里。",
              "Mercedes O 6600 电动版", "改装为电力驱动的经典客车,适合城际线路:安静,最高时速100公里。"),
    "zh_TW": ("電動車輛", "新增1990年起可用的電動車輛:三款客車、三款卡車和電池軌道巴士。",
              "Twin Coach 電動版", "改裝為電力驅動的經典客車:加速迅速,最高時速80公里。",
              "電動篷布卡車", "電動半拖車卡車。加速有力,可運輸多種貨物。",
              "電池軌道巴士", "電池驅動的軌道巴士:無需接觸網,加速迅速,最高時速100公里。",
              "電動立柱卡車", "帶立柱拖車的電動半拖車卡車,可運輸原木、鋼材等貨物。",
              "電動油罐車", "帶罐式拖車的電動半拖車卡車,可運輸液體貨物。",
              "Volvo 5000 電動版", "電力驅動的現代低地板客車:安靜、加速迅速,最高時速100公里。",
              "Mercedes O 6600 電動版", "改裝為電力驅動的經典客車,適合城際路線:安靜,最高時速100公里。"),
}
KEYS = ("EF_MOD_NAME", "EF_MOD_DESC", "EF_BUS_NAME", "EF_BUS_DESC", "EF_TRUCK_NAME", "EF_TRUCK_DESC", "EF_RAIL_NAME", "EF_RAIL_DESC",
        "EF_STAKE_NAME", "EF_STAKE_DESC", "EF_TANK_NAME", "EF_TANK_DESC", "EF_VOLVO_NAME", "EF_VOLVO_DESC",
        "EF_COACH_NAME", "EF_COACH_DESC")

BOLT = ["....##", "...##.", "..##..", ".#####", "...##.", "..##..", ".##...", ".#...."]


def replace(pattern, value, text, count=1):
    text, n = re.subn(pattern, lambda m: value, text, flags=re.S)
    if n == 0 or (count and n != count):
        raise SystemExit(f"{pattern}: {n} matches")
    return text


def with_badges(text, v):
    """Adds the signs to the two closest levels of detail. The game refers to parts in configs
    by their running number, so on trucks the numbers behind the cab move up."""
    truck = "/truck/" in v["dst"]
    # Semi-trailer truck: on the cab, otherwise at the very end
    end = re.compile(r"\n\t{6}\},\n\t{6}name = \"\w+_front_grp\",\n\t{6}transf = \{ 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, ([-\d.]+), 0, 0, 1, \}"
                     if truck else r"\n\t{4}\},\n\t{4}name = \"RootNode\"()")
    spots = list(end.finditer(text))
    assert len(spots) == 3, len(spots)
    for spot in reversed(spots[:2]):
        nodes = ""
        for n, (x, z, size) in enumerate(v["badge"], 1):
            s = size if x > 0 else -size
            nodes += ('\n{0}{{\n{0}\tmaterials = {{ "elektro_fahrzeuge/schild.mtl", "elektro_fahrzeuge/blitz.mtl", }},\n{0}\tmesh = "elektro_fahrzeuge/blitz.msh",\n'
                      '{0}\tname = "blitz_{1}",\n{0}\ttransf = {{ {2}, 0, 0, 0, 0, {2}, 0, 0, 0, 0, {3}, 0, {4:.4f}, 0, {5}, 1, }},\n{0}}},').format(
                          "\t" * (7 if truck else 5), n, s, size, x - float(spot[1] or 0), z)
        text = text[:spot.start()] + nodes + text[spot.start():]
    if truck:
        start = text.index("configs = {", text.index("roadVehicle = {"))
        parts = re.split(r"(?=\taxles = \{)", text[start:])
        assert len(parts) == 4
        for part, first in ((1, 17), (2, 10)):  # number of the trailer in this level of detail
            def move(m):
                return m[1] + re.sub(r"\d+", lambda d: str(int(d[0]) + (int(d[0]) >= first)), m[2])
            assert f"group = {first}," in parts[part]
            parts[part] = re.sub(r"((?:group|\w+Lights\w*) = )(\{[^}]*\}|\d+)", move, parts[part])
        text = text[:start] + "".join(parts)
    return text


def badge_mesh():
    """Round dark disc with yellow rim and lightning bolt, 1 m diameter, facing +x."""
    bolt = [(.12, .37), (-.21, -.05), (-.03, -.05), (-.12, -.37), (.21, .05), (.03, .05)]
    ring = [(math.cos(i * math.pi / 16), math.sin(i * math.pi / 16)) for i in range(32)]
    plate, yellow = [], []

    def flat(to, x, *points):
        (a, b), (c, d), (e, f) = points
        if (c - a) * (f - b) - (e - a) * (d - b) < 0:
            points = points[::-1]
        to.append([((x, y, z), (1, 0, 0)) for y, z in points])
    for (a, b), (c, d) in zip(ring, ring[1:] + ring[:1]):
        flat(plate, 0, (0, 0), (a / 2, b / 2), (c / 2, d / 2))
        inner, outer = [(a * .44, b * .44), (c * .44, d * .44)], [(a * .5, b * .5), (c * .5, d * .5)]
        flat(yellow, .02, inner[0], outer[0], outer[1])
        flat(yellow, .02, inner[0], outer[1], inner[1])
        # rim towards the back so the sign does not float on curved fronts
        p, q = ((a / 2, b / 2), (0, a, b)), ((c / 2, d / 2), (0, c, d))
        for u, w, s in ((p, q, (.02, .02, -.15)), (p, q, (.02, -.15, -.15))):
            corners = (u, w, w) if s[1] > 0 else (u, w, u)
            tri = [((x, *point), normal) for x, (point, normal) in zip(s, corners)]
            (ax, ay, az), (bx, by, bz), (cx, cy, cz) = (point for point, _ in tri)
            n = ((by - ay) * (cz - az) - (bz - az) * (cy - ay), (bz - az) * (cx - ax) - (bx - ax) * (cz - az), (bx - ax) * (cy - ay) - (by - ay) * (cx - ax))
            yellow.append(tri if n[1] * a + n[2] * b > 0 else tri[::-1])
    for i, j, k in ((0, 1, 2), (0, 2, 5), (3, 4, 5), (3, 5, 2)):
        flat(yellow, .02, bolt[i], bolt[j], bolt[k])
    corners = [c for tri in plate + yellow for c in tri]
    blob, attrs = b"", ""
    for name, size, values in (("normal", 3, [n for _, n in corners]), ("position", 3, [p for p, _ in corners]),
                               ("tangent", 4, [(0, -n[2], n[1], 1) if n[0] == 0 else (0, 1, 0, 1) for _, n in corners]),
                               ("uv0", 2, [(.5, .5)] * len(corners))):
        data = b"".join(struct.pack("<%df" % size, *value) for value in values)
        attrs += "\t\t%s = { count = %d, numComp = %d, offset = %d },\n" % (name, len(data), size, len(blob))
        blob += data
    subs, first = "", 0
    for part in (plate, yellow):
        n = len(part) * 3
        subs += "\t\t{ indices = { %s } },\n" % ", ".join(
            "%s = { count = %d, offset = %d }" % (name, n * 4, len(blob)) for name in ("normal", "position", "tangent", "uv0"))
        blob += struct.pack("<%dI" % n, *range(first, first + n))
        first += n
    return "function data()\nreturn {\n\tsubMeshes = {\n%s\t},\n\tvertexAttr = {\n%s\t},\n}\nend\n" % (subs, attrs), blob


MATERIAL = """function data()
return {
	order = 0,
	params = {
		fade_out_range = { fadeOutEndDist = 20000, fadeOutStartDist = 10000 },
		map_albedo = { fileName = "models/elektro_fahrzeuge/%s.tga", type = "TWOD" },
		map_metal_gloss_ao = { fileName = "default_metal_gloss_ao.dds", type = "TWOD" },
		polygon_offset = { factor = 0, units = 0 },
		two_sided = { flipNormal = false, twoSided = false },
	},
	type = "PHYSICAL",
}
end
"""


def badge():
    msh, blob = badge_mesh()
    write("res/models/mesh/elektro_fahrzeuge/blitz.msh", msh)
    write("res/models/mesh/elektro_fahrzeuge/blitz.msh.blob", blob)
    for name, bgr in (("schild", (32, 28, 26)), ("blitz", (0, 200, 255))):
        write(f"res/models/material/elektro_fahrzeuge/{name}.mtl", MATERIAL % name)
        write(f"res/textures/models/elektro_fahrzeuge/{name}.tga",
              struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0, 16, 16, 24, 0) + bytes(bgr) * 256)


def model(text, v):
    start = text.index("\n\tmetadata = {")
    head, meta = text[:start], text[start:]
    # leave out the exhaust smoke
    meta = replace(r"\n\t\tparticleSystem = \{.*?\n\t\t\},", "", meta)
    if "year" in v:
        meta = replace(r"yearFrom = -?\d+", f"yearFrom = {v['year']}", meta)
    meta = replace(r"yearTo = -?\d+", "yearTo = 0", meta)
    meta = replace(r'description = _\("[^"]*"\)', f'description = _("{v.get("desc", v["key"] + "_DESC")}")', meta)
    meta = replace(r'name = _\("[^"]*"\)', f'name = _("{v["key"]}_NAME")', meta)
    meta = replace(r"power = [\d.]+,\s*tractiveEffort = [\d.]+,\s*type = \"\w+\"",
                   'power = %d, tractiveEffort = %d, type = "%s"' % (v["power"], v["effort"], v.get("engine", "ELECTRIC")), meta)
    horn = "" if "scale" in v else '\n\t\t\t\thorn = "vehicle/truck_modern/horn.wav",'
    meta = replace(r"soundSet = \{.*?\}", 'soundSet = {%s\n\t\t\t\tname = "%s",\n\t\t\t}' % (horn, v.get("sound", "tram_modern")), meta)
    if "scale" in v:
        meta = replace(r"\bprice = -1,", "price = -1, priceScale = %.3f," % v["scale"], meta)
        meta = replace(r"\brunningCosts = -1,", "runningCosts = -1, runningCostScale = %.3f," % (v["scale"] * .8), meta)
    elif "price" in v:
        meta = replace(r"\bprice = -1", "price = %d" % v["price"], meta)
        meta = replace(r"\brunningCosts = -1", "runningCosts = %d" % v["upkeep"], meta)
    else:
        meta = replace(r"\brunningCostScale = 1\b", "runningCostScale = 0.8", meta)
    meta = replace(r"idleEmission = -1,\s*powerEmission = -1,\s*speedEmission = -1",
                   "idleEmission = %s, powerEmission = 0, speedEmission = %s" % v["noise"], meta)
    meta = replace(r"topSpeed = [\d.]+", "topSpeed = %.4f" % (v["speed"] / 3.6), meta)
    meta = replace(r"capacity = \d+", f"capacity = {v['capacity']}", meta, 0)
    return with_badges(head + meta, v) if "badge" in v else head + meta


def with_bolt(data):
    """Small yellow bolt at the top left, to recognise the vehicles in the depot."""
    width, height, bits, flags = struct.unpack("<HHBB", data[12:18])
    assert data[2] in (2, 3) and data[0] == 0
    out, size = bytearray(data), bits // 8
    scale = 3 if height >= 60 else 1
    for r, row in enumerate(BOLT):
        for c, mark in enumerate(row):
            if mark != "#":
                continue
            for dy in range(scale):
                for dx in range(scale):
                    x, y = 2 + c * scale + dx, 1 + r * scale + dy
                    y = y if flags & 32 else height - 1 - y
                    at = 18 + (y * width + x) * size
                    out[at:at + size] = bytes((40, 215, 255, 255)) if size == 4 else bytes(size)
    return bytes(out)


def write(path, data):
    path = MOD / path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data if isinstance(data, bytes) else data.encode("utf8"))


def picture(icons):
    """Image for the mod list, 320 x 180: three icons stacked, a bolt on the left."""
    w, h = 320, 180
    px = bytearray(bytes((95, 75, 55, 255)) * (w * h))
    parts = []
    for data in icons:
        iw, ih, _, flags = struct.unpack("<HHBB", data[12:18])
        rows = [data[18 + (y if flags & 32 else ih - 1 - y) * iw * 4:][:iw * 4] for y in range(ih)]
        parts.append((iw, [r for r in rows if any(r[3::4])]))  # leave out empty rows
    gap = (h - sum(len(rows) for _, rows in parts)) // (len(parts) + 1)
    assert gap >= 0
    top = gap
    for iw, rows in parts:
        left = w - iw - 12
        for y, row in enumerate(rows):
            for x in range(max(0, -left), iw):
                p, at = row[x * 4:x * 4 + 4], ((top + y) * w + left + x) * 4
                for i in range(3):
                    px[at + i] = (p[i] * p[3] + px[at + i] * (255 - p[3])) // 255
        top += len(rows) + gap
    for y in range(len(BOLT) * 9):
        for x in range(len(BOLT[0]) * 9):
            if BOLT[y // 9][x // 9] == "#":
                at = ((54 + y) * w + 14 + x) * 4
                px[at:at + 4] = bytes((40, 215, 255, 255))
    return struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0, w, h, 32, 0x28) + bytes(px)


def main():
    models, ui = zipfile.ZipFile(RES / "models/model.zip"), zipfile.ZipFile(RES / "textures/ui/ui.zip")
    icons = []
    for v in VEHICLES:
        source = models.read(f"model/{v['src']}.mdl").decode("utf8").replace("\r\n", "\n")
        write(f"res/models/model/{v['dst']}.mdl", model(source, v))
        for folder in ("models_small", "models_20"):
            for suffix in ("@2x", "_cblend@2x"):
                name = f"{folder}/{v['src']}{suffix}.tga"
                icon = ui.read(name)
                write(f"res/textures/ui/{folder}/{v['dst']}{suffix}.tga", with_bolt(icon))
                if (folder, suffix) == ("models_small", "@2x"):
                    icons.append(icon)
    badge()
    lines = ["-- Erzeugt von tools/make_mod.py, dort aendern", "function data()", "\treturn {"]
    for lang, texts in TEXTS.items():
        lines.append(f"\t\t{lang} = {{")
        lines += [f'\t\t\t{k} = "{t}",' for k, t in zip(KEYS, texts)]
        lines.append("\t\t},")
    write("strings.lua", "\n".join(lines + ["\t}", "end", ""]))
    write("image_00.tga", picture(icons[:3]))


if __name__ == "__main__":
    main()
