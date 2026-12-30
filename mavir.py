"""MAVIR rtdwweb: a magyar rendszerirányító saját adatközlése.

Miért kell ez, ha már van ENTSO-E alapú termelési adat: a MAVIR olyasmit is lát, amit
az ENTSO-E nem közöl.

- A háztartási méretű kiserőművek (HMKE) napelemes termelése. Ez a mérőóra mögött van,
  ezért a hálózati mérésekben nem termelésként, hanem kisebb fogyasztásként jelenik meg.
  Magyarországon ez ma már több ezer megawattnyi beépített teljesítmény, tehát enélkül
  a napenergia szerepéről hamis kép alakul ki.
- A hazai erőművek fajlagos szén-dioxid-kibocsátása, negyedóránként.
- A részletesebb erőművi bontás (lignit, feketekőszén, olaj, szemétégető külön).

A MAVIR ezeket táblázatként adja ki. A letöltés címe egyszerű, és a két időpont
ezredmásodpercben szabadon állítható:

    https://rtdwweb.mavir.hu/rtdwweb/webuser/chart/14699/export
        ?exportType=xlsx&fromTime=...&toTime=...&periodType=min&period=15

Fontos a helyes értelmezéshez, mérésekkel ellenőrizve:

- A bruttó rendszerterhelés pontosan a hazai termelés és az import-export szaldó összege.
- A részletes erőművi bontás összege ennél átlagosan 90 MW-tal kevesebb, tehát a bontás
  nem fedi le a teljes hazai termelést. Ezért a bontást rétegként, a hazai termelést
  vonalként rajzoljuk: így látszik, mit magyaráz meg a bontás, és mit nem.
- A szén-dioxid-adat csak a hazai erőművek kibocsátását tartalmazza, az importált
  villamos energiáét nem. Értéke ezért jóval alacsonyabb, mint a szokásos hálózati
  kibocsátási mutatók.
"""

from __future__ import annotations

import io
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd

import beallitas as B
import forrasok as F

# A rtdwweb minden ábrájának saját azonosítója van; ez az azonosító szerepel a letöltés címében.
ADATSOR = {
    "termeles": 14699,     # Erőművi termelés primer források szerint, import-export szaldóval
    "szendioxid": 1000703,  # Üvegházhatású gázok aránya a bruttó rendszerterhelésben
    "hmke": 19240,         # Háztartási méretű kiserőművek (HMKE) napelemes termelése
}

# A táblázat fejlécei magyarul, teljes mondatokkal. Rövid kulcsokra fordítjuk őket, mert
# azokkal lehet dolgozni. Az összehasonlítás szóköz- és kisbetű-tűrő, mert a forrásban
# előfordul dupla szóköz.
TERMELES_MEZOK = {
    "Bruttó hitelesített rendszerterhelés tény": "terheles_hiteles",
    "Bruttó rendszerterhelés tény - üzemirányítási": "terheles",
    "Hazai termelés (erőművi szumma)": "hazai_termeles",
    "Nukleáris erőművek": "atom",
    "Barnakőszén-lignit erőművek": "lignit",
    "Gáz (fosszilis) erőművek": "foldgaz",
    "Feketekőszén erőművek": "feketeszen",
    "Olaj (fosszilis) erőművek": "olaj",
    "Szárazföldi szélerőművek": "szel",
    "Biomassza erőművek": "biomassza",
    "Ipari PV": "ipari_pv",
    "Szemétégető erőművek": "szemetegeto",
    "Folyóvizes erőművek": "folyovizes",
    "Víztározós vízerőművek": "viztarozos",
    "Egyéb megújuló erőművek": "egyeb_megujulo",
    "Egyéb erőművek": "egyeb",
    "Import-export szaldó": "szaldo",
    "Egyéb Korrekció (KDSZ nem mért)": "korrekcio",
}
SZENDIOXID_MEZOK = {
    "Termelők által kiadott üvegház hatású gázok aránya a bruttó rendszerterhelésben "
    "- becsült - HMKE és SCTE nélkül": "becsult",
    "Termelők által kiadott üvegház hatású gázok aránya a bruttó rendszerterhelésben "
    "- becsült - HMKE és SCTE-vel": "becsult_hmke",
    "Termelők által kiadott üvegház hatású gázok aránya a bruttó rendszerterhelésben "
    "- tény - HMKE és SCTE nélkül": "teny",
    "Termelők által kiadott üvegház hatású gázok aránya a bruttó rendszerterhelésben "
    "- tény - HMKE és SCTE-vel": "teny_hmke",
}
HMKE_MEZOK = {
    "HMKE PV - Beépített teljesítmény (AC)": "beepitett",
    "HMKE PV - Előre jelzett termelés - Day-Ahead (DA)": "terv_da",
    "HMKE PV - Előre jelzett termelés - Intraday (ID)": "terv_id",
    "HMKE PV - Előre jelzett termelés - Ultrarövid táv (URT)": "terv_urt",
    "HMKE PV - Becsült tény termelés": "teny",
}

