# Puts back third_party/win_build_output (Chromium's checked-in outputs of Windows-only tools,
# MIDL .tlb and MC .bin), which ungoogled-chromium's binary pruning removes and a Linux
# cross-build cannot make. Run in the Windows source tree: python3 fetch-win-build-output.py
# <pruning.list> <chromium version>
# googlesource answers 429 (Too Many Requests) to bursts (01 Dec 2026, Chromium 158: 6 threads): 3 threads, each
# file retried with a growing pause; a file already there from an interrupted run is kept (written via .part).
import base64, concurrent.futures, os, sys, time, urllib.error, urllib.request
pruning, version = sys.argv[1], sys.argv[2]
paths = [l.strip() for l in open(pruning) if l.startswith("third_party/win_build_output/")]
def get(p):
    if os.path.exists(p):
        return p
    url = f"https://chromium.googlesource.com/chromium/src/+/{version}/{p}?format=TEXT"
    for attempt in range(8):
        try:
            data = base64.b64decode(urllib.request.urlopen(url, timeout=60).read())
            break
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503) or attempt == 7:
                raise
            time.sleep(min(5 * 2 ** attempt, 120))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p + ".part", "wb").write(data)
    os.replace(p + ".part", p)
    return p
with concurrent.futures.ThreadPoolExecutor(3) as ex:
    for p in ex.map(get, paths):
        print(p)
