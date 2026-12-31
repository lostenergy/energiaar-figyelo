"""Háttérgyűjtő: az adatokat akkor is összeszedi, ha senki nem nyitja meg az oldalt.

Ez a program nem jelenít meg semmit. Lekéri a forrásokat, összefésüli a tárolóban lévő
állapottal, és visszaírja a fájlokat. A GitHub futtatja magától, félóránként.

Miért jó ez:

- az előzmény hézagmentes lesz, mert nem a megnyitás gyűjti az adatot,
- az oldal gyorsabban nyílik, mert kész adatot talál,
- a holnapi ár akkor is bekerül, ha aznap senki nem nézte meg az alkalmazást.

Futtatás: python gyujto.py [mappa]
A mappa az, ahová a data könyvtár kerül; alapértelmezésben az aktuális könyvtár.
"""

from __future__ import annotations

import json
import sys
import traceback
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

import beallitas as B
import forrasok as F
import hirek as HI
import hupx as HU
import kibocsatas as K
import mavir as MV
import megfigyeles as M
import szamitas as S
import tarolas as T
import termeles as TE

# Melyik tábla melyik fájlba kerül. Ugyanazok az útvonalak, amiket az alkalmazás is olvas.
FAJLOK = {
    "napi": "data/villamos_napi.csv",
    "negyedora": "data/villamos_15perc.csv",
    "gaz": "data/gaz_masnapi.csv",
    "gaz_wd": "data/gaz_napon_belul.csv",
    "termeles_napi": "data/termeles_napi.csv",
    "kiesesek": "data/kiesesek.csv",
    "hirek": "data/hirek.csv",
    "naplo": "data/megfigyelesek.csv",
    "mavir_termeles": "data/mavir_termeles.csv",
    "mavir_szendioxid": "data/mavir_szendioxid.csv",
    "mavir_hmke": "data/mavir_hmke.csv",
    "hatarkeresztezo": "data/hatarkeresztezo.csv",
}
ALLAPOT_FAJL = "data/allapot.json"
NEGYEDORA_MEGORZES = 70  # ennyi napnyi negyedórás árat őrzünk meg részletesen


def friss_e(allapot: dict, percek: int = 45) -> bool:
    """Elég friss-e a gyűjtő munkája ahhoz, hogy ne kelljen élőben lekérni semmit.

    A jövőbe mutató időpontot is elutasítja, mert az órák elcsúszására utal.
    """
    jel = (allapot or {}).get("frissitve")
    if not jel:
        return False
    try:
        mikor = pd.Timestamp(jel)
    except (ValueError, TypeError):
        return False
    if mikor.tzinfo is None:
        mikor = mikor.tz_localize(B.IDOZONA)
    kor = (pd.Timestamp.now(tz=B.IDOZONA) - mikor).total_seconds() / 60
    return -5 <= kor <= percek


def _olvas(mappa: Path, utvonal: str, oszlopok: list[str]) -> pd.DataFrame:
    fajl = mappa / utvonal
    if not fajl.exists():
        return F.ures(oszlopok)
    return T.szoveg_tablava(fajl.read_text(encoding="utf-8"), oszlopok)


def _ir(mappa: Path, utvonal: str, tabla: pd.DataFrame) -> bool:
    """Csak akkor ír, ha tényleg változott; így a tárolóban nem lesz üres változás."""
    if tabla is None or tabla.empty:
        return False
    fajl = mappa / utvonal
    uj = T.tabla_szovegge(tabla)
    if fajl.exists() and fajl.read_text(encoding="utf-8") == uj:
        return False
    fajl.parent.mkdir(parents=True, exist_ok=True)
    fajl.write_text(uj, encoding="utf-8")
    return True


def _szamma(tabla: pd.DataFrame, oszlopok: list[str]) -> pd.DataFrame:
    for oszlop in oszlopok:
        if oszlop in tabla.columns:
            tabla[oszlop] = pd.to_numeric(tabla[oszlop], errors="coerce")
    return tabla


