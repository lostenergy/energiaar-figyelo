"""A hálózat szén-dioxid-tartalma: a hazai érték, és a behozatallal együtt számolt becslés.

Három, egymástól eltérő szám van forgalomban ugyanarra a dologra, és a keverésük hiba:

1. A MAVIR valós idejű adata. Csak a hazai erőművek közvetlen kibocsátása, a bruttó
   rendszerterhelésre vetítve. Az importált áram kibocsátása nincs benne, ezért alacsony.
2. Az itt számolt becslés. Az előzőt kiegészíti a behozatal kibocsátásával. Üzemeltetési
   döntéshez való: megmutatja, mikor tiszta a hálózat, tehát mikor érdemes terhelést oda
   tenni. Becslés, nem mérés.
3. A jogszabályi tényező. Épületenergetikai tanúsítványhoz és energetikai audithoz a
   9/2023. (V. 25.) ÉKM rendelet 455 g/kWh értéke kötelező, életciklusos alapon. Ez
   független attól, hogy éppen mit mutat a hálózat, és jelentésbe kizárólag ez való.

A becslés képlete, negyedóránként:

    teljes = hazai + (behozatal / terhelés) × a behozott áram fajlagos kibocsátása

A hazai tag már a teljes terhelésre van vetítve, ezt a MAVIR adatain méréssel ellenőriztük,
ezért elég hozzáadni a behozatal részarányával súlyozott import-kibocsátást.

A becslés korlátai, amelyeket a felületen is ki kell írni:

- A szomszédos országok fajlagos értéke éves átlag (Ember, 2025), nem valós idejű.
- Termelés alapú érték. A valóságban az átfolyó áram ennél összetettebb: Szlovákia például
  cseh és lengyel áramot is továbbad, ezért a tőle érkező áram piszkosabb, mint a saját
  termelése. A becslésünk emiatt inkább alábecsül.
- Kivitel esetén (negatív szaldó) nem korrigálunk, csak a hazai értéket mutatjuk.
"""

from __future__ import annotations

import pandas as pd

import beallitas as B
import mavir as MV

# Ember, Yearly Electricity Data, 2025-ös évre, életciklusos, termelés alapú, g/kWh.
# Ukrajna 2022-es adat, mert azóta nincs közölt érték. Szlovénia friss gördülő éves érték.
SZOMSZED_FAJLAGOS = {"sk": 95, "at": 117, "si": 155, "hr": 159, "ua": 251, "ro": 259, "rs": 693}
# Amelyik országot nem ismerjük fel: európai uniós átlag, 2025
ISMERETLEN_FAJLAGOS = 211

# Az Energy-Charts az országokat angol névvel adja vissza.
ORSZAG_KODOK = {"slovakia": "sk", "austria": "at", "slovenia": "si", "croatia": "hr",
                "ukraine": "ua", "romania": "ro", "serbia": "rs", "sk": "sk", "at": "at",
                "si": "si", "hr": "hr", "ua": "ua", "ro": "ro", "rs": "rs"}
ORSZAG_NEVEK = {"sk": "Szlovákia", "at": "Ausztria", "si": "Szlovénia", "hr": "Horvátország",
                "ua": "Ukrajna", "ro": "Románia", "rs": "Szerbia"}

OSZLOPOK = ["ido", "unix", "nap", "negyedora", "hazai_g", "import_arany", "import_g", "teljes_g"]
# A tárolt határkeresztező tábla oszlopai, rögzített sorrendben
ARAMLAS_OSZLOPOK = ["unix", "ido", "nap"] + sorted(set(ORSZAG_KODOK.values()))


def ures() -> pd.DataFrame:
    return pd.DataFrame(columns=OSZLOPOK)


def ures_aramlas() -> pd.DataFrame:
    return pd.DataFrame(columns=ARAMLAS_OSZLOPOK)


