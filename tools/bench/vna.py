"""Plug your network analyser in here. The bench scripts only need |S21| in dB over a band.

The original work used a SOLT-calibrated Siglent SNA5032A and took the median of
20*log10|S21| from 1 to 2 GHz per sweep (about 2.4 s each). Keep the instrument's own
calibrated sweep settings; don't change them from script.
"""


def s21_db():
    raise NotImplementedError("return the median |S21| in dB of one calibrated sweep")
