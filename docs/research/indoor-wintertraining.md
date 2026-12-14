# Indoor-Wintertraining (Rolle/Zwift bis Ende März)
Recherchiert: 2026-12-14 · Gültig bis ca.: 2027-10 (vor dem nächsten Winter neu prüfen) · Für: Trainingsplan Build 1/Build 2, Frage „lange Ausfahrten auf der Rolle“

Ergänzt `Trainingsplan Ausdauer.md`, das für Phasen, Zonen und Schlüsseleinheiten massgeblich bleibt. Diese Datei regelt nur,
wie die Vorgaben dort **indoor** umgesetzt werden. Aufgenommen sind nur Empfehlungen mit Quelle (Trainer mit Profi-Hintergrund
oder Studien). Eigene Ableitungen sind ausgeschlossen.

Rahmen (Vorgabe Roger): Indoor-Training bis Ende März 2027, Passsaison frühestens ab Anfang Mai 2027.

## Kurzfassung (entscheidungsrelevant)
1. **Lange Indoor-Fahrten um 20–25 % kürzen.** Brodie (USA-Cycling-Expert-Coach, betreut auch Profis): „Reduce total ride time for 'long' rides by 20 percent“, weil outdoor 15–25 % der Zeit gerollt oder gestanden wird [4]. Turner (Coach, Ex-UCI-Teamfahrer): „reducing the volume by around a quarter; a four-hour ride becomes three“, 3 h → 2:15 h [1]. — belegt [1][4]
2. **Alternative zur Zeitkürzung: Arbeit (kJ) statt Zeit planen.** CTS (Carmichael Training Systems): „Base your rides on Kilojoules, not time“. Outdoor ca. 600 kJ/h, indoor mit Tempoanteilen ca. 800 kJ/h. Ziel-kJ aus der Outdoor-Fahrt übernehmen und aufhören, wenn sie erreicht sind [2]. — belegt [2]
3. **Indoor in der Regel unter 2 h; länger nur für ausgewählte Fahrer.** Brodie hat Fahrten über 2 h nach eigener Aussage nur wenigen verordnet, „and those few have been professionals“ [4]. — belegt [4]
4. **Abweichende Lehrmeinung (Friel, 2010):** Indoor kürzer in Base (Base 3: 2–3 h), in Build aber „full duration as if outdoors“. Nach 2–3 Indoor-Tagen in Folge eine andere Sportart [3]. Friel ist damit die einzige Quelle, die in Build die volle Dauer verlangt. — belegt [3]
5. **Aufteilen ist eine zulässige Option:** 4 h → 2×2 h, 3 h → 2×1,5 h [1]. — belegt [1]
6. **Tempoanteile gehören in die Langfahrt indoor.** CTS: 2–3 lange Tempo-Intervalle in der zweiten Stunde, insgesamt 45–60 min Tempo [2]. Turner, bei einer Grenze von 2 h: 1 h Z2, dann 3×15 min Tempo mit 5 min Pause [1]. — belegt [1][2]
7. **Durability (Ermüdungsresistenz) hängt von Menge und Intensität der Vorarbeit ab.** Nach 2,5–15 kJ/kg intensiver Vorarbeit sinkt die Leistung um 10–20 %, nach lockerer Vorarbeit weniger [5]. Lockeres und intensives Training verbessern Durability beide [7]. — belegt [5][7] (Zahlen aus Abstracts)
8. **Indoor ist thermisch belastender.** Bei ähnlicher Kerntemperatur ist die Haut indoor wärmer und die Leistung tiefer [8]. Bei gleicher HF liegt die Leistung in Hitze ~17 % tiefer [9]. Ventilator auf Stirn und Brust [10]. — belegt [8][9][10]
9. **Flüssigkeit indoor: Schweissrate 0,8–1,4 l/h** bei mässiger Belastung, 80–100 % ersetzen, Schweissrate per Wägung messen [10]. Der Wert von 0,4–0,8 l/h in `Trainingsplan Ausdauer.md` liegt darunter. — belegt [10]
10. **Phasen-Timing passt zum Saisonstart.** Laut Engine: Build 1 ab 28.12., Build 2 ab 22.02., Peak/Taper 29.03.–02.05., Passsaison ab 03.05.2027. Das entspricht „frühestens Anfang Mai“. Peak/Taper fällt fast ganz in die Outdoor-Zeit; Indoor-Regeln gelten nur bis 31.03. — Fakt aus Plan-Engine (Berechnung 2026-12-14)

