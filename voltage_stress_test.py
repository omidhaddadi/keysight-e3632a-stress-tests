import random
import time
from datetime import datetime

import serial

PORT = "COM11"
BAUDRATE = 9600
CURRENT_LIMIT_A = 0.1
RUN_MINUTES = 30
DWELL_SECONDS = 30
STRESS_VOLTAGES = (0.5, 4.0, 5.0, 7.0, 8.0, 15.0)
CONFIRMATION = "I CONFIRM THE LOAD IS RATED FOR 0.5-15V AND 0.1A"

if input(f'Type exactly "{CONFIRMATION}" to continue: ') != CONFIRMATION:
    raise SystemExit("Confirmation did not match; test not started.")


def query(psu, command):
    psu.reset_input_buffer()
    psu.write((command + "\n").encode("ascii"))
    psu.flush()
    reply = psu.read_until(b"\n").decode("ascii", errors="replace").strip()
    if not reply:
        raise TimeoutError(f"No response to {command!r}.")
    return reply


known_psu = False
test_completed = False
with serial.Serial(
    PORT,
    BAUDRATE,
    bytesize=serial.EIGHTBITS,
    parity=serial.PARITY_NONE,
    stopbits=serial.STOPBITS_ONE,
    timeout=2,
    write_timeout=2,
    dsrdtr=True,
) as psu:
    try:
        identity = query(psu, "*IDN?")
        print("Connected to:", identity, flush=True)
        if "E3632A" not in identity:
            raise RuntimeError("Instrument is not an E3632A; test stopped.")
        known_psu = True

        psu.write(b"OUTP OFF\n")
        psu.flush()
        psu.write(f"APPL 12.0,{CURRENT_LIMIT_A}\n".encode("ascii"))
        psu.flush()
        if abs(float(query(psu, "VOLT?")) - 12.0) > 0.05:
            raise RuntimeError("Could not verify initial voltage; test stopped.")
        if abs(float(query(psu, "CURR?")) - CURRENT_LIMIT_A) > 0.02:
            raise RuntimeError("Could not verify current limit; test stopped.")

        psu.write(b"OUTP ON\n")
        psu.flush()
        if query(psu, "OUTP?") not in ("1", "+1"):
            raise RuntimeError("Supply did not report output on.")

        start = time.monotonic()
        duration = RUN_MINUTES * 60
        step = 0
        stress_index = 0
        stress_values = list(STRESS_VOLTAGES)
        random.shuffle(stress_values)
        print(
            f"{datetime.now():%H:%M:%S}  12.00 V  (initial); "
            f"current limit {CURRENT_LIMIT_A:.2f} A",
            flush=True,
        )

        while True:
            remaining = duration - (time.monotonic() - start)
            if remaining <= 0:
                break
            time.sleep(min(DWELL_SECONDS, remaining))
            if duration - (time.monotonic() - start) <= 0:
                break

            step += 1
            if step % 6 == 0:
                voltage = stress_values[stress_index % len(stress_values)]
                stress_index += 1
            else:
                voltage = round(random.uniform(12.0, 14.0), 2)

            psu.write(f"VOLT {voltage:.2f}\n".encode("ascii"))
            psu.flush()
            actual = float(query(psu, "VOLT?"))
            if abs(actual - voltage) > 0.05:
                raise RuntimeError(
                    f"Voltage readback mismatch: requested {voltage}, got {actual}."
                )
            print(f"{datetime.now():%H:%M:%S}  {actual:.2f} V", flush=True)

        psu.write(b"VOLT 13.4\n")
        psu.flush()
        actual = float(query(psu, "VOLT?"))
        if abs(actual - 13.4) > 0.05:
            raise RuntimeError(f"Could not set final voltage to 13.4 V; got {actual} V.")
        if query(psu, "OUTP?") not in ("1", "+1"):
            raise RuntimeError("Supply output is not on at test completion.")

        test_completed = True
        print(
            f"{datetime.now():%H:%M:%S}  Test complete; output remains ON at 13.4 V.",
            flush=True,
        )
    finally:
        if known_psu and not test_completed:
            try:
                psu.write(b"OUTP OFF\n")
                psu.flush()
                print("Test aborted or failed; output turned off.", flush=True)
            except (serial.SerialException, OSError) as exc:
                print(
                    f"Could not turn output off; check the supply immediately: {exc}",
                    flush=True,
                )