"""Pruebas sin red ni render: python3 tests/test_series.py
- una semana simulada: 5 series DISTINTAS por dia (una de cada), orden barajado, primer lugar distinto al ultimo de ayer
- dedupe de temas dentro de cada serie, catalogo >= 300 temas, variedad de frutas sin repetir combos"""
import sys, collections, itertools
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import series, topics, variety


def sim(days=7, slots=5, start="2026-12-14"):
    import datetime as dt
    h = {"used": [], "plans": {}, "topics": {}}
    d0 = dt.date.fromisoformat(start)
    log = []
    for k in range(days):
        day = (d0 + dt.timedelta(days=k)).isoformat()
        todays = []
        for slot in range(slots):
            sid = series.next_series(day, h)
            assert sid, (day, slot)
            ctx = series.pick_context(sid, h, seed=hash((day, slot)) & 0xFFFFFF) if sid != "frutas" else variety.pick(seed=k * 10 + slot, hist={"used": [u for u in h["used"] if u.get("series") == "frutas"]})
            ctx["series"] = sid
            if sid == "frutas":
                h["used"].append({**{x: ctx[x] for x in variety.KEYS}, "seed": ctx["seed"], "series": "frutas", "day": day})
            else:
                series.record(ctx, f"t{k}{slot}", "h", k * 10 + slot, day=day, hist=h, save_now=False)
            todays.append(sid)
        assert series.next_series(day, h) is None, "despues de 5 videos no debe tocar otra serie"
        log.append((day, todays))
    return h, log


def main():
    assert topics.total() >= 300, topics.total()
    assert set(topics.RAW) == {"datos_raros", "animales_curiosos", "inventos_locos", "espacio_curioso"}
    h, log = sim()
    for day, s in log:
        assert len(s) == 5 and len(set(s)) == 5 and set(s) == set(series.ORDER), (day, s)
    orders = [tuple(s) for _, s in log]
    assert len(set(orders)) >= 4, "el orden debe barajarse entre dias"
    for (_, a), (_, b) in zip(log, log[1:]):
        assert a[-1] != b[0], ("el primero de hoy repite el ultimo de ayer", a, b)
    # dedupe de temas dentro de cada serie
    for sid in set(series.ORDER) - {"frutas"}:
        t = [u["topic_id"] for u in h["used"] if u["series"] == sid]
        assert len(t) == len(set(t)) == 7, (sid, t)
    # un mes: sin repetir tema mientras queden temas, y sin repetir combos de frutas
    h2, _ = sim(days=30)
    for sid in set(series.ORDER) - {"frutas"}:
        t = [u["topic_id"] for u in h2["used"] if u["series"] == sid]
        assert len(t) == len(set(t)) == 30
    fr = [tuple(u[k] for k in variety.KEYS) for u in h2["used"] if u["series"] == "frutas"]
    assert len(fr) == len(set(fr)) == 30
    # el orden de un dia es estable (reproducible) y se guarda
    assert series.day_plan("2026-12-14", h) == series.day_plan("2026-12-14", h)
    # si una serie falla, el siguiente slot reintenta esa misma serie (no se registra)
    hh = {"used": [], "plans": {}, "topics": {}}
    first = series.next_series("2027-01-01", hh)
    assert series.next_series("2027-01-01", hh) == first
    # tema: ninguno de los 4 catalogos repite texto
    allt = [t[1] for k in topics.RAW for t in topics.topics(k)]
    assert len(allt) == len(set(allt))
    print("OK:", topics.total(), "temas;", variety.total_combinations(), "combos de frutas; semana:")
    for day, s in log:
        print(" ", day, s)


if __name__ == "__main__":
    main()
