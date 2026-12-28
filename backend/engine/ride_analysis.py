"""Auswertung einer Fahrt: Intervalle mit Soll aus dem Plan, Leistung gegen Puls je Minute (reine Funktionen)."""

MIN_BLOCK_SECONDS = 30  # kuerzere Bloecke sind Schnipsel der Erkennung
MATCH = 0.8  # so viel muessen sich Block und Planabschnitt gegenseitig decken
MIN_MINUTES = 10  # weniger Punkte sagen nichts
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


def minute_points(streams: dict) -> list[list[int]]:
    """Ein Punkt je Minute: [Watt, Puls, Haelfte 1|2].

    Watt ist der Schnitt samt Rollen, damit er nicht von der Verdichtung (Fahrtlaenge) abhaengt. Die Haelften
    teilen die gezeigten Punkte, Pausen verschieben die Grenze also nicht.
    """
    times = streams.get("time") or []
    watts, hr = streams.get("watts"), streams.get("heartrate")
    if not times or not watts or not hr:
        return []
    minutes: dict[int, list[tuple[float, float]]] = {}
    for t, w, h in zip(times, watts, hr):
        if w is not None and h:
            minutes.setdefault(int(t // 60), []).append((w, h))
    points = [
        [round(sum(w for w, _ in values) / len(values)), round(sum(h for _, h in values) / len(values))]
        for _, values in sorted(minutes.items())
    ]
    points = [point for point in points if point[0] >= MIN_WATTS]
    if len(points) < MIN_MINUTES:
        return []
    return [[*point, 1 if i < len(points) / 2 else 2] for i, point in enumerate(points)]
