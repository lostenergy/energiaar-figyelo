"""A háttérgyűjtő: összefésülés, írás és frissesség. Futtatás: python -m pytest -q"""

import json
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import beallitas as B  # noqa: E402
import forrasok as F  # noqa: E402
import gyujto as GY  # noqa: E402
import hirek as HI  # noqa: E402
import hupx as HU  # noqa: E402
import mavir as MV  # noqa: E402

MA = date.today()


def mavir_tabla(adatsor, kezdet, veg, perc=15):
    """Egyszerű próbaadat a rendszerirányító adatsoraihoz, negyedórás bontásban."""
    ertekek = {"termeles": {"terheles": 5000.0, "hazai_termeles": 4200.0, "atom": 2000.0,
                            "foldgaz": 900.0, "ipari_pv": 600.0, "szel": 300.0,
                            "szaldo": 800.0},
               "szendioxid": {"teny": 0.03, "teny_hmke": 0.029, "becsult": 0.031,
                              "becsult_hmke": 0.03},
               "hmke": {"beepitett": 3000.0, "terv_da": 250.0, "terv_urt": 210.0, "teny": 200.0}}
    sorok, mikor = [], pd.Timestamp(kezdet).tz_convert(B.IDOZONA)
    vegpont = pd.Timestamp(veg).tz_convert(B.IDOZONA)
    while mikor < vegpont:
        sor = {mezo: None for mezo in MV.MEZOK[adatsor].values()}
        sor.update(ertekek[adatsor])
        sor.update({"unix": int(mikor.timestamp()), "ido": mikor.strftime("%Y-%m-%d %H:%M"),
                    "nap": mikor.strftime("%Y-%m-%d"), "negyedora": mikor.strftime("%H:%M")})
        sorok.append(sor)
        mikor += pd.Timedelta(minutes=perc)
    return pd.DataFrame(sorok, columns=MV.OSZLOPOK[adatsor])


def hatarkeresztezo_valasz(kezdet, veg):
    """Óránkénti határkeresztező áramlás próbaadatként."""
    mikor = pd.Timestamp(kezdet).tz_localize(B.IDOZONA) if pd.Timestamp(kezdet).tz is None \
        else pd.Timestamp(kezdet)
    idok = [int((mikor + pd.Timedelta(hours=o)).timestamp()) for o in range(24)]
    return {"unix_seconds": idok,
            "countries": [{"name": "Slovakia", "data": [900] * 24},
                          {"name": "Austria", "data": [200] * 24},
                          {"name": "Serbia", "data": [-100] * 24}]}


def arak(kezdet, veg, szakasz_nap=60):
    """Negyedórás árak a kért napokra, egyszerű, felismerhető értékekkel."""
    sorok, nap = [], kezdet
    while nap <= min(veg, MA):
        kezd = int(pd.Timestamp(f"{nap} 00:00", tz=B.IDOZONA).timestamp())
        for qh in range(96):
            sorok.append({"unix": kezd + qh * 900, "ar": 100.0 + qh / 10, "perc": 15})
        nap += timedelta(days=1)
    if not sorok:
        return F.ures(F.VILLAMOS_OSZLOPOK)
    t = pd.DataFrame(sorok)
    helyi = pd.to_datetime(t["unix"], unit="s", utc=True).dt.tz_convert(B.IDOZONA)
    t["ido"] = helyi.dt.strftime("%Y-%m-%d %H:%M")
    t["nap"] = helyi.dt.strftime("%Y-%m-%d")
    t["negyedora"] = helyi.dt.strftime("%H:%M")
    t["ora"] = helyi.dt.hour
    return t[F.VILLAMOS_OSZLOPOK]


def termeles(kezdet, veg, szakasz_nap=30):
    sorok, nap = [], kezdet
    while nap <= min(veg, MA):
        kezd = int(pd.Timestamp(f"{nap} 00:00", tz=B.IDOZONA).timestamp())
        for qh in range(96):
            helyi = pd.Timestamp(kezd + qh * 900, unit="s", tz="UTC").tz_convert(B.IDOZONA)
            sorok.append({"unix": kezd + qh * 900, "ido": helyi.strftime("%Y-%m-%d %H:%M"),
                          "nap": nap.isoformat(), "ora": helyi.hour, "perc": 15,
                          "atom": 1800.0, "foldgaz": 1000.0, "egyeb_fosszilis": 200.0,
                          "egyeb_megujulo": 300.0, "szel": 400.0, "napenergia": 500.0,
                          "fogyasztas": 5000.0, "nettó_import": 800.0, "megujulo_arany": 24.0})
        nap += timedelta(days=1)
    return pd.DataFrame(sorok, columns=F.TERMELES_OSZLOPOK)


def gaz_masnapi():
    return pd.DataFrame([{"kulcs": f"{MA.isoformat()}|DA", "kereskedesi_nap": MA.isoformat(),
                          "termek": "DA", "szallitas_kezdete": MA.isoformat() + " 06:00",
                          "szallitas_vege": MA.isoformat() + " 06:00", "mennyiseg_mwh": 40000.0,
                          "kotesek": 25, "atlagar": 70.0, "ceerep": 69.9,
                          "ceerep_valtozas": -0.3}], columns=F.GAZ_MASNAPI_OSZLOPOK)


