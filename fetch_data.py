"""Download daily 2, 5 and 10-year par yields from the U.S. Treasury into data/yields.csv."""
import csv, io, time, urllib.request
URL = "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/{y}/all?type=daily_treasury_yield_curve&field_tdr_date_value={y}&page&_format=csv"

def main(first=1990, last=2026):
    rows = {}
    for y in range(first, last + 1):
        req = urllib.request.Request(URL.format(y=y), headers={"User-Agent": "Mozilla/5.0"})
        for r in csv.DictReader(io.StringIO(urllib.request.urlopen(req, timeout=60).read().decode())):
            m, d, yr = r["Date"].split("/")
            v = [r.get(k, "").strip() for k in ("2 Yr", "5 Yr", "10 Yr")]
            if all(v): rows[f"{yr}-{m}-{d}"] = v
        time.sleep(0.3)
    with open("data/yields.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["date", "y2", "y5", "y10"])
        w.writerows([d, *rows[d]] for d in sorted(rows))
    print(len(rows), "days,", min(rows), "to", max(rows))

if __name__ == "__main__": main()
