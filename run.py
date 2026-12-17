#!/usr/bin/env python3
"""Hameem Quran Competition: edit every new recitation video on the website.

Runs on GitHub Actions. Needs one secret: EDIT_KEY.
For each waiting video: download it, make 3 copies with edit.py, upload them back to the
website (the Drive script then moves them into "Hameem Competition - Edited"), mark it done.
Logs show only the HQ number, never names or the key.
"""
import json, os, shutil, sys, tempfile, time, traceback, urllib.error, urllib.parse, urllib.request
import edit

SITE = (os.environ.get("SITE") or "https://spring-cloud-41a3.saadharoon890.workers.dev").rstrip("/")
KEY = os.environ["EDIT_KEY"]
MAX_MINUTES = float(os.environ.get("MAX_MINUTES", "300"))
CHUNK = 16 * 1024 * 1024


def call(method, path, body=None, data=None, headers=None, tries=4):
    h = {"x-edit-key": KEY, "user-agent": "hameem-video-editor"}
    h.update(headers or {})
    if body is not None:
        data = json.dumps(body).encode()
        h["content-type"] = "application/json"
    for t in range(tries):
        try:
            req = urllib.request.Request(SITE + path, data=data, method=method, headers=h)
            with urllib.request.urlopen(req, timeout=300) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            if e.code == 507:  # website storage is full: wait for the Drive copy to free space
                print("website storage full, waiting 10 min")
                time.sleep(600)
                continue
            if e.code < 500 or t == tries - 1:
                raise RuntimeError(f"{method} {path.split('?')[0]} -> {e.code} {e.read()[:300]!r}")
        except (urllib.error.URLError, TimeoutError) as e:
            if t == tries - 1:
                raise
        time.sleep(5 * (t + 1))
    raise RuntimeError(f"{method} {path.split('?')[0]} gave up")


def download(f, dest):
    with open(dest, "wb") as out:
        off = 0
        while off < f["size"]:
            end = min(f["size"], off + CHUNK) - 1
            _, b = call("GET", "/api/edit/file?key=" + urllib.parse.quote(f["key"]), headers={"range": f"bytes={off}-{end}"})
            if not b:
                raise RuntimeError("empty download")
            out.write(b)
            off += len(b)


def main():
    started = time.time()
    done = failed = 0
    seen = set()
    while (time.time() - started) / 60 < MAX_MINUTES:
        _, b = call("GET", "/api/edit/pending")
        files = [f for f in json.loads(b).get("files", []) if f["id"] not in seen]
        if not files:
            break
        for f in files:
            if (time.time() - started) / 60 > MAX_MINUTES:
                break
            seen.add(f["id"])
            work = tempfile.mkdtemp()
            try:
                t0 = time.time()
                src = os.path.join(work, "in." + (f["key"].rsplit(".", 1)[-1] or "mp4"))
                download(f, src)
                info = {"name": f.get("name"), "city": f.get("city"),
                        "institution": f.get("institution") or f.get("school")}
                theme = "dark" if int(f["id"]) % 2 else "light"  # alternate the two website themes
                outs = edit.build(src, os.path.join(work, "out"), info, theme)
                for name, p in outs.items():
                    with open(p, "rb") as fh:
                        data = fh.read()
                    call("PUT", f"/api/edit/upload?id={f['id']}&name={name}.mp4", data=data,
                         headers={"content-type": "video/mp4", "content-length": str(len(data))})
                call("POST", "/api/edit/done", body={"id": f["id"]})
                done += 1
                print(f"{f['regNo']}: done in {time.time() - t0:.0f}s")
            except Exception as e:
                failed += 1
                print(f"{f['regNo']}: FAILED {e}")
                traceback.print_exc()
                try:
                    call("POST", "/api/edit/failed", body={"id": f["id"], "error": str(e)[:500]})
                except Exception as e2:
                    print("could not report failure:", e2)
            finally:
                shutil.rmtree(work, ignore_errors=True)
    print(f"edited {done}, failed {failed}")


if __name__ == "__main__":
    main()