IDO_OSZLOPOK = ["unix", "ido", "nap", "negyedora"]
TERMELES_OSZLOPOK = IDO_OSZLOPOK + list(TERMELES_MEZOK.values())
SZENDIOXID_OSZLOPOK = IDO_OSZLOPOK + list(SZENDIOXID_MEZOK.values())
HMKE_OSZLOPOK = IDO_OSZLOPOK + list(HMKE_MEZOK.values())

MEZOK = {"termeles": TERMELES_MEZOK, "szendioxid": SZENDIOXID_MEZOK, "hmke": HMKE_MEZOK}
OSZLOPOK = {"termeles": TERMELES_OSZLOPOK, "szendioxid": SZENDIOXID_OSZLOPOK,
            "hmke": HMKE_OSZLOPOK}

# Megjelenítési csoportok alulról fölfelé. A színek megegyeznek a termelési fül eddigi,
# színlátási zavarral is olvasható készletével; a háztartási napelem ugyanannak a sárgának
# a világosabb fokozata, mert ugyanaz a dolog, csak más forrásból mérve.
MIX = [
    ("atom", "Atom (Paks)", "#4a3aa7", ["atom"]),
    ("szen", "Szén és olaj", "#6B7785", ["lignit", "feketeszen", "olaj"]),
    ("foldgaz", "Földgáz", "#eb6834", ["foldgaz"]),
    ("viz_bio", "Víz, biomassza, egyéb megújuló", "#1baf7a",
     ["biomassza", "folyovizes", "viztarozos", "egyeb_megujulo", "szemetegeto"]),
    ("szel", "Szél", "#2a78d6", ["szel"]),
    ("ipari_pv", "Ipari napelem", "#eda100", ["ipari_pv"]),
    ("hmke_pv", "Háztartási napelem", "#f8d568", []),
]
EGYEB_CSOPORT = ("egyeb", "Egyéb erőművek", "#9aa3ad", ["egyeb"])


class MavirHiba(Exception):
    """Érthető hibaüzenet a MAVIR-lekérésről."""


def _kulcs(nev) -> str:
    """Fejlécnév összehasonlítható alakja: egy szóköz, kisbetű."""
    return re.sub(r"\s+", " ", str(nev)).strip().lower()


def _ms(mikor: datetime) -> int:
    """Időpont ezredmásodpercben, ahogy a MAVIR kéri. Időzóna nélküli jelölést helyinek vesz."""
    if mikor.tzinfo is None:
        mikor = mikor.replace(tzinfo=ZoneInfo(B.IDOZONA))
    return int(mikor.timestamp() * 1000)


def ures(adatsor: str) -> pd.DataFrame:
    return F.ures(OSZLOPOK[adatsor])


def _idopontok(oszlop: pd.Series) -> pd.Series:
    """A MAVIR időbélyege: „2026.12.29 11:15:00 +0100”. Nyári időszámításkor más az eltolás,
    ezért UTC-re olvassuk be, és utána váltjuk helyi időre."""
    ido = pd.to_datetime(oszlop, format="%Y.%m.%d %H:%M:%S %z", utc=True, errors="coerce")
    if ido.isna().all():
        ido = pd.to_datetime(oszlop, utc=True, errors="coerce")
    return ido


