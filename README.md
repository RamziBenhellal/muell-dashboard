# Müll-Dashboard: Tourenplanung mit Tabu Search

Fullstack-Dispositions-Dashboard für eine Kommune zur Optimierung der Müllabfuhr.
Der Rechenkern nutzt den Tabu-Search-Algorithmus, um 100 Mülltonnen-Standorte und 3 Deponien
effizient zu planen. Gleichzeitig ein Praxisprojekt für Tests, DevOps und CI/CD.

> Status: Version 1 in Entwicklung. Es werden synthetische Beispiel- und Distanzdaten verwendet.

## Tech-Stack


| Bereich           | Technologie                              |
| ----------------- | ---------------------------------------- |
| Backend           | Python, FastAPI                          |
| Optimierung       | Tabu Search (2-Opt-Nachbarschaft)        |
| Datenbank         | PostgreSQL                               |
| Frontend          | Angular                                  |
| CI/CD             | GitHub Actions                           |
| Hosting (geplant) | Render (Frontend, API), Neon (Datenbank) |

## Funktionen der ersten Version (Dashboard)

**Disponent (Leitstelle)**

- [ ]  Übersicht aller 100 Mülltonnen-Standorte und 3 Deponien (Koordinaten, Füllmenge, Status)
- [ ]  Einzelne Standorte als blockiert/gesperrt oder aktiv markieren (z. B. Baustelle)
- [ ]  Tabu-Search-Optimierung mit konfigurierbaren Parametern starten (Iterationen, Tabu-Dauer, LKW-Kapazität, Start-Deponie)
- [ ]  Optimierte Route inkl. Gesamtstrecke, eingesparter Kilometer (vs. Basisroute) und Deponie-Zwischenstopps ansehen
- [ ]  Berechnete Tourenläufe (Historie) speichern und vergleichen

## Fachliche Regeln

1. Die Kommune besteht aus genau 100 Mülltonnen-Standorten und 3 Deponien (103 Knoten insgesamt).
2. Zwischen allen 103 Punkten existiert eine symmetrische Distanzmatrix (in Kilometern, deterministisch generiert für reproduzierbare Tests).
3. Jeder Standort hat eine geschätzte Müllmenge (z. B. in kg) und einen Status (`active` oder `blocked`).
4. Gesperrte Standorte (`blocked`) werden in der Optimierung übersprungen.
5. Eine Tour startet an einer gewählten Deponie, besucht alle aktiven Standorte genau einmal und kehrt zu einer Deponie zurück.
6. Ist die maximale LKW-Kapazität erreicht, plant der Algorithmus automatisch einen Zwischenstopp zur nächstgelegenen der 3 Deponien zum Abladen ein.
7. Tabu Search nutzt 2-Opt-Züge, eine konfigurierbare Tabu-Dauer und das Aspirationskriterium.

## Datenmodell (Entwurf)


| Tabelle             | Felder                                                                                                                           |
| ------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| `depots`            | id, name, x, y                                                                                                                   |
| `bins`              | id, code, district, x, y, fill_kg, active                                                                                        |
| `optimization_runs` | id, depot_id, truck_capacity_kg, max_iterations, tabu_tenure, initial_distance_km, optimized_distance_km, route_json, created_at |

## Projektstruktur

- `backend/`: FastAPI-Anwendung inkl. Tabu-Search-Engine
- `frontend/`: Angular-Dashboard

## Umsetzung Version 1

- [X]  Repository und Grundstruktur
- [ ]  Backend mit `/health` und Tests
- [ ]  CI-Pipeline
- [ ]  Docker und erstes Deployment
- [ ]  Datenbank und Migrationen
- [ ]  Tabu-Search-Engine, 100 Standorte / 3 Deponien & API
- [ ]  Neon-Datenbank und Produktion
- [ ]  Angular-Dashboard
