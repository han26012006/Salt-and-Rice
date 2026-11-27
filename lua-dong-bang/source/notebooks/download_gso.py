"""
P12 Salt and Rice · T03 · download the raw public data again (GSO/NSO PX-Web + FAOSTAT bulk).

    python download_gso.py            # writes data/raw/gso, data/raw/gso_socio, data/raw/faostat

How the raw files in data/raw were first obtained (17/11/2026): the same requests as below, sent from a browser
on a team member's computer, because the cloud workspace used for the first pass cannot reach nso.gov.vn or
fao.org. The PX-Web JSON API (/api/v1/vi/) does not expose the agriculture database (HTTP 404), so tables are
requested through the PX-Web form (select values -> "Tiếp tục" with a file format), exactly as a person would.
FAOSTAT's query API now answers 401 without a token, so the public bulk file for Asia is used instead.

Test status (17/11/2026): the form logic of px_request() was checked against the live PX-Web pages for the two
hardest tables, V06.19 (37-unit list) and V02.03-07 (Ð/Đ labels): the POST it builds returns files whose byte size
and SHA-256 equal the manifest. Not yet run end to end with `requests` (session cookies) and not tested:
footnote_text() and save_faostat(). On the first Colab run, compare the new files with
data/raw/*/..._manifest.json. GSO updates tables in place, so a different hash can be a real update: then diff the
values before replacing anything, and log it.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import unicodedata
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, urljoin

import requests
from bs4 import BeautifulSoup

PX = "https://pxweb.nso.gov.vn"
DB_AGRI = "Nông nghiệp, lâm nghiệp và thủy sản"
DB_LIVING = "Y tế, văn hóa và MSDC"
DB_POP = "Dân số và lao động"
RICE_TABLES = [f"V06.{i}" for i in range(12, 25)]  # V06.12 national by season; V06.13–24 province × year
# V06.19–21 (Hè thu + Thu đông) list a different set of 37 units; the 17/11/2026 download kept all 37 and
# t03_pipeline.py filters them (cleaning log step 2). Keep that behaviour so the files match the manifest.
ALL_UNITS_TABLES = {"V06.19", "V06.20", "V06.21"}
SOCIO_TABLES = [(DB_LIVING, "V14.28"), (DB_LIVING, "V14.47"), (DB_POP, "V02.03-07"), (DB_POP, "V02.01")]
UNITS = ["CẢ NƯỚC", "Đồng bằng sông Cửu Long", "Long An", "Tiền Giang", "Bến Tre", "Trà Vinh", "Vĩnh Long",
         "Đồng Tháp", "An Giang", "Kiên Giang", "Cần Thơ", "Hậu Giang", "Sóc Trăng", "Bạc Liêu", "Cà Mau"]
FAO_ZIP = "https://bulks-faostat.fao.org/production/Production_Crops_Livestock_E_Asia.zip"
FAO_AREAS = {"237", "216", "115", "120", "28", "171", "101", "100", "351"}  # VN, TH, KH, LA, MM, PH, ID, IN, CN
FAO_ITEM = "27"  # Rice (CPC 0113, paddy)


def norm(s: str) -> str:
    s = unicodedata.normalize("NFC", s).replace("Ð", "Đ")
    return re.sub(r"\s+", " ", s).strip()


KEEP = {norm(u) for u in UNITS}


def px_request(sess: requests.Session, db: str, tid: str, fmt: str) -> requests.Response:
    """Fill the PX-Web selection form: all values of every variable, except the region list -> UNITS only
    (all units for ALL_UNITS_TABLES)."""
    url = f"{PX}/pxweb/vi/{quote(db)}/{quote(db)}/{tid}.px/"
    page = sess.get(url, timeout=60)
    page.raise_for_status()
    form = BeautifulSoup(page.text, "html.parser").find("form")
    data = [(i["name"], i.get("value", "")) for i in form.find_all("input")
            if i.get("type") in ("hidden", "text") and i.get("name")]
    for sel in form.find_all("select"):
        name, opts = sel["name"], sel.find_all("option")
        if name.endswith("OutputFormatDropDownList"):
            data.append((name, fmt))
            continue
        is_region = tid not in ALL_UNITS_TABLES and any(o.get_text(strip=True) == "Long An" for o in opts)
        data += [(name, o["value"]) for o in opts if not is_region or norm(o.get_text()) in KEEP]
    btn = form.find("input", {"type": "submit"})
    data.append((btn["name"], btn["value"]))
    resp = sess.post(urljoin(url, form["action"]), data=data, timeout=120)
    resp.raise_for_status()
    return resp


def footnote_text(resp: requests.Response) -> str:
    soup = BeautifulSoup(resp.content.decode("utf-8"), "html.parser")
    for t in soup(["script", "style"]):
        t.decompose()
    text = re.sub(r"\s+", " ", soup.get_text(" "))
    return text[text.rfind("Back ") + 5:].strip()


def save_px(tables: list[tuple[str, str]], out: Path, manifest_name: str) -> None:
    out.mkdir(parents=True, exist_ok=True)
    sess, man = requests.Session(), []
    for db, tid in tables:
        r = px_request(sess, db, tid, "FileTypeJsonStat")
        txt = r.content.decode("utf-8")
        (out / f"{tid}.json").write_text(txt, encoding="utf-8", newline="")
        fn = footnote_text(px_request(sess, db, tid, "footnoteView"))
        man.append(dict(table=tid, db=db, file=f"{tid}.json", http=r.status_code, bytes=len(r.content),
                        sha256_utf8=hashlib.sha256(txt.encode()).hexdigest(), footnote_view=fn))
        print(tid, r.status_code, len(r.content))
    meta = dict(retrieved_utc=datetime.now(timezone.utc).isoformat(), host=PX, tables=man,
                region_filter="by label (NFC, Ð->Đ): " + ", ".join(UNITS))
    (out / manifest_name).write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")


def save_faostat(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    r = requests.get(FAO_ZIP, timeout=300)
    r.raise_for_status()
    z = zipfile.ZipFile(io.BytesIO(r.content))
    text = z.read("Production_Crops_Livestock_E_Asia.csv").decode("windows-1252")
    lines = text.splitlines()
    head = next(csv.reader([lines[0]]))
    ia, ii = head.index("Area Code"), head.index("Item Code")
    keep = [lines[0]] + [ln for ln in lines[1:] if ln and (f := next(csv.reader([ln])))[ia] in FAO_AREAS
                         and f[ii] == FAO_ITEM]
    sub = "\n".join(keep)
    (out / "faostat_QCL_Asia_rice_subset.csv").write_text(sub, encoding="utf-8", newline="")
    for nm in ("Production_Crops_Livestock_E_Elements.csv", "Production_Crops_Livestock_E_Flags.csv"):
        (out / nm).write_text(z.read(nm).decode("windows-1252"), encoding="utf-8", newline="")
    meta = dict(source="FAOSTAT bulk QCL Asia", zip_url=FAO_ZIP, retrieved_utc=datetime.now(timezone.utc).isoformat(),
                zip_sha256=hashlib.sha256(r.content).hexdigest(), zip_bytes=len(r.content),
                last_modified=r.headers.get("last-modified"), rice_rows=len(keep) - 1,
                csv_subset_sha256_utf8=hashlib.sha256(sub.encode()).hexdigest())
    (out / "faostat_manifest.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print("FAOSTAT rows", len(keep) - 1)


if __name__ == "__main__":
    root = Path.cwd()
    save_px([(DB_AGRI, t) for t in RICE_TABLES], root / "data/raw/gso", "gso_download_manifest.json")
    save_px(SOCIO_TABLES, root / "data/raw/gso_socio", "gso_socio_manifest.json")
    save_faostat(root / "data/raw/faostat")
