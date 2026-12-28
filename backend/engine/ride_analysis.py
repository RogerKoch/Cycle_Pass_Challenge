"""Auswertung einer Fahrt: Intervalle mit Soll aus dem Plan, Leistung gegen Puls je Minute (reine Funktionen)."""

MIN_BLOCK_SECONDS = 30  # kuerzere Bloecke sind Schnipsel der Erkennung
MATCH = 0.8  # so viel muessen sich Block und Planabschnitt gegenseitig decken
MIN_MINUTES = 10  # weniger Punkte sagen nichts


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


def minute_points(streams: dict) -> list[list[int]]:
    """Ein Punkt je Minute: [Watt, Puls, Haelfte 1|2]. Minuten ohne Tritt oder Puls fehlen."""
    times = streams.get("time") or []
    watts, hr = streams.get("watts"), streams.get("heartrate")
    if not times or not watts or not hr:
        return []
    minutes: dict[int, list[tuple[float, float]]] = {}
    for t, w, h in zip(times, watts, hr):
        if w and h:
            minutes.setdefault(int(t // 60), []).append((w, h))
    if len(minutes) < MIN_MINUTES:
        return []
    half = times[-1] / 2
    return [
        [
            round(sum(w for w, _ in values) / len(values)),
            round(sum(h for _, h in values) / len(values)),
            1 if minute * 60 < half else 2,
        ]
        for minute, values in sorted(minutes.items())
    ]
