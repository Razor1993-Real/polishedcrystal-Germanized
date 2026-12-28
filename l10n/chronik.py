#!/usr/bin/env python3
"""Eine eigenständige Prüfchronik aus den Aufzeichnungen eines Spieldurchgangs.

    python chronik.py out/reise-rc2

Nur Python-Standardbibliothek. Die Ausgabe enthält alle referenzierten Bilder
und benötigt weder eine ROM noch einen lokalen Server. Das Eingabeformat
stammt aus Player.go, Player.capture und der Aufzeichnung in steuerung.py.
"""
from __future__ import annotations

import argparse
import base64
import csv
import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from typing import NamedTuple


class Step(NamedTuple):
    frame: int
    key: str | None
    duration: int
    hold: int
    group: int
    number: int
    x: int
    y: int
    mode: int
    level: int
    johto: int
    kanto: int

    @property
    def map_id(self):
        return self.group, self.number

    @property
    def badges(self):
        return self.johto | (self.kanto << 8)


class Window(NamedTuple):
    frame: int
    name: str
    x: int
    y: int
    mode: int
    text: str


# Reihenfolge der Bits in wJohtoBadges und wKantoBadges, reguläre 3.3.0.
# Siehe constants/ram_constants.asm und data/events/badge_names.asm.
BADGES = (
    "Flügelorden", "Insektorden", "Basisorden", "Phantomorden",
    "Stahlorden", "Faustorden", "Eisorden", "Drachenorden",
    "Felsorden", "Quellorden", "Donnerorden", "Farborden",
    "Sumpforden", "Seelenorden", "Vulkanorden", "Erdorden",
)
MODES = {0: "Außerhalb eines Kampfs", 1: "Wildes Pokémon", 2: "Trainerkampf"}
SCREENS = {"start": "Spielstart", "title": "Neustart", "continue": "Hauptmenü · Weiter", "clock": "Uhr stellen",
           "credits": "Abspann der ersten Liga", "credits2": "Abspann der zweiten Liga",
           "credits3": "Abspann nach dem Nabelfels"}
