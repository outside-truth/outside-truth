# Unit conversion: four packages against NIST's table

NIST, the US measurement institute, prints the factors that turn a foot of mercury or a troy pound into SI units.
We asked four released Python packages for the same conversions, each only for the units that it has, so the numbers of
units differ.

| Package | Units asked | Right | Off by less than 0.1% | Wrong factor | Cannot be converted |
|---|---|---|---|---|---|
| [pint](https://github.com/hgrecco/pint) 0.26.2 | 143 | 142 | 1 | 0 | 0 |
| [dimtensor](https://github.com/marcoloco23/dimtensor) 5.2.0 | 71 | 70 | 1 | 0 | 0 |
| [astropy](https://github.com/astropy/astropy) 8.0.3 | 51 | 49 | 2 | 0 | 0 |
| [unitpy](https://github.com/dylanwal/unitpy) 0.0.19 | 117 | 107 | 0 | 7 | 3 |

The ten in unitpy differ in kind: seven wrong factors, two wrong dimensions and one name that it cannot read. Its
README says that it "directly implements" NIST's definitions, and for most of the table it does. It is free work, done
almost entirely by one person. We reported the ten units on 25 December 2026, in a
[pull request](https://github.com/dylanwal/unitpy/pull/20) that proposes a correction for all but the degree Rankine,
which an earlier one covers. By 29 December 2026 there was no answer.

## The ten units in unitpy 0.0.19

| Unit | unitpy gives | NIST prints | Reported before us? |
|---|---|---|---|
| foot of mercury | 40.63666 Pa | 40636.66 Pa | no report found |
| foot of water | 2.989067 Pa | 2989.067 Pa | no report found |
| point, computer | 0.003527778 m | 0.0003527778 m | no report found |
| point, printer's | 0.003514598 m | 0.0003514598 m | no report found |
| U.S. survey foot | 0.3280833 m | 0.3048006 m | no report found |
| troy pound | 0.03732417 kg | 0.3732417 kg | [issue 6](https://github.com/dylanwal/unitpy/issues/6), closed |
| degree Rankine | 1.8 K | 0.5555556 K | [issue 15](https://github.com/dylanwal/unitpy/issues/15) and [a fix](https://github.com/dylanwal/unitpy/pull/18), open |
| standard gravity | the right number, in m·s² | 9.80665 m/s² | no report found |
| gal | the right number, in m·s² | 0.01 m/s² | no report found |
| ton-force | the right number, under a name that it cannot read | 8896.443 N | no report found |

We searched the project's own issues and pull requests on the same day. Its conversion tests use none of these units.

## Run it

The first run downloads about 30 MB of packages, and Python 3.12 if there is none, and may take a minute. `measure`
ends with exit status 1, because it finds errors. In part, on an Apple M4 Pro with macOS 27.3:

```bash
uv run outside-truth fetch examples/unit-conversions/truth.toml
uv run outside-truth measure examples/unit-conversions/truth.toml
```

```
  unitpy: length                              3 of 19 wrong (16%), 95% interval 3.4% to 40%
  unitpy: area and volume                     0 of 25 wrong (0%), 95% interval 0% to 14%
  unitpy: mass, force, pressure               4 of 32 wrong (12%), 95% interval 3.5% to 29%
  unitpy: energy, power, time                 0 of 23 wrong (0%), 95% interval 0% to 15%
  unitpy: angle, light, electricity, rest     3 of 18 wrong (17%), 95% interval 3.6% to 41%
…
Wrong: unitpy/mass-force-pressure/foot_of_mercury: the truth is 40636.66, the pipeline gave 40.63666
Wrong: unitpy/mass-force-pressure/foot_of_water: the truth is 2989.067, the pipeline gave 2.989067
```

An answer counts as wrong if it is off by more than 5 in 10 million, the rounding of NIST's seven digits. That is
strict. The four small differences above are:

- dimtensor's torr has six digits where NIST has seven.
- pint's therm (EC) is 100 000 Btu, 0.0004% less than the legal value that NIST prints. A
  [change](https://github.com/hgrecco/pint/pull/2648) is proposed.
- astropy's debye is the rounded one of the [FITS standard](https://fits.gsfc.nasa.gov/fits_standard.html), Table 4.
- astropy describes its horsepower as electrical, but the value is that of the mechanical one, 0.04% less. This has
  been [reported to the project](https://github.com/astropy/astropy/issues/20965).

## How it was set up

- **The truth** is Appendix B.8 of NIST's [Special Publication 811](https://www.nist.gov/pml/special-publication-811),
  2008. [The reader](read_sp811.py) takes the factors out of the pinned PDF. On 25 December 2026 all its 445 rows had
  the same factor as NIST's web page, except the electronvolt and the faraday, two measured constants that we left out.
  In the row of the thermochemical Btu the PDF has a wrong symbol, which [units.csv](units.csv) repeats.
  A [test](test_unit_conversions.py) gets NIST's factors for the ten units above from definitions.
- **Unit names** can be ambiguous. A package's "fathom" may mean the survey fathom or the international fathom.
  A coding agent mapped the NIST units to each package's [names](names). We exclude units that a package lacks
  or does not describe clearly.

## What this does not show

- **How often users are affected.** Each unit counts once, and most of these units are rare.
- **A blind test.** We had read the tables of all but astropy before we chose the tolerance.
- **A clean first run.** We corrected our own work after it: the reader took the wrong row for the mile per hour, and
  our mapping asked for two units in a way that the packages do not support. The counts are from after that.
- **All that we ran.** We asked five more packages, and left them out to keep this short. None had an error above 0.1%
  except one, in two units, whose project had corrected it but not yet released the correction.

NIST and the authors of these packages do not endorse this example.
