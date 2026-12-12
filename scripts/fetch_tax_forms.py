"""Download archived CRA T1 income tax forms from the Internet Archive.

The forms are the primary source for the tax parameters in data/tax/ (see
data/tax/README.md).  Two archived copies of the CRA's prior-year packages:

  default   cra-arc.gc.ca/formspubs/prioryear/t1/<year>/   (1985-2015, by index)
  "store"   canada.ca/content/dam/cra-arc/formspubs/pbg/<form>/<form>-YYe.pdf
            (the tax-calculation forms only, any year)

Files land in data/cache/tax/t1/ (git-ignored).  Re-running skips what is
already there.  The archive rate-limits, so this is slow by design.
"""
import gzip
import re
import sys
import time
import urllib.error
import urllib.request

from common import CACHE, USER_AGENT

OUT = CACHE / "tax" / "t1"
CDX = ("https://web.archive.org/cdx/search/cdx?url=cra-arc.gc.ca/formspubs/prioryear/t1/{year}/"
       "&matchType=prefix&collapse=urlkey&fl=original,timestamp"
       "&filter=statuscode:200&filter=mimetype:application/pdf&limit=5000")
# 5000 = common federal forms, 5005 Quebec, 5006 Ontario, 5007 Manitoba,
# 5009 Alberta, 5010 British Columbia.
# s1 = Schedule 1 (federal tax), c and tc = provincial tax and credit forms,
# r = return, pc = provincial information sheet, d = provincial worksheet.
WANTED = re.compile(r"/(\d{4})/((?:5000|5005|5006|5007|5009|5010)-(?:s1|c|tc|r|pc|d))/[^/]*?(\d\d)e\.pdf$")
RETURN_ONLY_FROM = {"5000", "5006"}  # the return is the same in every province


def get(url, timeout=120, tries=8):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    wait = 30
    for _ in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read()
                # some captures are stored gzip-compressed
                return gzip.decompress(body) if body[:2] == b"\x1f\x8b" else body
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            print(f"  http {e.code}, waiting {wait}s", flush=True)
        except Exception as e:  # timeouts, resets
            print(f"  {type(e).__name__}, waiting {wait}s", flush=True)
        time.sleep(wait)
        wait = min(wait * 2, 300)
    return None


def index(year):
    path = OUT / f"cdx_{year}.txt"
    if not path.exists() or path.stat().st_size < 1000:
        body = get(CDX.format(year=year), timeout=180)
        if not body or body.lstrip().startswith(b"<"):
            print(f"{year}: no index", flush=True)
            return []
        path.write_bytes(body)
        time.sleep(5)
    rows = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        parts = line.split()
        if len(parts) == 2:
            rows.append(parts)
    return rows


def main(years, only=None):
    OUT.mkdir(parents=True, exist_ok=True)
    for year in years:
        for original, stamp in index(year):
            m = WANTED.search(original)
            if not m or "fill" in original:
                continue
            form = m.group(2)
            if only and form.split("-")[1] not in only:
                continue
            if form.endswith("-r") and form.split("-")[0] not in RETURN_ONLY_FROM:
                continue
            dest = OUT / f"{year}_{original.rsplit('/', 1)[1]}"
            if dest.exists() and dest.stat().st_size > 5000:
                continue
            body = get(f"https://web.archive.org/web/{stamp}id_/{original}")
            if body and body[:4] == b"%PDF":
                dest.write_bytes(body)
                print(f"ok  {dest.name} {len(body)}", flush=True)
            else:
                print(f"bad {dest.name}", flush=True)
            time.sleep(4)
    print("DONE", flush=True)


STORE = ("https://web.archive.org/web/2020id_/https://www.canada.ca/content/dam/"
         "cra-arc/formspubs/pbg/{form}/{form}-{yy}e.pdf")
OLD = ("https://web.archive.org/web/2013id_/http://www.cra-arc.gc.ca/formspubs/prioryear/t1/"
       "{year}/{form}/{name}")
# Federal tax: Schedule 1 to 2018, then part of the return.  Provincial tax:
# forms 428 (the "-c" files) from 2000 (Alberta 2001).
STORE_FORMS = ("5000-s1", "5006-r", "5005-r", "5006-c", "5007-c", "5009-c", "5010-c")
# Also used: 5007-a (Manitoba family tax benefit, 2008 on) and 5005-s10
# (Quebec parental insurance premiums, 2006 on); pass them as the forms argument.
# Some years sit in a differently named folder: 5010-c-s2 (B.C. 2007-2012),
# 5007-c-s2 (Manitoba 2007) and 5007-a-s2 (Manitoba 2008-2012).
# Quebec's own return (Revenu Quebec TP-1) is not fetched here; data/tax/sources.csv
# gives its locations.


def store(years, forms=STORE_FORMS):
    OUT.mkdir(parents=True, exist_ok=True)
    for year in years:
        for form in forms:
            if form == "5000-s1" and year > 2018 or form.endswith("-r") and year < 2019:
                continue
            name = f"{form}-{year % 100:02d}e.pdf"
            dest = OUT / f"{year}_{name}"
            if dest.exists() and dest.stat().st_size > 5000:
                continue
            body = get(STORE.format(form=form, yy=f"{year % 100:02d}"), tries=3)
            if not (body and body[:4] == b"%PDF"):     # a few captures are error pages
                time.sleep(4)
                body = get(OLD.format(year=year, form=form, name=name), tries=3)
            if body and body[:4] == b"%PDF":
                dest.write_bytes(body)
                print(f"ok  {dest.name} {len(body)}", flush=True)
            else:
                print(f"bad {dest.name}", flush=True)
            time.sleep(4)
    print("DONE", flush=True)


if __name__ == "__main__":
    # usage: fetch_tax_forms.py [first_year last_year [kinds, e.g. tc,s1]]
    #        fetch_tax_forms.py store first_year last_year [forms, e.g. 5006-c,5000-s1]
    args = sys.argv[1:]
    if args and args[0] == "store":
        store(range(int(args[1]), int(args[2]) + 1),
              tuple(args[3].split(",")) if len(args) > 3 else STORE_FORMS)
        sys.exit()
    years = range(int(args[0]), int(args[1]) + 1) if len(args) >= 2 else range(1985, 2016)
    main(years, set(args[2].split(",")) if len(args) > 2 else None)