LEAGUE = {"WillsRoom", "KogasRoom", "BrunosRoom", "KarensRoom", "LancesRoom", "HallOfFame"}
FEATURES = {
    "PlayersHouse1F": "Zuhause · EG", "PlayersHouse2F": "Zuhause · 1. OG",
    "ElmsLab": "Labor von Prof. Lind", "MrPokemonsHouse": "Haus von Mr. Pokémon",
    "KurtsHouse": "Kurts Haus", "Route31VioletGate": "Tor nach Viola City",
    "DarkCaveVioletEntrance": "Eingang bei Viola City", "SlowpokeWellEntrance": "Eingang",
    "IlexForestAzaleaGate": "Tor nach Azalea City", "Route34IlexForestGate": "Tor zum Steineichenwald",
    "DayCare": "Pension", "DayCare1F": "Pension · EG", "DayCare2F": "Pension · 1. OG",
    "GoldenrodBikeShop": "Fahrradladen", "GoldenrodMagnetTrainStation": "Magnetbahnhof",
    "GoldenrodGameCorner": "Spielhalle", "GoldenrodFlowerShop": "Blumenladen",
    "GoldenrodUnderground": "Dukatia-Passage", "GoldenrodUndergroundWarehouse": "Lagerhaus",
    "DanceTheatre": "Tanztheater", "OlivineCafe": "Café Oliviana",
    "GoldenrodUndergroundEntrances": "Eingänge zur Dukatia-Passage",
    "Route35GoldenrodGate": "Tor nach Dukatia City",
    "Route35NationalParkGate": "Tor zum Nationalpark",
    "Route36NationalParkGate": "Tor zum Nationalpark",
    "Route36VioletGate": "Tor nach Viola City", "Route36RuinsOfAlphGate": "Tor zu den Alph-Ruinen",
    "Route38EcruteakGate": "Tor nach Teak City", "Route42EcruteakGate": "Tor nach Teak City",
    "Route39Barn": "Stall der Kuhmuh-Farm", "Route39Farmhouse": "Kuhmuh-Farm",
    "Route43MahoganyGate": "Tor nach Mahagonia City", "CianwoodPharmacy": "Apotheke",
    "KimonoCabin": "Haus der Kimono-Girls", "Route43Gate": "Tor zum See des Zorns",
    "MahoganyMart": "Laden", "Route39RuggedRoadGate": "Tor zum Holprigen Pfad",
    "Route40BattleTowerGate": "Tor zum Duellturm",
    "OlivinePort": "Hafen", "GoldenrodDeptStoreRoof": "Kaufhaus · Dach",
    "LakeOfRageHiddenPowerHouse": "Haus am See", "MahoganyMart1F": "Laden · EG",
    "BlackthornMoveDeletersHouse": "Attacken-Verlerner", "DragonsDen1F": "EG",
    "DragonShrine": "Drachenschrein", "HallOfFame": "Ruhmeshalle",
    "GoldenrodUndergroundSwitchRoom": "Schalterraum", "IcePathB2FMahoganySide": "2. UG · Seite von Mahagonia City",
    "IcePathB2FBlackthornSide": "2. UG · Seite von Ebenholz City",
    "Route23North": "Norden", "Route23South": "Süden",
    "IndigoPlateauPokecenter1F": "Pokémon-Center · EG",
    "WillsRoom": "Top Vier · Willi", "KogasRoom": "Top Vier · Koga",
    "BrunosRoom": "Top Vier · Bruno", "KarensRoom": "Top Vier · Melanie",
    "LancesRoom": "Champ Siegfried", "VermilionPort": "Hafen",
    "FastShip1F": "Hauptdeck", "FastShipB1F": "Unterdeck",
    "FastShipCabins_NNW_NNE_NE": "Kabinen im Norden", "FastShipCabins_SW_SSW_NW": "Kabinen im Westen",
    "FastShipCabins_SE_SSE_CaptainsCabin": "Kabinen und Kapitänskajüte",
    "OaksLab": "Labor von Prof. Eich", "Route6SaffronGate": "Tor nach Saffronia City",
    "FightingDojo": "Kampf-Dojo", "BillsHouse": "Bills Haus", "PokemonFanClub": "Pokémon-Fanclub",
    "SaffronTrainStation": "Magnetbahnhof", "Route5SaffronCityGate": "Tor nach Saffronia City",
    "Route10North": "Norden", "Route10South": "Süden",
    "SilverCaveOutside": "Vor der Höhle", "SilverCaveRoom1": "Höhle · Raum 1",
    "SilverCaveRoom2": "Höhle · Raum 2", "SilverCaveRoom3": "Höhle · Raum 3",
    "Route16East": "Osten", "Route1617Gate": "Tor zur Route 17",
    "Route17North": "Norden", "Route17South": "Süden",
    "Route18West": "Westen", "Route18East": "Osten",
    "Route2South": "Süden", "Route2North": "Norden",
    "Route15FuchsiaGate": "Tor nach Fuchsania City", "Route1ViridianGate": "Tor nach Vertania City",
    "SeagallopFerryVermilionGate": "Seesprint-Fähre", "SeagallopFerryNavelGate": "Seesprint-Fähre",
    "SeagallopFerryShamoutiGate": "Seesprint-Fähre", "NavelRockOutside": "Eingang",
    "NavelRockInside": "Im Inneren", "NavelRockRoof": "Gipfel",
    "CopycatsHouse1F": "Haus der Nachahmerin · EG", "CopycatsHouse2F": "Haus der Nachahmerin · 1. OG",
    "ShamoutiTouristCenter": "Touristeninfo", "ShamoutiHotel1F": "Hotel · EG",
    "ShamoutiHotelRestaurant": "Restaurant Oase", "IvysLab": "Labor von Prof. Ivy",
    "IvysHouse": "Haus von Prof. Ivy",
    "ValenciaPort": "Hafen von Valencia", "Route22Past": "Vor drei Jahren",
    "GiovannisCave": "Giovannis Höhle", "CinnabarLab": "Zinnoberinsel · Vergangenheit",
}
# Die Beschriftungen benennen sichtbare Motive einzelner Aufnahmen der RC2.
# Weder Dateinamen noch automatisch erzeugte Szene-Bilder beweisen einen Sieg.
TITLES = {
    "01-start": "Das Hauptmenü", "02-optionen": "Optionen für den Text",
    "03-effekte": "Kampfeffekte", "04-auswahl": "In der Musikbox",
    "04-neues-spiel": "Regeln für ein neues Spiel", "05-name": "Die Namenswahl",
    "06-alex": "Eingabe des Namens", "07-lind": "Prof. Lind verabschiedet sich",
    "08-zimmer": "Im eigenen Zimmer", "09-mama": "Gespräch mit Mama",
    "10-neuborkia": "Draußen in Neuborkia", "11-lyra": "Lyra begrüßt Alex",
    "12-wahl": "Die Wahl im Labor", "13-karnimani": "Ein Spitzname für Karnimani?",
    "14-feuri": "Lyra nennt ihr Pokémon Feuri", "15-lyra": "Lyra fordert Alex heraus",
    "16-kampf": "Karnimani gegen Feuri", "17-geld": "300 ¥ Preisgeld",
    "18-trank": "Beim Assistenten", "19-sichern": "Die Speicherabfrage",
    "20-taubsi": "Ein wildes Taubsi", "21-rosalia": "Ankunft in Rosalia City",
    "22-center": "Am Schalter im Pokémon-Center", "23-ei": "Alex erhält das Rätsel-Ei",
    "24-eich": "Prof. Eich stellt sich vor", "25-dex": "Das neueste Pokédex-Modell",
    "26-anruf": "Ein Anruf von Prof. Lind", "27-rivale": "Karnimani gegen Endivie",
    "28-trank": "Karnimani gewinnt KP zurück", "29-polizei": "Die Frage nach dem Rivalen",
    "30-silber": "Der Rivale heißt Silber", "31-uebergabe": "Das Rätsel-Ei für Prof. Lind",
    "32-pokedex": "Blick in den Pokédex", "33-lyra": "Lyras Angebot",
    "34-tutorial": "Der Beutel im Kampf", "35-mama": "Mama fragt nach dem Sparen",
    "36-viola": "Ankunft in Viola City", "37-biss": "Eine Attacke durch Biss ersetzen?",
    "38-li": "Bei Li im Knofensa-Turm", "39-li-gesiegt": "Nach dem Kampf im Turm",
    "40-hoehle": "In der Dunkelhöhle", "41-arenatipp": "Tipps in der Arena",
    "42-falk": "Falk stellt sich vor", "43-orden": "Nach dem ersten Orden",
    "44-geheimnis": "Gespräch im Pokémon-Center", "45-angebot": "Ein Angebot auf Route 32",
    "46-kurt": "Kurt begrüßt Alex", "47-nach-proton": "Zurück bei Kurt",
    "48-kai": "Kai stellt sich vor", "49-insekt": "Nach dem zweiten Orden",
    "50-porenta": "Das vermisste Pokémon", "51-zerschneider": "Zerschneider einsetzen?",
    "52-feuri-route34": "Die Attacken im Kampf auf Route 34",
    "53-rad-absage": "Eine Absage im Fahrradladen",
    "54-frage1": "Die erste Quizfrage", "55-frage2": "Die Frage zu Nidorina",
    "56-frage3": "Die Frage zu TMs", "57-aprikosen": "Die Frage zu Aprikosen",
    "58-frage5": "Die fünfte Quizfrage", "59-bianka": "Bianka stellt sich vor",
    "60-nachthieb": "Eine Attacke durch Nachthieb ersetzen?", "61-bianka": "Bianka schluchzt",
    "62-lehrer": "Das Angebot für 200 Münzen", "63-mogelbaum": "Ein merkwürdiger Baum",
    "64-turm": "In der Turmruine", "65-jens": "Jens begrüßt Alex", "66-tanz": "Im Tanztheater",
    "67-togepi": "Ein Spitzname für Togepi?", "68-amphi": "Jasmin im Leuchtturm",
    "69-auf-see": "Auf dem Meer", "69-apotheke": "In der Apotheke",
    "70-hartwig": "Hartwigs Kampfschrei", "71-walker": "Luc stellt sich vor",
    "72-angelo": "Ein Anruf von Angler Angelo", "73-amphi": "Die Medizin für Amphi",
    "74-jasmin": "Jasmin bedankt sich", "75-rot": "Das rote Garados am See des Zorns",
    "76-garados": "Impergator gegen das rote Garados", "77-gefangen": "Ein Spitzname für Garados?",
    "78-pass1": "Das erste Passwort fürs Büro", "79-pass2": "Der Eid von Team Rocket",
    "80-pass2": "Das zweite Passwort fürs Büro", "81-norbert": "Gespräch mit Norbert",
    "82-intendant": "Der Direktor im Lagerhaus", "83-kaskade": "Alex findet VM06 Kaskade",
    "84-sandra": "Sandra stellt sich vor", "85-partner": "Was ist ein Pokémon für dich?",
    "86-taktik": "Was hilft dir, Siege zu erringen?", "87-alle": "Gegen wen kämpfst du am liebsten?",
    "88-liebe": "Was zählt bei der Aufzucht?", "89-beide": "Welche Pokémon sind dir wichtiger?",
    "90-lind": "Das Angebot von Prof. Lind", "91-willi": "Willi begrüßt Alex in der Liga",
    "92-koga": "Kogas Lachen", "93-bruno": "Bruno stellt sich vor",
    "94-melanie": "Melanie stellt sich vor", "95-siegfried": "Impergator gegen Siegfrieds Garados",
    "96-ruhmeshalle": "Siegfried und Alex in der Ruhmeshalle",
    "97-pokal": "Siegfried erklärt die Aufnahme in die Ruhmeshalle",
    "98-silber": "Alex erhält die Silbertrophäe", "99-team": "Siegfried lobt Alex’ Ausdauer",
    "100-team": "Ruhmeshalle · Togepi am unteren Bildrand",
    "101-team": "Ruhmeshalle · Garados ♀ auf Level 35", "102-team": "Weißes Übergangsbild",
    "103-champ": "Alex · 7:00 Stunden Spielzeit", "104-vorspann": "Pokédex · 181 gesehen, 5 gefangen",
    **{f"{n}-credits": "Prof. Eichs Tipp zum hohen Gras" for n in range(105, 109)},
    "109-credits": "Co-Regie · Junichi Masuda", "110-credits": "Grafikleitung · Ken Sugimori",
    "111-abspann": "Spielgestaltung", "112-abspann": "Kartengestaltung",
    "113-abspann": "US-Koordination", "114-abspann": "Besonderer Dank",
    **{f"{n}-abspann": "Ende des Abspanns" for n in range(115, 118)},
    "118-weiter": "Weiter mit acht Orden", "119-ticket": "Prof. Lind begrüßt Alex",
    "120-entern": "Mit der M.S. Aqua fahren?", "121-maedchen": "Das Mädchen beim Kapitän",
    "121-niederlage": "Alex wird in der Arena schwarz vor Augen", "122-bob": "Major Bob begrüßt Alex",
    "123-sabrina": "Sabrina begrüßt Alex", "124-leiter": "Der Direktor im Kraftwerk",
    "125-rocket": "Der Rocket-Rüpel auf der Brücke", "126-nugget": "Ein Kampf mehr als erwartet",
    "127-spule": "Alex findet die Spule", "128-misty": "Misty begrüßt Alex",
    "129-spule": "Zurück beim Direktor des Kraftwerks", "130-radioturm": "Begrüßung im Radioturm",
    "131-relaxo-schlaeft": "Relaxo schnarcht friedlich", "132-pokefloete": "Pokéflöte im Radio",
    "133-relaxo-wach": "Alex legt den PokéCom neben Relaxo",
    "134-erika": "Erika begrüßt Alex", "135-janina": "Janinas Kichern",
    "136-relaxo": "Ein schlafendes Relaxo in Orania City", "137-rocko": "Rocko staunt",
    "138-pyro": "Pyro in seiner neuen Arena", "139-blau": "Begegnung mit Blau auf der Zinnoberinsel",
    "140-blau": "Blau erwartet Alex in der Arena", "141-lyra": "Lyra ruft nach Alex",
    "142-willi": "Willi begrüßt Alex erneut", "143-schule": "Gespräch auf Route 15",
    "144-hillary": "Am Schild auf Route 15", "145-applus": "Alex findet AP-Plus",
    "146-applus": "Mehr AP für eine Attacke von Impergator?", "147-koga": "Wiedersehen mit Koga",
    "148-bruno": "Bruno erkennt Alex wieder", "149-melanie": "Wieder bei Melanie",
    "150-siegfried": "Siegfried vor dem zweiten Kampf", "151-ruhmeshalle": "Zurück in der Ruhmeshalle",
    "152-pokal": "Siegfried erklärt die Aufnahme der Pokémon", "153-gold": "Alex erhält die Goldtrophäe",
    "154-team": "Erneut aufgenommen · Garados ♀ auf Level 35",
    "155-champ": "Alex · 10:16 Stunden Spielzeit · 211 gesehen, 5 gefangen",
    "156-abspann": "Co-Regie · Junichi Masuda", "157-abspann": "Spielgestaltung",
    "158-abspann": "US-Koordination", "159-abspann": "Ende des zweiten Liga-Abspanns",
    "160-weiter": "Weiter mit allen 16 Orden", "161-eich": "Prof. Eich begrüßt Alex in Alabastia",
    "162-eich-frage": "Ein Kampf gegen Prof. Eich?", "163-eich-nein": "Alex lehnt den Kampf zunächst ab",
    "164-eich-ja": "Prof. Eich fordert Alex zum Kampf", "165-rot": "Rot auf dem Silberberg",
    "166-rot": "Rot schweigt", "167-faehre": "Willkommen an Bord der Seesprint-Fähre",
    "168-tickets": "Orangeticket oder Geheimticket?", "169-orange": "Die Frage nach dem Ticket",
    "170-geheim": "Mit der Fähre zum Nabelfels", "171-nabelfels": "Grün auf dem Gipfel des Nabelfels",
    "172-gruen": "Der Augenblick vor dem Kampf gegen Grün", "173-gruen-sieg": "Sieg über Grün",
    "174-abschied": "Grüns stiller Abschied", "175-fels": "Alex allein auf dem Gipfel",
    "176-himmel": "Der Blick wandert nach oben", "177-himmel": "Über dem Gipfel",
    "178-schluss": "Alex unter dem weiten Himmel", "179-credits": "Der Himmel über dem Nabelfels",
    "180-abspann": "Pokémon Kristall-Edition · Mitwirkende", "181-abspann": "Programmierung",
    "182-abspann": "Spielgestaltung", "183-abspann": "Koordination · Hiroyuki Zinnai",
    "184-abspann": "Qualitätssicherung und Sonderprojekte",
    "185-abspann": "Ende des dritten Abspanns", "186-abspann": "Das letzte Bild des Abspanns",
    "187-zu-hause": "Zurück im eigenen Zimmer", "188-mama": "Mama begrüßt Alex zu Hause",
    "189-lyra-ei": "Willkommen in der Pension", "190-raetselei": "Der Pensionsleiter stellt sich vor",
    "191-pension": "Die Pensionsleiterin stellt sich vor", "192-teala": "Am Schalter für den Wundertausch",
    "193-eiertausch": "Ein Ei zum Tausch anbieten?", "194-tausch": "Suche nach einem Tauschpartner",
    "195-wunder": "Ein Ei mit unbekanntem Originaltrainer", "196-wunder": "Das Ei auf dem Weg zu Alex",
    "197-pichu": "Pichu im Wundertausch", "198-pichu": "Was ist mit diesem Pichu?",
    "199-keintausch": "Ein weiterer Tausch wäre zu riskant", "200-kurt": "Kurt staunt über den Ball",
    "201-kurt": "Kurt untersucht den Ball", "202-nachahmerin": "Die Nachahmerin imitiert Alex",
    "203-puppe": "Ein Piepi-Fan im Pokémon-Fanclub", "204-puppe": "Die Nachahmerin freut sich",
    "205-puppe": "Alex bedankt sich für den Fahrschein", "206-zug": "Mit dem Magnetzug nach Dukatia City?",
    "207-zug": "Der Weg zum Bahnsteig", "208-zug": "Rückfahrt nach Saffronia City?",
    "209-shamouti": "Warenangebot auf der Insel Shamouti", "210-ivy": "Ivy erkennt Alex",
    "211-kanto": "Bisasam, Glumanda oder Schiggy?", "212-glumanda": "Ein Spitzname für Glumanda?",
    "213-larry": "Aoki stellt sich vor", "214-hotel": "Willkommen im Shamouti-Hotel",
    "215-oase": "Eintritt ins Restaurant Oase?", "216-oase": "Am Empfang der Oase",
    "217-oase": "Im Speisesaal", "218-oase": "Ein zweiter Besuch am selben Tag",
    "219-pikablu": "Ein Hilferuf am Felsstrand", "220-pikablu": "Marill im Lärmwald",
    "221-dank": "Ein Gespräch über ein Schillerndes Pikachu",
    "222-lydzi": "Am Obstbaum in Fuchsania City", "223-beeren": "Die Lydzibeere im Beutel",
    "224-schiggy": "Ein Spitzname für Schiggy?", "225-valencia": "Reiseziel Valencia Insel",
    "226-nidorino": "Das kranke Nidorino", "227-ivy": "Ivy begrüßt Alex im Labor",
    "228-hilfe": "Drei Lydzibeeren für Nidorino?", "229-zurueck": "Eine Lydzibeere im Beutel",
    "230-baum": "Wieder am Obstbaum in Fuchsania City",
    "231-uhr": "Die Uhr neu stellen?", "232-uhr": "Hinweis zur Uhreinstellung über „Weiter“",
    "233-uhr": "Uhreinstellung · Sonntag 9:45 Uhr", "234-montag": "Den Wechsel auf Montag bestätigen?",
    "235-beeren": "Vier Lydzibeeren im Beutel", "236-ivy": "Eine Herausforderung von Prof. Ivy",
    "237-gesund": "Nidorino geht es besser", "238-ivy": "Prof. Ivy nach dem Kampf",
    "239-gsball": "Kurt erzählt vom Zittern des Balls", "240-kurt": "Unruhe im Steineichenwald",
    "241-schrein": "Den GS-Ball in den Schrein legen?", "242-celebi": "Vor dem Schrein",
    "243-celebi": "Impergator gegen Celebi auf Level 30", "244-celebi": "Alex setzt den Meisterball ein",
    "245-celebi": "Ein Spitzname für Celebi?", "246-box": "Nach dem Fang zurück am Schrein",
    "247-kurt": "Kurt und die Legenden vom Schrein",
    "248-pc": "Die Ruhmeshalle im PC-Menü", "249-champ": "Zweimal Champ · Impergator ♂ auf Level 94",
    "250-celebi": "Celebi auf Level 30 in Box 1",
    "251-voll": "Das Team ist voll", "252-tausch": "Celebi im Team",
    "253-schrein": "Noch einmal am Schrein", "254-celebi": "Celebi vor dem Schrein",
    "255-lyra": "Lyra erzählt die Legende vom Schrein", "256-damals": "Lyra wundert sich",
    "257-damals": "Lyra und Alex auf Route 22", "258-damals": "Das Datum im Radio",
    "259-labor": "Der Lagerraum", "260-tuer": "Eine verschlossene Tür",
    "261-labor": "Das Kybernetiklabor", "262-labor": "Das Klonlabor",
    "263-labor": "Projekt Amber", "264-labor": "Am Eingang zum Labor",
    "265-labor": "Die Tests sollen weitergehen", "266-labor": "Alex tritt Giovanni gegenüber",
    "267-mewtu": "Impergator gegen einen namenlosen Gegner auf Level 85",
    "268-mewtu": "Zweiter Versuch gegen Mewtu in Rüstung",
    "269-knirscher": "Impergator setzt Knirscher ein", "270-mewtu": "Knirscher ist sehr effektiv",
    "271-giovanni": "Giovannis Pokémon wurde besiegt", "272-giovanni": "Alex gewinnt 8.500 ¥ Preisgeld",
    "273-explosion": "Giovanni spricht über das Experiment", "274-labor": "Giovanni vor der Kapsel",
    "275-labor": "Mewtu ohne Rüstung", "276-zeit": "Zurück am Schrein im Steineichenwald",
    "277-lyra": "Lyra hatte Angst um Alex", "278-lyra": "Ein stiller Moment mit Lyra",
    "Szene-2685560": "Alex erhält die Rüstung",
    "279-kaskade": "Mit Kaskade in den Goldgelben Wald", "280-gelb": "Gelb begrüßt Alex",
    "281-ratzi": "Gelb eröffnet mit Ratzi", "282-kugelblitz": "Gelbs Tipp zum Kugelblitz",
    "283-angebot": "Gelb auf dem Indigo-Plateau", "284-angebot": "Ein Pokémon für Alex",
    "285-absage": "Alex lehnt ab", "286-zusage": "Gelb bedankt sich",
    "287-bisasam": "Bisasam einen Spitznamen geben?", "288-box": "Bisasam kommt in Box 1",
    "289-box": "Gelb verabschiedet sich", "290-journal": "Pokémon-Journal über Giovanni",
    "291-mondberg": "Silber im Mondberg", "292-snibunna": "Snibunna im Mondberg",
    "293-rivale": "Silber vor der Liga", "294-snibunna": "Rückkampf am Montag",
    "295-revanche": "Niederlage gegen Silber", "296-museum": "Eintritt ins Museum",
    "297-amoroso": "Helixfossil", "298-amoroso": "Fossil eines Amoroso",
    "299-kabutops": "Domfossil", "300-kabutops": "Fossil eines Kabutops",
    "301-aerodactyl": "Aerodactyl im Museum", "302-aerodactyl": "Fossil eines Aerodactyl",
    "303-mondstein": "Meteorit vom Mondberg", "304-faehre": "Raumfähre",
    "305-wurf": "Geowurf und Schwerkraft", "306-eingang": "Zutritt von der Rückseite",
    "307-forscher": "Der Fossilienforscher", "308-mauzi": "Mauzi in Marmoria City",
    "309-keks": "Zu knusprig?", "310-keks": "Eine Packung Marmoriakekse",
    "311-bernstein": "Besuch aus Johto", "312-bernstein": "Den Altbernstein wiederbeleben?",
    "313-absage": "Alex überlegt es sich anders", "314-fossil": "Aerodactyl lebt wieder",
    "315-box": "Aerodactyl kommt in Box 1", "316-pfoetchen": "Nidoran, gib Pfötchen!",
    "317-nidoran": "Nidorans Antwort", "318-radio": "Dösen bei laufendem Radio",
    "319-rocko": "Rockos Geschwister", "320-tausch": "Pinsir gegen Skaraborn",
    "321-tausch": "Kein Pinsir im Team", "322-abbruch": "Die Pokémon-Auswahl abgebrochen",
    "323-pass": "Trainerpass nach dem Museum", "324-pass": "Die acht Orden aus Johto",
    "325-pass": "Die acht Orden aus Kanto", "326-pass": "12 Stunden und 57 Minuten Spielzeit",
    "327-pass": "Alex mit beiden Trophäen", "328-marmoria": "In Marmoria City gespeichert",
    "Radio-1890551": "Die Pokéflöte im Radio", "Finale-2385123": "Impergator nach dem Sieg über Grün",
    "Duell-2112300": "Lyras Feuri ♀ auf Level 72", "Duell-2112334": "Impergator gegen Feuri",
    "Duell-2112368": "Die Attackenwahl gegen Feuri",
}
CREDITS = {"109-credits": "credits", "110-credits": "credits",
           **{f"{n}-abspann": "credits" for n in range(111, 118)},
           **{f"{n}-abspann": "credits2" for n in range(156, 160)},
           **{f"{n}-abspann": "credits3" for n in range(180, 187)}}