def feldolgoz(tartalom: bytes, adatsor: str) -> pd.DataFrame:
    """A letöltött táblázatból egységes tábla: időoszlopok és a rövid nevű értékek."""
    mezok, oszlopok = MEZOK[adatsor], OSZLOPOK[adatsor]
    try:
        nyers = pd.read_excel(io.BytesIO(tartalom))
    except Exception as e:
        raise MavirHiba(f"MAVIR: a táblázatot nem sikerült beolvasni ({type(e).__name__})") from e
    if nyers.empty or len(nyers.columns) < 2:
        return F.ures(oszlopok)

    ido = _idopontok(nyers[nyers.columns[0]])
    tabla = pd.DataFrame(index=nyers.index)
    terkep = {_kulcs(fejlec): rovid for fejlec, rovid in mezok.items()}
    for fejlec in nyers.columns[1:]:
        rovid = terkep.get(_kulcs(fejlec))
        if rovid:
            tabla[rovid] = pd.to_numeric(nyers[fejlec], errors="coerce").round(3)
    for rovid in mezok.values():
        if rovid not in tabla.columns:
            tabla[rovid] = pd.NA

    helyi = ido.dt.tz_convert(B.IDOZONA)
    # Másodpercben számolunk. A kivonásos alak azért kell, mert a pandas időbélyegének
    # felbontása változhat (nano- vagy mikroszekundum), és az osztás akkor elcsúszna.
    tabla["unix"] = (ido - pd.Timestamp(0, tz="UTC")).dt.total_seconds()
    tabla["ido"] = helyi.dt.strftime("%Y-%m-%d %H:%M")
    tabla["nap"] = helyi.dt.strftime("%Y-%m-%d")
    tabla["negyedora"] = helyi.dt.strftime("%H:%M")
    tabla = tabla[ido.notna()]
    # A csak üres sorok (a jövő felé) nem hordoznak információt.
    ertekek = list(mezok.values())
    tabla = tabla[tabla[ertekek].notna().any(axis=1)]
    if tabla.empty:
        return F.ures(oszlopok)
    tabla["unix"] = tabla["unix"].astype("int64")
    return tabla[oszlopok].drop_duplicates("unix", keep="last") \
        .sort_values("unix").reset_index(drop=True)


def leker(adatsor: str, kezdet: datetime, veg: datetime, perc: int = 15) -> pd.DataFrame:
    """Egy adatsor letöltése a megadott időszakra."""
    cim = f"{B.MAVIR_URL}/{ADATSOR[adatsor]}/export"
    valasz = F.keres(cim, {"exportType": "xlsx", "fromTime": _ms(kezdet), "toTime": _ms(veg),
                           "periodType": "min", "period": perc},
                     f"MAVIR ({adatsor})", fejlec=B.MAVIR_FEJLEC)
    if valasz.status_code != 200:
        raise MavirHiba(f"MAVIR HTTP {valasz.status_code} ({adatsor})")
    return feldolgoz(valasz.content, adatsor)


def leker_mind(kezdet: datetime, veg: datetime, perc: int = 15) -> tuple[dict, list[str]]:
    """Mind a három adatsor, egyszerre lekérve. A hibák nem állítják meg a többit."""
    adatok: dict[str, pd.DataFrame] = {}
    hibak: list[str] = []

    def egy(adatsor: str):
        try:
            return adatsor, leker(adatsor, kezdet, veg, perc), None
        except Exception as e:
            return adatsor, ures(adatsor), f"MAVIR {adatsor}: {e}"

    with ThreadPoolExecutor(max_workers=3) as vegrehajto:
        for adatsor, tabla, hiba in vegrehajto.map(egy, list(ADATSOR)):
            adatok[adatsor] = tabla
            if hiba:
                hibak.append(hiba)
    return adatok, hibak


def napok(veg: date, hany: int) -> tuple[datetime, datetime]:
    """Lekérési időszak: a mai nap végéig visszafelé ennyi nap."""
    zona = ZoneInfo(B.IDOZONA)
    vege = datetime.combine(veg + timedelta(days=1), datetime.min.time(), tzinfo=zona)
    return vege - timedelta(days=hany), vege


def egyesit(regi: pd.DataFrame, uj: pd.DataFrame, adatsor: str,
            megorzes: int | None = None) -> pd.DataFrame:
    """Régi és új adat összefésülése, az új az erősebb. A régi adatot a megőrzési ablak vágja."""
    oszlopok = OSZLOPOK[adatsor]
    reszek = [t for t in (regi, uj) if t is not None and not t.empty]
    if not reszek:
        return F.ures(oszlopok)
    egyben = pd.concat(reszek, ignore_index=True)
    for oszlop in oszlopok:
        if oszlop not in egyben.columns:
            egyben[oszlop] = pd.NA
    egyben["unix"] = pd.to_numeric(egyben["unix"], errors="coerce")
    egyben = egyben.dropna(subset=["unix"])
    if egyben.empty:
        return F.ures(oszlopok)
    egyben["unix"] = egyben["unix"].astype("int64")
    egyben = egyben.drop_duplicates("unix", keep="last").sort_values("unix")
    if megorzes:
        hatar = egyben["unix"].max() - megorzes * 86400
        egyben = egyben[egyben["unix"] >= hatar]
    return egyben[oszlopok].reset_index(drop=True)


