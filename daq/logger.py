"""Log DHT11 + thermistor readings from the Arduino to a CSV file."""
import argparse
import csv
import time
from datetime import datetime

import serial


def parse_line(line):
    """Turn 'temp,humidity,raw' into numbers, or return None if the line is bad."""
    parts = line.strip().split(",")
    if len(parts) != 3:
        return None
    try:
        return float(parts[0]), float(parts[1]), int(parts[2])
    except ValueError:
        return None


def main():
    parser = argparse.ArgumentParser(description="Log Arduino sensor data to CSV.")
    parser.add_argument("--port", required=True, help="e.g. /dev/cu.usbmodem1101")
    parser.add_argument("--baud", type=int, default=9600)
    parser.add_argument("--out", default="data/log.csv")
    parser.add_argument("--duration", type=float, default=None,
                        help="seconds to log (default: until Ctrl+C)")
    args = parser.parse_args()

    ser = serial.Serial(args.port, args.baud, timeout=5)
    time.sleep(2)              # opening the port restarts the Arduino; wait for it
    ser.reset_input_buffer()   # throw away any half-sent startup junk

    start = time.time()
    with open(args.out, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "elapsed_s", "dht_temp_c",
                         "dht_humidity_pct", "thermistor_adc"])
        print(f"Logging to {args.out}. Press Ctrl+C to stop.")
        try:
            while args.duration is None or time.time() - start < args.duration:
                line = ser.readline().decode("ascii", errors="ignore")
                reading = parse_line(line)
                if reading is None:
                    print(f"Skipped bad line: {line!r}")
                    continue
                row = [datetime.now().isoformat(timespec="seconds"),
                       round(time.time() - start, 1), *reading]
                writer.writerow(row)
                f.flush()      # save to disk now, so a crash doesn't lose data
                print(row)
        except KeyboardInterrupt:
            print("\nStopped.")
    ser.close()


if __name__ == "__main__":
    main()