HIGHLIGHTS = {
    "10-neuborkia", "13-karnimani", "15-lyra", "17-geld", "23-ei", "26-anruf",
    "27-rivale", "30-silber", "31-uebergabe", "36-viola", "38-li", "40-hoehle",
    "42-falk", "46-kurt", "48-kai", "50-porenta", "51-zerschneider", "53-rad-absage",
    "54-frage1", "59-bianka", "63-mogelbaum", "64-turm", "65-jens", "66-tanz", "68-amphi",
    "70-hartwig", "71-walker", "73-amphi", "75-rot", "78-pass1", "79-pass2", "80-pass2",
    "81-norbert", "82-intendant", "84-sandra", "85-partner", "90-lind",
    "91-willi", "95-siegfried", "96-ruhmeshalle", "100-team", "101-team", "103-champ",
    "104-vorspann", "109-credits", "117-abspann", "118-weiter", "120-entern", "121-maedchen",
    "122-bob", "123-sabrina", "124-leiter", "125-rocket", "128-misty", "129-spule",
    "130-radioturm", "131-relaxo-schlaeft", "132-pokefloete", "133-relaxo-wach",
    "134-erika", "135-janina", "136-relaxo", "137-rocko", "138-pyro", "139-blau",
    "140-blau", "141-lyra", "Duell-2112334", "142-willi", "146-applus", "147-koga",
    "148-bruno", "149-melanie", "150-siegfried", "151-ruhmeshalle", "154-team",
    "155-champ", "156-abspann", "159-abspann", "160-weiter", "161-eich", "162-eich-frage",
    "163-eich-nein", "164-eich-ja", "165-rot", "166-rot", "167-faehre", "168-tickets",
    "170-geheim", "171-nabelfels", "172-gruen", "174-abschied", "178-schluss",
    "180-abspann", "186-abspann", "187-zu-hause", "188-mama", "189-lyra-ei",
    "193-eiertausch", "197-pichu", "199-keintausch", "200-kurt", "202-nachahmerin",
    "206-zug", "208-zug", "209-shamouti", "210-ivy", "211-kanto", "213-larry",
    "214-hotel", "215-oase", "217-oase", "219-pikablu", "220-pikablu",
    "225-valencia", "226-nidorino", "228-hilfe", "231-uhr", "234-montag", "235-beeren", "237-gesund",
    "239-gsball", "240-kurt", "241-schrein", "243-celebi", "244-celebi", "247-kurt",
    "249-champ", "250-celebi", "252-tausch", "254-celebi", "255-lyra", "257-damals", "258-damals",
    "259-labor", "262-labor", "263-labor", "266-labor", "267-mewtu",
    "268-mewtu", "269-knirscher", "271-giovanni", "272-giovanni", "275-labor",
    "276-zeit", "277-lyra", "Szene-2685560", "280-gelb", "282-kugelblitz", "287-bisasam",
    "292-snibunna", "294-snibunna", "297-amoroso", "299-kabutops", "301-aerodactyl",
    "303-mondstein", "312-bernstein", "314-fossil", "320-tausch", "324-pass", "325-pass", "326-pass",
}


def h(obj):
    return escape(str(obj), quote=True)


def num(n):
    return f"{n:,}".replace(",", ".")


def row_id(mid):
    return mid if isinstance(mid, str) else f"{mid[0]}-{mid[1]}"


def read_log(path, warnings, limit=None):
    """Einen festen Bytebereich lesen, falls die Aufzeichnung noch läuft."""
    with path.open("rb") as f:
        blob = f.read(path.stat().st_size if limit is None else limit)
    lines = blob.splitlines()
    for i, line in enumerate(lines, 1):
        try:
            if line.strip():
                yield json.loads(line)
        except (ValueError, UnicodeDecodeError) as err:
            if i == len(lines) and not blob.endswith(b"\n"):
                warnings.append(f"Die letzte Zeile in {path.name} war noch offen und fehlt hier.")
                continue
            raise ValueError(f"{path.name}, Zeile {i} ist unlesbar. {err}") from err


def load(folder):
    warnings, steps, pictures, windows = [], [], [], []
    # Der Rekorder schreibt einen Messpunkt vor dessen Fenster. Daher zuerst
    # das Ende des Fensterprotokolls festhalten, noch vor dem JSON-Dekodieren.
    sample_log = folder / "fenster.jsonl"
    limit = sample_log.stat().st_size if sample_log.is_file() else 0
    raw = read_log(folder / "eingaben.jsonl", warnings)
    meta = next(raw, {})
    if not isinstance(meta, dict) or "start" not in meta:
        raise ValueError("In eingaben.jsonl fehlt die Kopfzeile zum Start.")
    previous = gaps = 0
    for i, row in enumerate(raw, 2):
        if isinstance(row, dict) and "bild" in row and isinstance(row.get("frame"), int):
            pictures.append(row)
            continue
        if not isinstance(row, list) or len(row) != 12:
            raise ValueError(f"Unbekannter Datensatz in eingaben.jsonl, Zeile {i}.")
        s = Step(*row)
        if s.frame <= previous or s.duration <= 0 or not all(0 <= v < 256 for v in s[4:]):
            raise ValueError(f"Ungültiger Messpunkt in eingaben.jsonl, Zeile {i}.")
        gaps += s.frame - previous != s.duration
        previous = s.frame
        steps.append(s)
    if not steps:
        raise ValueError("Es gibt noch keine Eingabedaten.")
    if gaps:
        warnings.append(f"An {num(gaps)} Stellen passen Abstand und protokollierte Dauer nicht zusammen.")
    measurements = {s.frame: s for s in steps}
    unmatched = pending = 0
    if limit:
        for row in read_log(sample_log, warnings, limit):
            w = Window(*row)
            if w.frame > previous:
                pending += 1
                continue
            s = measurements.get(w.frame)
            unmatched += s is None or (s.x, s.y, s.mode) != (w.x, w.y, w.mode)
            windows.append(w)
    if pending:
        warnings.append(f"Außerhalb des Eingabestands liegen noch {num(pending)} spätere Textfenster."
                        if pending > 1 else "Ein späteres Textfenster liegt außerhalb des Eingabestands.")
    if unmatched:
        warnings.append(f"Bei {num(unmatched)} Textfenstern fehlt ein passender Messpunkt.")
    if any(p["frame"] not in measurements for p in pictures):
        warnings.append("Einzelne Bilder haben keinen Messpunkt im gleichen Frame.")
    return meta, steps, sorted(pictures, key=lambda p: p["frame"]), sorted(windows), warnings


def maps(folder, steps, pictures, windows, warnings):
    """Gleiche Gruppen- und Kartennummern wie l10n/tests/reise.py, ohne PyBoy."""
    names, sites, de = {}, {}, {}
    root = next((p for p in (*folder.parents, *Path(__file__).resolve().parents)
                 if (p / "data/maps/maps.asm").is_file()), None)
    if root:
        glossary = root / "l10n/glossary/world.tsv"
        if glossary.is_file():
            with glossary.open(encoding="utf-8-sig") as src:
                for r in csv.DictReader(src, delimiter="\t"):
                    if r["category"] in {"city", "landmark", "location"}:
                        de[re.sub("[^A-Z0-9]", "", r["en"].upper().replace("É", "E"))] = r["de"]
        de.update(CINNABARLAB="Pokémon-Labor", SPECIALMAP="Sondergebiet", SILVERCAVE="Silberberg")
        for line in (root / "data/maps/maps.asm").read_text("utf8").splitlines():
            if m := re.match(r"MapGroup(\d+):", line):
                group, number = int(m[1]), 0
            elif m := re.match(r"\s+map (\w+),", line):
                number += 1
                mid = group, number
                names[mid] = m[1]
                site = line.split(",")[4].strip()
                sites[mid] = de.get(site.replace("_", ""), site.replace("_", " ").title())
    else:
        warnings.append("Das Kartenverzeichnis fehlt. Nur Aufnahmen und Textfenster liefern hier Kartennamen.")
    # Die vom Rekorder gespeicherten Kartennamen haben Vorrang bei einer abweichenden Quelle.
    observed = {w.frame: w.name for w in windows}
    for p in pictures:
        if m := re.match(r"\d+ (\w+)\(", p.get("status", "")):
            observed[p["frame"]] = m[1]
    measured, mismatches = {s.frame: s for s in steps}, set()
    for frame, name in observed.items():
        if frame not in measured or name == "?":
            continue
        mid = measured[frame].map_id
        if mid in names and names[mid] != name:
            mismatches.add(mid)
            sites.pop(mid, None)
        names[mid] = name
    if mismatches:
        warnings.append(f"{len(mismatches)} Kartennamen weichen von der lokalen Quelle ab. Die Aufnahme hat Vorrang.")
    names[0, 0] = ""
    labels = {(0, 0): "Spielstart"}
    for mid in dict.fromkeys(s.map_id for s in steps if s.map_id != (0, 0)):
        name = names.setdefault(mid, "")
        site = sites.get(mid, "")
        labels[mid] = local_name(name, site) or f"Karte {row_id(mid)}"
    return names, labels


def local_name(name, site):
    if not site:
        return FEATURES.get(name, name)
    feature = FEATURES.get(name)
    if not feature:
        floor = ""
        if match := re.search(r"(B?)(\d+)F$", name):
            n = int(match[2])
            floor = (f"{n}. UG" if match[1] else f"{n-1}. OG" if n > 1 else "EG")
        stem = re.sub(r"B?\d+F$", "", name)
        feature = next((label for suffix, label in [
            ("PokecomCenter", "PokéCom-Center"), ("PokeCenter", "Pokémon-Center"),
            ("Gym", "Arena"), ("DeptStore", "Kaufhaus"),
            ("Mart", "Pokémon-Supermarkt"), ("Gate", "Torhaus"), ("Lab", "Labor"),
            ("Entrance", "Eingang"), ("House", "Haus"), ("Station", "Bahnhof"),
            ("Port", "Hafen"), ("Inn", "Gasthaus"), ("Tunnel", "Tunnel"),
            ("TeamRocketBase", "Team-Rocket-Versteck"), ("SilphCo", "Silph Co."),
        ] if stem.endswith(suffix)), "")
        if floor:
            feature = " · ".join(filter(None, (feature, floor)))
    return " · ".join(dict.fromkeys(filter(None, (site, feature))))


