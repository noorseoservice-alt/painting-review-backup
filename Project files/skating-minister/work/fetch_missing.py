"""Fetch the images Wikimedia's rate limit blocked earlier. Slow on purpose."""
import json, os, ssl, sys, time, urllib.parse, urllib.request
import certifi
CTX = ssl.create_default_context(cafile=certifi.where())
UA = {"User-Agent": "ImageFetcher/1.0 (personal research script)"}
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "img")
WANT = {
    "glengarry.jpg": "Sir Henry Raeburn - Colonel Alastair Ranaldson Macdonell of Glengarry (1771 - 1828) - Google Art Project.jpg",
    "drummond.jpg": "The Drummond Children MET DP170905.jpg",
    "adam_smith.jpg": "Adam Smith The Muir portrait.jpg",
}
def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), context=CTX, timeout=60).read()
for out, title in WANT.items():
    dst = os.path.join(OUT, out)
    if os.path.exists(dst) and os.path.getsize(dst) > 20000:
        print("have", out); continue
    for attempt in range(8):
        try:
            q = urllib.parse.urlencode({"action": "query", "titles": "File:" + title, "prop": "imageinfo",
                                        "iiprop": "url|size", "iiurlwidth": 3000, "format": "json"})
            info = next(iter(json.loads(get("https://commons.wikimedia.org/w/api.php?" + q))["query"]["pages"].values()))["imageinfo"][0]
            url = info["thumburl"] if info["width"] > 3000 else info["url"]
            time.sleep(20)
            data = get(url)
            open(dst, "wb").write(data)
            print("got", out, len(data), info["width"], info["height"]); break
        except Exception as e:
            print("retry", out, attempt, e); time.sleep(45 * (attempt + 1))
    time.sleep(30)
