#!/usr/bin/env python3
"""
Generate indian_cars_catalog.csv with 400+ entries covering all major Indian
car segments: hatchbacks, sedans, compact/mid/large SUVs, MPVs, EVs, premium.

Data sources: CarDekho, CarWale, Manufacturer Specs, BNCAP, GNCAP (Nov 2024).
Prices: Mumbai (MH) on-road estimates.
Safety: BNCAP/GNCAP stars × 2  (5★ = 10, 4★ = 8, 3★ = 6, 2★ = 4, untested = 5).
"""

import csv
import re
from pathlib import Path

OUTPUT = Path("/Users/verma.shaurya_283/Desktop/radar_chart/indian_cars_catalog.csv")
SOURCE = "CarDekho / CarWale / Manufacturer Specs"
DATE = "2024-11"

# ─── Brand-level defaults ───────────────────────────────────────────────────
# wp/wd/wc/wh/we = warranty score for Petrol/Diesel/CNG/Hybrid/Electric
BRANDS = {
    "Maruti Suzuki": dict(service=10, resale=10,  wp=4, wd=4, wc=4, wh=5, we=8),
    "Hyundai":       dict(service=9,  resale=8,   wp=6, wd=6, wc=6, wh=6, we=6),
    "Tata":          dict(service=8.5,resale=7,   wp=6, wd=6, wc=6, wh=6, we=10),
    "Mahindra":      dict(service=8,  resale=7.5, wp=6, wd=6, wc=6, wh=6, we=8),
    "Toyota":        dict(service=8,  resale=9,   wp=6, wd=6, wc=6, wh=7, we=6),
    "Kia":           dict(service=7,  resale=7,   wp=6, wd=6, wc=6, wh=6, we=6),
    "Honda":         dict(service=7.5,resale=8,   wp=6, wd=6, wc=6, wh=7, we=7),
    "MG":            dict(service=6,  resale=5.5, wp=9, wd=9, wc=9, wh=9, we=10),
    "Skoda":         dict(service=6,  resale=6,   wp=7, wd=7, wc=7, wh=7, we=7),
    "Volkswagen":    dict(service=6,  resale=6,   wp=7, wd=7, wc=7, wh=7, we=7),
    "Renault":       dict(service=6,  resale=5,   wp=4, wd=4, wc=4, wh=5, we=8),
    "Nissan":        dict(service=5.5,resale=5,   wp=4, wd=4, wc=4, wh=5, we=8),
    "Jeep":          dict(service=5,  resale=6,   wp=7, wd=7, wc=7, wh=7, we=7),
    "BYD":           dict(service=4,  resale=4,   wp=7, wd=7, wc=7, wh=7, we=10),
    "Citroen":       dict(service=5,  resale=5,   wp=7, wd=7, wc=7, wh=7, we=8),
    "Volvo":         dict(service=5.5,resale=6.5, wp=8, wd=8, wc=8, wh=8, we=9),
    "BMW":           dict(service=6,  resale=7,   wp=7, wd=7, wc=7, wh=7, we=8),
    "Mercedes-Benz": dict(service=6,  resale=7,   wp=7, wd=7, wc=7, wh=7, we=8),
    "Audi":          dict(service=6,  resale=7,   wp=7, wd=7, wc=7, wh=7, we=8),
    "Lexus":         dict(service=5,  resale=7,   wp=7, wd=7, wc=7, wh=8, we=8),
    "Land Rover":    dict(service=4.5,resale=6,   wp=7, wd=7, wc=7, wh=7, we=8),
    "Porsche":       dict(service=5,  resale=7.5, wp=7, wd=7, wc=7, wh=7, we=8),
    "Isuzu":         dict(service=5.5,resale=7,   wp=6, wd=7, wc=6, wh=6, we=7),
    "Force":         dict(service=5,  resale=6,   wp=5, wd=5, wc=5, wh=5, we=7),
    "Mini":          dict(service=5.5,resale=6,   wp=7, wd=7, wc=7, wh=7, we=8),
}

# ─── Running cost ₹/100 km by fuel × segment ───────────────────────────────
RC = {
    "Petrol":  {"compact": 590, "mid": 660, "large": 820, "premium": 1050},
    "Diesel":  {"compact": 480, "mid": 555, "large": 690, "premium": 840},
    "CNG":     {"compact": 290, "mid": 320, "large": 380, "premium": 410},
    "Hybrid":  {"compact": 420, "mid": 450, "large": 530, "premium": 600},
    "Electric":{"compact": 100, "mid": 115, "large": 130, "premium": 150},
}

def rc(fuel, seg):
    return RC.get(fuel, RC["Petrol"])[seg]

def warranty(brand, fuel):
    b = BRANDS[brand]
    return {"Petrol": b["wp"], "Diesel": b["wd"], "CNG": b["wc"],
            "Hybrid": b["wh"], "Electric": b["we"]}.get(fuel, b["wp"])

def slug(make, model, trim, fuel):
    raw = f"{make}-{model}-{trim}-{fuel}".lower()
    return re.sub(r"[^a-z0-9]+", "-", raw).strip("-")

# ─── Model catalogue ────────────────────────────────────────────────────────
# Each entry: make, model, body_style, safety (NCAP→/10), boot_l,
#             gc_mm, comfort, segment, url, resale_override (optional)
# variants: list of (trim, fuel, seats, onroad_price, [range_km])