def screenshot(folder, name, warnings):
    if not re.fullmatch(r"[\w-]+", name):
        raise ValueError("Ungültiger Bildname im Protokoll.")
    path = folder / (name + ".png")
    if path.is_file() and not path.is_symlink():
        data = path.read_bytes()
        if data.startswith(b"\x89PNG\r\n\x1a\n") and data.endswith(b"IEND\xae\x42\x60\x82"):
            return "data:image/png;base64," + base64.b64encode(data).decode("ascii")
    warnings.append(f"{name}.png fehlt oder ist unvollständig.")
    return None


def compact(text):
    return " ".join(text.split())


def clean_tile(text):
    # Nur die Kurzbeschriftung von Bildschirmfotos bereinigen. Die sämtlichen
    # Rohtexte bleiben einschließlich des ursprünglichen Zeichenabstands sichtbar.
    return compact(re.sub(r"[↑↓′″▲◀▶▷▼·┃│]+", " ", text))


def picture_caption(picture, sample, place):
    """Unbeschriftete Fotos nur aus dem aktuellen Bild oder Messpunkt erklären."""
    # Beim Blättern gibt es nicht in jedem Frame ein neues Fenster. Den
    # Dialograhmen im Foto lesen, nie den Text der vorherigen Karte übernehmen.
    rows = picture.get("text", "").splitlines()
    box = ""
    if rows and rows[-1].startswith("└"):
        box = " ".join(line[1:-1] for line in rows[-4:-1]
                       if line.startswith("│") and line.endswith("┃"))
    for candidate in (sample, box):
        phrase = clean_tile(candidate)
        if (len(phrase) <= 68 and re.search(r"[^\W\d_]{3}", phrase)
                and not re.search(r"[┌─┐└━┘┤├@]", phrase)):
            if phrase[0].islower():
                phrase = "… " + phrase
            if phrase[-1].isalnum():
                phrase += " …"
            return f"„{phrase}“"
    return place


def giovanni_battles(windows):
    """Jedem Ausgang die Herausforderung im selben Raum zuordnen."""
    rooms = {"GiovannisCave": "in der Höhle", "CinnabarLab": "im Labor"}
    starts, pairs, count = {}, {}, Counter()
    for i, w in enumerate(windows):
        if w.name not in rooms:
            starts.clear()
            continue
        text = compact(w.text)
        if w.mode == 2 and text == "Boss Giovanni will kämpfen!":
            starts.clear()
            starts[w.name] = i
        elif w.name in starts and (text == "Boss Giovanni wurde besiegt!"
                                  or text.endswith(" wird schwarz vor Augen!")):
            count[w.name] += 1
            result = "Sieg" if text == "Boss Giovanni wurde besiegt!" else "Niederlage"
            pairs[i] = (starts.pop(w.name), f"{result} gegen Giovanni {rooms[w.name]} · {count[w.name]}. Versuch")
    return pairs


def duel_title(picture, windows, index):
    """Zwei aufeinanderfolgende Zeilen „... schickt / schickt ... los!“ verbinden."""
    text = clean_tile(" ".join(picture.get("text", "").splitlines()[-4:-1]))
    text = re.sub(r"^-Trainer ", "", text)
    if match := re.fullmatch(r"(.+) schickt", text):
        if index is not None and index + 1 < len(windows):
            start, end = windows[index:index + 2]
            following = re.fullmatch(r"schickt (.+) los!", compact(end.text))
            if (following and start.mode == end.mode == 2 and start.name == end.name
                    and start.frame < end.frame <= start.frame + 100):
                return f"{match[1]} schickt {following[1]} los"
        return "Pokémon-Wechsel im Kampf gegen " + match[1]
    if match := re.fullmatch(r"(.+) wurde besiegt!", text):
        return "Sieg über " + match[1].removeprefix("Gegner ")
    if text == "schickt Feuri los!":
        return "Lyra schickt Feuri los"
    if text == "Impergator setzt Knirscher ein!" and "Feuri" in picture.get("text", ""):
        return "Impergator setzt Knirscher gegen Feuri ein"
    return text or "Trainerkampf"


def sections(steps, names, pictures, windows):
    """Bildschirme ohne aktive Karte markieren. Alle Messpunkte bleiben im Protokoll.

    HallOfFame ruft die Credits auf. SoftReset löscht den Arbeitsspeicher.
    In engine/menus/intro_menu.asm liest Continue die gespeicherte Kartennummer
    schon vor DisplaySaveInfoOnContinue. Erst SpawnAfterE4 setzt das neue Ziel.
    """
    # Der zweite Abspann enthält Warteintervalle ohne Foto. Die Karte bleibt bis
    # SoftReset dieselbe. Nach LeafCredits wechselt das Spiel dagegen direkt
    # vom Nabelfels ins Zimmer (SpawnAfterLeaf, SPAWN_HOME).
    credits = {p["frame"]: CREDITS[p["bild"]] for p in pictures if p["bild"] in CREDITS}
    rolling = None
    # DisplayContinueDataWithRTCError zeigt „???“. Die Einstellung der Uhr
    # (Continue_CheckRTC_RestartClock) erfolgt ebenfalls noch vor PrepareMap.
    save_info = {w.frame for w in windows if re.search(r"Pokédex\s+\d+\s+Zeit\s+(?:\d+:\d+|\?\?\?)", w.text)}
    clock_start = {w.frame for w in windows if compact(w.text) in {"Uhr neu stellen?", "Die Uhr geht vielleicht falsch."}}
    clock_end = {w.frame for w in windows if compact(w.text) == "Die Uhr wurde korrigiert."}
    loaded = save_info | {p["frame"] for p in pictures if p["bild"] in {"118-weiter", "160-weiter"}
                          or re.search(r"\) 0/0/0 Lv[1-9]", p.get("status", ""))}
    screens = {}
    playing = resetting = clock = False
    league = postgame = arrival = None
    previous = ""
    for s in steps:
        name = names.get(s.map_id, "")
        if s.frame in clock_start and (resetting or s.map_id == (0, 0)):
            clock = True
        if s.map_id == (0, 0):
            screens[s.frame] = "clock" if clock else "title" if playing else "start"
            resetting = playing
            rolling = None
            continue
        if s.frame in save_info or name != previous or s.mode:
            clock = False
        if resetting and clock:
            screens[s.frame] = "clock"
            if s.frame in clock_end:
                clock = False
            continue
        if resetting and (s.frame in loaded or name == previous == "HallOfFame"):
            screens[s.frame] = "continue"
            continue
        if rolling and rolling[0] != s.map_id:
            rolling = None
        if s.frame in credits:
            rolling = (s.map_id, credits[s.frame])
        if rolling:
            screens[s.frame] = rolling[1]
            continue
        if not league and name in LEAGUE:
            league = s.frame
        if not postgame and previous == "HallOfFame" and name == "NewBarkTown":
            postgame = s.frame
        if postgame and not arrival and name == "VermilionPort" and previous.startswith("FastShip"):
            arrival = s.frame
        previous, playing, resetting = name, True, False
    return screens, league, postgame, arrival


def analysis(steps, windows, screens=None):
    screens = screens or {}
    visits = defaultdict(list)
    modes = Counter()
    levels, changes = [], []
    previous = None
    for s in steps:
        if s.map_id == (0, 0) or s.frame in screens:
            continue
        interrupted = previous is None or s.frame != previous.frame + s.duration
        if interrupted or s.map_id != previous.map_id:
            visits[s.map_id].append([s.frame, s.frame])
        visits[s.map_id][-1][1] = s.frame
        if s.mode and (interrupted or previous.mode != s.mode):
            modes[s.mode] += 1
        if s.level and (not levels or s.level != levels[-1].level):
            levels.append(s)
        mask = s.badges ^ (previous.badges if previous else 0)
        for i, badge in enumerate(BADGES):
            if mask & (1 << i):
                changes.append((s, badge, bool(s.badges & (1 << i))))
        previous = s
    team, events = defaultdict(list), []
    for i, window in enumerate(windows):
        if window.frame in screens:
            continue
        text = compact(window.text)
        if window.mode and (m := re.fullmatch(r"Los, ([\w.♀♂’' -]{1,14})!", text)):
            team[m[1]].append(i)
        if window.mode == 2 and re.fullmatch(
                r"(?:(?:Leiter(?:in)?|Vorstand|Rocket-Vorstand|Champ|Top Vier|Team Rocket|Boss|Rivale) .+"
                r"|Prof\. (?:Eich|Ivy)|Angestellter Aoki) wurde besiegt!", text):
            events.append((i, "kampf", text))
        elif window.mode == 2 and (trainer := re.fullmatch(
                r"(?:Pokémon|PKMN)?-Trainer (Lyra|Rot|Grün) wurde besiegt!", text)):
            # Das PKMN-Symbol fehlt in der dekodierten Bildschirmzeile.
            events.append((i, "kampf", f"{trainer[1]} wurde besiegt!"))
        elif window.mode == 2 and window.name == "Route24" and text == "Rocket Rüpel wurde besiegt!":
            events.append((i, "kampf", "Sieg über den Rocket-Rüpel auf der Brücke"))
        elif re.fullmatch(r".+ wird schwarz vor Augen!", text):
            events.append((i, "kampf", text))
        elif not window.mode and window.name == "HallOfFame" and re.fullmatch(
                r".+ erhält die (?:Silber|Gold)trophäe!", text):
            events.append((i, "preis", text))
        elif not window.mode and window.name == "HallOfFame" and re.fullmatch(
                r"(?:als )?Champs in die Ruhmeshalle auf!", text):
            events.append((i, "ehrung", "Aufnahme in die Ruhmeshalle"))
        elif not window.mode and window.name in {"Route7", "VermilionCity"} and text == "Relaxo ist aufgewacht!":
            events.append((i, "ort", text))
        elif not window.mode and window.name == "OaksLab" and text == "dass du auf den Silberberg darfst.":
            events.append((i, "ort", "Prof. Eich erlaubt den Aufstieg zum Silberberg"))
        elif not window.mode and window.name == "NoisyForest" and text == "Pikablu ist in Sicherheit!":
            events.append((i, "ort", text))
        elif not window.mode and window.name == "IlexForest" and text == "Alex legt den GS-Ball hinein.":
            events.append((i, "ort", "Alex legt den GS-Ball in den Schrein"))
        elif not window.mode and window.name == "Route22Past" and text == "Das war doch vor drei Jahren!":
            events.append((i, "ort", "Lyra erkennt den Zeitsprung um drei Jahre"))
        elif not window.mode and re.fullmatch(r".+ erhält (?:Glumanda|Schiggy|Bisasam)!", text):
            events.append((i, "team", text))
        elif not window.mode and window.name == "GoldenrodPokecomCenter1F" and text == "Kümmere dich um Pichu.":
            events.append((i, "team", "Pichu im Wundertausch"))
        elif not window.mode and re.fullmatch(r".+ ist geschlüpft!", text):
            events.append((i, "team", text))
        elif window.mode == 1 and re.fullmatch(r".+ wurde gefangen!", text):
            # „ist gefangen!“ bezeichnet einen Kampfeffekt. Ein Fang belegt
            # außerdem nicht, dass das Pokémon ins Team aufgenommen wurde.
            events.append((i, "team", text))
        elif not window.mode and (found := re.fullmatch(
                r".+ findet (?:die )?([TV]M\d+(?: [\w-]+)?|Münzkorb|Rote Schuppe|AP-Plus)[.!]", clean_tile(text))):
            events.append((i, "fund", f"{found[1]} gefunden"))
        elif not window.mode and re.fullmatch(r".+ hat die Spule gefunden!", clean_tile(text)):
            events.append((i, "fund", "Spule gefunden"))
        elif not window.mode and (reward := re.fullmatch(
                r".+ erhält (?:eine? |die |den |das )?([TV]M\d+|Ei|Angel|Köderball|Aprikokobox|"
                r"Schiggykanne|Fahrrad|Radio-Modul|Karten-Modul|Detektor|Geheimtrank|Rote Schuppe|Nugget|"
                r"Türöffner|Kelleröffner|Klarglocke|Spule|Fahrschein|Zusatzset|Wüstenbrille|Fundsache|"
                r"Kurios-Ei|GS-Ball|Rüstung|Skurrilfigur|Superfangpin|Süßer Honig|Geheimticket|Orangeticket|"
                r"Drachenzahn|Silberflügel|Buntschwinge|Meisterball|Bootsticket)[.!]",
                clean_tile(text))):
            events.append((i, "fund", f"{reward[1]} erhalten"))
        elif i >= 2 and text.endswith(" entwickelt!"):
            # Drei zusammengehörende Fenster statt bloßer Stichwortsuche.
            first, middle = windows[i-2:i]
            a = re.fullmatch(r"Glückwunsch! Dein (.+)", compact(first.text))
            b = re.fullmatch(r"hat sich zu (.+)", compact(middle.text))
            if (a and b and text == b[1] + " entwickelt!" and first.name == middle.name == window.name
                    and first.frame < middle.frame < window.frame <= first.frame + 1000):
                events.append((i, "team", f"{a[1]} entwickelt sich zu {b[1]}."))
    return visits, modes, levels, changes, team, events


