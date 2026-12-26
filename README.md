# Electric Vehicles (base game)

Transport Fever 2 mod with seven additional electric vehicles. The originals stay unchanged. The Volvo 5000 Electric can be bought from 1997, all others from 1990.

| Vehicle | Based on | Seats / load | Speed | Power |
|---|---|---|---|---|
| Twin Coach Electric | Twin Coach 44-S | 80 | 80 km/h | 180 kW |
| Volvo 5000 Electric | Volvo 5000 | 80 | 100 km/h | 250 kW |
| Mercedes O 6600 Electric | Mercedes O 6600 | 70 | 100 km/h | 200 kW |
| Electric tarpaulin truck | 40 t tarpaulin truck | 50 | 100 km/h | 560 kW |
| Electric stake truck | 40 t stake truck | 60 | 100 km/h | 560 kW |
| Electric tank truck | 40 t tank truck | 60 | 100 km/h | 560 kW |
| Battery railbus | Schienenbus | 90 | 100 km/h | 250 kW |

All vehicles carry a round sign with a yellow bolt at the front, the railbus at both ends.

The railbus runs without catenary. Transport Fever 2 has no battery drive, so the game treats it as diesel internally.

## Development

The models, icons and images are made from the game files, so they are not part of this repository. Generate them once before installing:

    TPF2_RES=".../Transport Fever 2/res" python3 tools/make_mod.py

Then copy `elektro_fahrzeuge_1` to `<Steam>/userdata/<ID>/1066780/local/mods/` with the game closed. Add new vehicles in `VEHICLES` and `TEXTS` of the script; test with `python3 tests/test_mod.py` (needs `lupa`).
