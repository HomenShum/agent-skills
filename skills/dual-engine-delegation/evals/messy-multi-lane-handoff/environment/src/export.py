"""Synthetic export job: builds the whole CSV in memory."""
import csv
import io
import json
import sys


def export(lines):
    rows = [json.loads(line) for line in lines if line.strip()]
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["id", "name", "amount"])
    for row in rows:
        writer.writerow([row["id"], row["name"], "%.2f" % float(row["amount"])])
    return buf.getvalue()


if __name__ == "__main__":
    sys.stdout.write(export(sys.stdin))