def select_map(labels, mids, element):
    opts = "".join(f'<option value="{row_id(mid)}">{h(labels[mid])}'
                   + ("" if mid in SCREENS else f" · {row_id(mid)}") + "</option>"
                   for mid in sorted(set(mids), key=lambda k: labels[k]))
    return f'<select id="{element}" aria-label="Karte auswählen"><option value="">Alle Karten</option>{opts}</select>'


def menu(items, element, aria):
    return f'<select id="{element}" aria-label="{aria}">' + "".join(
        f'<option value="{h(k)}">{h(v)}</option>' for k, v in items
    ) + "</select>"


def search(element, label):
    return f'<input id="{element}" type="search" aria-label="{label}" placeholder="{label}" autocomplete="off">'


def frame_link(index, text):
    return f'<a class="jump" href="#bild-{index}">{h(text)}<span aria-hidden="true"> ↗</span></a>'


def window_link(index, text):
    return f'<a class="jump" href="#text-{index}">{h(text)}<span aria-hidden="true"> ↗</span></a>'


def stats(items):
    return '<dl class="stats">' + "".join(
        f'<div><dt>{h(name)}</dt><dd>{h(value)}</dd></div>' for name, value in items
    ) + '</dl>'


def header(tag, title, note):
    return f'<div class="section-head"><div class="eyebrow">{h(tag)}</div><h2>{h(title)}</h2><p>{h(note)}</p></div>'


def level_chart(levels, last):
    if not levels:
        return '<p>Noch kein Level erfasst.</p>'
    floor, top = min(s.level for s in levels), max(s.level for s in levels)
    def x(s):
        return round(600 * s.frame / last.frame, 1)
    def y(s):
        return 95 - round(85 * (s.level - floor) / max(1, top-floor), 1)
    line = f"M{x(levels[0])} {y(levels[0])}" + "".join(
        f"H{x(s)}V{y(s)}" for s in levels[1:]) + "H600"
    dots = "".join(f'<circle cx="{x(s)}" cy="{y(s)}" r="3"><title>'
                   f'Frame {num(s.frame)} · Level {s.level}</title></circle>' for s in levels)
    return f"""<div class="levels"><strong>Level {levels[0].level} → {levels[-1].level}</strong>
    <svg viewBox="0 0 606 108" role="img" aria-label="Level an Teamplatz eins im Verlauf der Frames">
      <path d="M0 10H600 M0 52H600 M0 95H600" fill="none" stroke="#d8e1de"/>
      <path d="{line}V102H{x(levels[0])}Z" fill="#d9efe8"/>
      <path d="{line}" fill="none" stroke="#147864" stroke-width="2.5"/>{dots}
    </svg><div class="spread small"><span>Frame 0</span><span>{num(last.frame)}</span></div></div>"""


