"""Verdichtet die Sekundenwerte einer Fahrt fuer die Anzeige."""

MAX_POINTS = 1500
MEAN_KEYS = ("watts", "heartrate", "cadence", "altitude")
FIRST_KEYS = ("time", "lat", "lng")


def condense(streams: dict[str, list], max_points: int = MAX_POINTS) -> dict[str, list]:
    """Fasst je `step` Messwerte zusammen.

    Args:
        streams: Listen je Messgroesse, `time` ist Pflicht (Sekunden ab Start).
        max_points: hoechste Anzahl Punkte im Ergebnis.

    Returns:
        Gleich lange Listen: Zeit und Position nehmen den ersten Wert, der Rest den Mittelwert.
        Messgroessen ohne einen einzigen Wert fehlen.
    """
    times = streams.get("time") or []
    step = max(1, -(-len(times) // max_points))
    result = {}
    for key in FIRST_KEYS + MEAN_KEYS:
        values = streams.get(key)
        if not values or all(v is None for v in values):
            continue
        row = []
        for start in range(0, len(times), step):
            chunk = [v for v in values[start:start + step] if v is not None]
            if not chunk:
                row.append(None)
            elif key in FIRST_KEYS:
                row.append(chunk[0])
            else:
                row.append(round(sum(chunk) / len(chunk), 1))
        result[key] = row
    return result