def villamos(mappa: Path, ma: date, hibak: list) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Negyedórás árak és napi összesítés, a tőzsde és a tartalék forrás összefésülésével."""
    tarolt = _olvas(mappa, FAJLOK["negyedora"], F.VILLAMOS_OSZLOPOK)
    tarolt_napi = _szamma(_olvas(mappa, FAJLOK["napi"], S.NAPI_OSZLOPOK),
                          ["zsinor", "csucs", "csucson_kivul", "min_ar", "max_ar", "idoszakok"])
    reszek = [tarolt]

    van_elozmeny = (not tarolt_napi.empty
                    and tarolt_napi["nap"].max() >= (ma - timedelta(days=5)).isoformat()
                    and len(tarolt_napi) >= B.ELOZMENY_NAP * 0.6)
    if not van_elozmeny:
        try:
            kezdet = ma - timedelta(days=B.ELOZMENY_NAP)
            reszek.append(F.leker_villamos(kezdet, ma - timedelta(days=B.FRISS_NAP + 1)))
        except Exception as e:
            hibak.append(f"Villamos előzmény: {e}")
    try:
        reszek.append(F.leker_villamos(ma - timedelta(days=B.FRISS_NAP), ma + timedelta(days=2)))
    except Exception as e:
        hibak.append(f"Villamos árak: {e}")
    try:
        tozsde = HU.leker_arak(ma - timedelta(days=B.FRISS_NAP), ma + timedelta(days=2))
        if not tozsde.empty:
            reszek.append(tozsde[F.VILLAMOS_OSZLOPOK])
    except Exception as e:
        hibak.append(f"HUPX: {e}")

    egyben = F.egyesit(reszek, "unix")
    if egyben.empty:
        return tarolt, tarolt_napi

    szamolt = S.napi_osszesites(egyben)
    napi = pd.concat([t for t in (tarolt_napi, szamolt) if not t.empty], ignore_index=True)
    napi = napi.drop_duplicates("nap", keep="last").sort_values("nap").reset_index(drop=True)

    # A részletes negyedórás árakból csak a közelmúltat őrizzük meg, hogy a fájl kezelhető maradjon.
    hatar = (ma - timedelta(days=NEGYEDORA_MEGORZES)).isoformat()
    return egyben[egyben["nap"] >= hatar].reset_index(drop=True), napi


def termeles(mappa: Path, ma: date, hibak: list) -> pd.DataFrame:
    tarolt = _szamma(_olvas(mappa, FAJLOK["termeles_napi"], TE.NAPI_OSZLOPOK),
                     [o for o in TE.NAPI_OSZLOPOK if o != "nap"])
    hosszu_kell = (tarolt.empty or len(tarolt) < 45
                   or tarolt["nap"].max() < (ma - timedelta(days=4)).isoformat())
    try:
        if hosszu_kell:
            regebbi = F.leker_termeles(ma - timedelta(days=B.TERMELES_ELOZMENY_NAP),
                                       ma - timedelta(days=4))
            tarolt = TE.egyesit_napi(tarolt, TE.napi_osszesites(regebbi))
        friss = F.leker_termeles(ma - timedelta(days=3), ma)
        return TE.egyesit_napi(tarolt, TE.napi_osszesites(friss))
    except Exception as e:
        hibak.append(f"Termelés: {e}")
        return tarolt


def mavir(mappa: Path, ma: date, hibak: list) -> dict[str, pd.DataFrame]:
    """A rendszerirányító három adatsora: termelési bontás, szén-dioxid, háztartási napelem.

    Mindegyikből egy gördülő ablakot őrzünk meg, mert negyedórás adatról van szó, és a
    régebbi részletek már nem érdekesek.
    """
    kezdet, veg = MV.napok(ma, B.MAVIR_NAP)
    friss, uj_hibak = MV.leker_mind(kezdet, veg)
    hibak.extend(uj_hibak)
    ki = {}
    for adatsor in MV.ADATSOR:
        tarolt = MV.szamma(_olvas(mappa, FAJLOK[f"mavir_{adatsor}"], MV.OSZLOPOK[adatsor]), adatsor)
        ki[adatsor] = MV.egyesit(tarolt, friss.get(adatsor), adatsor, B.MAVIR_MEGORZES)
    return ki


def hatarkeresztezo(mappa: Path, ma: date, hibak: list) -> pd.DataFrame:
    """Honnan jön a behozott áram. Ebből számolható a hálózat valódi szén-dioxid-tartalma."""
    tarolt = K.szamma_aramlas(_olvas(mappa, FAJLOK["hatarkeresztezo"], K.ARAMLAS_OSZLOPOK))
    try:
        friss = K.aramlas_tabla(F.leker_hatarkeresztezo(ma - timedelta(days=B.MAVIR_NAP), ma))
    except Exception as e:
        hibak.append(f"Határkeresztező áramlás: {e}")
        friss = K.ures_aramlas()
    return K.egyesit_aramlas(tarolt, friss, B.MAVIR_MEGORZES)


def gaz(mappa: Path, hibak: list) -> tuple[pd.DataFrame, pd.DataFrame]:
    masnapi = _olvas(mappa, FAJLOK["gaz"], F.GAZ_MASNAPI_OSZLOPOK)
    napon_belul = _olvas(mappa, FAJLOK["gaz_wd"], F.GAZ_NAPON_BELUL_OSZLOPOK)
    try:
        masnapi = F.egyesit([masnapi, F.leker_gaz_masnapi()], "kulcs")
    except Exception as e:
        hibak.append(f"CEEGEX másnapi: {e}")
    try:
        napon_belul = F.egyesit([napon_belul, F.leker_gaz_napon_belul()], "kulcs")
    except Exception as e:
        hibak.append(f"CEEGEX napon belül: {e}")
    return (_szamma(masnapi, ["mennyiseg_mwh", "kotesek", "atlagar", "ceerep", "ceerep_valtozas"]),
            _szamma(napon_belul, ["gazora", "mennyiseg_mwh", "atlagar", "valtozas"]))


def kiesesek(ma: date, hibak: list) -> pd.DataFrame:
    try:
        return HU.leker_kiesesek(ma)
    except Exception as e:
        hibak.append(f"Kiesések: {e}")
        return HU.ures_kiesesek()


def hirek(hibak: list) -> pd.DataFrame:
    try:
        gyujtes = HI.osszegyujt(napok=B.HIREK_NAP, darab=B.HIREK_DARAB)
        hibak.extend(f"Hír: {h}" for h in gyujtes["hibak"])
        tabla = gyujtes["hirek"].copy()
        if not tabla.empty:
            tabla["ido"] = pd.to_datetime(tabla["ido"], utc=True).dt.strftime("%Y-%m-%d %H:%M%z")
        return tabla
    except Exception as e:
        hibak.append(f"Hírek: {e}")
        return pd.DataFrame(columns=HI.OSZLOPOK)


def naplo(mappa: Path, most: datetime, napi: pd.DataFrame, gaz_tabla: pd.DataFrame,
          termeles_napi: pd.DataFrame) -> pd.DataFrame:
    """A megfigyelési napló vezetése: mi volt új ebben a körben."""
    regi = _olvas(mappa, FAJLOK["naplo"], M.OSZLOPOK)
    hataridos = _olvas(mappa, "hataridos.csv", ["jegyzes_nap"])
    mutatok = {}
    if not napi.empty:
        utolso = napi.dropna(subset=["zsinor"]).tail(30)
        if not utolso.empty:
            mutatok["aram_30nap"] = float(utolso["zsinor"].mean())
    if not termeles_napi.empty and "nap_arany" in termeles_napi.columns:
        friss = pd.to_numeric(termeles_napi["nap_arany"], errors="coerce").dropna()
        if not friss.empty:
            mutatok["nap_arany"] = float(friss.tail(1).iloc[0])
    if not gaz_tabla.empty:
        da = gaz_tabla[gaz_tabla["termek"] == "DA"].dropna(subset=["atlagar"]).tail(30)
        if not da.empty:
            mutatok["gaz_30nap"] = float(da["atlagar"].mean())
    uj = M.uj_esemenyek(regi, most, napi, gaz_tabla, hataridos, mutatok)
    return M.egyesit(regi, uj)


def fut(mappa: Path) -> dict:
    """Egy teljes gyűjtési kör. Visszaadja, mi változott és mi hibázott."""
    most = pd.Timestamp.now(tz=ZoneInfo(B.IDOZONA))
    ma = most.date()
    hibak: list[str] = []

    negyedora, napi = villamos(mappa, ma, hibak)
    termeles_napi = termeles(mappa, ma, hibak)
    mavir_tablak = mavir(mappa, ma, hibak)
    aramlas_tabla = hatarkeresztezo(mappa, ma, hibak)
    gaz_masnapi, gaz_napon_belul = gaz(mappa, hibak)
    kieses_tabla = kiesesek(ma, hibak)
    hir_tabla = hirek(hibak)
    naplo_tabla = naplo(mappa, most.to_pydatetime(), napi, gaz_masnapi, termeles_napi)

    irt = []
    for kulcs, tabla in (("negyedora", negyedora), ("napi", napi), ("gaz", gaz_masnapi),
                         ("gaz_wd", gaz_napon_belul), ("termeles_napi", termeles_napi),
                         ("kiesesek", kieses_tabla), ("hirek", hir_tabla), ("naplo", naplo_tabla),
                         ("hatarkeresztezo", aramlas_tabla),
                         *((f"mavir_{nev}", t) for nev, t in mavir_tablak.items())):
        try:
            if _ir(mappa, FAJLOK[kulcs], tabla):
                irt.append(FAJLOK[kulcs])
        except OSError as e:
            hibak.append(f"{FAJLOK[kulcs]}: {e}")

    # Az euró-forint árfolyam is ide kerül, így az alkalmazásnak semmit nem kell lekérnie.
    try:
        arfolyam = F.leker_arfolyam()
    except Exception as e:
        hibak.append(f"Árfolyam: {e}")
        arfolyam = {}

    allapot = {"frissitve": most.strftime("%Y-%m-%d %H:%M:%S%z"),
               "napok": int(len(napi)), "hibak": hibak, "irt_fajlok": irt,
               "arfolyam": arfolyam, "verzio": B.VERZIO}
    (mappa / ALLAPOT_FAJL).parent.mkdir(parents=True, exist_ok=True)
    (mappa / ALLAPOT_FAJL).write_text(json.dumps(allapot, ensure_ascii=False, indent=1) + "\n",
                                      encoding="utf-8")
    return allapot


def main() -> int:
    mappa = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    try:
        allapot = fut(mappa)
    except Exception:
        traceback.print_exc()
        return 1
    print(f"Gyűjtés kész: {allapot['napok']} napnyi előzmény, "
          f"{len(allapot['irt_fajlok'])} fájl változott.")
    for hiba in allapot["hibak"]:
        print("  figyelem:", hiba)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