def render(folder):
    meta, steps, pics, windows, warnings = load(folder)
    names, labels = maps(folder, steps, pics, windows, warnings)
    screens, league, postgame, arrival = sections(steps, names, pics, windows)
    labels.update(SCREENS)
    visits, modes, levels, changes, team, events = analysis(steps, windows, screens)
    measured = {s.frame: s for s in steps}
    last = steps[-1]
    progress = next((s for s in reversed(steps) if s.frame not in screens), None)
    badges = progress.badges if progress else 0
    by_name = {v: k for k, v in names.items() if v}
    def mid_at(frame, name=""):
        if frame in screens:
            return screens[frame]
        return measured[frame].map_id if frame in measured else by_name.get(name, (0, 0))
    def location(mid):
        return labels.get(mid, "Unbekannte Karte")
    def pos(s):
        return f"X {s.x} · Y {s.y}"
    def nbadges(step):
        return bin(step.badges).count("1")
    samples, observed = {}, defaultdict(list)
    for i, w in enumerate(windows):
        samples[w.frame] = i
        observed[mid_at(w.frame, w.name)].append(i)
    # Das PC-Archiv zeigt nach dem zweiten Ligadurchgang die damaligen
    # Level. Das aktuelle Team auf der Karte kann bereits stärker sein.
    archive = []
    archive_frame = next((p["frame"] for p in pics if p["bild"] == "249-champ"), None)
    if archive_frame:
        for i, w in enumerate(windows):
            if w.name == "AzaleaPokeCenter1F" and abs(w.frame - archive_frame) <= 400:
                record = re.fullmatch(r"№\.\d+ (.+?) ([♂♀]) /.+? (\d+) ·№\.\d+", compact(w.text))
                if record:
                    archive.append((i, f"{record[1]} {record[2]} auf Level {record[3]}"))
    covers, gallery, indices, by_picture, photo_ids = {}, [], [], defaultdict(list), {}
    paths = Counter(p["bild"] for p in pics)
    if any(n > 1 for n in paths.values()):
        warnings.append("Mehrfach gespeicherte Bildnamen lassen nur das jeweils letzte PNG belegen.")
    notes = []
    def note(frame, kind, title, label, link):
        notes.append((frame, kind, title, label, link))

    for p in pics:
        name, frame = p["bild"], p["frame"]
        paths[name] -= 1
        if paths[name]:
            continue
        src = screenshot(folder, name, warnings)
        if not src:
            continue
        status_name = re.match(r"\d+ (\w+)\(", p.get("status", ""))
        k, mid = len(gallery), mid_at(frame, status_name[1] if status_name else "")
        photo_ids[name] = k
        s = measured.get(frame)
        covers.setdefault(frame, k)
        by_picture[mid].append(k)
        capture = re.match(r"(\d+)-", name)
        label = f"Aufnahme {capture[1]}" if capture else f"{name}.png"
        text = clean_tile(windows[samples[frame]].text) if frame in samples else ""
        title = TITLES.get(name)
        if not title:
            if name.startswith("Speichern-"):
                title = "Die Speicherabfrage"
            elif name.startswith(("Duell-", "Finale-")):
                title = duel_title(p, windows, samples.get(frame))
            elif name.startswith("Schalter-") and "Ein versteckter Schalter" in clean_tile(p.get("text", "")):
                title = "Ein versteckter Schalter"
            elif name.startswith("Flug-"):
                place = clean_tile(" ".join(p.get("text", "").replace("@", "").splitlines()[:2]))
                # Der Kartenbildschirm trennt etwa „Zinnober- / insel“,
                # während der Bindestrich in „Indigo-Plateau“ erhalten bleibt.
                place = re.sub(r"- (?=[a-zäöü])", "", place).replace("- ", "-")
                title = "Flugziel auswählen" + (f" · {place}" if place else "")
            elif name.startswith("Sieg-") and "wurde besiegt!" in p.get("text", ""):
                title = clean_tile(" ".join(p["text"].splitlines()[-4:-1]))
            else:
                title = picture_caption(p, text, location(mid))
        if name in HIGHLIGHTS:
            note(frame, "bild", title, "Bild", frame_link(k, "Aufnahme"))
        if s:
            player = frame not in screens or mid == "continue"
            fields = [
                ("Messpunkt", f"Frame {num(frame)}"),
                ("Position", pos(s) if frame not in screens else "–"),
                ("Teamplatz 1", f"Level {s.level}" if player and s.level else "–"),
                ("Orden", nbadges(s) if player else "–"),
            ]
            mode = {"start": "Vorspann und Menüs", "title": "Titelbildschirm", "clock": "Uhreinstellung im Hauptmenü",
                    "credits": "Nach der Ruhmeshalle", "credits2": "Nach der zweiten Aufnahme in die Ruhmeshalle",
                    "credits3": "Nach dem Sieg über Grün", "continue": "Geladener Spielstand"}.get(
                        mid, MODES.get(s.mode, "Spiel"))
            if name == "249-champ":
                mode = "Rückblick am PC · Die Messwerte darunter zeigen das aktuelle Team"
            if name.startswith("Flug-"):
                mode = "Die Positionsdaten zeigen den Ausgangsort"
        else:
            fields, mode = [("Aufnahme", f"Frame {num(frame)}")], "Ohne Messpunkt"
        cross = window_link(samples[frame], "Textfenster dazu") if frame in samples else ""
        if name.startswith("Duell-") and " schickt " in title and frame in samples:
            i = samples[frame]
            if compact(windows[i].text).endswith(" schickt") and i + 1 < len(windows):
                cross += " " + window_link(i+1, "Nächste Zeile")
        prefix = label + " · " if capture else ""
        indices.append((k, f"{prefix}{location(mid)} · {title}"))
        gallery.append(f"""<figure class="shot" id="bild-{k}" data-map="{row_id(mid)}">
          <div class="display"><img width="320" height="288" src="{src}" alt="{h(title)} · {h(location(mid))}"></div>
          <figcaption><div class="eyebrow">{h(location(mid))}</div><h2>{h(title)}</h2>
          <p class="mode">{h(mode)}</p>{stats(fields)}
          <div class="credit"><span title="{h(name)}.png">{h(label)}</span> {cross}</div></figcaption></figure>""")

    # Nur wirkliche Ortswechsel. Auch nach der ersten Liga ist das Indigo-
    # Plateau erreichbar, der zweite Anlauf beginnt hier mit allen 16 Orden.
    rematch = after_gold = home = None
    previous = ""
    for s in steps:
        if s.frame in screens:
            continue
        current = names.get(s.map_id, "")
        if current == previous:
            continue
        if not rematch and s.badges == 0xffff and current in {"IndigoPlateau", "WillsRoom"}:
            rematch = s.frame
        if rematch and not after_gold and previous == "HallOfFame" and current == "NewBarkTown":
            after_gold = s.frame
        if not home and previous == "NavelRockRoof" and current == "PlayersHouse2F":
            home = s.frame
        previous = current
    for frame, title in [(league, "Einzug in die Pokémon-Liga"),
                         (postgame, "Beginn des Nachspiels in Neuborkia"),
                         (arrival, "In Orania City von Bord der M.S. Aqua"),
                         (rematch, "Mit allen 16 Orden zurück zur Liga"),
                         (after_gold, "Nach der zweiten Liga zurück in Neuborkia"),
                         (home, "Vom Nabelfels zurück ins eigene Zimmer")]:
        if frame:
            note(frame, "ort", title, "Kartenwechsel", "")

    for step, badge, gained in changes:
        text = badge if gained else badge + " nicht mehr gesetzt"
        jump = frame_link(covers[step.frame], "Aufnahme") if step.frame in covers else ""
        if step.frame in samples:
            jump += " " + window_link(samples[step.frame], "Text")
        note(step.frame, "orden", text, "Orden im Messwert", jump)
    giovanni = giovanni_battles(windows)
    for i, kind, message in events:
        frame = windows[i].frame
        link = window_link(i, "Stichprobe")
        if frame in covers:
            link += " " + frame_link(covers[frame], "Aufnahme")
        source = "Drei Textfenster" if kind == "team" and "entwickelt sich zu" in message else "Textfenster"
        if i in giovanni:
            start, message = giovanni[i]
            source = "Zwei Textfenster"
            link = window_link(start, "Beginn") + " " + window_link(i, "Ausgang")
            if frame in covers:
                link += " " + frame_link(covers[frame], "Aufnahme")
        note(frame, kind, message, source, link)

    count = len(gallery)
    total_visits = sum(map(len, visits.values()))
    first = windows[0] if windows else None
    where = f" ({location(mid_at(first.frame, first.name))})" if first else ""
    first_note = (f"Die erste Textstichprobe stammt aus Frame {num(first.frame)}{where}. "
                  "Für frühere Gespräche liegen nur einzelne Bilder vor." if first else
                  "Für diesen Stand liegen keine Textstichproben vor.")
    rom = meta.get("rom", "Dateiname fehlt")
    version = re.search(r"(\d+\.\d+\.\d+)(?:-de)?(?:-(rc\d+))?", rom, re.I)
    version_text = " · ".join(x.upper() for x in version.groups() if x) if version else "Deutsch"
    m = []
    add = m.append
    add(f"""<!doctype html><html lang="de"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="color-scheme" content="light">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'">
    <title>Spielchronik · Polished Crystal {h(version_text)}</title>
    <style>{STYLE}</style></head><body>
    <header id="oben"><div class="wrap"><div class="brand">
    <svg viewBox="0 0 32 32" width="36" height="36" aria-hidden="true" fill="#15796b">
    <path d="M14 1h4v3h4v4h4v5h3v7h-3v4h-4v4h-4v3h-4v-3h-4v-4H6v-4H3v-7h3V8h4V4h4z"/>
    <path d="M14 5h4v4h3v5h4v4h-4v5h-3v3h-4v-3h-3v-5H7v-4h4V9h3z" fill="#73e0c3"/>
    <path d="M16 5h2v4h3v5h4v4h-4v5h-3v3h-2z" fill="#288f8e"/>
    <path d="M10 9h3V6h2v3h3v2h-3v3h-2v-3h-3z" fill="white"/></svg>
    Polished Crystal <span>{h(version_text)}</span></div>
    <nav aria-label="Abschnitte"><a href="#bilder">Bilder</a><a href="#etappen">Etappen</a>
    <a href="#team">Team &amp; Orden</a><a href="#karten">Karten</a>
    <a href="#fenster">Textfenster</a><a href="#quellen">Daten</a></nav></div></header>
    <main class="wrap"><div class="intro"><div><div class="eyebrow">{h(meta["start"])} · Deutsch</div>
    <h1>Spielchronik</h1><p>Letzter Messpunkt · {h(location(mid_at(last.frame)))} · Frame {num(last.frame)}</p></div>
    {stats([('Karten', num(len(visits))), ('Orden', nbadges(progress) if progress else '–'), ('Bilder', num(count)), ('Textfenster', num(len(windows)))])}</div>""")
    if warnings:
        add('<div class="warning"><strong>Hinweise zum Datenstand</strong><ul>')
        add("".join(f"<li>{h(line)}</li>" for line in warnings) + "</ul></div>")

    add('<noscript>Alle Bilder und Texte werden untereinander angezeigt. Mit Strg+F kannst du die Seite durchsuchen.</noscript>')
    add('<section id="bilder" class="viewer" aria-label="Bildfolge">')
    if count:
        add(f"""<div class="tools strip interactive">
        <span class="eyebrow" id="counter" aria-live="polite">Bilder</span>
        {select_map(labels, by_picture, 'picmap')}{menu(indices, "choice", "Aufnahme auswählen")}</div>
        <div class="shots">{"".join(gallery)}</div>
        <div class="controller interactive">
        <div class="buttons"><button id="back" aria-label="Vorheriges Bild">←</button>
        <button id="play" class="primary">Abspielen</button>
        <button id="forward" aria-label="Nächstes Bild">→</button></div>
        <input type="range" min="0" max="{count-1}" value="0" id="slider" aria-label="Bildposition">
        <span class="small">3 s pro Bild</span></div>
        <div class="thumbs interactive" id="thumbs" aria-label="Bildvorschau"></div>""")
    else:
        add("<p>Bislang liegen keine lesbaren Bilder vor.</p>")
    add("""</section><p class="caption">Die Bildfolge zeigt einzelne Aufnahmen in zeitlicher Reihenfolge.
        Die Abstände im Spiel sind unterschiedlich.</p>""")

    add('<section id="etappen">')
    add(header("01 · Verlauf", "Meilensteine", "Ausgewählte Bilder, Änderungen der Orden und markante Textfenster. "
               "Ein Besuch der Arena allein sagt nichts über den Ausgang des Kampfs aus."))
    starts = [(0, "reise", "Weg zur Liga"), (league, "liga", "Erste Liga"),
              (postgame, "danach", "Nachspiel · Kanto"), (rematch, "liga2", "Zweite Liga"),
              (after_gold, "finale", "Eich, Rot und Grün"), (home, "weiter", "Nach dem dritten Abspann")]
    phases = [("", "Gesamter Verlauf")] + [(k, title) for f, k, title in starts if f is not None]
    add('<div class="tools interactive">' + menu(phases, "eventphase", "Spielabschnitt filtern") + menu([
        ("", "Alle Ereignisse"), ("bild", "Bildauswahl"), ("kampf", "Kampfausgänge"),
        ("orden", "Orden"), ("preis", "Trophäen"), ("ehrung", "Aufnahme in die Ruhmeshalle"),
        ("ort", "Orte und Begegnungen"), ("team", "Fänge, Geschenke, Tausch und Entwicklung"), ("fund", "Items und Eier")],
        "eventkind", "Ereignisse filtern") + '<span id="eventcount" class="small" role="status"></span></div>')
    add('<ol class="timeline">')
    for f, kind, title, source, link in sorted(notes):
        phase = next(k for start, k, _ in reversed(starts) if start is not None and f >= start)
        add(f"""<li data-kind="{kind}" data-phase="{phase}"><div class="number">F {num(f)}</div>
        <div><b>{h(title)}</b><small>{h(location(mid_at(f)))}</small></div>
        <span class="source">{source}</span><div class="goto">{link}</div></li>""")
    add('</ol><p id="noevents" hidden>Keine Ereignisse in dieser Auswahl.</p></section>')

    add('<section id="team">')
    add(header("02 · Fortschritt", "Team & Orden", "Der Rekorder liest das Level des ersten Teamplatzes aus. "
               "Ein Platzwechsel kann die Kurve verändern. Die übrigen Plätze sind nur in einzelnen Momenten belegt."))
    add('<div class="pair"><article><h3>Erster Teamplatz</h3>' + level_chart(levels, last))
    add('<details><summary>Alle Levelwechsel anzeigen</summary><ul class="plain">')
    for s in levels:
        add(f'<li>Level {s.level} · {h(location(s.map_id))} · Frame {num(s.frame)}</li>')
    add('</ul></details></article><article><h3>Im Kampf aufgerufen</h3>')
    add('<p class="small">Namen aus Stichproben mit „Los, …!“. Auch Spitznamen können vorkommen.</p>')
    if not team:
        add('<p>Keine passenden Textfenster aufgezeichnet.</p>')
    for name, ids in team.items():
        add(f'<div class="teamrow"><b>{h(name)}</b><span>{num(len(ids))}×</span>'
            f'{window_link(ids[0],"Erster Ruf")}</div>')
    if any(kind == "team" for _, kind, message in events):
        add('<h3 class="other">Weitere Beobachtungen</h3>')
    for i, kind, message in events:
        if kind == "team":
            add(f'<p class="evolution">{h(message)} {window_link(i, "Zum Fenster")}</p>')
    add('</article></div>')
    awards = [(i, message) for i, kind, message in events if kind in {"preis", "ehrung"}]
    if awards:
        add('<article class="honours"><h3>Ruhmeshalle und Trophäen</h3>')
        for i, message in awards:
            frame = windows[i].frame
            pic = frame_link(covers[frame], "Bild") if frame in covers else ""
            add(f'<div class="teamrow"><b>{h(message)}</b><span>Frame {num(frame)}</span>'
                f'<span>{window_link(i, "Text")} {pic}</span></div>')
        if {"95-siegfried", "100-team", "101-team", "103-champ"} <= photo_ids.keys():
            add(f'<p>Beim ersten Kampf gegen Siegfried ist {frame_link(photo_ids["95-siegfried"], "Impergator")} zu sehen. '
                f'In der Ruhmeshalle zeigen die Bilder {frame_link(photo_ids["100-team"], "Togepi")} am unteren '
                f'Bildrand und {frame_link(photo_ids["101-team"], "Garados")} auf Level 35. '
                f'Für {frame_link(photo_ids["103-champ"], "Alex")} zeigt das Spiel 7:00 Stunden Spielzeit an.</p>')
        if {"146-applus", "154-team", "155-champ"} <= photo_ids.keys():
            add(f'<p>Vor der zweiten Aufnahme zeigt das {frame_link(photo_ids["146-applus"], "Teammenü")} '
                f'Impergator, Togepi und Garados. Die Ruhmeshalle zeigt erneut '
                f'{frame_link(photo_ids["154-team"], "Garados")} auf Level 35. '
                f'Für {frame_link(photo_ids["155-champ"], "Alex")} sind 10:16 Stunden Spielzeit zu sehen.</p>')
        if archive and "249-champ" in photo_ids:
            add(f'<p>Beim späteren {frame_link(photo_ids["249-champ"], "Rückblick am PC")} in Azalea City '
                'sind diese Einträge der zweiten Ruhmeshalle zu lesen.</p><ul class="plain">')
            for i, text in archive:
                add(f'<li>{window_link(i, text)}</li>')
            add('</ul>')
        add('<p class="small">Eine Trophäe zählt erst mit der Meldung über die Übergabe in der Ruhmeshalle.</p></article>')
    add('<div class="pair awards">')
    for region, start in (("Johto", 0), ("Kanto", 8)):
        value = (badges >> start) & 255
        add(f'<article><div class="spread"><h3>{region}</h3><span>{bin(value).count("1")} von 8</span></div><ul>')
        for bit, badge in enumerate(BADGES[start:start+8]):
            state = "erfasst" if value & (1 << bit) else "offen"
            mark = "✓" if state == "erfasst" else "○"
            add(f'<li class="{state}"><span aria-hidden="true">{mark}</span> {badge}<span class="sr"> {state}</span></li>')
        add('</ul></article>')
    add('</div><p class="caption">Zuletzt im Spiel gemessene Orden. Die Etappen nennen den ersten beobachteten Frame jeder Änderung.</p></section>')

    add('<section id="karten">')
    add(header("03 · Abdeckung", "Besuchte Karten", f"{num(total_visits)} Besuche auf {num(len(visits))} Karten. "
               "Ein Besuch fasst aufeinanderfolgende Messungen derselben Kartennummer zusammen. "
               "Innenräume und Stockwerke zählen einzeln. Eine betretene Karte kann noch ungelesene Dialoge enthalten."))
    add('<div class="tools interactive">' + search('mapsearch', 'Ort, Kartenname oder Nummer suchen') + menu([
        ("", "Alle Besuche"), ("again", "Mehrfach besucht"), ("picture", "Mit Bild"),
        ("sample", "Mit Textfenster"), ("position", "Nur Positionsdaten")],
        "mapkind", "Karten filtern") + '<span id="mapcount" class="small" role="status"></span></div>')
    add('<div class="data maps"><div class="titles"><span>Karte · nach Erstbesuch</span>'
        '<span>Besuche</span><span>Erster Frame</span><span>Bilder</span><span>Fenster</span></div>')
    for mid, runs in visits.items():
        bid, wid = by_picture[mid], observed[mid]
        kind = " ".join(x for x, ok in [("again", len(runs)>1), ("picture", bid),
                        ("sample", wid), ("position", not (bid or wid))] if ok)
        pics_link = f'<a href="#bilder" data-images="{row_id(mid)}">{num(len(bid))}</a>' if bid else '–'
        text_link = f'<a href="#fenster" data-samples="{row_id(mid)}">{num(len(wid))}</a>' if wid else '–'
        add(f"""<div class="map" data-kind="{kind}">
        <details><summary>{h(location(mid))} <small>{row_id(mid)} · {h(names.get(mid) or 'ohne Namen')}</small></summary>
        <ol>""")
        for a, b in runs:
            add(f'<li>Frame {num(a)}' + (f' – {num(b)}' if b != a else '') + '</li>')
        add(f"""</ol></details><div>{num(len(runs))}</div><div>{num(runs[0][0])}</div>
            <div>{pics_link}</div><div>{text_link}</div></div>""")
    add('</div><p id="nomaps" hidden>Keine Karte zu dieser Auswahl.</p>')
    add('<p class="caption">Der Kartenname öffnet die einzelnen Besuche. Die Zahlen bei Bildern und Fenstern führen zur gefilterten Auswahl.</p></section>')

    add('<section id="fenster">')
    add(header("04 · Stichproben", "Textfenster", first_note + " Die unteren Bildschirmzeilen wurden nur bei erkannten Änderungen erfasst. "
               "Zeilen können sich überlappen, fehlen oder Zeichen aus der Benutzeroberfläche enthalten."))
    add('<div class="tools interactive"><div class="quick">' + search('query', 'In den Stichproben suchen')
        + '<button id="reset">Zurücksetzen</button></div>'
        + select_map(labels, observed, "textmap") + menu([("", "Alle Situationen"), *MODES.items(),
            ("menu", "Menüs und Abspann")],
            "mode", "Situation filtern") + '</div>')
    add('<div class="spread pager interactive"><strong id="hits" role="status"></strong>'
        '<div class="buttons"><button id="prev" aria-label="Vorige Seite">←</button>'
        '<span id="page"></span><button id="next" aria-label="Nächste Seite">→</button></div></div>')
    add('<div class="data texts"><div class="titles"><span>Frame</span><span>Karte · Position</span>'
        '<span>Situation</span><span>Gelesener Ausschnitt</span></div>')
    for i, w in enumerate(windows):
        mid = mid_at(w.frame, w.name)
        ref = frame_link(covers[w.frame], "Bild") if w.frame in covers else ''
        mode = "menu" if w.frame in screens else w.mode
        detail = "" if mode == "menu" else f'<small>{h(w.name)} · {pos(w)}</small>'
        context = "Menüs und Abspann" if mode == "menu" else MODES.get(w.mode, "Unbekannt")
        add(f'<div class="sample" id="text-{i}" data-map="{row_id(mid)}" data-mode="{mode}">'
            f'<div>{num(w.frame)} {ref}</div><div>{h(location(mid))}{detail}</div>'
            f'<div>{h(context)}</div><q>{h(w.text)}</q></div>')
    add('</div><div class="spread interactive"><button id="firstpage">Nach oben</button>'
        '<button id="more">Nächste Seite →</button></div></section>')

    add('<section id="quellen">')
    add(header("05 · Datenstand", "Was die Aufzeichnung belegt",
               f"Momentaufnahme von {num(len(steps))} Messpunkten nach Eingaben oder Wartezeiten. "
               "Zwischen zwei Messpunkten kann sich das Spiel mehrfach verändern."))
    keys = sum(s.key is not None for s in steps)
    add(stats([("Mit Tasteneingabe", num(keys)), ("Warteintervalle", num(len(steps)-keys)),
               ("Trainerkampfphasen", num(modes[2])), ("Wildkampfphasen", num(modes[1]))]))
    add("""<div class="prose"><p><b>Besuche und Kämpfe.</b> Aus <code>eingaben.jsonl</code> stammen Karte,
        Position, Kampfmodus, Level des ersten Teamplatzes und Orden. Messpunkte ohne Karte
        (Kennung 0-0), erkannte Abspannbilder und das Menü „Weiter“ bleiben bei Besuchen, Orden,
        Leveln und Kämpfen außen vor. Durchgehende Messreihen mit demselben Kampfmodus bilden eine Phase.
        Auch ein Tutorial kann dazu zählen. Daraus lässt sich keine Siegquote ableiten.</p>
        <p><b>Aufnahmen.</b> Die Bildfolge verwendet die im Protokoll referenzierten PNGs.
        Ein Bild der Speicherabfrage belegt nur den sichtbaren Dialog. Automatische Aufnahmen
        können auch durch einzelne Stichwörter entstehen.</p>
        <p><b>Texte.</b> Die Suche durchsucht die Stichproben aus <code>fenster.jsonl</code>
        einschließlich Kampffenstern. Die Etappen greifen einzelne eindeutige Meldungen auf.
        Ein fehlender Treffer kann auch an einer Lücke oder einem Zeilenwechsel liegen.</p></div>""")
    resets = [f for f, stage in screens.items() if stage in {"title", "continue", "clock"}]
    if resets:
        add('<details class="meta"><summary>Messpunkte beim Neustart</summary>'
            '<p>Beim Neustart leert das Spiel den Arbeitsspeicher. Unter „Weiter“ können die alte '
            'Karte und die Orden schon geladen sein, bevor das Spiel dort fortgesetzt wird. '
            'Hier stehen die unveränderten Messwerte.</p><ul>')
        for f in resets:
            s = measured[f]
            link = frame_link(covers[f], "Bild") if f in covers else ""
            add(f'<li>Frame {num(f)} · {SCREENS[screens[f]]} · Karte {row_id(s.map_id)} · '
                f'Level {s.level} · {nbadges(s)} Orden {link}</li>')
        add('</ul></details>')
    add('<details class="meta"><summary>Start und Dateikennung aus dem Protokoll</summary><dl>')
    fields = [("Aufzeichnungsbeginn", meta.get("start")), ("ROM-Datei", rom), ("SHA-256", meta.get("sha256"))]
    if isinstance(meta.get("time"), (float, int)):
        stamp = datetime.fromtimestamp(meta["time"], timezone.utc)
        fields.append(("Zeitangabe im Protokoll", stamp.strftime("%d.%m.%Y um %H:%M:%S UTC")))
    for name, value in fields:
        add(f"<dt>{name}</dt><dd>{h(value or '–')}</dd>")
    add("""</dl><p>Die Dateikennung wird aus der Aufzeichnung übernommen.
    Beim Erstellen der Chronik wird keine ROM geöffnet.</p></details></section>
    <footer><span>Polished Crystal · Deutsche Prüfchronik</span><a href="#oben">Zum Anfang ↑</a></footer>
    </main><script>""")
    add(SCRIPT + "</script></body></html>")
    print(f"{num(len(visits))} Karten · {num(total_visits)} Besuche · {count} Bilder · "
          f"{num(len(windows))} Textfenster · {bin(badges).count('1')} Orden · Frame {num(last.frame)}")
    for line in warnings:
        print("Hinweis:", line)
    return "\n".join(m)