def szamma(tabla: pd.DataFrame, adatsor: str) -> pd.DataFrame:
    """A tárolóból visszaolvasott tábla számoszlopait számmá alakítja."""
    if tabla is None or tabla.empty:
        return F.ures(OSZLOPOK[adatsor])
    ki = tabla.copy()
    for oszlop in ["unix"] + list(MEZOK[adatsor].values()):
        if oszlop in ki.columns:
            ki[oszlop] = pd.to_numeric(ki[oszlop], errors="coerce")
    return ki


def _utolso(tabla: pd.DataFrame, oszlop: str) -> pd.Series | None:
    """Az utolsó sor, amelyben a megadott oszlopnak van értéke."""
    if tabla is None or tabla.empty or oszlop not in tabla.columns:
        return None
    ervenyes = tabla[pd.to_numeric(tabla[oszlop], errors="coerce").notna()]
    return None if ervenyes.empty else ervenyes.sort_values("unix").iloc[-1]


def _szam(sor, mezo):
    if sor is None or mezo not in sor.index:
        return None
    ertek = pd.to_numeric(sor[mezo], errors="coerce")
    return None if pd.isna(ertek) else float(ertek)


def _elso_ertek(*ertekek):
    """Az első olyan érték, amelyik nem hiányzik. A nulla is érvényes érték."""
    for ertek in ertekek:
        if ertek is not None:
            return ertek
    return None


def aktualis(termeles: pd.DataFrame, hmke: pd.DataFrame, szendioxid: pd.DataFrame) -> dict:
    """A legutolsó negyedóra összefoglalója: mennyi megy most, miből, mekkora kibocsátással."""
    sor = _utolso(termeles, "terheles")
    hmke_sor = _utolso(hmke, "teny")
    co2_sor = _utolso(szendioxid, "teny_hmke")
    if co2_sor is None:
        co2_sor = _utolso(szendioxid, "becsult_hmke")

    ki = {mezo: _szam(sor, mezo) for mezo in TERMELES_MEZOK.values()}
    ki["ido"] = sor["ido"] if sor is not None else None
    ki["hmke"] = _szam(hmke_sor, "teny")
    ki["hmke_ido"] = hmke_sor["ido"] if hmke_sor is not None else None
    ki["hmke_beepitett"] = _szam(hmke_sor, "beepitett")
    ki["hmke_terv"] = _elso_ertek(_szam(hmke_sor, "terv_urt"), _szam(hmke_sor, "terv_da"))

    # A grammos érték olvashatóbb: a forrás tonna/MWh-ban adja, ami számra ugyanaz, mint a g/kWh.
    co2 = _elso_ertek(_szam(co2_sor, "teny_hmke"), _szam(co2_sor, "becsult_hmke"))
    ki["szendioxid_g_kwh"] = round(co2 * 1000, 1) if co2 is not None else None
    ki["szendioxid_ido"] = co2_sor["ido"] if co2_sor is not None else None

    nap_egyutt = [v for v in (ki.get("ipari_pv"), ki.get("hmke")) if v is not None]
    ki["nap_egyutt"] = sum(nap_egyutt) if nap_egyutt else None
    alap = ki.get("terheles")
    if alap and ki["nap_egyutt"] is not None:
        # A háztartási napelem a mérőóra mögött termel, ezért a teljes igényhez hozzáadjuk.
        teljes_igeny = alap + (ki["hmke"] or 0)
        ki["nap_arany"] = round(ki["nap_egyutt"] / teljes_igeny * 100, 1)
        ki["teljes_igeny"] = round(teljes_igeny, 1)
    else:
        ki["nap_arany"] = None
        ki["teljes_igeny"] = None
    return ki


