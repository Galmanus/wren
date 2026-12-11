"""Copies the answers from the private store. The token is read from .tools/blob.env and never printed.

  python collect.py count           how many started and finished, no results by group (that is what the plan allows before 23:00)
  python collect.py get answers.json   everything, for the one analysis
"""
import collections, concurrent.futures as cf, json, os, re, sys, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TOKEN = re.search(r'BLOB_READ_WRITE_TOKEN="?([^"\n]+)', open(os.path.join(HERE, "../.tools/blob.env")).read())[1]


def fetch(url):
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + TOKEN, "x-api-version": "12"})
    return json.load(urllib.request.urlopen(req, timeout=60))


def listing(prefix):
    cursor, out = "", []
    while True:
        d = fetch("https://blob.vercel-storage.com/?" + urllib.parse.urlencode({"prefix": prefix, "limit": 1000, **({"cursor": cursor} if cursor else {})}))
        out += d["blobs"]
        if not d.get("hasMore"):
            return out
        cursor = d["cursor"]


TEST = lambda b: re.search(r"/0{24}", b["pathname"])            # ids with 24 zeros are our own checks
start, done = ([b for b in listing(p) if not TEST(b)] for p in ("start/", "done/"))
if sys.argv[1] == "count":
    print(len(start), "started,", len(done), "finished; our own checks left out")
else:
    with cf.ThreadPoolExecutor(16) as ex:
        rows = list(ex.map(lambda b: fetch(b["url"]), start + done))
    json.dump(rows, open(sys.argv[2], "w"))
    print(collections.Counter((r["step"], r["arm"]) for r in rows))