MODELS = [

    # ═══════════════════════════════════════════════════════════════════════
    # MARUTI SUZUKI
    # ═══════════════════════════════════════════════════════════════════════
    {"make":"Maruti Suzuki","model":"Alto K10","body_style":"Hatchback",
     "safety":5,"boot":214,"gc":160,"comfort":5.5,"segment":"compact",
     "url":"https://www.cardekho.com/maruti-suzuki/alto-k10",
     "variants":[
         ("STD MT","Petrol",5,365000),("LXI MT","Petrol",5,460000),
         ("VXI MT","Petrol",5,545000),("VXI+ AGS","Petrol",5,655000),
         ("VXI CNG MT","CNG",5,585000),
     ]},
    {"make":"Maruti Suzuki","model":"S-Presso","body_style":"Hatchback",
     "safety":5,"boot":240,"gc":180,"comfort":6,"segment":"compact",
     "url":"https://www.cardekho.com/maruti-suzuki/s-presso",
     "variants":[
         ("STD MT","Petrol",5,440000),("LXI MT","Petrol",5,520000),
         ("VXI MT","Petrol",5,610000),("VXI+ AGS","Petrol",5,760000),
         ("VXI CNG MT","CNG",5,635000),
     ]},
    {"make":"Maruti Suzuki","model":"Celerio","body_style":"Hatchback",
     "safety":5,"boot":235,"gc":165,"comfort":6,"segment":"compact",
     "url":"https://www.cardekho.com/maruti-suzuki/celerio",
     "variants":[
         ("LXI MT","Petrol",5,560000),("VXI MT","Petrol",5,635000),
         ("ZXI MT","Petrol",5,715000),("ZXI+ AMT","Petrol",5,820000),
         ("VXI CNG MT","CNG",5,700000),
     ]},
    {"make":"Maruti Suzuki","model":"WagonR","body_style":"Hatchback",
     "safety":5,"boot":341,"gc":170,"comfort":6,"segment":"compact",
     "url":"https://www.cardekho.com/maruti-suzuki/wagon-r",
     "variants":[
         ("LXI 1.0 MT","Petrol",5,580000),("VXI 1.2 MT","Petrol",5,690000),
         ("ZXI 1.2 MT","Petrol",5,760000),("ZXI+ 1.2 AGS","Petrol",5,860000),
         ("VXI CNG MT","CNG",5,745000),("ZXI CNG MT","CNG",5,815000),
     ]},
    {"make":"Maruti Suzuki","model":"Swift","body_style":"Hatchback",
     "safety":4,"boot":268,"gc":163,"comfort":7,"segment":"compact",
     "url":"https://www.cardekho.com/maruti-suzuki/swift",
     "variants":[
         ("LXI MT","Petrol",5,690000),("VXI MT","Petrol",5,795000),
         ("ZXI MT","Petrol",5,895000),("ZXI+ AMT","Petrol",5,1050000),
     ]},
    {"make":"Maruti Suzuki","model":"Baleno","body_style":"Hatchback",
     "safety":5,"boot":318,"gc":170,"comfort":7.5,"segment":"compact",
     "url":"https://www.cardekho.com/maruti-suzuki/baleno",
     "variants":[
         ("Sigma MT","Petrol",5,690000),("Delta MT","Petrol",5,780000),
         ("Zeta MT","Petrol",5,885000),("Alpha MT","Petrol",5,990000),
         ("Alpha AGS","Petrol",5,1065000),
     ]},
    {"make":"Maruti Suzuki","model":"Fronx","body_style":"Coupe SUV",
     "safety":5,"boot":308,"gc":190,"comfort":7.5,"segment":"compact",
     "url":"https://www.cardekho.com/maruti-suzuki/fronx",
     "variants":[
         ("Sigma 1.2 MT","Petrol",5,760000),("Delta 1.2 MT","Petrol",5,870000),
         ("Zeta 1.0 Turbo MT","Petrol",5,1000000),
         ("Alpha 1.0 Turbo AGS","Petrol",5,1200000),
     ]},
    {"make":"Maruti Suzuki","model":"Ignis","body_style":"Hatchback",
     "safety":5,"boot":260,"gc":180,"comfort":6.5,"segment":"compact",
     "url":"https://www.cardekho.com/maruti-suzuki/ignis",
     "variants":[
         ("Sigma MT","Petrol",5,590000),("Delta MT","Petrol",5,665000),
         ("Zeta MT","Petrol",5,760000),("Alpha AMT","Petrol",5,870000),
     ]},
    {"make":"Maruti Suzuki","model":"Dzire","body_style":"Sedan",
     "safety":5,"boot":378,"gc":163,"comfort":6.5,"segment":"compact",
     "url":"https://www.cardekho.com/maruti-suzuki/dzire",
     "variants":[
         ("LXI MT","Petrol",5,690000),("VXI MT","Petrol",5,790000),
         ("ZXI MT","Petrol",5,895000),("ZXI+ AMT","Petrol",5,1100000),
         ("VXI CNG MT","CNG",5,870000),("ZXI CNG MT","CNG",5,975000),
     ]},
    {"make":"Maruti Suzuki","model":"Ciaz","body_style":"Sedan",
     "safety":5,"boot":510,"gc":170,"comfort":7.5,"segment":"mid",
     "url":"https://www.cardekho.com/maruti-suzuki/ciaz",
     "variants":[
         ("Sigma MT","Petrol",5,920000),("Delta MT","Petrol",5,1025000),
         ("Zeta MT","Petrol",5,1130000),("Alpha AT","Petrol",5,1280000),
     ]},
    {"make":"Maruti Suzuki","model":"Brezza","body_style":"SUV",
     "safety":5,"boot":328,"gc":198,"comfort":7.5,"segment":"compact",
     "url":"https://www.cardekho.com/maruti-suzuki/brezza",
     "variants":[
         ("LXI MT","Petrol",5,870000),("VXI MT","Petrol",5,1005000),
         ("ZXI MT","Petrol",5,1180000),("ZXI+ AT","Petrol",5,1500000),
         ("ZXI+ CNG MT","CNG",5,1255000),
     ]},
    {"make":"Maruti Suzuki","model":"Grand Vitara","body_style":"SUV",
     "safety":5,"boot":373,"gc":210,"comfort":8.5,"segment":"mid",
     "url":"https://www.cardekho.com/maruti-suzuki/grand-vitara",
     "variants":[
         ("Sigma MT","Petrol",5,1050000),("Delta MT","Petrol",5,1200000),
         ("Zeta AT","Petrol",5,1385000),
         ("Zeta+ Hybrid AT","Hybrid",5,1900000),
         ("Alpha Hybrid AT","Hybrid",5,2100000),
     ]},
    {"make":"Maruti Suzuki","model":"Ertiga","body_style":"MPV",
     "safety":5,"boot":209,"gc":180,"comfort":7,"segment":"compact",
     "url":"https://www.cardekho.com/maruti-suzuki/ertiga",
     "variants":[
         ("LXI MT","Petrol",7,870000),("VXI MT","Petrol",7,990000),
         ("ZXI MT","Petrol",7,1105000),("ZXI+ AT","Petrol",7,1255000),
         ("VXI CNG MT","CNG",7,1055000),("ZXI+ CNG MT","CNG",7,1215000),
     ]},
    {"make":"Maruti Suzuki","model":"XL6","body_style":"MPV",
     "safety":5,"boot":209,"gc":180,"comfort":7.5,"segment":"mid",
     "url":"https://www.cardekho.com/maruti-suzuki/xl6",
     "variants":[
         ("Zeta MT","Petrol",6,1185000),("Alpha AT","Petrol",6,1355000),
         ("Zeta CNG MT","CNG",6,1305000),("Alpha CNG MT","CNG",6,1435000),
     ]},
    {"make":"Maruti Suzuki","model":"Jimny","body_style":"SUV",
     "safety":5,"boot":85,"gc":210,"comfort":6.5,"segment":"compact",
     "url":"https://www.cardekho.com/maruti-suzuki/jimny",
     "variants":[
         ("Zeta MT","Petrol",4,1255000),("Alpha MT","Petrol",4,1505000),
         ("Alpha AT","Petrol",4,1655000),
     ]},
    {"make":"Maruti Suzuki","model":"Invicto","body_style":"MPV",
     "safety":5,"boot":232,"gc":185,"comfort":9,"segment":"mid",
     "url":"https://www.cardekho.com/maruti-suzuki/invicto",
     "variants":[
         ("Zeta Hybrid AT","Hybrid",7,2510000),
         ("Alpha Hybrid AT","Hybrid",7,2860000),
     ]},

    # ═══════════════════════════════════════════════════════════════════════
    # HYUNDAI
    # ═══════════════════════════════════════════════════════════════════════
    {"make":"Hyundai","model":"Grand i10 Nios","body_style":"Hatchback",
     "safety":6,"boot":260,"gc":165,"comfort":7,"segment":"compact",
     "url":"https://www.cardekho.com/hyundai/grand-i10-nios",
     "variants":[
         ("ERA MT","Petrol",5,580000),("Magna MT","Petrol",5,690000),
         ("Sportz MT","Petrol",5,795000),("Sportz AMT","Petrol",5,870000),
         ("Magna CNG MT","CNG",5,765000),("Sportz CNG MT","CNG",5,855000),
     ]},
    {"make":"Hyundai","model":"Exter","body_style":"SUV",
     "safety":5,"boot":391,"gc":185,"comfort":7,"segment":"compact",
     "url":"https://www.cardekho.com/hyundai/exter",
     "variants":[
         ("EX MT","Petrol",5,610000),("S MT","Petrol",5,710000),
         ("SX MT","Petrol",5,815000),("SX(O) AMT","Petrol",5,1005000),
         ("S CNG MT","CNG",5,785000),("SX CNG MT","CNG",5,875000),
     ]},
    {"make":"Hyundai","model":"i20","body_style":"Hatchback",
     "safety":5,"boot":311,"gc":165,"comfort":8,"segment":"compact",
     "url":"https://www.cardekho.com/hyundai/i20",
     "variants":[
         ("Era 1.2 MT","Petrol",5,715000),("Magna 1.2 MT","Petrol",5,825000),
         ("Sportz 1.2 MT","Petrol",5,945000),
         ("Asta 1.0T MT","Petrol",5,1105000),
         ("Asta(O) 1.0T DCT","Petrol",5,1285000),
         ("Magna CNG MT","CNG",5,955000),
     ]},
    {"make":"Hyundai","model":"Aura","body_style":"Sedan",
     "safety":5,"boot":402,"gc":170,"comfort":6.5,"segment":"compact",
     "url":"https://www.cardekho.com/hyundai/aura",
     "variants":[
         ("EX MT","Petrol",5,640000),("S MT","Petrol",5,745000),
         ("SX MT","Petrol",5,870000),("SX+ AMT","Petrol",5,985000),
         ("S CNG MT","CNG",5,815000),("SX+ CNG MT","CNG",5,1065000),
     ]},
    {"make":"Hyundai","model":"Venue","body_style":"SUV",
     "safety":5,"boot":350,"gc":195,"comfort":7.5,"segment":"compact",
     "url":"https://www.cardekho.com/hyundai/venue",
     "variants":[
         ("E 1.2 MT","Petrol",5,795000),("S 1.2 MT","Petrol",5,920000),
         ("S 1.5 Diesel MT","Diesel",5,1055000),
         ("SX 1.0T MT","Petrol",5,1135000),
         ("SX(O) 1.0T DCT","Petrol",5,1500000),
         ("SX CNG MT","CNG",5,1055000),
     ]},
    {"make":"Hyundai","model":"Creta","body_style":"SUV",
     "safety":5,"boot":433,"gc":190,"comfort":8.5,"segment":"mid",
     "url":"https://www.cardekho.com/hyundai/creta",
     "variants":[
         ("E 1.5 Petrol MT","Petrol",5,1105000),
         ("EX 1.5 Petrol MT","Petrol",5,1255000),
         ("S 1.5 Diesel MT","Diesel",5,1355000),
         ("S+ 1.5 Diesel AT","Diesel",5,1605000),
         ("SX 1.5 Diesel AT","Diesel",5,1855000),
         ("SX(O) 1.5 Diesel AT","Diesel",5,2100000),
         ("SX(O) 1.5T Petrol AT","Petrol",5,2005000),
     ]},
    {"make":"Hyundai","model":"Creta Electric","body_style":"SUV",
     "safety":5,"boot":433,"gc":190,"comfort":9,"segment":"mid",
     "url":"https://www.cardekho.com/hyundai/creta-electric",
     "variants":[
         ("Smart 42 kWh","Electric",5,1800000,390),
         ("Smart+ 51.4 kWh","Electric",5,1990000,473),
         ("Excellence 51.4 kWh","Electric",5,2300000,473),
     ]},
    {"make":"Hyundai","model":"Verna","body_style":"Sedan",
     "safety":5,"boot":528,"gc":165,"comfort":8.5,"segment":"mid",
     "url":"https://www.cardekho.com/hyundai/verna",
     "variants":[
         ("EX 1.5 MT","Petrol",5,1105000),("S 1.5 MT","Petrol",5,1255000),
         ("S+ 1.5 MT","Petrol",5,1385000),
         ("SX 1.5T DCT","Petrol",5,1755000),
         ("SX(O) 1.5T DCT","Petrol",5,1955000),
     ]},
    {"make":"Hyundai","model":"Alcazar","body_style":"SUV",
     "safety":5,"boot":180,"gc":200,"comfort":8.5,"segment":"mid",
     "url":"https://www.cardekho.com/hyundai/alcazar",
     "variants":[
         ("Prestige 1.5 Diesel MT 7-str","Diesel",7,1705000),
         ("Prestige 1.5 Diesel AT 7-str","Diesel",7,1905000),
         ("Platinum 1.5 Diesel AT 6-str","Diesel",6,2105000),
         ("Signature 1.5 Diesel AT 6-str","Diesel",6,2410000),
     ]},
    {"make":"Hyundai","model":"Tucson","body_style":"SUV",
     "safety":5,"boot":540,"gc":182,"comfort":9,"segment":"large",
     "url":"https://www.cardekho.com/hyundai/tucson",
     "variants":[
         ("Smart 2.0 Petrol AT","Petrol",5,2800000),
         ("Platinum 2.0 Diesel AT","Diesel",5,3600000),
     ]},
    {"make":"Hyundai","model":"Ioniq 5","body_style":"SUV",
     "safety":5,"boot":527,"gc":160,"comfort":9.5,"segment":"large",
     "url":"https://www.cardekho.com/hyundai/ioniq-5",
     "variants":[
         ("RWD Standard Range","Electric",5,4600000,385),
         ("RWD Long Range","Electric",5,5000000,481),
     ]},

    # ═══════════════════════════════════════════════════════════════════════
    # TATA
    # ═══════════════════════════════════════════════════════════════════════
    {"make":"Tata","model":"Tiago","body_style":"Hatchback",
     "safety":8,"boot":242,"gc":170,"comfort":7.5,"segment":"compact",
     "url":"https://www.cardekho.com/tata/tiago",
     "variants":[
         ("XE MT","Petrol",5,530000),("XM MT","Petrol",5,620000),
         ("XT MT","Petrol",5,710000),("XZ MT","Petrol",5,815000),
         ("XZ+ MT","Petrol",5,885000),("XZ+ AMT","Petrol",5,965000),
         ("XZ+ CNG MT","CNG",5,955000),
     ]},
    {"make":"Tata","model":"Tigor","body_style":"Sedan",
     "safety":8,"boot":316,"gc":165,"comfort":7,"segment":"compact",
     "url":"https://www.cardekho.com/tata/tigor",
     "variants":[
         ("XE MT","Petrol",5,600000),("XM MT","Petrol",5,680000),
         ("XT MT","Petrol",5,760000),("XZ+ MT","Petrol",5,870000),
         ("XZ+ AMT","Petrol",5,955000),("XZ CNG MT","CNG",5,850000),
     ]},
    {"make":"Tata","model":"Altroz","body_style":"Hatchback",
     "safety":8,"boot":345,"gc":165,"comfort":8,"segment":"compact",
     "url":"https://www.cardekho.com/tata/altroz",
     "variants":[
         ("XE 1.2 MT","Petrol",5,635000),("XM 1.2 MT","Petrol",5,735000),
         ("XT 1.2 MT","Petrol",5,820000),("XZ 1.2 MT","Petrol",5,920000),
         ("XZ+ MT","Petrol",5,1025000),("XZ+ Dark Edition","Petrol",5,1150000),
         ("XZ+ 1.5 Diesel MT","Diesel",5,1055000),
         ("XT CNG MT","CNG",5,870000),
     ]},
    {"make":"Tata","model":"Punch","body_style":"SUV",
     "safety":10,"boot":366,"gc":190,"comfort":8,"segment":"compact",
     "url":"https://www.cardekho.com/tata/punch",
     "variants":[
         ("Pure MT","Petrol",5,600000),("Adventure MT","Petrol",5,700000),
         ("Accomplished MT","Petrol",5,820000),
         ("Creative+ MT","Petrol",5,980000),
         ("Creative+ S MT","Petrol",5,1100000),
         ("Creative AMT","Petrol",5,870000),
         ("Creative CNG MT","CNG",5,925000),
     ]},
    {"make":"Tata","model":"Punch EV","body_style":"SUV",
     "safety":10,"boot":366,"gc":190,"comfort":8,"segment":"compact",
     "url":"https://www.cardekho.com/tata/punch-ev",
     "variants":[
         ("Smart 25 kWh","Electric",5,1005000,315),
         ("Smart+ 35 kWh","Electric",5,1200000,421),
         ("Adventure 35 kWh","Electric",5,1305000,421),
         ("Empowered+ LR","Electric",5,1600000,421),
     ]},
    {"make":"Tata","model":"Nexon","body_style":"SUV",
     "safety":10,"boot":350,"gc":209,"comfort":8,"segment":"compact",
     "url":"https://www.cardekho.com/tata/nexon",
     "variants":[
         ("Smart MT","Petrol",5,800000),("Pure MT","Petrol",5,920000),
         ("Adventure MT","Petrol",5,1105000),
         ("Fearless MT","Petrol",5,1305000),
         ("Creative+ S MT","Petrol",5,1600000),
         ("Adventure 1.5 Diesel MT","Diesel",5,1205000),
         ("Fearless+ 1.5 Diesel MT","Diesel",5,1505000),
     ]},
    {"make":"Tata","model":"Nexon EV","body_style":"SUV",
     "safety":10,"boot":350,"gc":209,"comfort":8,"segment":"compact",
     "url":"https://www.cardekho.com/tata/nexon-ev",
     "variants":[
         ("Creative 30 kWh","Electric",5,1400000,325),
         ("Fearless 45 kWh","Electric",5,1700000,465),
         ("Creative+ LR 45 kWh","Electric",5,2000000,465),
         ("Empowered+ 45 kWh","Electric",5,2200000,465),
     ]},
    {"make":"Tata","model":"Tigor EV","body_style":"Sedan",
     "safety":8,"boot":316,"gc":165,"comfort":7,"segment":"compact",
     "url":"https://www.cardekho.com/tata/tigor-ev",
     "variants":[
         ("XM","Electric",5,1200000,306),
         ("XZ+","Electric",5,1500000,306),
     ]},
    {"make":"Tata","model":"Harrier","body_style":"SUV",
     "safety":5,"boot":425,"gc":200,"comfort":8.5,"segment":"mid",
     "url":"https://www.cardekho.com/tata/harrier",
     "variants":[
         ("Smart MT","Diesel",5,1500000),("Pure MT","Diesel",5,1700000),
         ("Adventure MT","Diesel",5,1950000),
         ("Fearless AT","Diesel",5,2200000),
         ("Fearless+ AT","Diesel",5,2500000),
     ]},
    {"make":"Tata","model":"Safari","body_style":"SUV",
     "safety":10,"boot":447,"gc":200,"comfort":8.5,"segment":"mid",
     "url":"https://www.cardekho.com/tata/safari",
     "variants":[
         ("Smart 6-str","Diesel",6,1600000),
         ("Pure 6-str","Diesel",6,1850000),
         ("Adventure 7-str","Diesel",7,2050000),
         ("Fearless 7-str AT","Diesel",7,2305000),
         ("Adventure Edition 7-str","Diesel",7,2455000),
     ]},
    {"make":"Tata","model":"Curvv","body_style":"Coupe SUV",
     "safety":10,"boot":500,"gc":212,"comfort":8.5,"segment":"mid",
     "url":"https://www.cardekho.com/tata/curvv",
     "variants":[
         ("Smart 1.2 MT","Petrol",5,1005000),
         ("Pure 1.2 MT","Petrol",5,1155000),
         ("Creative+ S MT","Petrol",5,1600000),
         ("Accomplished+ 1.5 Diesel AT","Diesel",5,1850000),
     ]},
    {"make":"Tata","model":"Curvv EV","body_style":"Coupe SUV",
     "safety":10,"boot":500,"gc":212,"comfort":8.5,"segment":"mid",
     "url":"https://www.cardekho.com/tata/curvv-ev",
     "variants":[
         ("Creative 45 kWh","Electric",5,1700000,502),
         ("Empowered+ 55 kWh","Electric",5,2100000,585),
     ]},

    # ═══════════════════════════════════════════════════════════════════════
    # MAHINDRA
    # ═══════════════════════════════════════════════════════════════════════
    {"make":"Mahindra","model":"KUV100 NXT","body_style":"Hatchback",
     "safety":5,"boot":243,"gc":170,"comfort":6,"segment":"compact",
     "url":"https://www.cardekho.com/mahindra/kuv100-nxt",
     "variants":[
         ("K2+ Petrol MT","Petrol",5,600000),("K4+ Petrol MT","Petrol",5,700000),
         ("K6+ Petrol MT","Petrol",6,790000),
         ("K4+ Diesel MT","Diesel",5,745000),("K6+ Diesel MT","Diesel",6,845000),
     ]},
    {"make":"Mahindra","model":"Bolero","body_style":"SUV",
     "safety":5,"boot":400,"gc":190,"comfort":5.5,"segment":"compact",
     "url":"https://www.cardekho.com/mahindra/bolero",
     "variants":[
         ("B4 MT","Diesel",7,945000),("B6 MT","Diesel",7,1075000),
         ("B6(O) MT","Diesel",7,1185000),
     ]},
    {"make":"Mahindra","model":"Bolero Neo","body_style":"SUV",
     "safety":5,"boot":537,"gc":180,"comfort":6.5,"segment":"compact",
     "url":"https://www.cardekho.com/mahindra/bolero-neo",
     "variants":[
         ("N4 MT","Diesel",7,1005000),("N8 MT","Diesel",7,1155000),
         ("N10 MT","Diesel",7,1285000),("N10 Plus MT","Diesel",7,1405000),
     ]},
    {"make":"Mahindra","model":"XUV300","body_style":"SUV",
     "safety":8,"boot":257,"gc":180,"comfort":7.5,"segment":"compact",
     "url":"https://www.cardekho.com/mahindra/xuv300",
     "variants":[
         ("W4 Petrol MT","Petrol",5,820000),("W6 Petrol MT","Petrol",5,1005000),
         ("W8 Petrol MT","Petrol",5,1185000),
         ("W4 Diesel MT","Diesel",5,900000),("W6 Diesel MT","Diesel",5,1085000),
         ("W8 Option Diesel MT","Diesel",5,1400000),
     ]},
    {"make":"Mahindra","model":"XUV 3XO","body_style":"SUV",
     "safety":10,"boot":364,"gc":201,"comfort":8.5,"segment":"compact",
     "url":"https://www.cardekho.com/mahindra/xuv-3xo",
     "variants":[
         ("MX1 Petrol MT","Petrol",5,790000),("MX3 Petrol MT","Petrol",5,1005000),
         ("AX3 Petrol MT","Petrol",5,1205000),
         ("AX5 Petrol AT","Petrol",5,1505000),
         ("AX7 L Diesel AT","Diesel",5,1800000),
         ("MX1 Diesel MT","Diesel",5,870000),
         ("MX3 Diesel MT","Diesel",5,1055000),
     ]},
    {"make":"Mahindra","model":"Marazzo","body_style":"MPV",
     "safety":5,"boot":245,"gc":185,"comfort":7.5,"segment":"mid",
     "url":"https://www.cardekho.com/mahindra/marazzo",
     "variants":[
         ("M2 MT","Diesel",7,1205000),("M4 MT","Diesel",7,1405000),
         ("M6 MT","Diesel",7,1555000),("M8 MT","Diesel",8,1705000),
     ]},
    {"make":"Mahindra","model":"Scorpio Classic","body_style":"SUV",
     "safety":5,"boot":400,"gc":180,"comfort":6.5,"segment":"mid",
     "url":"https://www.cardekho.com/mahindra/scorpio-classic",
     "variants":[
         ("S MT","Diesel",7,1315000),("S11 MT","Diesel",9,1705000),
     ]},
    {"make":"Mahindra","model":"Scorpio-N","body_style":"SUV",
     "safety":9,"boot":290,"gc":200,"comfort":8,"segment":"mid",
     "url":"https://www.cardekho.com/mahindra/scorpio-n",
     "variants":[
         ("Z2 Petrol MT","Petrol",6,1365000),("Z4 Petrol MT","Petrol",6,1605000),
         ("Z6 Diesel MT","Diesel",6,1805000),("Z8 Diesel MT","Diesel",6,2005000),
         ("Z8 L Diesel AT 7-str","Diesel",7,2605000),
     ]},
    {"make":"Mahindra","model":"Thar","body_style":"SUV",
     "safety":5,"boot":155,"gc":226,"comfort":6,"segment":"compact",
     "url":"https://www.cardekho.com/mahindra/thar",
     "variants":[
         ("LX Petrol MT Hard Top","Petrol",4,1205000),
         ("LX Diesel MT Hard Top","Diesel",4,1355000),
         ("LX Diesel AT Hard Top","Diesel",4,1505000),
         ("LX Petrol MT Soft Top","Petrol",4,1155000),
     ]},
    {"make":"Mahindra","model":"Thar Roxx","body_style":"SUV",
     "safety":10,"boot":428,"gc":226,"comfort":8,"segment":"mid",
     "url":"https://www.cardekho.com/mahindra/thar-roxx",
     "variants":[
         ("MX1 Petrol MT RWD","Petrol",5,1255000),
         ("MX3 Diesel MT RWD","Diesel",5,1505000),
         ("MX5 Diesel MT 4WD","Diesel",5,1755000),
         ("AX7 L Diesel AT 4WD","Diesel",5,2205000),
     ]},
    {"make":"Mahindra","model":"XUV700","body_style":"SUV",
     "safety":10,"boot":480,"gc":200,"comfort":9,"segment":"large",
     "url":"https://www.cardekho.com/mahindra/xuv700",
     "variants":[
         ("MX Petrol MT 5-str","Petrol",5,1405000),
         ("AX3 Petrol MT 7-str","Petrol",7,1705000),
         ("AX5 Diesel MT 7-str","Diesel",7,2005000),
         ("AX7 Diesel AT 7-str","Diesel",7,2405000),
         ("AX7 L Diesel AT 7-str","Diesel",7,2755000),
     ]},
    {"make":"Mahindra","model":"Alturas G4","body_style":"SUV",
     "safety":5,"boot":218,"gc":210,"comfort":8.5,"segment":"large",
     "url":"https://www.cardekho.com/mahindra/alturas-g4",
     "variants":[
         ("2WD AT","Diesel",7,3105000),("4WD AT","Diesel",7,3405000),
     ]},

    # ═══════════════════════════════════════════════════════════════════════
    # TOYOTA
    # ═══════════════════════════════════════════════════════════════════════
    {"make":"Toyota","model":"Glanza","body_style":"Hatchback",
     "safety":5,"boot":318,"gc":170,"comfort":7.5,"segment":"compact",
     "url":"https://www.cardekho.com/toyota/glanza",
     "variants":[
         ("E MT","Petrol",5,750000),("S MT","Petrol",5,870000),
         ("G MT","Petrol",5,985000),("V AMT","Petrol",5,1105000),
     ]},
    {"make":"Toyota","model":"Urban Cruiser Hyryder","body_style":"SUV",
     "safety":5,"boot":373,"gc":210,"comfort":8,"segment":"mid",
     "url":"https://www.cardekho.com/toyota/urban-cruiser-hyryder",
     "variants":[
         ("E MT","Petrol",5,820000),("S MT","Petrol",5,1005000),
         ("G AT","Petrol",5,1255000),
         ("S Hybrid AT","Hybrid",5,1705000),
         ("G Hybrid AT","Hybrid",5,1905000),
         ("Alpha Hybrid AT","Hybrid",5,2005000),
     ]},
    {"make":"Toyota","model":"Innova Crysta","body_style":"MPV",
     "safety":5,"boot":300,"gc":178,"comfort":8.5,"segment":"large",
     "url":"https://www.cardekho.com/toyota/innova-crysta",
     "variants":[
         ("GX 7-str Petrol MT","Petrol",7,2005000),
         ("GX 7-str Diesel MT","Diesel",7,2205000),
         ("VX 7-str Diesel MT","Diesel",7,2505000),
         ("ZX 7-str Diesel AT","Diesel",7,3005000),
         ("GX CNG MT","CNG",7,2205000),
     ]},
    {"make":"Toyota","model":"Innova HyCross","body_style":"MPV",
     "safety":5,"boot":300,"gc":185,"comfort":9,"segment":"large",
     "url":"https://www.cardekho.com/toyota/innova-hycross",
     "variants":[
         ("G Petrol AT","Petrol",7,1985000),
         ("GX Petrol AT","Petrol",8,2105000),
         ("VX Hybrid AT","Hybrid",7,2705000),
         ("ZX Hybrid AT","Hybrid",7,3255000),
     ]},
    {"make":"Toyota","model":"Fortuner","body_style":"SUV",
     "safety":5,"boot":296,"gc":279,"comfort":9,"segment":"large",
     "url":"https://www.cardekho.com/toyota/fortuner",
     "variants":[
         ("4x2 Diesel MT","Diesel",7,3800000),
         ("4x2 Diesel AT","Diesel",7,4305000),
         ("4x4 Diesel MT","Diesel",7,4805000),
         ("Legender 4x2 AT","Diesel",7,5005000),
         ("Legender 4x4 AT","Diesel",7,5455000),
     ]},
    {"make":"Toyota","model":"Hilux","body_style":"Pick-up",
     "safety":5,"boot":1030,"gc":310,"comfort":7.5,"segment":"large",
     "url":"https://www.cardekho.com/toyota/hilux",
     "variants":[
         ("Low MT","Diesel",5,3105000),("High AT","Diesel",5,3705000),
     ]},
    {"make":"Toyota","model":"Camry","body_style":"Sedan",
     "safety":5,"boot":524,"gc":155,"comfort":9.5,"segment":"premium",
     "url":"https://www.cardekho.com/toyota/camry",
     "variants":[("Hybrid AT","Hybrid",5,4805000)]},
    {"make":"Toyota","model":"Vellfire","body_style":"MPV",
     "safety":5,"boot":150,"gc":155,"comfort":10,"segment":"premium",
     "url":"https://www.cardekho.com/toyota/vellfire",
     "variants":[("Hybrid AT","Hybrid",7,12805000)]},

    # ═══════════════════════════════════════════════════════════════════════
    # KIA
    # ═══════════════════════════════════════════════════════════════════════
    {"make":"Kia","model":"Sonet","body_style":"SUV",
     "safety":5,"boot":392,"gc":211,"comfort":7.5,"segment":"compact",
     "url":"https://www.cardekho.com/kia/sonet",
     "variants":[
         ("HTE 1.2 Petrol MT","Petrol",5,790000),
         ("HTK 1.2 Petrol MT","Petrol",5,920000),
         ("HTK+ 1.0T Petrol IMT","Petrol",5,1105000),
         ("HTX 1.5 Diesel MT","Diesel",5,1155000),
         ("HTX+ 1.5 Diesel MT","Diesel",5,1355000),
         ("GTX+ 1.0T DCT","Petrol",5,1605000),
         ("HTX CNG MT","CNG",5,1155000),
     ]},
    {"make":"Kia","model":"Seltos","body_style":"SUV",
     "safety":5,"boot":433,"gc":190,"comfort":8.5,"segment":"mid",
     "url":"https://www.cardekho.com/kia/seltos",
     "variants":[
         ("HTE 1.5 Petrol MT","Petrol",5,1055000),
         ("HTK 1.5 Petrol MT","Petrol",5,1205000),
         ("HTX 1.5 Diesel MT","Diesel",5,1505000),
         ("HTX+ 1.5 Diesel AT","Diesel",5,1855000),
         ("X-Line 1.5 Diesel AT","Diesel",5,2255000),
         ("GTX+ 1.5T DCT","Petrol",5,2005000),
     ]},
    {"make":"Kia","model":"Carens","body_style":"MPV",
     "safety":5,"boot":216,"gc":195,"comfort":8,"segment":"mid",
     "url":"https://www.cardekho.com/kia/carens",
     "variants":[
         ("Premium 1.5 Petrol MT","Petrol",7,1055000),
         ("Prestige 1.5 Diesel MT","Diesel",7,1305000),
         ("Prestige+ 1.5 Diesel AT","Diesel",6,1605000),
         ("Luxury 1.5 Diesel AT 6-str","Diesel",6,1920000),
         ("Premium CNG MT","CNG",7,1255000),
     ]},
    {"make":"Kia","model":"EV6","body_style":"Crossover",
     "safety":5,"boot":520,"gc":160,"comfort":9.5,"segment":"premium",
     "url":"https://www.cardekho.com/kia/ev6",
     "variants":[
         ("GT Line RWD","Electric",5,5505000,528),
         ("GT Line AWD","Electric",5,6505000,506),
     ]},

    # ═══════════════════════════════════════════════════════════════════════
    # HONDA
    # ═══════════════════════════════════════════════════════════════════════
    {"make":"Honda","model":"Amaze","body_style":"Sedan",
     "safety":5,"boot":420,"gc":170,"comfort":7,"segment":"compact",
     "url":"https://www.cardekho.com/honda/amaze",
     "variants":[
         ("E MT","Petrol",5,755000),("S MT","Petrol",5,870000),
         ("VX MT","Petrol",5,1005000),("ZX CVT","Petrol",5,1150000),
         ("S Diesel MT","Diesel",5,920000),("VX Diesel MT","Diesel",5,1055000),
     ]},
    {"make":"Honda","model":"City","body_style":"Sedan",
     "safety":5,"boot":506,"gc":165,"comfort":8,"segment":"mid",
     "url":"https://www.cardekho.com/honda/city",
     "variants":[
         ("V MT","Petrol",5,1205000),("VX MT","Petrol",5,1385000),
         ("ZX CVT","Petrol",5,1705000),("V CNG MT","CNG",5,1305000),
     ]},
    {"make":"Honda","model":"City e:HEV","body_style":"Sedan",
     "safety":5,"boot":506,"gc":165,"comfort":8.5,"segment":"mid",
     "url":"https://www.cardekho.com/honda/city-hybrid",
     "variants":[
         ("V Hybrid AT","Hybrid",5,2005000),("ZX Hybrid AT","Hybrid",5,2205000),
     ]},
    {"make":"Honda","model":"Elevate","body_style":"SUV",
     "safety":5,"boot":458,"gc":220,"comfort":8.5,"segment":"mid",
     "url":"https://www.cardekho.com/honda/elevate",
     "variants":[
         ("SV MT","Petrol",5,1105000),("V MT","Petrol",5,1205000),
         ("VX MT","Petrol",5,1485000),("ZX CVT","Petrol",5,2005000),
     ]},

    # ═══════════════════════════════════════════════════════════════════════
    # MG
    # ═══════════════════════════════════════════════════════════════════════
    {"make":"MG","model":"Hector","body_style":"SUV",
     "safety":5,"boot":587,"gc":196,"comfort":8,"segment":"mid",
     "url":"https://www.cardekho.com/mg/hector",
     "variants":[
         ("Style Petrol MT 5-str","Petrol",5,1385000),
         ("Select Petrol CVT 5-str","Petrol",5,1605000),
         ("Smart Diesel MT 5-str","Diesel",5,1555000),
         ("Sharp Pro Diesel MT 5-str","Diesel",5,2005000),
         ("Sharp Pro Diesel MT 7-str","Diesel",7,2205000),
     ]},
    {"make":"MG","model":"Hector Plus","body_style":"SUV",
     "safety":5,"boot":587,"gc":196,"comfort":8,"segment":"mid",
     "url":"https://www.cardekho.com/mg/hector-plus",
     "variants":[
         ("Select Petrol CVT 6-str","Petrol",6,1805000),
         ("Sharp Pro Diesel MT 6-str","Diesel",6,2205000),
         ("Savvy Plus Diesel AT 6-str","Diesel",6,2505000),
     ]},
    {"make":"MG","model":"Astor","body_style":"SUV",
     "safety":5,"boot":448,"gc":177,"comfort":8,"segment":"mid",
     "url":"https://www.cardekho.com/mg/astor",
     "variants":[
         ("Style 1.5 MT","Petrol",5,1005000),
         ("Super 1.5 MT","Petrol",5,1205000),
         ("Smart 1.5 CVT","Petrol",5,1405000),
         ("Savvy 1.3T AT","Petrol",5,1705000),
     ]},
    {"make":"MG","model":"Gloster","body_style":"SUV",
     "safety":5,"boot":258,"gc":210,"comfort":9,"segment":"large",
     "url":"https://www.cardekho.com/mg/gloster",
     "variants":[
         ("Super 6-str 2WD MT","Diesel",6,3205000),
         ("Sharp 6-str 2WD AT","Diesel",6,3605000),
         ("Savvy 6-str AWD AT","Diesel",6,4205000),
     ]},
    {"make":"MG","model":"ZS EV","body_style":"SUV",
     "safety":5,"boot":448,"gc":177,"comfort":8.5,"segment":"mid",
     "url":"https://www.cardekho.com/mg/zs-ev",
     "variants":[
         ("Excite 44.5 kWh","Electric",5,1905000,461),
         ("Exclusive Pro 50.3 kWh","Electric",5,2505000,461),
     ]},
    {"make":"MG","model":"Comet EV","body_style":"Hatchback",
     "safety":5,"boot":63,"gc":155,"comfort":6,"segment":"compact",
     "url":"https://www.cardekho.com/mg/comet-ev",
     "variants":[
         ("Excite 17.3 kWh","Electric",4,700000,230),
         ("Exclusive 17.3 kWh","Electric",4,755000,230),
         ("Pace 17.3 kWh","Electric",4,805000,230),
     ]},
    {"make":"MG","model":"Windsor EV","body_style":"MPV",
     "safety":5,"boot":579,"gc":170,"comfort":9,"segment":"mid",
     "url":"https://www.cardekho.com/mg/windsor-ev",
     "variants":[
         ("Excite 38 kWh","Electric",5,1405000,331),
         ("Exclusive 38 kWh","Electric",5,1805000,331),
         ("Essence 38 kWh","Electric",5,2205000,331),
     ]},

    # ═══════════════════════════════════════════════════════════════════════
    # SKODA
    # ═══════════════════════════════════════════════════════════════════════
    {"make":"Skoda","model":"Kushaq","body_style":"SUV",
     "safety":5,"boot":385,"gc":188,"comfort":8,"segment":"mid",
     "url":"https://www.cardekho.com/skoda/kushaq",
     "variants":[
         ("Active 1.0 MT","Petrol",5,1205000),
         ("Ambition 1.0 MT","Petrol",5,1405000),
         ("Style 1.0 AT","Petrol",5,1605000),
         ("Monte Carlo 1.5 AT","Petrol",5,2005000),
     ]},
    {"make":"Skoda","model":"Slavia","body_style":"Sedan",
     "safety":5,"boot":521,"gc":179,"comfort":8.5,"segment":"mid",
     "url":"https://www.cardekho.com/skoda/slavia",
     "variants":[
         ("Active 1.0 MT","Petrol",5,1205000),
         ("Ambition 1.0 MT","Petrol",5,1405000),
         ("Style 1.0 AT","Petrol",5,1605000),
         ("Style 1.5 AT","Petrol",5,1855000),
     ]},
    {"make":"Skoda","model":"Octavia","body_style":"Sedan",
     "safety":5,"boot":600,"gc":155,"comfort":9,"segment":"large",
     "url":"https://www.cardekho.com/skoda/octavia",
     "variants":[
         ("Style 2.0 TSI AT","Petrol",5,3605000),
         ("L&K 2.0 TSI AT","Petrol",5,4005000),
     ]},
    {"make":"Skoda","model":"Superb","body_style":"Sedan",
     "safety":5,"boot":625,"gc":155,"comfort":9.5,"segment":"premium",
     "url":"https://www.cardekho.com/skoda/superb",
     "variants":[("L&K 2.0 TSI AT","Petrol",5,5405000)]},
    {"make":"Skoda","model":"Kodiaq","body_style":"SUV",
     "safety":5,"boot":630,"gc":188,"comfort":9,"segment":"large",
     "url":"https://www.cardekho.com/skoda/kodiaq",
     "variants":[("Style 2.0 TSI AT","Petrol",7,4805000)]},

    # ═══════════════════════════════════════════════════════════════════════
    # VOLKSWAGEN
    # ═══════════════════════════════════════════════════════════════════════
    {"make":"Volkswagen","model":"Taigun","body_style":"SUV",
     "safety":5,"boot":385,"gc":188,"comfort":8,"segment":"mid",
     "url":"https://www.cardekho.com/volkswagen/taigun",
     "variants":[
         ("Comfortline 1.0 MT","Petrol",5,1205000),
         ("Highline 1.0 AT","Petrol",5,1505000),
         ("Topline 1.5 AT","Petrol",5,2005000),
         ("GT Plus 1.5 DSG","Petrol",5,2205000),
     ]},
    {"make":"Volkswagen","model":"Virtus","body_style":"Sedan",
     "safety":5,"boot":521,"gc":179,"comfort":8.5,"segment":"mid",
     "url":"https://www.cardekho.com/volkswagen/virtus",
     "variants":[
         ("Comfortline 1.0 MT","Petrol",5,1205000),
         ("Highline 1.0 AT","Petrol",5,1505000),
         ("Topline 1.5 AT","Petrol",5,1865000),
         ("GT Plus 1.5 DSG","Petrol",5,2105000),
     ]},
    {"make":"Volkswagen","model":"Tiguan","body_style":"SUV",
     "safety":5,"boot":615,"gc":190,"comfort":9,"segment":"large",
     "url":"https://www.cardekho.com/volkswagen/tiguan",
     "variants":[
         ("Comfortline 2.0 TSI AT","Petrol",5,3905000),
         ("Elegance 2.0 TSI AT","Petrol",5,4605000),
     ]},

    # ═══════════════════════════════════════════════════════════════════════
    # RENAULT
    # ═══════════════════════════════════════════════════════════════════════
    {"make":"Renault","model":"Kwid","body_style":"Hatchback",
     "safety":5,"boot":279,"gc":180,"comfort":5.5,"segment":"compact",
     "url":"https://www.cardekho.com/renault/kwid",
     "variants":[
         ("STD 0.8 MT","Petrol",5,450000),("RXE 1.0 MT","Petrol",5,580000),
         ("RXL 1.0 MT","Petrol",5,645000),("RXT 1.0 AMT","Petrol",5,755000),
         ("Climber 1.0 AMT","Petrol",5,825000),
     ]},
    {"make":"Renault","model":"Kiger","body_style":"SUV",
     "safety":5,"boot":405,"gc":205,"comfort":7,"segment":"compact",
     "url":"https://www.cardekho.com/renault/kiger",
     "variants":[
         ("RXE MT","Petrol",5,600000),("RXL MT","Petrol",5,755000),
         ("RXT Turbo MT","Petrol",5,955000),
         ("RXZ Turbo CVT","Petrol",5,1205000),
     ]},
    {"make":"Renault","model":"Triber","body_style":"MPV",
     "safety":5,"boot":84,"gc":182,"comfort":6.5,"segment":"compact",
     "url":"https://www.cardekho.com/renault/triber",
     "variants":[
         ("RXE MT","Petrol",7,635000),("RXL MT","Petrol",7,745000),
         ("RXT AMT","Petrol",7,875000),("RXZ MT","Petrol",7,925000),
     ]},

    # ═══════════════════════════════════════════════════════════════════════
    # NISSAN
    # ═══════════════════════════════════════════════════════════════════════
    {"make":"Nissan","model":"Magnite","body_style":"SUV",
     "safety":5,"boot":336,"gc":205,"comfort":7,"segment":"compact",
     "url":"https://www.cardekho.com/nissan/magnite",
     "variants":[
         ("XE MT","Petrol",5,600000),("XL MT","Petrol",5,715000),
         ("XV MT","Petrol",5,835000),
         ("XV Turbo CVT","Petrol",5,1215000),
         ("XV Premium Turbo CVT","Petrol",5,1385000),
     ]},

    # ═══════════════════════════════════════════════════════════════════════
    # JEEP
    # ═══════════════════════════════════════════════════════════════════════
    {"make":"Jeep","model":"Compass","body_style":"SUV",
     "safety":5,"boot":438,"gc":200,"comfort":8.5,"segment":"large",
     "url":"https://www.cardekho.com/jeep/compass",
     "variants":[
         ("Sport 1.4 Petrol MT","Petrol",5,2105000),
         ("Sport+ 1.4 Petrol AT","Petrol",5,2405000),
         ("Limited 2.0 Diesel AT","Diesel",5,2905000),
         ("Model S 2.0 Diesel AT","Diesel",5,3205000),
     ]},
    {"make":"Jeep","model":"Meridian","body_style":"SUV",
     "safety":5,"boot":215,"gc":198,"comfort":8.5,"segment":"large",
     "url":"https://www.cardekho.com/jeep/meridian",
     "variants":[
         ("Longitude 2.0 Diesel AT","Diesel",7,2905000),
         ("Limited 2.0 Diesel AT","Diesel",7,3305000),
         ("Limited X 4x4 AT","Diesel",7,3855000),
     ]},
    {"make":"Jeep","model":"Wrangler","body_style":"SUV",
     "safety":5,"boot":142,"gc":253,"comfort":7,"segment":"premium",
     "url":"https://www.cardekho.com/jeep/wrangler",
     "variants":[("Unlimited 4x4 Petrol AT","Petrol",5,6505000)]},

    # ═══════════════════════════════════════════════════════════════════════
    # BYD
    # ═══════════════════════════════════════════════════════════════════════
    {"make":"BYD","model":"Atto 3","body_style":"SUV",
     "safety":5,"boot":440,"gc":175,"comfort":9,"segment":"mid",
     "url":"https://www.cardekho.com/byd/atto-3",
     "variants":[
         ("Standard 49.9 kWh","Electric",5,3005000,345),
         ("Premium 60.5 kWh","Electric",5,3505000,521),
     ]},
    {"make":"BYD","model":"Seal","body_style":"Sedan",
     "safety":5,"boot":400,"gc":150,"comfort":9.5,"segment":"large",
     "url":"https://www.cardekho.com/byd/seal",
     "variants":[
         ("Dynamic 82.5 kWh","Electric",5,4105000,650),
         ("Premium AWD","Electric",5,5305000,580),
     ]},
    {"make":"BYD","model":"eMax 7","body_style":"MPV",
     "safety":5,"boot":180,"gc":160,"comfort":9,"segment":"large",
     "url":"https://www.cardekho.com/byd/emax-7",
     "variants":[
         ("Standard 55.4 kWh","Electric",7,2660000,420),
         ("Premium 71.8 kWh","Electric",7,3205000,530),
     ]},

    # ═══════════════════════════════════════════════════════════════════════
    # CITROEN
    # ═══════════════════════════════════════════════════════════════════════
    {"make":"Citroen","model":"C3","body_style":"Hatchback",
     "safety":5,"boot":316,"gc":170,"comfort":7,"segment":"compact",
     "url":"https://www.cardekho.com/citroen/c3",
     "variants":[
         ("Live MT","Petrol",5,600000),("Feel MT","Petrol",5,720000),
         ("Shine MT","Petrol",5,870000),("Shine Turbo MT","Petrol",5,1005000),
     ]},
    {"make":"Citroen","model":"C3 Aircross","body_style":"SUV",
     "safety":5,"boot":390,"gc":180,"comfort":7.5,"segment":"compact",
     "url":"https://www.cardekho.com/citroen/c3-aircross",
     "variants":[
         ("Live 1.2 MT 5-str","Petrol",5,1005000),
         ("Feel 1.2 MT 7-str","Petrol",7,1155000),
         ("Shine Turbo AT 7-str","Petrol",7,1405000),
     ]},
    {"make":"Citroen","model":"eC3","body_style":"Hatchback",
     "safety":5,"boot":316,"gc":170,"comfort":7,"segment":"compact",
     "url":"https://www.cardekho.com/citroen/ec3",
     "variants":[
         ("Feel 29 kWh","Electric",5,1205000,320),
         ("Shine 29 kWh","Electric",5,1505000,320),
     ]},
    {"make":"Citroen","model":"Basalt","body_style":"Coupe SUV",
     "safety":5,"boot":470,"gc":180,"comfort":8,"segment":"mid",
     "url":"https://www.cardekho.com/citroen/basalt",
     "variants":[
         ("Feel 1.2 MT","Petrol",5,1005000),("Feel+ 1.2 AT","Petrol",5,1255000),
         ("Shine 1.2T MT","Petrol",5,1205000),("Shine 1.2T AT","Petrol",5,1485000),
     ]},

    # ═══════════════════════════════════════════════════════════════════════
    # VOLVO
    # ═══════════════════════════════════════════════════════════════════════
    {"make":"Volvo","model":"XC40","body_style":"SUV",
     "safety":5,"boot":460,"gc":193,"comfort":9,"segment":"premium",
     "url":"https://www.cardekho.com/volvo/xc40",
     "variants":[
         ("B4 Petrol AT","Petrol",5,4605000),
         ("Recharge Pure Electric","Electric",5,5705000,418),
     ]},
    {"make":"Volvo","model":"XC60","body_style":"SUV",
     "safety":5,"boot":505,"gc":216,"comfort":9.5,"segment":"premium",
     "url":"https://www.cardekho.com/volvo/xc60",
     "variants":[
         ("B5 AWD AT","Petrol",5,6905000),
         ("Recharge AT","Hybrid",5,7905000),
     ]},
    {"make":"Volvo","model":"XC90","body_style":"SUV",
     "safety":5,"boot":302,"gc":230,"comfort":10,"segment":"premium",
     "url":"https://www.cardekho.com/volvo/xc90",
     "variants":[
         ("B6 AWD AT","Petrol",7,10005000),
         ("Recharge AWD AT","Hybrid",7,11005000),
     ]},
    {"make":"Volvo","model":"S90","body_style":"Sedan",
     "safety":5,"boot":500,"gc":155,"comfort":9.5,"segment":"premium",
     "url":"https://www.cardekho.com/volvo/s90",
     "variants":[("B6 AWD AT","Petrol",5,9405000)]},
    {"make":"Volvo","model":"C40 Recharge","body_style":"Coupe SUV",
     "safety":5,"boot":413,"gc":175,"comfort":9,"segment":"premium",
     "url":"https://www.cardekho.com/volvo/c40-recharge",
     "variants":[
         ("Core RWD","Electric",5,5705000,530),
         ("Ultimate AWD","Electric",5,6505000,480),
     ]},

    # ═══════════════════════════════════════════════════════════════════════
    # BMW
    # ═══════════════════════════════════════════════════════════════════════
    {"make":"BMW","model":"2 Series Gran Coupe","body_style":"Sedan",
     "safety":5,"boot":430,"gc":148,"comfort":8.5,"segment":"premium",
     "url":"https://www.cardekho.com/bmw/2-series-gran-coupe",
     "variants":[
         ("220i Sport Line AT","Petrol",5,4605000),
         ("220d M Sport AT","Diesel",5,5005000),
     ]},
    {"make":"BMW","model":"3 Series","body_style":"Sedan",
     "safety":5,"boot":480,"gc":150,"comfort":9,"segment":"premium",
     "url":"https://www.cardekho.com/bmw/3-series",
     "variants":[
         ("320Li Luxury Line AT","Petrol",5,6305000),
         ("330i M Sport AT","Petrol",5,7205000),
         ("320d M Sport AT","Diesel",5,6905000),
     ]},
    {"make":"BMW","model":"5 Series","body_style":"Sedan",
     "safety":5,"boot":520,"gc":155,"comfort":9.5,"segment":"premium",
     "url":"https://www.cardekho.com/bmw/5-series",
     "variants":[
         ("530i Luxury Line AT","Petrol",5,7705000),
         ("530d M Sport AT","Diesel",5,8305000),
         ("i5 eDrive40 M Sport","Electric",5,11505000,582),
     ]},
    {"make":"BMW","model":"X1","body_style":"SUV",
     "safety":5,"boot":540,"gc":180,"comfort":9,"segment":"premium",
     "url":"https://www.cardekho.com/bmw/x1",
     "variants":[
         ("sDrive20i Sport AT","Petrol",5,4805000),
         ("sDrive20d M Sport AT","Diesel",5,5205000),
         ("iX1 eDrive20 M Sport","Electric",5,5605000,440),
     ]},
    {"make":"BMW","model":"X3","body_style":"SUV",
     "safety":5,"boot":550,"gc":192,"comfort":9.5,"segment":"premium",
     "url":"https://www.cardekho.com/bmw/x3",
     "variants":[
         ("xDrive20i Luxury Line AT","Petrol",5,7205000),
         ("xDrive20d M Sport AT","Diesel",5,7805000),
     ]},
    {"make":"BMW","model":"X5","body_style":"SUV",
     "safety":5,"boot":650,"gc":229,"comfort":9.5,"segment":"premium",
     "url":"https://www.cardekho.com/bmw/x5",
     "variants":[
         ("xDrive40i M Sport AT","Petrol",7,11605000),
         ("xDrive30d M Sport AT","Diesel",7,12005000),
     ]},
    {"make":"BMW","model":"iX","body_style":"SUV",
     "safety":5,"boot":500,"gc":191,"comfort":9.5,"segment":"premium",
     "url":"https://www.cardekho.com/bmw/ix",
     "variants":[
         ("xDrive40 Sport","Electric",5,11805000,425),
         ("xDrive50 Sport","Electric",5,13505000,630),
     ]},

    # ═══════════════════════════════════════════════════════════════════════
    # MERCEDES-BENZ
    # ═══════════════════════════════════════════════════════════════════════
    {"make":"Mercedes-Benz","model":"A-Class Limousine","body_style":"Sedan",
     "safety":5,"boot":420,"gc":140,"comfort":8.5,"segment":"premium",
     "url":"https://www.cardekho.com/mercedes-benz/a-class-limousine",
     "variants":[("A 200d Progressive AT","Diesel",5,4705000)]},
    {"make":"Mercedes-Benz","model":"C-Class","body_style":"Sedan",
     "safety":5,"boot":455,"gc":150,"comfort":9.5,"segment":"premium",
     "url":"https://www.cardekho.com/mercedes-benz/c-class",
     "variants":[
         ("C 200 Progressive AT","Petrol",5,6905000),
         ("C 220d AMG Line AT","Diesel",5,7905000),
         ("C 300 AMG Line AT","Petrol",5,8305000),
     ]},
    {"make":"Mercedes-Benz","model":"E-Class","body_style":"Sedan",
     "safety":5,"boot":540,"gc":155,"comfort":9.5,"segment":"premium",
     "url":"https://www.cardekho.com/mercedes-benz/e-class",
     "variants":[
         ("E 200 Progressive AT LWB","Petrol",5,9705000),
         ("E 220d AMG Line AT LWB","Diesel",5,10805000),
     ]},
    {"make":"Mercedes-Benz","model":"GLA","body_style":"SUV",
     "safety":5,"boot":421,"gc":180,"comfort":9,"segment":"premium",
     "url":"https://www.cardekho.com/mercedes-benz/gla",
     "variants":[
         ("GLA 200d Progressive AT","Diesel",5,5705000),
         ("GLA 220d AMG Line AT","Diesel",5,6605000),
     ]},
    {"make":"Mercedes-Benz","model":"GLC","body_style":"SUV",
     "safety":5,"boot":600,"gc":183,"comfort":9.5,"segment":"premium",
     "url":"https://www.cardekho.com/mercedes-benz/glc",
     "variants":[
         ("GLC 220d Progressive AT 4MATIC","Diesel",5,9005000),
         ("GLC 300 AMG Line AT 4MATIC","Petrol",5,10805000),
     ]},
    {"make":"Mercedes-Benz","model":"GLE","body_style":"SUV",
     "safety":5,"boot":630,"gc":177,"comfort":9.5,"segment":"premium",
     "url":"https://www.cardekho.com/mercedes-benz/gle",
     "variants":[
         ("GLE 300d 4MATIC AT","Diesel",7,12805000),
         ("GLE 400d AMG Line 4MATIC AT","Diesel",7,14605000),
     ]},
    {"make":"Mercedes-Benz","model":"EQA","body_style":"SUV",
     "safety":5,"boot":340,"gc":175,"comfort":9,"segment":"premium",
     "url":"https://www.cardekho.com/mercedes-benz/eqa",
     "variants":[("EQA 250 Progressive","Electric",5,6605000,429)]},
    {"make":"Mercedes-Benz","model":"EQB","body_style":"SUV",
     "safety":5,"boot":495,"gc":165,"comfort":9,"segment":"premium",
     "url":"https://www.cardekho.com/mercedes-benz/eqb",
     "variants":[("EQB 300 4MATIC AT","Electric",7,7905000,423)]},
    {"make":"Mercedes-Benz","model":"S-Class","body_style":"Sedan",
     "safety":5,"boot":550,"gc":155,"comfort":10,"segment":"premium",
     "url":"https://www.cardekho.com/mercedes-benz/s-class",
     "variants":[("S 450 4MATIC AT LWB","Petrol",5,24405000)]},

    # ═══════════════════════════════════════════════════════════════════════
    # AUDI
    # ═══════════════════════════════════════════════════════════════════════
    {"make":"Audi","model":"A4","body_style":"Sedan",
     "safety":5,"boot":465,"gc":148,"comfort":9,"segment":"premium",
     "url":"https://www.cardekho.com/audi/a4",
     "variants":[
         ("Premium 2.0 TFSI AT","Petrol",5,4805000),
         ("Premium Plus 2.0 TFSI AT","Petrol",5,5405000),
     ]},
    {"make":"Audi","model":"Q3","body_style":"SUV",
     "safety":5,"boot":530,"gc":184,"comfort":9,"segment":"premium",
     "url":"https://www.cardekho.com/audi/q3",
     "variants":[
         ("Premium 1.5 TFSI AT","Petrol",5,4605000),
         ("Premium Plus 1.5 TFSI AT","Petrol",5,5205000),
         ("Technology 1.5 TFSI AT","Petrol",5,5905000),
     ]},
    {"make":"Audi","model":"Q5","body_style":"SUV",
     "safety":5,"boot":610,"gc":180,"comfort":9.5,"segment":"premium",
     "url":"https://www.cardekho.com/audi/q5",
     "variants":[
         ("Premium 2.0 TFSI quattro AT","Petrol",5,7705000),
         ("Technology 2.0 TFSI quattro AT","Petrol",5,9205000),
     ]},
    {"make":"Audi","model":"Q7","body_style":"SUV",
     "safety":5,"boot":770,"gc":194,"comfort":9.5,"segment":"premium",
     "url":"https://www.cardekho.com/audi/q7",
     "variants":[
         ("Premium Plus 3.0 TFSI quattro AT","Petrol",7,10805000),
         ("Technology 3.0 TFSI quattro AT","Petrol",7,12705000),
     ]},
    {"make":"Audi","model":"e-tron","body_style":"SUV",
     "safety":5,"boot":660,"gc":180,"comfort":9.5,"segment":"premium",
     "url":"https://www.cardekho.com/audi/e-tron",
     "variants":[
         ("50 quattro Technology AT","Electric",5,11505000,379),
         ("55 quattro Technology AT","Electric",5,13005000,484),
     ]},

    # ═══════════════════════════════════════════════════════════════════════
    # LAND ROVER
    # ═══════════════════════════════════════════════════════════════════════
    {"make":"Land Rover","model":"Defender","body_style":"SUV",
     "safety":5,"boot":400,"gc":291,"comfort":9,"segment":"premium",
     "url":"https://www.cardekho.com/land-rover/defender",
     "variants":[
         ("90 Diesel AT","Diesel",5,11805000),
         ("110 Diesel AT","Diesel",5,12905000),
         ("90 P400e Hybrid AT","Hybrid",5,13505000),
     ]},
    {"make":"Land Rover","model":"Discovery Sport","body_style":"SUV",
     "safety":5,"boot":503,"gc":212,"comfort":9,"segment":"premium",
     "url":"https://www.cardekho.com/land-rover/discovery-sport",
     "variants":[
         ("S Diesel AT","Diesel",7,7205000),
         ("SE Diesel AT","Diesel",7,8805000),
         ("HSE Diesel AT","Diesel",7,9905000),
     ]},
    {"make":"Land Rover","model":"Range Rover Evoque","body_style":"SUV",
     "safety":5,"boot":591,"gc":212,"comfort":9.5,"segment":"premium",
     "url":"https://www.cardekho.com/land-rover/range-rover-evoque",
     "variants":[
         ("S Diesel AT","Diesel",5,7505000),
         ("HSE Diesel AT","Diesel",5,9405000),
     ]},

    # ═══════════════════════════════════════════════════════════════════════
    # LEXUS
    # ═══════════════════════════════════════════════════════════════════════
    {"make":"Lexus","model":"NX","body_style":"SUV",
     "safety":5,"boot":520,"gc":180,"comfort":9.5,"segment":"premium",
     "url":"https://www.cardekho.com/lexus/nx",
     "variants":[("NX 350h F Sport Hybrid AT","Hybrid",5,7905000)]},
    {"make":"Lexus","model":"ES","body_style":"Sedan",
     "safety":5,"boot":450,"gc":150,"comfort":9.5,"segment":"premium",
     "url":"https://www.cardekho.com/lexus/es",
     "variants":[("ES 300h Luxury Hybrid AT","Hybrid",5,6905000)]},
    {"make":"Lexus","model":"RX","body_style":"SUV",
     "safety":5,"boot":461,"gc":190,"comfort":9.5,"segment":"premium",
     "url":"https://www.cardekho.com/lexus/rx",
     "variants":[("RX 500h F Sport+ Hybrid AT","Hybrid",5,13505000)]},

    # ═══════════════════════════════════════════════════════════════════════
    # ISUZU
    # ═══════════════════════════════════════════════════════════════════════
    {"make":"Isuzu","model":"D-Max","body_style":"Pick-up",
     "safety":5,"boot":1050,"gc":230,"comfort":7,"segment":"large",
     "url":"https://www.cardekho.com/isuzu/d-max",
     "variants":[
         ("V-Cross 4x4 MT High","Diesel",5,2605000),
         ("V-Cross 4x4 AT High","Diesel",5,2905000),
     ]},
    {"make":"Isuzu","model":"MU-X","body_style":"SUV",
     "safety":5,"boot":215,"gc":230,"comfort":8,"segment":"large",
     "url":"https://www.cardekho.com/isuzu/mu-x",
     "variants":[("4x4 AT","Diesel",7,3405000)]},

    # ═══════════════════════════════════════════════════════════════════════
    # FORCE
    # ═══════════════════════════════════════════════════════════════════════
    {"make":"Force","model":"Gurkha","body_style":"SUV",
     "safety":5,"boot":350,"gc":230,"comfort":5.5,"segment":"compact",
     "url":"https://www.cardekho.com/force/gurkha",
     "variants":[
         ("3-Door 4x4 MT","Diesel",4,1605000),
         ("5-Door 4x4 MT","Diesel",5,1855000),
     ]},

    # ═══════════════════════════════════════════════════════════════════════
    # PORSCHE
    # ═══════════════════════════════════════════════════════════════════════
    {"make":"Porsche","model":"Cayenne","body_style":"SUV",
     "safety":5,"boot":770,"gc":196,"comfort":9.5,"segment":"premium",
     "url":"https://www.cardekho.com/porsche/cayenne",
     "variants":[
         ("Cayenne 3.0 V6 AT","Petrol",5,17205000),
         ("Cayenne E-Hybrid AT","Hybrid",5,19805000),
     ]},
    {"make":"Porsche","model":"Macan","body_style":"SUV",
     "safety":5,"boot":488,"gc":194,"comfort":9.5,"segment":"premium",
     "url":"https://www.cardekho.com/porsche/macan",
     "variants":[
         ("Macan T 2.0 AT","Petrol",5,9705000),
         ("Macan S 2.9 AT","Petrol",5,11605000),
     ]},
]


