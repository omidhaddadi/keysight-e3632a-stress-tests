# Keysight E3632A Stress-Test Scripts

Python scripts for remotely controlling a Keysight E3632A DC power supply over
RS-232, plus logs and notes from recorded test runs.

## Included scripts

- `voltage_stress_test.py` sets a 0.1 A current limit, cycles through normal
  12-14 V setpoints and occasional stress setpoints from 0.5-15 V for 30
  minutes, then sets 13.4 V and leaves the output on after a successful run.
- `current_stress_test.py` holds voltage at 13.4 V and varies the current
  limit every 30 seconds. The version included here runs for 1,440 minutes
  (24 hours), varies the limit from 0.01 to 0.30 A, and finishes at a 0.30 A
  limit with the output on.

Both scripts expect the supply on `COM11`, configured for 9600 baud, 8 data
bits, no parity, one stop bit, and DTR/DSR handshaking.

## Safety

These scripts control real power-supply outputs. Confirm that the connected
load, wiring, and polarity are appropriate for the complete voltage and
current-limit range before running a script. The current limit caps available
current; it does not make the load draw that current. During the test, monitor
the setup. A successful run intentionally leaves the supply output on. If
communication fails, verify the output state at the instrument itself.

## Setup and run

Install Python, then install the dependency:

```powershell
py -m pip install -r requirements.txt
```

Configure the supply's RS-232 settings to match the script, connect it on
`COM11`, and run one script at a time:

```powershell
py voltage_stress_test.py
```

or:

```powershell
py current_stress_test.py
```

Each script requires an explicit confirmation at startup. Update the constants
in the script if the COM port, serial settings, duration, voltage, or current
limits need to differ from the values documented above.

## Test records

See [TEST_RESULTS.md](TEST_RESULTS.md) for a summary of recorded runs.
Original logs are [voltage_stress_test.log](voltage_stress_test.log) and
[stress-50h.log](stress-50h.log).