def aramlas_tabla(adat: dict) -> pd.DataFrame:
    """Tárolható alakú határkeresztező tábla: rögzített oszlopok, helyi idővel."""
    nyers = feldolgoz_aramlas(adat)
    if nyers.empty or "unix" not in nyers.columns:
        return ures_aramlas()
    helyi = pd.to_datetime(nyers["unix"], unit="s", utc=True).dt.tz_convert(B.IDOZONA)
    nyers["ido"] = helyi.dt.strftime("%Y-%m-%d %H:%M")
    nyers["nap"] = helyi.dt.strftime("%Y-%m-%d")
    for oszlop in ARAMLAS_OSZLOPOK:
        if oszlop not in nyers.columns:
            nyers[oszlop] = pd.NA
    kodok = [o for o in ARAMLAS_OSZLOPOK if o not in ("unix", "ido", "nap")]
    nyers = nyers[nyers[kodok].notna().any(axis=1)]
    if nyers.empty:
        return ures_aramlas()
    return nyers[ARAMLAS_OSZLOPOK].drop_duplicates("unix", keep="last") \
        .sort_values("unix").reset_index(drop=True)


def egyesit_aramlas(regi: pd.DataFrame, uj: pd.DataFrame, megorzes: int | None = None):
    """Régi és új határkeresztező adat összefésülése, gördülő megőrzési ablakkal."""
    reszek = [t for t in (regi, uj) if t is not None and not t.empty]
    if not reszek:
        return ures_aramlas()
    egyben = pd.concat(reszek, ignore_index=True)
    for oszlop in ARAMLAS_OSZLOPOK:
        if oszlop not in egyben.columns:
            egyben[oszlop] = pd.NA
    egyben["unix"] = pd.to_numeric(egyben["unix"], errors="coerce")
    egyben = egyben.dropna(subset=["unix"])
    if egyben.empty:
        return ures_aramlas()
    egyben["unix"] = egyben["unix"].astype("int64")
    egyben = egyben.drop_duplicates("unix", keep="last").sort_values("unix")
    if megorzes:
        egyben = egyben[egyben["unix"] >= egyben["unix"].max() - megorzes * 86400]
    return egyben[ARAMLAS_OSZLOPOK].reset_index(drop=True)


def szamma_aramlas(tabla: pd.DataFrame) -> pd.DataFrame:
    """A tárolóból visszaolvasott áramlási tábla számoszlopait számmá alakítja."""
    if tabla is None or tabla.empty:
        return ures_aramlas()
    ki = tabla.copy()
    for oszlop in ARAMLAS_OSZLOPOK:
        if oszlop not in ("ido", "nap") and oszlop in ki.columns:
            ki[oszlop] = pd.to_numeric(ki[oszlop], errors="coerce")
    return ki


def feldolgoz_aramlas(adat: dict) -> pd.DataFrame:
    """Az Energy-Charts határkeresztező válaszából országonkénti oszlopok.

    A válasz szerkezete ugyanaz, mint a termelésé: időbélyegek és soronként egy-egy
    adatsor névvel. Az előjel iránya nincs rögzítve, ezért nem is támaszkodunk rá:
    az arányokat a MAVIR szaldójához igazítva állapítjuk meg.
    """
    idok = (adat or {}).get("unix_seconds") or []
    if not idok:
        return pd.DataFrame(columns=["unix"])
    sorozatok = None
    for kulcs in ("countries", "production_types", "series", "data"):
        ertek = (adat or {}).get(kulcs)
        if isinstance(ertek, list) and ertek and isinstance(ertek[0], dict):
            sorozatok = ertek
            break
    if sorozatok is None:
        return pd.DataFrame(columns=["unix"])

    tabla = pd.DataFrame({"unix": pd.Series(idok, dtype="int64")})
    for elem in sorozatok:
        nev = str(elem.get("name") or "").strip().lower()
        kod = ORSZAG_KODOK.get(nev)
        if kod is None:
            continue
        ertekek = pd.to_numeric(pd.Series(elem.get("data") or [])[:len(idok)], errors="coerce")
        oszlop = tabla.get(kod)
        tabla[kod] = ertekek.reindex(range(len(idok))) if oszlop is None \
            else oszlop.add(ertekek.reindex(range(len(idok))), fill_value=0.0)
    return tabla


def _kodok(aramlas: pd.DataFrame) -> list[str]:
    """Az országoszlopok. A tárolt tábla időoszlopokat is tartalmaz, azok nem számok."""
    ismert = set(ORSZAG_KODOK.values())
    return [o for o in aramlas.columns if o in ismert]


