"""A MAVIR rtdwweb adatainak feldolgozása. Futtatás: python -m pytest -q

A próbák valódi táblázatfájlt építenek, ugyanolyan fejléccel és időbélyeggel, ahogyan a
rendszerirányító adja, így a feldolgozás a tényleges formátumon van ellenőrizve.
"""

import io
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import pytest
from openpyxl import Workbook

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import beallitas as B  # noqa: E402
import mavir as MV  # noqa: E402


def xlsx(fejlecek: list[str], sorok: list[list]) -> bytes:
    """Olyan táblázat, amilyet a MAVIR exportja ad: egy munkalap, első sor a fejléc."""
    munkafuzet = Workbook()
    lap = munkafuzet.active
    lap.title = "Exportált adatok"
    lap.append(["Időpont"] + fejlecek)
    for sor in sorok:
        lap.append(sor)
    puffer = io.BytesIO()
    munkafuzet.save(puffer)
    return puffer.getvalue()


TERMELES_FEJLEC = list(MV.TERMELES_MEZOK)
HMKE_FEJLEC = list(MV.HMKE_MEZOK)


def termeles_fajl(kezdet="2026.12.29 11:15:00 +0100", darab=4) -> bytes:
    sorok = []
    mikor = pd.Timestamp(datetime.strptime(kezdet, "%Y.%m.%d %H:%M:%S %z"))
    for i in range(darab):
        ertekek = [5300 + i, 5250 + i, 4100 + i, 2058.0, 122.9, 291.5, 0, -0.05, 54.4, 92.9,
                   1250.3 + i * 10, 13.7, 12.3, 0, 16.7, 65.6, 1138.8, 76.1]
        sorok.append([mikor.strftime("%Y.%m.%d %H:%M:%S %z")] + ertekek)
        mikor += pd.Timedelta(minutes=15)
    return xlsx(TERMELES_FEJLEC, sorok)


def test_feldolgoz_felismeri_az_oszlopokat():
    t = MV.feldolgoz(termeles_fajl(), "termeles")
    assert list(t.columns) == MV.TERMELES_OSZLOPOK
    assert len(t) == 4
    assert t["atom"].iloc[0] == 2058.0
    assert t["ipari_pv"].iloc[3] == 1280.3
    assert t["korrekcio"].iloc[0] == 76.1


def test_feldolgoz_idopontja_helyi_ido_es_masodperc():
    t = MV.feldolgoz(termeles_fajl(), "termeles")
    assert t["ido"].iloc[0] == "2026-12-29 11:15"
    assert t["nap"].iloc[0] == "2026-12-29"
    assert t["negyedora"].iloc[1] == "11:30"
    # Az időbélyeg másodpercben van, tehát két negyedóra között pontosan 900 a különbség.
    assert int(t["unix"].iloc[1]) - int(t["unix"].iloc[0]) == 900
    varhato = int(pd.Timestamp("2026-12-29 11:15", tz=B.IDOZONA).timestamp())
    assert int(t["unix"].iloc[0]) == varhato


def test_feldolgoz_turi_a_dupla_szokozt_es_a_hianyzo_oszlopot():
    """A forrás fejlécében előfordul dupla szóköz, és egy-egy oszlop el is maradhat."""
    fejlec = [f.replace(" - ", " -  ") for f in HMKE_FEJLEC[:4]]
    adat = xlsx(fejlec, [["2026.12.29 15:15:00 +0100", 3062, 226, 274, 157]])
    t = MV.feldolgoz(adat, "hmke")
    assert t["beepitett"].iloc[0] == 3062
    assert t["terv_urt"].iloc[0] == 157
    assert pd.isna(t["teny"].iloc[0])        # a hiányzó oszlop üresen marad, nem hiba


def test_feldolgoz_elhagyja_a_teljesen_ures_sorokat():
    """A jövő felé a táblázat üres sorokat is tartalmaz; azok nem hordoznak információt."""
    sorok = [["2026.12.29 11:15:00 +0100", 3062, 226, 274, 157, 150],
             ["2026.12.29 11:30:00 +0100", None, None, None, None, None]]
    t = MV.feldolgoz(xlsx(HMKE_FEJLEC, sorok), "hmke")
    assert len(t) == 1


def test_feldolgoz_ures_fajlbol_ures_tablat_ad():
    t = MV.feldolgoz(xlsx(TERMELES_FEJLEC, []), "termeles")
    assert t.empty and list(t.columns) == MV.TERMELES_OSZLOPOK


def test_feldolgoz_rossz_tartalomra_erthetoen_hibazik():
    with pytest.raises(MV.MavirHiba):
        MV.feldolgoz(b"ez nem tablazat", "termeles")


def test_egyesit_az_ujat_tartja_meg_es_vag_a_megorzesi_ablak():
    regi = MV.feldolgoz(termeles_fajl("2026.12.20 10:00:00 +0100", 4), "termeles")
    uj = MV.feldolgoz(termeles_fajl("2026.12.29 11:15:00 +0100", 4), "termeles")
    egyben = MV.egyesit(regi, uj, "termeles", megorzes=3)
    assert len(egyben) == 4                   # a kilenc nappal korábbi rész kiesik
    assert egyben["nap"].min() == "2026-12-29"
    # Ugyanazt az adatot kétszer beírva nem keletkezik duplikátum
    assert len(MV.egyesit(uj, uj, "termeles")) == 4