## Konsequenzen für das Projekt
- **Empfohlene Regel (Mehrheit der Quellen [1][2][4]):** Indoor-Langfahrten −25 % gegenüber der Outdoor-Vorgabe (Turners Tabelle [1]). Gekürzt wird der Z2-Anteil; Tempo-, Sweet-Spot- und Bergsimulationsblöcke bleiben vollständig [1][2].
- **Auswirkung auf die geplanten Langfahrten** (Outdoor-Werte aus der Engine, −25 % nach [1]):

  | Phase / Woche | Outdoor | Indoor | Woche outdoor → indoor |
  |---|---|---|---|
  | Build 1 W1–2 | 3:00 h | 2:15 h | 7,6 → 6,9 h |
  | Build 1 W4–5 | 3:30 h | 2:40 h | 8,3 → 7,4 h |
  | Build 1 W7–8 | 4:00 h | 3:00 h | 8,6 → 7,6 h |
  | Build 2 W1–2 (Sa / So) | 3:00 / 2:30 h | 2:15 / 1:50 h | 9,0 → 7,6 h |
  | Build 2 W3–4 (Sa / So) | 3:30 / 3:00 h | 2:40 / 2:15 h | 10,0 → 8,4 h |
  | Build 2 W5 | 3:00 h | 2:15 h | 7,1 → 6,4 h |

- **Profil-Parameter `indoor_until`** (Datum, Rogers Vorgabe: 31.03.2027). Danach gelten die Outdoor-Dauern aus `Trainingsplan Ausdauer.md`.
- **Titel** zeigen die Indoor-Dauer. Das behebt für indoor auch das Titel-Problem aus todo #31.
- **Ernährung:** Die kcal der Langfahrt folgen automatisch der kürzeren Dauer. Hinweis Flüssigkeit indoor 0,8–1,4 l/h [10].
- **Offener Entscheid:** Zeitkürzung −25 % [1][4] oder kJ-Ziel [2]. Die kJ-Variante braucht pro Langfahrt einen kJ-Zielwert und eine Abbruchregel in der App.
- Die Umsetzung ist ein eigenes Feature (Spec über `/kogu-core:spec`), nicht Teil dieser Recherche.

## Details

### Dauer indoor vs. outdoor
| Quelle | Hintergrund | Empfehlung |
|---|---|---|
| Brodie, TrainingPeaks [4] | USA Cycling Expert Coach, NSCA-CSCS, Arbeit mit Profi-Radfahrern | Langfahrten −20 %; Indoor-Fahrten möglichst < 2 h; > 2 h nur bei wenigen, Profis |
| Turner, Cycling Weekly [1] | Sportwissenschaftler, Coach, 3 Jahre UCI-Team | Volumen −25 % (4 h → 3 h, 3 h → 2:15 h, 2 h → 1:30 h) oder aufteilen (2×2 h); 60 min indoor ≠ 90 min outdoor |
| Feldman, CTS [2] | CTS Pro Cycling Coach | kJ statt Zeit; indoor ~800 kJ/h statt ~600 kJ/h; 45–60 min Tempo einbauen |
| Friel [3] | Autor *Cyclist's Training Bible*, Mitgründer TrainingPeaks, Coach seit 1980 | Base 1: 1–1,5 h, Base 2: 1,5–2,5 h, Base 3: 2–3 h, Build: volle Outdoor-Dauer; nach 2–3 Indoor-Tagen andere Sportart |

Grundlage der Kürzung: Outdoor wird 15–25 % der Zeit gerollt oder gestanden [4]. Ein festes Umrechnungsverhältnis aus kontrollierten Studien wurde nicht gefunden. Die Empfehlungen sind Praxisregeln erfahrener Trainer.

