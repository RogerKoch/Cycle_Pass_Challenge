"""Auswertung einer Fahrt: Intervalle mit Soll aus dem Plan, Puls-Drift zwischen den Haelften (reine Funktionen)."""

MIN_BLOCK_SECONDS = 30  # kuerzere Bloecke sind Schnipsel der Erkennung
MATCH = 0.8  # so viel muessen sich Block und Planabschnitt gegenseitig decken
MIN_MINUTES = 20  # 30 min Fahrt abzueglich Einfahren
WARMUP_SECONDS = 10 * 60  # Einfahren wuerde die Drift kuenstlich erhoehen
MIN_WATTS = 50  # Minutenschnitt darunter ist Rollen oder Stillstand


def blocks(intervals: list[dict], segments: list[dict]) -> list[dict]:
    """Erkannte Intervalle, je mit Soll-Watt des passenden Planabschnitts.

    Args:
        intervals: Bloecke von intervals.icu ({"from", "to", "work", "watts", "hr"}, Zeiten in Sekunden).
        segments: Watt-Abschnitte der geplanten Einheit ({"from", "to", "low", "high"}).

    Returns:
        Bloecke mit "low"/"high" (None ohne passenden Abschnitt); leer, wenn es nichts zu vergleichen gibt.
    """
    result = []
    for block in intervals:
        length = block["to"] - block["from"]
        if length < MIN_BLOCK_SECONDS:
            continue
        match = None
        for segment in segments:
            overlap = min(block["to"], segment["to"]) - max(block["from"], segment["from"])
            if overlap >= MATCH * max(length, segment["to"] - segment["from"]):
                match = segment
        result.append({**block, "low": match and match["low"], "high": match and match["high"]})
    return result if len(result) > 1 else []  # ein Block = die ganze Fahrt


def half_comparison(streams: dict) -> dict | None:
    """Watt und Puls der 1. und 2. Haelfte samt Puls-Drift.

    Gezaehlt werden ganze Minuten nach dem Einfahren, ohne Rollen und Stillstand; die Haelften teilen diese
    Minuten, Pausen verschieben die Grenze also nicht. Watt ist der Schnitt samt Rollsekunden, damit er nicht
    von der Verdichtung (Fahrtlaenge) abhaengt.

    Returns:
        {"first": {"watts", "hr"}, "second": {...}, "drift": % weniger Watt je Herzschlag in der 2. Haelfte};
        None bei zu kurzer Fahrt oder ohne Leistung und Puls.
    """
    times = streams.get("time") or []
    watts, hr = streams.get("watts"), streams.get("heartrate")
    if not times or not watts or not hr:
        return None
    minutes: dict[int, list[tuple[float, float]]] = {}
    for t, w, h in zip(times, watts, hr):
        if t >= WARMUP_SECONDS and w is not None and h:
            minutes.setdefault(int(t // 60), []).append((w, h))
    points = [
        (sum(w for w, _ in values) / len(values), sum(h for _, h in values) / len(values))
        for _, values in sorted(minutes.items())
    ]
    points = [point for point in points if point[0] >= MIN_WATTS]
    if len(points) < MIN_MINUTES:
        return None
    middle = len(points) // 2
    first, second = (
        (sum(w for w, _ in half) / len(half), sum(h for _, h in half) / len(half))
        for half in (points[:middle], points[middle:])
    )
    return {
        "first": {"watts": round(first[0]), "hr": round(first[1])},
        "second": {"watts": round(second[0]), "hr": round(second[1])},
        "drift": round((1 - (second[0] / second[1]) / (first[0] / first[1])) * 100, 1),
    }