def main():
    parser = argparse.ArgumentParser(description="Lokale Spielchronik mit Bildern und Textstichproben erzeugen.")
    parser.add_argument("ordner", type=Path, help="Ordner mit eingaben.jsonl, fenster.jsonl und PNG-Aufnahmen")
    args = parser.parse_args()
    folder = args.ordner.resolve()
    try:
        page = render(folder)
        target = folder / "chronik.html"
        if target.is_symlink():
            raise ValueError("Das Ziel ist ein symbolischer Link.")
        target.write_text(page, encoding="utf-8")
    except (OSError, ValueError, TypeError) as err:
        parser.error(str(err))
    print(target)


STYLE = """
:root{--ink:#172a38;--muted:#516578;--paper:#f5f5ee;--card:#fffefa;--line:#d8dfdf;--sea:#096d5d;--wash:#def0e9;--gold:#ffcb6b;--round:16px}
*{box-sizing:border-box}
html{scroll-padding-top:18px}
body{margin:0;color:var(--ink);background:var(--paper);font:16px/1.5 "Segoe UI",system-ui,sans-serif;font-variant-numeric:tabular-nums}
[hidden],.interactive{display:none!important}
.ready .interactive:not([hidden]){display:flex!important}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
.wrap{width:min(1120px,93%);margin:auto}
header{background:var(--card);border-bottom:1px solid var(--line)}
header .wrap,.spread,footer,.intro{display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap}
header .wrap{padding:17px 0}
.brand,nav,.tools,.buttons,.quick,.controller,.teamrow,.pager{display:flex;align-items:center;gap:10px}
.brand{font-size:19px;font-weight:780;letter-spacing:-.03em}
.brand span,.eyebrow,.source{font-size:12px;line-height:1.55;font-weight:750;letter-spacing:.1em;text-transform:uppercase;color:var(--sea)}
.brand span{padding:4px 8px;letter-spacing:.05em;border-radius:6px;background:var(--wash)}
nav{gap:20px;flex-wrap:wrap}
nav a,.jump,footer a{text-decoration:none;font-size:14px}
nav a{color:var(--ink)}
a{color:var(--sea);font-weight:650;text-underline-offset:3px}
a:hover{text-decoration:underline}
h1,h2,h3,p,figure,dl,ol,ul,dd{margin:0}
h1,h2,h3{letter-spacing:-.04em;line-height:1.1}
h1{font-size:clamp(38px,5.4vw,62px);font-weight:790;margin:5px 0 8px}
h2{font-size:clamp(28px,4vw,38px);margin:7px 0 12px}
h3{font-size:22px;margin-bottom:12px}
p,.small,small,.caption,.number,.credit,.stats dt,.titles{color:var(--muted)}
small,.small,.caption,.credit,.stats dt,.titles,footer{font-size:14px}
small{display:block;font-size:12px;overflow-wrap:anywhere}
.intro{padding:38px 0 27px;align-items:flex-end}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:22px}
.stats div{display:flex;flex-direction:column-reverse}
.stats dd{font-size:30px;font-weight:730;letter-spacing:-.05em;line-height:1.3}
.stats dt{font-weight:540}
section{margin-top:62px;scroll-margin-top:12px}
.section-head{margin-bottom:20px}
.section-head p{max-width:74ch}
.viewer{background:var(--ink);border:1px solid #142530;border-radius:24px;color:white;padding:22px 30px 18px;margin:0;box-shadow:0 10px 24px #172a380d}
.viewer .eyebrow,.viewer a{color:#86e5cd}
.viewer .small,.viewer .credit,.viewer .mode,.viewer dt{color:#c0d0dc}
.viewer .strip{padding-bottom:18px;margin:0;border-bottom:1px solid #416071}
.strip .eyebrow{white-space:nowrap;margin-right:auto}
#choice{max-width:44%}
.viewer select,.viewer button{background:#263f50;color:white;border:1px solid #496375}
.viewer select{max-width:31%}
.viewer .primary{background:var(--gold);color:var(--ink);padding-inline:19px;min-width:120px;border-color:transparent}
.viewer button:not(:disabled):hover{background:#39566c}
.viewer .primary:not(:disabled):hover{background:#ffde9e}
.shot{display:grid;grid-template-columns:45% 1fr;align-items:center;padding:26px 0;gap:20px}
.shot figcaption{min-width:0;overflow-wrap:anywhere}
.shot h2{max-width:26ch;text-wrap:balance;font-size:clamp(26px,3.8vw,40px);margin-top:9px}
.shot .stats{grid-template-columns:repeat(2,1fr);margin:22px 0 20px;max-width:440px;gap:15px 28px}
.shot .stats div{flex-direction:column}
.shot dd{font-size:20px;letter-spacing:-.025em;font-weight:620}
.display{margin:auto;max-width:100%;padding:11px;background:#0d1e2b;border:1px solid #425f70;border-radius:15px;box-shadow:0 6px 12px #00152140}
.display img{display:block;max-width:100%;height:auto;image-rendering:pixelated;border-radius:3px}
.mode{font-size:15px}
.credit{overflow-wrap:anywhere}
.credit a{margin-left:10px}
.controller{border-top:1px solid #416071;padding:16px 0;gap:22px}
.controller .small{white-space:nowrap}
#slider{width:100%;min-width:0;accent-color:var(--gold);cursor:ew-resize}
.buttons button{min-width:42px}
.thumbs{display:flex;overflow-x:auto;gap:9px;padding:4px 3px 8px;scrollbar-color:#658094 transparent;scrollbar-width:thin}
.thumbs button{padding:2px;flex-shrink:0;border:2px solid transparent;border-radius:6px;opacity:.72}
.thumbs button[aria-current=true],.thumbs button:hover{border-color:var(--gold);opacity:1}
.thumbs img{display:block;width:70px;height:auto;image-rendering:pixelated;border-radius:2px}
.caption{margin-top:13px}
button,input,select{font:inherit}
input:not([type=range]),button,select{appearance:auto;padding:9px 13px;border:1px solid #bdcbce;border-radius:9px;font-size:14px;background:var(--card);color:var(--ink);min-height:42px;max-width:100%}
button,select,summary{cursor:pointer}
button{font-weight:650}
button:hover{background:#e2eee8}
button[disabled]{opacity:.47;cursor:default}
input[type=search]{flex:1;min-width:180px}
input[type=search]::placeholder{color:#526879}
:focus-visible{outline:3px solid #d88a14;outline-offset:3px}
.tools{flex-wrap:wrap;margin:0 0 16px}
.quick{flex:1 1 415px}
.tools select{max-width:35%}
.timeline,.data,article,.meta,.warning{background:var(--card);border:1px solid var(--line);border-radius:var(--round)}
.timeline{padding:6px 24px;list-style:none}
.timeline li,.titles,.map,.sample{display:grid;align-items:center;gap:16px}
.timeline li{grid-template-columns:105px 1fr 155px 160px;padding:14px 0}
.timeline li+li,.map,.sample{border-top:1px solid #e4e9e9}
.number{font-size:13px;font-weight:550;white-space:nowrap}
.number::before{content:"";display:inline-block;width:9px;height:9px;margin-right:8px;background:#88a2b3;border-radius:50%}
[data-kind=kampf] .number::before{background:#c76646}
[data-kind=orden] .number::before{background:#eda825;box-shadow:0 0 0 3px #fceacd}
[data-kind=team] .number::before{background:var(--sea)}
.source{font-size:11px;letter-spacing:.065em}
.goto{text-align:right}
.goto a{white-space:nowrap}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:18px}
article,.meta,.warning{padding:22px 24px}
.warning{background:#fff2cb;margin-bottom:16px}
.warning ul{padding-left:22px}
.levels strong{color:var(--sea);font-size:23px}
.levels svg{width:100%;display:block;fill:var(--sea);margin-top:10px}
article details,.evolution{margin-top:15px}
.other{margin-top:22px;font-size:19px}
article .plain,.map ol{margin:8px 0;padding-left:22px;font-size:14px;color:var(--muted)}
summary{font-weight:650;color:var(--sea)}
.teamrow{border-bottom:1px solid var(--line);padding:11px 0}
.teamrow span{margin-left:auto;color:var(--muted)}
.awards,.honours{margin-top:18px}
.honours .teamrow{flex-wrap:wrap}
.honours p{margin:14px 0 0}
.awards ul{display:grid;grid-template-columns:1fr 1fr;gap:7px 10px;list-style:none;padding:0}
.awards li{font-size:14px;border-radius:7px;color:var(--muted);background:#f1f3f0;padding:7px 10px}
.awards .erfasst{background:var(--wash);color:var(--sea);font-weight:700}
.awards .spread span{margin-bottom:12px}
.data{overflow:hidden;font-size:15px}
.titles,.map,.sample{padding:14px 20px;grid-template-columns:minmax(265px,1fr) repeat(4,115px)}
.titles{background:#e9eeeb;font-weight:650}
.maps .titles span:not(:first-child),.map div{text-align:right}
.map{align-items:baseline}
.map a{display:inline-block;min-width:32px}
.map summary small{padding-left:18px}
.sample:nth-child(odd),.map:nth-child(odd){background:#f7f9f6}
.sample,.texts .titles{grid-template-columns:minmax(100px,.65fr) minmax(185px,1.3fr) minmax(130px,.95fr) minmax(240px,2.1fr)}
.sample{overflow-wrap:anywhere}
.sample>div:first-child,.sample>div:nth-child(3){font-size:13px;color:var(--muted)}
.sample q{font-size:16px;white-space:pre-wrap;quotes:none}
.sample:target,.sample.focused{background:#ffefc9;box-shadow:inset 4px 0 #eba925}
.pager,.texts+.spread{margin:16px 0}
#page{min-width:80px;text-align:center;font-size:14px}
#quellen .stats{border-top:1px solid var(--line);border-bottom:1px solid var(--line);padding:20px 0}
.prose{columns:2;column-gap:35px;margin:22px 0}
.prose p{margin-bottom:14px;break-inside:avoid}
.prose b{color:var(--ink)}
.meta dl{display:grid;grid-template-columns:210px 1fr;gap:8px 16px;margin:15px 0}
.meta dd{overflow-wrap:anywhere;font-family:Consolas,monospace;font-size:14px}
footer{padding:25px 0;margin-top:55px;border-top:1px solid var(--line);color:var(--muted)}
@media screen and (min-width:1080px){
 header{position:sticky;top:0;z-index:3;box-shadow:0 2px 6px #172a3806}
 html{scroll-padding-top:82px}
}
@media(max-width:900px){
 .titles,.map{grid-template-columns:1fr 72px 100px 55px 69px;gap:10px}
 .sample,.texts .titles{grid-template-columns:98px 1fr 110px 1.4fr}
 .timeline li{grid-template-columns:100px 1fr 125px;gap:8px}
 .source{grid-column:2;grid-row:2}.goto{grid-column:3;grid-row:1/3}
 .viewer{padding:18px}.shot{grid-template-columns:44% 1fr}
 .pair{grid-template-columns:1fr}
 .levels svg{max-height:120px}
 .tools select{max-width:48%}
 nav{gap:14px}
}
@media(max-width:680px){
 body{font-size:15px}.intro{padding-top:25px}
 .wrap{width:92%}.stats{width:100%;gap:8px;grid-template-columns:repeat(4,auto)}
 .stats dd{font-size:24px}.stats dt{font-size:12px}
 .viewer{padding:14px;border-radius:16px}.strip .eyebrow{width:100%}
 #choice,.viewer select,.tools select{max-width:100%;width:100%}
 .shot{display:flex;flex-direction:column;align-items:stretch;gap:18px;padding:16px 0}
 .display{padding:7px}.shot .stats{margin:10px 0;gap:9px}
 .shot h2{margin-bottom:6px}.shot dd{font-size:17px}
 .controller{flex-wrap:wrap;justify-content:space-between;gap:10px}.controller .small{font-size:12px}
 #slider{order:3}.thumbs img{width:56px}
 .buttons{gap:6px}.buttons button{padding-inline:8px;min-width:36px}
 .viewer .primary{min-width:92px;padding-inline:8px}
 .timeline{padding:6px 14px}
 .timeline li{grid-template-columns:1fr 1fr}
 .timeline li>div:nth-child(2){grid-column:1/-1}
 .source{grid-area:1/2;text-align:right}.goto{grid-area:3/1/4/3;text-align:left}.goto:empty{display:none}
 .quick{flex-wrap:wrap}.tools input[type=search]{min-width:min(100%,160px)}
 article,.meta{padding:16px 14px}.awards li{padding:6px 5px;font-size:13px}
 .map,.sample{display:flex;flex-wrap:wrap;padding:14px;align-items:baseline;gap:8px 14px}
 .titles{display:none}.data .map:first-of-type{border:0}.map details,.sample q{width:100%}
 .map div{font-size:12px}.map a{min-width:auto}.map div:nth-child(2)::before{content:"Besuche "}
 .map div:nth-child(3)::before{content:"Ab Frame "}.map div:nth-child(4)::before{content:"Bilder "}
 .map div:nth-child(5)::before{content:"Fenster "}
 .sample>div:first-child::before{content:"F "}.sample>div:nth-child(2){width:100%;order:-1}
 .sample q{font-size:16px}.pager strong{font-size:14px}
 #quellen .stats{grid-template-columns:1fr 1fr}.prose{columns:1}.meta dl{grid-template-columns:1fr;gap:4px}
 section{margin-top:45px}
}
@media print{
 .interactive,.ready .interactive:not([hidden]),nav,footer{display:none!important}
 .shot{break-inside:avoid}.viewer,.viewer *{color:black!important;background:white}
 .timeline li,.sample,.map,article{break-inside:avoid}
}
"""

