import random
import time
from datetime import datetime

import serial

PORT = "COM11"
BAUDRATE = 9600
VOLTAGE_V = 13.4
MIN_CURRENT_LIMIT_A = 0.01
MAX_CURRENT_LIMIT_A = 0.3
RUN_MINUTES = 1440
DWELL_SECONDS = 30
CONFIRMATION = "I CONFIRM THE LOAD IS RATED FOR 13.4V AND 0.3A"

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

        current_limit = round(
            random.uniform(MIN_CURRENT_LIMIT_A, MAX_CURRENT_LIMIT_A), 3
        )
        psu.write(b"OUTP OFF\n")
        psu.flush()
        psu.write(f"APPL {VOLTAGE_V},{current_limit:.3f}\n".encode("ascii"))
        psu.flush()
        if abs(float(query(psu, "VOLT?")) - VOLTAGE_V) > 0.05:
            raise RuntimeError("Could not verify voltage; test stopped.")
        if abs(float(query(psu, "CURR?")) - current_limit) > 0.003:
            raise RuntimeError("Could not verify initial current limit; test stopped.")

        psu.write(b"OUTP ON\n")
        psu.flush()
        if query(psu, "OUTP?") not in ("1", "+1"):
            raise RuntimeError("Supply did not report output on.")

        start = time.monotonic()
        duration = RUN_MINUTES * 60
        print(
            f"{datetime.now():%H:%M:%S}  {VOLTAGE_V:.2f} V; "
            f"current limit {current_limit:.3f} A",
            flush=True,
        )

        while True:
            remaining = duration - (time.monotonic() - start)
            if remaining <= 0:
                break
            time.sleep(min(DWELL_SECONDS, remaining))
            if duration - (time.monotonic() - start) <= 0:
                break

            current_limit = round(
                random.uniform(MIN_CURRENT_LIMIT_A, MAX_CURRENT_LIMIT_A), 3
            )
            psu.write(f"CURR {current_limit:.3f}\n".encode("ascii"))
            psu.flush()
            actual_voltage = float(query(psu, "VOLT?"))
            actual_current = float(query(psu, "CURR?"))
            if abs(actual_voltage - VOLTAGE_V) > 0.05:
                raise RuntimeError(
                    f"Voltage readback mismatch: expected {VOLTAGE_V}, "
                    f"got {actual_voltage}."
                )
            if abs(actual_current - current_limit) > 0.003:
                raise RuntimeError(
                    f"Current-limit readback mismatch: requested {current_limit}, "
                    f"got {actual_current}."
                )
            print(
                f"{datetime.now():%H:%M:%S}  {actual_voltage:.2f} V; "
                f"current limit {actual_current:.3f} A",
                flush=True,
            )

        current_limit = MAX_CURRENT_LIMIT_A
        psu.write(f"CURR {current_limit:.3f}\n".encode("ascii"))
        psu.flush()
        actual_current = float(query(psu, "CURR?"))
        if abs(actual_current - MAX_CURRENT_LIMIT_A) > 0.003:
            raise RuntimeError(
                f"Could not verify final current limit of "
                f"{MAX_CURRENT_LIMIT_A} A; got {actual_current} A."
            )

        psu.write(f"VOLT {VOLTAGE_V}\n".encode("ascii"))
        psu.flush()
        actual_voltage = float(query(psu, "VOLT?"))
        if abs(actual_voltage - VOLTAGE_V) > 0.05:
            raise RuntimeError(
                f"Could not verify final voltage of {VOLTAGE_V} V; "
                f"got {actual_voltage} V."
            )
        if query(psu, "OUTP?") not in ("1", "+1"):
            raise RuntimeError("Supply output is not on at test completion.")

        test_completed = True
        print(
            f"{datetime.now():%H:%M:%S}  Test complete; output remains ON at "
            f"{VOLTAGE_V:.2f} V with current limit {current_limit:.3f} A.",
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
