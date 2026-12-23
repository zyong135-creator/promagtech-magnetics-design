# ProMagTech Power Magnetics Design Skill

An engineering design and verification skill for power magnetic components — flat-wire inductors, PFC inductors, planar transformers, common-mode / EMI chokes, toroidal and EI cores.

**Designed to be callable, not just readable**: the skill encodes a disciplined design workflow, per-topic reference guides, and dependency-free Python sizing scripts. Every conclusion is expected to be backed by operating conditions, equations, manufacturer guaranteed data, and measured validation.

> Public, sanitized edition. Contains general engineering methodology only — no customer projects, customer part numbers, internal process parameters, or cost data.

## Install as an Agent Skill

Clone this repository into your agent skills directory:

```bash
# WorkBuddy / Claude Code user-level skills
git clone https://github.com/zyong135-creator/promagtech-magnetics-design.git \
  ~/.workbuddy/skills/promagtech-magnetics-design
```

Once the session reloads, the skill triggers automatically on magnetic design tasks, or can be invoked explicitly by name `promagtech-magnetics-design`.

## Structure

```
SKILL.md                                   # router: hard rules, workflow, deliverable format
references/
  engineering-experience.md                # V2: field-proven selection rules by duty case
  core-selection.md                        # material & core form selection, substitution rules
  flatwire-inductor.md                     # flat-wire / high-current PFC inductor design
  planar-transformer.md                    # planar transformer, PCB winding, volt-second, insulation
  common-mode-emi.md                       # common-mode choke & EMI filtering
  thermal-and-loss.md                      # copper loss, core loss, thermal loop
  verification-and-design-review.md        # review checklist, risk grading, test plan
scripts/
  core_ap_estimate.py                      # AP-based core size estimation
  inductor_sizing.py                       # turns, air gap, window, DCR, copper loss
  planar_transformer_sizing.py             # volt-second, integer turns candidates, window, copper loss
```

## Quick Start

```bash
# 1) Estimate required core AP (area product)
python scripts/core_ap_estimate.py inductor --L 100e-6 --Irms 30 --Ipeak 50 --Bmax 0.28
python scripts/core_ap_estimate.py transformer --VA 1000 --f 200000 --dB 0.2

# 2) Size a gapped inductor against a chosen core (Ae/Aw in mm^2, MLT in mm)
python scripts/inductor_sizing.py --L 100e-6 --Irms 30 --Ipeak 50 --f 100000 \
  --Ae 730 --Aw 370 --Bmax 0.28 --MLT 165 --gap-segments 4

# 3) Size a planar transformer and compare integer turns candidates
python scripts/planar_transformer_sizing.py --Vin 48 --Vout 12 --Pout 1000 \
  --f 200000 --Ae 140 --Aw 200 --Bmax 0.2
```

All scripts use Python 3 standard library only and print their assumptions and validation status in the output.

## Engineering Discipline

1. Fix operating conditions before calculating: topology, L / turns ratio, I_rms, I_peak (including transients), f_sw, waveform, T_amb_max, temperature rise limit, size limits, insulation requirements.
2. Close the full loop: `turns → air gap → Bmax → window → DCR / copper loss → core loss → temperature rise → saturation margin → manufacturability`.
3. Use manufacturer **guaranteed** values for substitution checks; catalog summary values are for screening only.
4. Label validation state explicitly: `calculation only` / `simulated` / `prototype measured` / `production verified`.
5. Treat scripts as first-pass estimators. Always verify against the latest core manufacturer datasheet, thermal test, and prototype measurements.

## Data Sources & Disclaimer

Formulas are standard power-electronics engineering practice (Ampere-turns, volt-second balance, AP method, Dowell/skin-depth, Steinmetz, resistor temperature coefficient). Material property ranges are illustrative public-domain figures — **always consult the specific manufacturer datasheet for the exact part number and temperature**.

This skill is provided as-is for engineering reference. It does not replace manufacturer datasheets, safety-standard compliance testing, EMI measurement, or prototype validation.

## License

MIT — see [LICENSE](LICENSE).

---

**SHENZHEN PROMAGTECH CO., LTD.** | [www.promagtech.com](https://www.promagtech.com)
