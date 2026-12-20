# Recorded Test Results

This summary distinguishes the checked-in source logs from console results
recorded during interactive sessions. A programmed setpoint/readback is not a
measurement of the connected load's behavior.

## Voltage test

- One 30-minute run completed. The instrument's setpoint readbacks matched the
  requested values; the script turned the output off at normal completion.
- A later 30-minute run encountered a COM11 serial write failure after about
  17 minutes. Its attempt to turn the output off also failed, so that run's
  final output state was unknown.
- [`voltage_stress_test.log`](voltage_stress_test.log) contains
  additional 3,000-minute run attempts. It records no completed run; each
  attempt ends as incomplete, with the log reporting the output turned off.

## User-stopped run

- [`stress-50h.log`](stress-50h.log) records a 3,000-minute test
  stopped by the user after approximately 14 minutes. The log states that the
  supply was set to 13.40 V and left on at a 0.10 A current limit.

## Current-limit test

The checked-in `current_stress_test.py` source configures a 24-hour run and
finishes at a 0.30 A current limit. No corresponding current-test output log
was found among the included files, so this repository does not claim that
this version completed a run.

## Interpretation

These records report controller setpoints and instrument readbacks/status;
they do not establish the voltage/current delivered under load, device
reliability, or test pass/fail criteria. Confirm instrument state locally if a
serial communication error occurs.