def mix_tabla(termeles: pd.DataFrame, hmke: pd.DataFrame, naptol: str | None = None) -> pd.DataFrame:
    """Rétegenkénti teljesítmény az ábrához: a bontás csoportosítva, a háztartási napelemmel.

    A csoportok összege nem egyenlő a hazai termeléssel: a MAVIR bontása átlagosan 90 MW-tal
    kevesebbet fed le. Ezért a hazai termelés és a terhelés külön oszlopként is itt marad,
    hogy vonalként rá lehessen rajzolni az ábrára.
    """
    if termeles is None or termeles.empty:
        return pd.DataFrame(columns=["ido", "unix"] + [k for k, _, _, _ in MIX])
    t = szamma(termeles, "termeles")
    if naptol:
        t = t[t["nap"] >= naptol]
    if t.empty:
        return pd.DataFrame(columns=["ido", "unix"] + [k for k, _, _, _ in MIX])

    ki = pd.DataFrame({"unix": t["unix"].values, "ido": t["ido"].values})
    for kulcs, _, _, mezok in MIX + [EGYEB_CSOPORT]:
        tagok = [m for m in mezok if m in t.columns]
        ki[kulcs] = t[tagok].sum(axis=1, min_count=1).values if tagok else 0.0
    for mezo in ("hazai_termeles", "terheles", "szaldo", "korrekcio"):
        ki[mezo] = t[mezo].values if mezo in t.columns else None

    ki["hmke_pv"] = 0.0
    if hmke is not None and not hmke.empty:
        h = szamma(hmke, "hmke")[["unix", "teny"]].dropna(subset=["unix", "teny"])
        if not h.empty:
            ki = ki.merge(h, on="unix", how="left", suffixes=("", "_h"))
            ki["hmke_pv"] = pd.to_numeric(ki.pop("teny"), errors="coerce").fillna(0.0)
            # A háztartási adat néha egy negyedórával le van maradva. Az utolsó ilyen sorokat
            # elhagyjuk, különben az ábra végén nullára esne a napelemes réteg.
            ki = ki[ki["unix"] <= int(h["unix"].max())]
    return ki.sort_values("unix").reset_index(drop=True)


def terv_teny(hmke: pd.DataFrame, naptol: str | None = None) -> pd.DataFrame:
    """A háztartási napelem előrejelzése és becsült ténye, az eltéréssel."""
    if hmke is None or hmke.empty:
        return pd.DataFrame(columns=["ido", "unix", "terv_da", "terv_urt", "teny", "elteres"])
    t = szamma(hmke, "hmke")
    if naptol:
        t = t[t["nap"] >= naptol]
    if t.empty:
        return pd.DataFrame(columns=["ido", "unix", "terv_da", "terv_urt", "teny", "elteres"])
    ki = t[["ido", "unix", "terv_da", "terv_urt", "teny"]].copy()
    ki["elteres"] = ki["teny"] - ki["terv_da"]
    return ki.reset_index(drop=True)


NAPI_HMKE_OSZLOPOK = ["nap", "teny_mwh", "terv_mwh", "urt_mwh", "elteres_szazalek", "csucs_mw"]


def napi_hmke(hmke: pd.DataFrame) -> pd.DataFrame:
    """Napi energia a háztartási napelemekből (MWh), és az előrejelzés napi hibája.

    Csak azokat a negyedórákat veszi figyelembe, amelyekre már van becsült tény: a nap
    hátralévő részére szóló előrejelzés beszámítása hamis eltérést mutatna.
    """
    if hmke is None or hmke.empty:
        return pd.DataFrame(columns=NAPI_HMKE_OSZLOPOK)
    t = szamma(hmke, "hmke").dropna(subset=["teny"])
    if t.empty:
        return pd.DataFrame(columns=NAPI_HMKE_OSZLOPOK)
    sorok = []
    for nap, csoport in t.groupby("nap", sort=True):
        teny = float(csoport["teny"].sum()) / 4  # negyedórás teljesítményből energia
        terv = float(csoport["terv_da"].fillna(0).sum()) / 4
        urt = float(csoport["terv_urt"].fillna(0).sum()) / 4
        sorok.append({"nap": nap, "teny_mwh": round(teny, 1), "terv_mwh": round(terv, 1),
                      "urt_mwh": round(urt, 1),
                      "elteres_szazalek": round((teny / terv - 1) * 100, 1) if terv else None,
                      "csucs_mw": round(float(csoport["teny"].max()), 1)})
    return pd.DataFrame(sorok, columns=NAPI_HMKE_OSZLOPOK)