def _irany(aramlas: pd.DataFrame, szaldo: pd.DataFrame | None) -> int:
    """Melyik előjel jelenti a behozatalt. A MAVIR szaldójához hasonlítva derül ki.

    Nem feltételezzük az adatközlés előjelszabályát, mert az forrásonként más lehet; a
    rendszerirányító szaldója viszont biztosan pozitív behozatalnál, és ehhez igazodunk.
    A két adatsor felbontása eltérhet (órás és negyedórás), ezért időbélyeg szerint
    párosítjuk őket, nem sorrend szerint.
    """
    kodok = _kodok(aramlas)
    if not kodok or szaldo is None or len(szaldo) == 0:
        return 1
    osszeg = aramlas[kodok].apply(pd.to_numeric, errors="coerce").sum(axis=1, min_count=1)
    bal = pd.DataFrame({"unix": pd.to_numeric(aramlas["unix"], errors="coerce"),
                        "a": osszeg.values})
    jobb = pd.DataFrame({"unix": pd.to_numeric(szaldo["unix"], errors="coerce"),
                         "b": pd.to_numeric(szaldo["szaldo"], errors="coerce")})
    egyutt = bal.merge(jobb, on="unix", how="inner").dropna()
    if len(egyutt) < 4:
        return 1
    kapcsolat = egyutt["a"].corr(egyutt["b"])
    return -1 if pd.notna(kapcsolat) and kapcsolat < 0 else 1


def import_fajlagos(aramlas: pd.DataFrame, szaldo: pd.DataFrame | None = None) -> pd.Series:
    """A behozott áram fajlagos kibocsátása negyedóránként, g/kWh.

    Csak a behozatali irányú áramlásokat súlyozzuk: a kivitel nem hordoz behozott kibocsátást.
    """
    kodok = _kodok(aramlas)
    if not kodok:
        return pd.Series(dtype="float64")
    jel = _irany(aramlas, szaldo)
    # A tárolóból visszaolvasott tábla oszlopai szöveggé válhatnak, és a hiányzó határokon
    # üres az érték: mindkettőt számmá alakítjuk, a hiányt nulla áramlásnak véve.
    szamok = aramlas[kodok].apply(pd.to_numeric, errors="coerce").fillna(0.0)
    be = (szamok * jel).clip(lower=0)
    sulyok = be.sum(axis=1)
    kibocsatas = sum(be[k] * SZOMSZED_FAJLAGOS.get(k, ISMERETLEN_FAJLAGOS) for k in kodok)
    # Ahol nincs behozatal, ott nincs mit súlyozni: üres marad, nem nulla.
    return pd.to_numeric(kibocsatas / sulyok.where(sulyok > 0), errors="coerce").round(1)


def halozati(szendioxid: pd.DataFrame, termeles: pd.DataFrame,
             aramlas: pd.DataFrame | None = None, naptol: str | None = None) -> pd.DataFrame:
    """Negyedórás tábla: hazai érték, behozatali arány, és a behozatallal együtt számolt becslés.

    Ha nincs határkeresztező adat, a teljes érték üresen marad: inkább ne mutassunk semmit,
    mint kitalált számot.
    """
    if szendioxid is None or szendioxid.empty or termeles is None or termeles.empty:
        return ures()
    co2 = MV.szamma(szendioxid, "szendioxid")
    terh = MV.szamma(termeles, "termeles")[["unix", "terheles", "szaldo"]]
    egyben = co2.merge(terh, on="unix", how="inner")
    if naptol:
        egyben = egyben[egyben["nap"] >= naptol]
    if egyben.empty:
        return ures()

    ki = egyben[["ido", "unix", "nap", "negyedora"]].copy()
    hazai = egyben["teny_hmke"].where(egyben["teny_hmke"].notna(), egyben["becsult_hmke"])
    ki["hazai_g"] = (pd.to_numeric(hazai, errors="coerce") * 1000).round(1)
    # Csak behozatalnál korrigálunk; kivitelnél a hazai érték áll meg önmagában.
    arany = (egyben["szaldo"] / egyben["terheles"]).clip(lower=0)
    ki["import_arany"] = arany.round(4)

    ki["import_g"] = pd.NA
    if aramlas is not None and not aramlas.empty:
        fajlagos = import_fajlagos(aramlas, egyben[["unix", "szaldo"]])
        if not fajlagos.empty:
            parok = pd.DataFrame({"unix": aramlas["unix"].values, "import_g": fajlagos.values})
            ki = ki.merge(parok, on="unix", how="left", suffixes=("_regi", ""))
            ki = ki.drop(columns=[o for o in ki.columns if o.endswith("_regi")])
            # Az óránkénti adat a negyedórákra kiterjeszthető: az összetétel lassan változik.
            ki["import_g"] = ki["import_g"].ffill(limit=3)

    import_resz = pd.to_numeric(ki["import_g"], errors="coerce") * ki["import_arany"]
    # Kivitelkor nincs behozott kibocsátás, tehát a hazai érték önmagában teljes; ilyenkor
    # a hiányzó áramlási adat sem akadály.
    import_resz = import_resz.where(ki["import_arany"] > 0, 0.0)
    ki["teljes_g"] = (ki["hazai_g"] + import_resz).round(1)
    return ki[OSZLOPOK].sort_values("unix").reset_index(drop=True)