# ─── Generate rows ──────────────────────────────────────────────────────────
FIELDNAMES = [
    "car_id","make","model","trim","fuel_type","trim_best_seller_verified",
    "seat_count","body_style","onroad_price_inr","safety_score","boot_l",
    "ground_clearance_mm","service_score","range_km","running_cost_100km",
    "comfort_score","warranty_score","resale_score","source_name",
    "source_url","source_date","image_url",
]

seen_ids: set[str] = set()
rows: list[dict] = []

for m in MODELS:
    brand     = BRANDS[m["make"]]
    service   = brand["service"]
    resale    = m.get("resale_override", brand["resale"])
    for v in m["variants"]:
        trim, fuel, seats, price = v[0], v[1], v[2], v[3]
        range_km = v[4] if len(v) > 4 else ""
        car_id = slug(m["make"], m["model"], trim, fuel)
        # deduplicate
        base_id, n = car_id, 1
        while car_id in seen_ids:
            n += 1; car_id = f"{base_id}-{n}"
        seen_ids.add(car_id)
        rows.append({
            "car_id": car_id,
            "make": m["make"],
            "model": m["model"],
            "trim": trim,
            "fuel_type": fuel,
            "trim_best_seller_verified": "false",
            "seat_count": seats,
            "body_style": m["body_style"],
            "onroad_price_inr": price,
            "safety_score": m["safety"],
            "boot_l": m["boot"],
            "ground_clearance_mm": m["gc"],
            "service_score": service,
            "range_km": range_km,
            "running_cost_100km": rc(fuel, m["segment"]),
            "comfort_score": m["comfort"],
            "warranty_score": warranty(m["make"], fuel),
            "resale_score": resale,
            "source_name": SOURCE,
            "source_url": m.get("url", "https://www.cardekho.com"),
            "source_date": DATE,
            "image_url": "",
        })

with OUTPUT.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
    writer.writeheader()
    writer.writerows(rows)

print(f"✅  Written {len(rows)} rows → {OUTPUT}")

# Quick breakdown
from collections import Counter
bodies  = Counter(r["body_style"] for r in rows)
fuels   = Counter(r["fuel_type"]  for r in rows)
brands  = Counter(r["make"]       for r in rows)
print("\nBy body style:", dict(sorted(bodies.items())))
print("By fuel type: ", dict(sorted(fuels.items())))
print(f"\nTop brands (all {len(brands)} brands):")
for b, n in sorted(brands.items(), key=lambda x: -x[1]):
    print(f"  {b}: {n}")