def test_aktualis_osszeadja_a_ketfele_napelemet():
    termeles = MV.feldolgoz(termeles_fajl(), "termeles")
    hmke = MV.feldolgoz(xlsx(HMKE_FEJLEC,
                             [["2026.12.29 12:00:00 +0100", 3062, 500, 480, 460, 450]]), "hmke")
    co2 = MV.feldolgoz(xlsx(list(MV.SZENDIOXID_MEZOK),
                            [["2026.12.29 12:00:00 +0100", 0.041, 0.040, 0.031, 0.030]]),
                       "szendioxid")
    a = MV.aktualis(termeles, hmke, co2)
    assert a["hmke"] == 450
    assert a["nap_egyutt"] == pytest.approx(a["ipari_pv"] + 450)
    # A grammos érték a tonna/MWh ezerszerese
    assert a["szendioxid_g_kwh"] == 30.0
    # A háztartási termelés a mérőóra mögött van, ezért a teljes igényhez hozzáadódik
    assert a["teljes_igeny"] == pytest.approx(a["terheles"] + 450)


def test_mix_tabla_rakja_a_haztartasi_napelemet_a_retegek_tetejere():
    termeles = MV.feldolgoz(termeles_fajl(), "termeles")
    hmke = MV.feldolgoz(xlsx(HMKE_FEJLEC, [
        ["2026.12.29 11:15:00 +0100", 3062, 500, 480, 460, 450],
        ["2026.12.29 11:30:00 +0100", 3062, 510, 490, 470, 460]]), "hmke")
    mix = MV.mix_tabla(termeles, hmke)
    # A háztartási adat két negyedórára van meg, tehát az ábra sem mehet tovább: különben
    # a napelemes réteg a végén nullára esne, mintha lement volna a nap.
    assert len(mix) == 2
    assert list(mix["hmke_pv"]) == [450, 460]
    assert mix["szen"].iloc[0] == pytest.approx(122.9 + 0 + -0.05)


def test_napi_hmke_csak_a_tenyadatos_negyedorakat_hasonlitja():
    sorok = [["2026.12.29 11:15:00 +0100", 3062, 400, 390, 380, 200],
             ["2026.12.29 11:30:00 +0100", 3062, 400, 390, 380, 200],
             ["2026.12.29 11:45:00 +0100", 3062, 400, 390, 380, None]]
    napi = MV.napi_hmke(MV.feldolgoz(xlsx(HMKE_FEJLEC, sorok), "hmke"))
    assert len(napi) == 1
    assert napi["teny_mwh"].iloc[0] == pytest.approx(100.0)   # 2 × 200 MW negyedóra
    assert napi["terv_mwh"].iloc[0] == pytest.approx(200.0)   # a harmadik sor nem számít bele
    assert napi["elteres_szazalek"].iloc[0] == pytest.approx(-50.0)


def test_leker_cime_es_parameterei(monkeypatch):
    """A lekérés a MAVIR címét és ezredmásodperces időpontjait használja."""
    rogzitett = {}

    class Valasz:
        status_code = 200
        content = termeles_fajl()

    def hamis_keres(cim, parameterek=None, nev="", fejlec=None):
        rogzitett.update(cim=cim, parameterek=parameterek, fejlec=fejlec)
        return Valasz()

    monkeypatch.setattr(MV.F, "keres", hamis_keres)
    kezdet = datetime(2026, 12, 29, 11, 0)
    veg = datetime(2026, 12, 30, 11, 0)
    t = MV.leker("termeles", kezdet, veg)
    assert rogzitett["cim"].endswith("/14699/export")
    assert rogzitett["parameterek"]["exportType"] == "xlsx"
    assert rogzitett["parameterek"]["period"] == 15
    # Ezredmásodperc, helyi időzónával értelmezve
    assert rogzitett["parameterek"]["fromTime"] == MV._ms(kezdet)
    assert (rogzitett["parameterek"]["toTime"]
            - rogzitett["parameterek"]["fromTime"]) == 24 * 3600 * 1000
    assert "Referer" in (rogzitett["fejlec"] or {})
    assert not t.empty


def test_leker_mind_tulel_egy_kieso_adatsort(monkeypatch):
    def neha_rossz(adatsor, kezdet, veg, perc=15):
        if adatsor == "szendioxid":
            raise MV.MavirHiba("MAVIR HTTP 503")
        return MV.feldolgoz(termeles_fajl(), "termeles") if adatsor == "termeles" \
            else MV.ures("hmke")

    monkeypatch.setattr(MV, "leker", neha_rossz)
    tablak, hibak = MV.leker_mind(datetime(2026, 12, 29), datetime(2026, 12, 30))
    assert not tablak["termeles"].empty
    assert tablak["szendioxid"].empty
    assert any("szendioxid" in h for h in hibak)