def napi(halozati_tabla: pd.DataFrame) -> pd.DataFrame:
    """Napi átlag, legtisztább és legpiszkosabb negyedóra."""
    oszlopok = ["nap", "atlag_g", "legjobb_g", "legjobb_ora", "legrosszabb_g",
                "legrosszabb_ora", "import_atlag"]
    if halozati_tabla is None or halozati_tabla.empty:
        return pd.DataFrame(columns=oszlopok)
    alap = "teljes_g" if halozati_tabla["teljes_g"].notna().any() else "hazai_g"
    t = halozati_tabla.dropna(subset=[alap])
    if t.empty:
        return pd.DataFrame(columns=oszlopok)
    sorok = []
    for nap, csoport in t.groupby("nap", sort=True):
        legjobb = csoport.loc[csoport[alap].idxmin()]
        legrosszabb = csoport.loc[csoport[alap].idxmax()]
        sorok.append({"nap": nap, "atlag_g": round(float(csoport[alap].mean()), 1),
                      "legjobb_g": round(float(legjobb[alap]), 1),
                      "legjobb_ora": legjobb["negyedora"],
                      "legrosszabb_g": round(float(legrosszabb[alap]), 1),
                      "legrosszabb_ora": legrosszabb["negyedora"],
                      "import_atlag": round(float(csoport["import_arany"].mean()) * 100, 1)})
    return pd.DataFrame(sorok, columns=oszlopok)


def ablakok(halozati_tabla: pd.DataFrame, nap: str, hossz_ora: int = 3) -> dict | None:
    """A nap legtisztább és legpiszkosabb összefüggő időszaka, megadott hosszal.

    Ez a terheléseltoláshoz való: egy hőszivattyút vagy egy hőtárolót nem egy negyedórára,
    hanem néhány órára érdemes időzíteni.
    """
    if halozati_tabla is None or halozati_tabla.empty:
        return None
    alap = "teljes_g" if halozati_tabla["teljes_g"].notna().any() else "hazai_g"
    t = halozati_tabla[halozati_tabla["nap"] == nap].dropna(subset=[alap]).sort_values("unix")
    hossz = hossz_ora * 4
    if len(t) < hossz:
        return None
    gordulo = t[alap].rolling(hossz).mean()
    legjobb_vege, legrosszabb_vege = gordulo.idxmin(), gordulo.idxmax()
    helyek = {h: i for i, h in enumerate(t.index)}

    def ablak(veg_index):
        vege = helyek[veg_index]
        reszlet = t.iloc[vege - hossz + 1:vege + 1]
        return {"kezdet": reszlet["negyedora"].iloc[0], "veg": reszlet["negyedora"].iloc[-1],
                "atlag": round(float(reszlet[alap].mean()), 1)}

    legjobb, legrosszabb = ablak(legjobb_vege), ablak(legrosszabb_vege)
    kulonbseg = legrosszabb["atlag"] - legjobb["atlag"]
    return {"legjobb": legjobb, "legrosszabb": legrosszabb,
            "kulonbseg": round(kulonbseg, 1),
            "arany": round(kulonbseg / legrosszabb["atlag"] * 100, 0)
            if legrosszabb["atlag"] else None,
            "becsult": alap == "teljes_g", "hossz_ora": hossz_ora}