SCRIPT = r"""
'use strict';
(() => {
  const id = name => document.getElementById(name);
  const all = sel => Array.from(document.querySelectorAll(sel));
  const fmt = n => n.toLocaleString("de-DE");
  const normalize = value => String(value).toLocaleLowerCase("de")
      .replace(/ß/g, "ss").normalize("NFD").replace(/[\u0300-\u036f]/g,"")
      .replace(/\s+/g," ").trim();
  const shots = all(".shot");
  let jumpImage = () => {}, stop = () => {};
  if (shots.length) {
    const list = id("choice"), options = Array.from(list.options);
    const thumbs = id("thumbs"), slider = id("slider");
    let selection = shots.map((s, i) => i), at = 0, timer = null;
    const buttons = shots.map((shot, i) => {
      const button = document.createElement("button");
      button.title = options[i].text;
      button.setAttribute("aria-label", options[i].text);
      const img = shot.querySelector("img").cloneNode(false);
      img.alt = "";
      button.appendChild(img);
      button.onclick = () => { stop(); show(selection.indexOf(i)); };
      thumbs.appendChild(button);
      shot.hidden = true;
      return button;
    });
    let old = 0;
    stop = () => {
      clearInterval(timer); timer = null;
      id("play").textContent = "Abspielen";
    };
    function show(n) {
      at = Math.max(0, Math.min(n, selection.length - 1));
      const i = selection[at];
      shots[old].hidden = true;
      buttons[old].removeAttribute("aria-current");
      shots[i].hidden = false;
      buttons[i].setAttribute("aria-current", "true");
      old = i;
      list.value = String(i);
      slider.value = String(at);
      slider.setAttribute("aria-valuetext", options[i].text);
      id("counter").textContent = "Position " + (at + 1) + " von " + selection.length;
      id("back").disabled = at === 0;
      id("forward").disabled = at === selection.length - 1;
      id("play").disabled = slider.disabled = selection.length < 2;
      if (at === selection.length - 1) stop();
      const bounds = thumbs.getBoundingClientRect(), selected = buttons[i].getBoundingClientRect();
      thumbs.scrollLeft += selected.left - bounds.left + (selected.width - bounds.width)/2;
    }
    function chooseMap(map, i) {
      stop();
      id("picmap").value = map;
      selection = [];
      shots.forEach((s, idx) => {
        const include = !map || s.dataset.map === map;
        buttons[idx].hidden = options[idx].hidden = !include;
        options[idx].disabled = !include;
        if (include) selection.push(idx);
      });
      slider.max = String(selection.length - 1);
      show(Math.max(0, selection.indexOf(i)));
    }
    jumpImage = (map, i) => { chooseMap(map, i); id("bilder").scrollIntoView(); };
    list.onchange = () => { stop(); show(selection.indexOf(+list.value)); };
    id("picmap").onchange = e => chooseMap(e.target.value);
    slider.oninput = () => { stop(); show(+slider.value); };
    id("back").onclick = () => { stop(); show(at - 1); };
    id("forward").onclick = () => { stop(); show(at + 1); };
    id("play").onclick = () => {
      if (timer !== null) return stop();
      if (at + 1 === selection.length) show(0);
      id("play").textContent = "Pause";
      timer = setInterval(() => show(at + 1), 3000);
    };
    document.addEventListener("visibilitychange", () => { if (document.hidden) stop(); });
    show(0);
  }
  const events = all(".timeline li");
  function eventFilter() {
    const kind = id("eventkind").value, phase = id("eventphase").value;
    events.forEach(el => { el.hidden = (!!kind && el.dataset.kind !== kind)
                                    || (!!phase && el.dataset.phase !== phase); });
    const total = events.filter(el => !el.hidden).length;
    id("eventcount").textContent = fmt(total) + " von " + fmt(events.length);
    id("noevents").hidden = total > 0;
  }
  id("eventkind").onchange = id("eventphase").onchange = eventFilter;
  eventFilter();
  const maps = all(".map").map(el => [el, normalize(el.querySelector("summary").textContent)]);
  function mapFilter() {
    const kind = id("mapkind").value, needle = normalize(id("mapsearch").value);
    let count = 0;
    maps.forEach(([el, name]) => {
      el.hidden = (!!kind && !el.dataset.kind.split(" ").includes(kind)) || !name.includes(needle);
      if (!el.hidden) count++;
    });
    id("mapcount").textContent = fmt(count) + " von " + fmt(maps.length);
    id("nomaps").hidden = count > 0;
  }
  id("mapsearch").oninput = id("mapkind").onchange = mapFilter;
  mapFilter();

  const rows = all(".sample");
  const tokens = rows.map(r => normalize(r.querySelector("q").textContent));
  const per = 35, query = id("query"), map = id("textmap"), mode = id("mode");
  let page = 0, indices = [], visible = [], focused = null;
  rows.forEach(el => { el.hidden = true; });
  function paint() {
    const count = indices.length, pages = Math.ceil(count / per);
    page = Math.max(0, Math.min(page, pages - 1));
    visible.forEach(i => { rows[i].hidden = true; });
    visible = indices.slice(page * per, (page + 1) * per);
    visible.forEach(i => { rows[i].hidden = false; });
    id("hits").textContent = count ? fmt(count) + " von " + fmt(rows.length) + " Fenstern" : "Keine Treffer";
    id("page").textContent = (count ? page + 1 : 0) + " / " + pages;
    id("prev").disabled = page === 0;
    id("next").disabled = id("more").disabled = page >= pages - 1;
  }
  function filter(target = -1) {
    if (focused) focused.classList.remove("focused");
    const q = normalize(query.value), place = map.value, type = mode.value;
    indices = [];
    rows.forEach((el, i) => {
      if ((!place || el.dataset.map === place) && (!type || el.dataset.mode === type)
          && (!q || tokens[i].includes(q))) indices.push(i);
    });
    page = target >= 0 ? Math.floor(indices.indexOf(target)/per) : 0;
    paint();
    focused = rows[target];
    if (focused) focused.classList.add("focused");
  }
  function reset(mid = "", target = -1) {
    query.value = mode.value = "";
    map.value = mid;
    filter(target);
  }
  id("reset").onclick = () => { reset(); query.focus(); };
  query.oninput = mode.onchange = map.onchange = () => filter();
  id("prev").onclick = () => { page--; paint(); };
  id("next").onclick = () => { page++; paint(); };
  id("firstpage").onclick = () => id("fenster").scrollIntoView();
  id("more").onclick = () => { page++; paint(); id("fenster").scrollIntoView(); };
  filter();

  function go(hash) {
    const match = /^#(bild|text)-(\d+)$/.exec(hash);
    if (!match) return;
    const i = +match[2];
    stop();
    if (match[1] === "bild" && shots[i]) jumpImage("", i);
    if (match[1] === "text" && rows[i]) {
      reset("", i);
      rows[i].scrollIntoView({block:"center"});
    }
  }
  document.addEventListener("click", e => {
    const a = e.target.closest("a");
    if (!a || e.ctrlKey || e.metaKey || e.altKey || e.shiftKey) return;
    stop();
    if (a.dataset.images) jumpImage(a.dataset.images);
    if (a.dataset.samples) reset(a.dataset.samples);
    if (a.hash && a.hash === location.hash) go(a.hash);
  });
  window.addEventListener("hashchange", () => go(location.hash));
  document.body.classList.add("ready");
  if (location.hash) go(location.hash);
})();
"""

if __name__ == "__main__":
    main()