def gaz_napon_belul(most=None):
    return pd.DataFrame([{"kulcs": f"{MA.isoformat()}|3", "gaznap": MA.isoformat(), "gazora": 3,
                          "mennyiseg_mwh": 320.0, "atlagar": 70.4, "valtozas": 0.2}],
                        columns=F.GAZ_NAPON_BELUL_OSZLOPOK)


def hirek_valasz(napok=10, darab=10):
    return {"hirek": pd.DataFrame([{"terulet": "magyar", "ido": pd.Timestamp.now(tz="UTC"),
                                    "cim": "Drágul a gáz", "link": "https://p/1",
                                    "forras": "Próba", "pont": 2}], columns=HI.OSZLOPOK),
            "hibak": [], "forrasok": 9}


@pytest.fixture
def forrasok(monkeypatch):
    monkeypatch.setattr(F, "leker_villamos", arak)
    monkeypatch.setattr(F, "leker_termeles", termeles)
    monkeypatch.setattr(F, "leker_gaz_masnapi", gaz_masnapi)
    monkeypatch.setattr(F, "leker_gaz_napon_belul", gaz_napon_belul)
    monkeypatch.setattr(F, "leker_arfolyam", lambda: {"arfolyam": 390.0, "forras": "próba",
                                                      "nap": MA.isoformat()})
    monkeypatch.setattr(HU, "leker_arak", lambda k, v: arak(k, v).assign(forgalom=2000.0))
    monkeypatch.setattr(HU, "leker_kiesesek", lambda nap: HU.ures_kiesesek())
    monkeypatch.setattr(HI, "osszegyujt", lambda **k: hirek_valasz())
    monkeypatch.setattr(MV, "leker", mavir_tabla)
    monkeypatch.setattr(F, "leker_hatarkeresztezo", hatarkeresztezo_valasz)


def test_gyujtes_letrehozza_a_fajlokat(tmp_path, forrasok):
    allapot = GY.fut(tmp_path)
    assert allapot["hibak"] == []
    assert (tmp_path / "data/villamos_napi.csv").exists()
    assert (tmp_path / "data/villamos_15perc.csv").exists()
    assert (tmp_path / "data/gaz_masnapi.csv").exists()
    assert (tmp_path / "data/termeles_napi.csv").exists()
    assert (tmp_path / "data/hirek.csv").exists()
    assert (tmp_path / "data/mavir_termeles.csv").exists()
    assert (tmp_path / "data/mavir_hmke.csv").exists()
    assert (tmp_path / "data/hatarkeresztezo.csv").exists()
    allapot_fajl = json.loads((tmp_path / GY.ALLAPOT_FAJL).read_text(encoding="utf-8"))
    assert allapot_fajl["napok"] > 300          # az első kör a hosszú előzményt is lehozza
    assert allapot_fajl["arfolyam"]["arfolyam"] == 390.0
    assert GY.friss_e(allapot_fajl)             # a frissen írt állapot friss


def test_masodik_kor_nem_ir_ha_nincs_valtozas(tmp_path, forrasok):
    GY.fut(tmp_path)
    masodik = GY.fut(tmp_path)
    # a napló időbélyeget kaphat, de az áradatok nem íródnak újra
    assert "data/villamos_napi.csv" not in masodik["irt_fajlok"]
    assert "data/gaz_masnapi.csv" not in masodik["irt_fajlok"]


def test_egy_forras_kiesese_nem_allitja_meg_a_tobbit(tmp_path, forrasok, monkeypatch):
    def rossz():
        raise F.ForrasHiba("CEEGEX nem érhető el")

    monkeypatch.setattr(F, "leker_gaz_masnapi", rossz)
    allapot = GY.fut(tmp_path)
    assert any("CEEGEX" in h for h in allapot["hibak"])
    assert (tmp_path / "data/villamos_napi.csv").exists()   # az árak attól még megvannak


def test_megorzi_a_korabbi_elozmenyt(tmp_path, forrasok):
    """A gyűjtés nem törölheti a tárolóban lévő régi napokat."""
    (tmp_path / "data").mkdir(parents=True)
    (tmp_path / "data/villamos_napi.csv").write_text(
        "nap,zsinor,csucs,csucson_kivul,min_ar,min_ido,max_ar,max_ido,idoszakok\n"
        "2020-01-01,42.0,44.0,40.0,30.0,03:00,55.0,19:00,96\n", encoding="utf-8")
    GY.fut(tmp_path)
    napi = (tmp_path / "data/villamos_napi.csv").read_text(encoding="utf-8")
    assert "2020-01-01,42.0" in napi


def test_friss_e_hatarok():
    most = pd.Timestamp.now(tz=B.IDOZONA)
    assert GY.friss_e({"frissitve": most.strftime("%Y-%m-%d %H:%M:%S%z")})
    assert GY.friss_e({"frissitve": (most - pd.Timedelta(minutes=40)).strftime("%Y-%m-%d %H:%M:%S%z")})
    assert not GY.friss_e({"frissitve": (most - pd.Timedelta(hours=3)).strftime("%Y-%m-%d %H:%M:%S%z")})
    assert not GY.friss_e({"frissitve": (most + pd.Timedelta(hours=2)).strftime("%Y-%m-%d %H:%M:%S%z")})
    assert not GY.friss_e({}) and not GY.friss_e(None)
    assert not GY.friss_e({"frissitve": "nem dátum"})
    # időzóna nélküli jelölést helyi időnek vesszük
    assert GY.friss_e({"frissitve": most.strftime("%Y-%m-%d %H:%M:%S")})