# A forgalomban lévő tényezők, hogy a felületen egymás mellett lássanak. Mind érvényes,
# mind mást mér; a félreértések abból jönnek, hogy a számot a forrása nélkül idézik.
TENYEZOK = [
    (550.5, "2025, kereskedői energiamix, módszertanváltás után",
     "MVM Next, kötelező tájékoztatás",
     "Piaci alapú Scope 2, ha tőlük vásároltok"),
    (455, "Életciklusos, jogszabályban rögzített",
     "9/2023. (V. 25.) ÉKM rendelet, 7. melléklet",
     "Épületenergetikai számítás és tanúsítvány. Kötelező."),
    (315, "2015, közvetlen, termelés alapú", "JRC Covenant of Mayors, 2026-os kiadás",
     "Csak összevetésül: ennyit tisztult a hálózat tíz év alatt"),
    (172, "2024, életciklusos, termelés alapú", "JRC Covenant of Mayors, 2026-os kiadás",
     "Nemzetközi összevetés, önkormányzati kibocsátási leltár"),
    (162, "2025, életciklusos, termelés alapú", "Ember, Yearly Electricity Data",
     "A legfrissebb éves érték a magyar termelésre"),
    (132, "2024, közvetlen, termelés alapú", "JRC Covenant of Mayors, 2026-os kiadás",
     "Helyalapú Scope 2, közvetlen szemlélettel"),
    (365, "Közvetlen, energiatartalom alapján",
     "IPCC 2006-os útmutató, az ÉKM rendelet előtti számításokhoz",
     "Régebbi épületenergetikai számításokban fordul elő"),
    (274.9, "2024, kereskedői energiamix, a régi módszerrel",
     "MVM Next, kötelező tájékoztatás",
     "A 2025-ös értékkel nem összehasonlítható"),
    (74, "Helyben termelt napelemes áram, életciklusos",
     "9/2023. (V. 25.) ÉKM rendelet, 7. melléklet",
     "Épületenergetikai számítás, saját napelemre"),
]
TENYEZOK.sort(key=lambda sor: -sor[0])

# A 9/2023. (V. 25.) ÉKM rendelet 7. mellékletének (Súlyozó tényezők) 2. pontja, teljes
# egészében. Oszlopok: energiahordozó, f_nren (nem megújuló primerenergia), f_ren (megújuló
# primerenergia), f_tot (teljes), f_CO2eq g/kWh. Épületenergetikai számításban ezek kötelezőek.
EKM_TENYEZOK = [
    ("Szén és más szilárd fosszilis", 1.1, 0.0, 1.1, 456),
    ("Fűtőolaj és más folyékony fosszilis", 1.1, 0.0, 1.1, 308),
    ("Földgáz és más gáznemű fosszilis", 1.1, 0.0, 1.1, 297),
    ("Fa, pellet és más szilárd biomassza", 0.6, 0.6, 1.2, 40),
    ("Szilárd biomassza, kedvezményes eset", 0.2, 1.0, 1.2, 40),
    ("Folyékony biomassza", 0.5, 1.0, 1.5, 70),
    ("Biogáz", 0.4, 1.0, 1.4, 83),
    ("Villamos energia, hálózati", 2.3, 0.3, 2.6, 455),
    ("Távhő", 1.38, 0.0, 1.38, 374),
    ("Távhűtés", 1.38, 0.0, 1.38, 374),
    ("Hulladékhő", 0.0, 0.0, 0.0, 0),
    ("Napelem, helyben termelt", 0.0, 1.0, 1.0, 74),
    ("Napkollektor, termikus", 0.0, 1.0, 1.0, 25),
    ("Szél", 0.0, 1.0, 1.0, 12),
    ("Környezeti hő (hőszivattyú)", 0.0, 1.0, 1.0, 27),
    ("Hálózatba exportált villamos energia", 2.3, 0.3, 2.6, 455),
]
# A rendelet lábjegyzete a villamos energia sorához: atomerőmű önfogyasztására minden
# tényező nulla.
EKM_LABJEGYZET = ("Az atomerőművek saját önfogyasztására a rendelet mind a négy tényezőt "
                  "nullának veszi.")
# Fajlagos szén-dioxid-kibocsátás követelménye, kg/m²év. Csak új épületre vonatkozik.
EKM_KOVETELMENY = {"referencia": 25, "uj_epulet": 20,
                   "megjegyzes": ("Lakó- és szállás jellegű épületre. Egyéb rendeltetésnél, "
                                  "így irodánál is, a referenciaépület módszerével kell "
                                  "meghatározni. Jelentős felújításra nincs ilyen követelmény.")}


def jogszabalyi() -> dict:
    """A jelentéshez kötelező tényezők, hogy a felületen is látsszon a különbség."""
    return {"ekm_villamos": B.EKM_VILLAMOS_G, "ekm_helyi_pv": B.EKM_HELYI_PV_G,
            "forras": "9/2023. (V. 25.) ÉKM rendelet, 7. melléklet"}