### Durability
- Durability gilt als eigener Leistungsparameter neben VO2max, Schwelle und Ökonomie [6]. Bei Amateuren sagt sie den Rennerfolg vorher [12].
- Review (21 Studien): 10–20 % Leistungsabfall nach 2,5–15 kJ/kg intensiver Vorarbeit; gleiche oder grössere lockere Vorarbeit kostet weniger. kJ allein beschreiben die Ermüdung ungenau [5].
- Trainierbarkeit: Locker- und Intensivtraining verbessern Durability beide, ohne signifikanten Gruppenunterschied (Matomäki et al. 2023) [7]. CTS empfiehlt harte Efforts spät in langen Fahrten [11].

### Hitze und Flüssigkeit
- Outdoor vs. Labor (randomisiert): outdoor mehr Leistung, Kerntemperatur ähnlich, Haut outdoor kühler [8].
- Hitze bei gleicher HF: −17 % Leistung [9].
- Schweissrate 0,8–1,4 l/h, Ersatz 80–100 %, Ventilator auf Stirn und Brust [10].

## Offen / von Roger zu prüfen
- **Entscheid: −25 % Zeit [1] oder kJ-Ziel [2]?** Friel [3] hält in Build die volle Dauer für richtig. Er ist allein mit dieser Meinung, und sein Beitrag ist von 2010.
- **Wochenvolumen Build 2:** Auch indoor bis 8,4 h/Woche, über dem Budget von 6–8 h (CLAUDE.md). Entscheiden, ob das so bleiben soll.
- Zahlen zu [5][6][7][9] stammen aus Abstracts und Suchauszügen; die Volltexte wurden nicht gelesen.
- Eigene Schweissrate indoor einmal messen [10].

## Quellen
[1] Andy Turner – „Sorry, 60 minutes indoors does not equate to 90 minutes outside …“, Cycling Weekly, 26.10.2026 – https://www.cyclingweekly.com/fitness/sorry-60-minutes-indoors-does-not-equate-to-90-minutes-outside-but-you-also-dont-need-to-replicate-your-long-ride-on-the-turbo-trainer – abgerufen 2026-12-14
[2] Clayton Feldman (CTS) – Tips and Workouts for Going Long on the Indoor Trainer, aktualisiert 07.03.2025 – https://trainright.com/weekend-reading-tips-and-workouts-for-going-long-on-the-indoor-trainer – abgerufen 2026-12-14
[3] Joe Friel – How Long for Indoor Rides?, 23.12.2010 – https://joefrieltraining.com/how-long-for-indoor-rides/ – abgerufen 2026-12-14
[4] Menachem Brodie – How to Prescribe Better Workouts on the Trainer, TrainingPeaks, aktualisiert 28.04.2026 – https://www.trainingpeaks.com/blog/how-to-prescribe-better-workouts-on-the-trainer/ – abgerufen 2026-12-14
[5] Is intensity the most important factor in determining the amount of prior work … cyclists’ acute durability? A systematic review – https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12881052/ – abgerufen 2026-12-14
[6] Durability as an independent parameter of endurance performance in cycling – https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12243304/ – abgerufen 2026-12-14
[7] Matomäki et al. 2023 – Durability is improved by both low and high intensity endurance training – https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9977827/ – abgerufen 2026-12-14
[8] Physiological and psychological responses to outdoor vs. laboratory cycling – https://pubmed.ncbi.nlm.nih.gov/24476776/ – abgerufen 2026-12-14
[9] Heat vs. temperate cycling at matched heart rate (Eur J Appl Physiol 2023) – https://link.springer.com/article/10.1007/s00421-023-05225-0 – abgerufen 2026-12-14
[10] Wattbike – Expert cycling guide to sweating and dehydration – https://wattbike.com/blogs/training-programmes/expert-cycling-guide-to-sweating-and-dehydration – abgerufen 2026-12-14
[11] TrainRight (CTS) – Durability training / fatigue resistance – https://trainright.com/durability-training-fatigue-resistance/ – abgerufen 2026-12-14
[12] Enhanced durability predicts success in amateur road cycling – https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12116599/ – abgerufen 2026-12-14
