# Downloads the AHDB Recommended Lists (winter wheat, winter barley, spring barley, winter oilseed rape), one workbook per edition, 2004/05 to 2027/28. Usage: get_ahdb.py [CROP] The lists are copyrighted by AHDB and are not passed on; this script fetches them from the publisher.
import html, re, ssl, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import certifi
RAW = Path(__file__).resolve().parents[2] / "data/raw/ahdb"; CTX = ssl.create_default_context(cafile=certifi.where()); SITE = "https://ahdb.org.uk/knowledge-library/"
CROPS = {"winter_wheat": ("winter-wheat", r"winter.wheat"), "winter_barley": ("winter-barley", r"winter.barley"), "spring_barley": ("spring-barley", r"spring.barley"), "oilseed_rape": ("winter-oilseed-rape", r"winter.oilseed.rape")}
def get(u, n=30_000_000): return urllib.request.urlopen(urllib.request.Request(u.replace(" ", "%20"), headers={"User-Agent": "research-client"}), timeout=20, context=CTX).read(n)
def links(page):
    for x in dict.fromkeys(re.findall(r'href="([^"]+)"', get(SITE + page).decode("utf8", "replace"))):
        x = html.unescape(x); m = re.search(r"[?&]src=([^&]+)", x); x = urllib.parse.unquote(m.group(1)) if m else x
        n = urllib.parse.unquote(x).split("/")[-1]
        if re.search(r"\.(xlsx?|pdf)$", n, re.I): yield n, x
if __name__ == "__main__":
    ARCHIVE = list(links("recommended-lists-for-cereals-and-oilseeds-rl-archive")); jobs = []
    for c, (page, pat) in CROPS.items():
        if len(sys.argv) > 1 and c != sys.argv[1]: continue
        for n, u in list(links(page + "-recommended-and-candidate-lists")) + ARCHIVE:
            if re.search(pat, n, re.I) and not re.search(r"candidate|not.added|regional|sowing|sites|harvest.results", n, re.I): jobs.append((c, n, u))
    def one(j):
        c, n, u = j; e = re.search(r"/RL(\d{4})-?(\d\d)", urllib.parse.unquote(u)); f = RAW / c / re.sub(r"[^A-Za-z0-9.]+", "_", (e.group(1) + "_" if e else "") + n); f.parent.mkdir(parents=True, exist_ok=True)
        if f.exists(): return c, f.name, "have"
        try: b = get(u); f.write_bytes(b); time.sleep(.3); return c, f.name, len(b)
        except Exception as x: return c, f.name, repr(x)[:90]
    with ThreadPoolExecutor(3) as ex:
        for r in ex.map(one, jobs): print(*r)
