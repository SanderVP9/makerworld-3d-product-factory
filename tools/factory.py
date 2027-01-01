"""Productbeheer voor de MakerWorld-fabriek. Alleen standaardbibliotheek.

  python tools/factory.py new <slug> --title "..." --idea "..." --category <groep> [--difference "..."] [--test]
  python tools/factory.py list | verify | history
  python tools/factory.py freeze <id>
  python tools/factory.py newversion <id> --reason "..."
  python tools/factory.py originality <id>      controleert de originaliteitsbeoordeling
  python tools/factory.py physical <id> --result geslaagd|mislukt --quote "letterlijk citaat gebruiker"
  python tools/factory.py pubcheck <id>         maakt een nieuw publicatiecontroleformulier
  python tools/factory.py status <id> <status> [--approval "letterlijk citaat gebruiker"] [--url ...]
"""
import argparse, hashlib, json, os, re, stat, sys
from datetime import datetime
from pathlib import Path

STATUSES = ["Pending", "Approved", "Published", "Archive"]
SUBDIRS = ["CAD", "STL", "renders", "photos", "docs"]
ALLOWED = {"Pending": ["Approved", "Archive"], "Approved": ["Published", "Pending", "Archive"],
           "Published": ["Archive"], "Archive": ["Pending"]}
BEGIN, END = "<!-- AUTO:BEGIN -->", "<!-- AUTO:END -->"
ROOT = Path(__file__).resolve().parent.parent


def die(msg):
    sys.exit("GEWEIGERD: " + msg)


def now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_config():
    return json.loads((ROOT / "config/factory.json").read_text(encoding="utf-8"))


def write_atomic(path, text):
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def save(folder, data):
    write_atomic(folder / "product.json", json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def products():
    out = []
    for status in STATUSES:
        for f in sorted((ROOT / "products" / status).glob("MW-*/product.json")):
            out.append((status, f.parent, json.loads(f.read_text(encoding="utf-8"))))
    return out


def find(pid):
    hits = [p for p in products() if p[2]["id"] == pid]
    if len(hits) != 1:
        die(f"{pid}: {len(hits)} producten gevonden, verwacht precies 1")
    return hits[0]


def log(data, text):
    data["events"].append({"at": now(), "version": data["version"], "text": text})


def version_files(folder, version):
    """Alle bestanden van een versie: de naam bevat _vNN."""
    pat = re.compile(rf"_v{version:02d}(?!\d)")
    return sorted(p for d in SUBDIRS for p in (folder / d).rglob("*") if p.is_file() and pat.search(p.name))


def frozen_problems(folder, data):
    bad = []
    for v, files in data["frozen"].items():
        for rel, digest in files.items():
            p = folder / rel
            if not p.exists():
                bad.append(f"{data['id']} v{v}: ONTBREEKT {rel}")
            elif sha(p) != digest:
                bad.append(f"{data['id']} v{v}: GEWIJZIGD {rel}")
    return bad


def doc_base(data):
    return f"{data['slug']}_v{data['version']:02d}"


def technical_label(data):
    qc = data["qc"]
    if not qc or qc["version"] != data["version"]:
        return "Niet technisch gecontroleerd"
    return "Technisch gecontroleerd" if qc["passed"] else "Technisch afgekeurd"


def physical_label(data):
    ph = data.get("physical")
    if not ph or ph["version"] != data["version"]:
        return "Nog niet fysiek getest"
    return "Fysiek getest: " + ph["result"]


def write_originality(folder, data, previous=None):
    form = previous or {"searches": [], "comparables": [], "none_found_explanation": "",
                        "own_catalogue": {"compared_ids": [], "conclusion": ""}, "distinguishing_feature": ""}
    form = {"verdict": "open", "_keuzes": "onderscheidend | onvoldoende", "checked_at": "",
            "_searches": "minstens 2 sites: {site, query}", "_comparables": "minstens 3: {title, url, difference}",
            **{k: v for k, v in form.items() if k not in ("verdict", "checked_at")},
            "more_than_size_color_text_pattern": False}
    with open(folder / "docs" / f"{doc_base(data)}_originaliteit.json", "x", encoding="utf-8") as f:
        json.dump(form, f, indent=2, ensure_ascii=False)


def originality_problems(folder, data):
    """Lege lijst als de beoordeling compleet en positief is. Toetst volledigheid, niet de waarheid."""
    path = folder / "docs" / f"{doc_base(data)}_originaliteit.json"
    if not path.exists():
        return [f"docs/{path.name} ontbreekt"]
    o, bad = json.loads(path.read_text(encoding="utf-8")), []
    if o["verdict"] != "onderscheidend":
        bad.append(f"oordeel is '{o['verdict']}'")
    if not o["checked_at"]:
        bad.append("checked_at ontbreekt")
    if len({s.get("site") for s in o["searches"] if s.get("site") and s.get("query")}) < 2:
        bad.append("op minder dan 2 sites gezocht")
    good = [c for c in o["comparables"] if c.get("title") and c.get("difference")
            and str(c.get("url", "")).startswith("https://")]
    if len(good) < 3 and not o["none_found_explanation"].strip():
        bad.append("minder dan 3 vergelijkbare modellen met url en verschil, zonder uitleg")
    others = {d["id"] for _, _, d in products()} - {data["id"]}
    missing = others - set(o["own_catalogue"]["compared_ids"])
    if missing:
        bad.append("niet vergeleken met eigen producten " + ", ".join(sorted(missing)))
    if not o["distinguishing_feature"].strip():
        bad.append("onderscheidend kenmerk ontbreekt")
    if o["more_than_size_color_text_pattern"] is not True:
        bad.append("verschil is niet meer dan maat, kleur, tekst of patroon")
    return bad


def cmd_originality(a):
    _, folder, data = find(a.id)
    bad = originality_problems(folder, data)
    if bad:
        die("; ".join(bad))
    print("OK: originaliteitsbeoordeling compleet")


def cmd_physical(a):
    _, folder, data = find(a.id)
    if not a.quote.strip():
        die("--quote met de letterlijke testmelding van de gebruiker is verplicht")
    if str(data["version"]) not in data["frozen"]:
        die("een fysieke test hoort bij een bevroren versie")
    data["physical"] = {"at": now(), "version": data["version"], "result": a.result, "quote": a.quote}
    log(data, f"Fysieke test door gebruiker: {a.result}")
    save(folder, data)
    cmd_history(None)
    print(physical_label(data))


PUB_ITEMS = {
    "rules_current": "Actuele Model Upload, Print Profile en Community Guidelines vandaag opnieuw gelezen",
    "photos": "Minstens 3 scherpe foto's van de echte, complete print vanuit verschillende hoeken; cover niet misleidend",
    "ai_label": "AI-vermelding nagekeken in regels en uploadformulier, en juist ingevuld",
    "print_profile": "3MF voor de P1S met succes geprint; titel, printtijd, kleuren en foto's kloppen met het profiel",
    "license_ip": "Juiste licentie en uploadtype; geen merken, andermans ontwerp of beeld",
    "fusion_license": "Gebruik past binnen de Fusion-licentie (Personal is niet-commercieel)"}


def cmd_pubcheck(a):
    _, folder, data = find(a.id)
    n = len(list((folder / "docs").glob(f"{doc_base(data)}_publicatiecheck_r*.json"))) + 1
    path = folder / "docs" / f"{doc_base(data)}_publicatiecheck_r{n:02d}.json"
    form = {"checked_at": now(), "items": {k: {"question": q, "ok": None, "evidence": ""} for k, q in PUB_ITEMS.items()}}
    with open(path, "x", encoding="utf-8") as f:
        json.dump(form, f, indent=2, ensure_ascii=False)
    print(path)


def pubcheck_problems(folder, data):
    files = sorted((folder / "docs").glob(f"{doc_base(data)}_publicatiecheck_r*.json"))
    if not files:
        return ["publicatiecontrole ontbreekt (pubcheck)"]
    form = json.loads(files[-1].read_text(encoding="utf-8"))
    bad = [f"publicatiecontrole '{k}' niet akkoord of zonder bewijs" for k in PUB_ITEMS
           if form["items"].get(k, {}).get("ok") is not True or not form["items"][k]["evidence"].strip()]
    age = datetime.now().astimezone() - datetime.fromisoformat(form["checked_at"])
    if age.days >= load_config()["publication_check_max_age_days"]:
        bad.append("publicatiecontrole is verouderd")
    return bad


def cmd_new(a):
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", a.slug):
        die("slug mag alleen a-z, 0-9 en streepjes bevatten")
    existing = products()
    if any(d["slug"] == a.slug for _, _, d in existing):
        die(f"slug '{a.slug}' bestaat al; gebruik newversion voor een verbetering")
    same = [d["id"] for _, _, d in existing if d.get("category") == a.category and d.get("kind") != "test"]
    if same and not (a.difference or "").strip():
        die(f"categorie '{a.category}' bevat al {', '.join(same)}; leg met --difference uit wat wezenlijk anders is")
    number = max([int(d["id"][3:]) for _, _, d in existing] + [0]) + 1
    pid = f"MW-{number:04d}"
    folder = ROOT / "products/Pending" / f"{pid}_{a.slug}"
    folder.mkdir()
    for s in SUBDIRS:
        (folder / s).mkdir()
    data = {"id": pid, "slug": a.slug, "title": a.title, "idea": a.idea, "category": a.category,
            "difference": a.difference, "kind": "test" if a.test else "product", "created": now(),
            "version": 1, "qc": None, "frozen": {}, "approval": None, "physical": None, "url": None, "events": []}
    log(data, "Aangemaakt")
    write_originality(folder, data)
    save(folder, data)
    cmd_history(None)
    print(folder)


def cmd_freeze(a):
    _, folder, data = find(a.id)
    v = str(data["version"])
    if v in data["frozen"]:
        die(f"{a.id} v{v} is al bevroren")
    check_qc(folder, data)
    bad = frozen_problems(folder, data)
    if bad:
        die("; ".join(bad))
    if data["kind"] != "test" and originality_problems(folder, data):
        die("; ".join(originality_problems(folder, data)))
    text = folder / "docs" / f"{doc_base(data)}_beschrijving.md"
    if not text.exists():
        die(f"docs/{text.name} ontbreekt")
    files = version_files(folder, data["version"])
    data["frozen"][v] = {p.relative_to(folder).as_posix(): sha(p) for p in files}
    log(data, f"Versie bevroren ({len(files)} bestanden)")
    save(folder, data)
    for p in files:
        p.chmod(stat.S_IREAD)
    cmd_history(None)
    print(f"{a.id} v{v}: {len(files)} bestanden bevroren en alleen-lezen")


def cmd_newversion(a):
    status, folder, data = find(a.id)
    if status != "Pending":
        die("zet het product eerst terug naar Pending (een gepubliceerd product via Archive)")
    if str(data["version"]) not in data["frozen"]:
        die("huidige versie is nog niet bevroren")
    old = folder / "docs" / f"{doc_base(data)}_originaliteit.json"
    data["version"] += 1
    data["qc"] = data["approval"] = data["physical"] = None
    write_originality(folder, data, json.loads(old.read_text(encoding="utf-8")) if old.exists() else None)
    log(data, "Nieuwe versie: " + a.reason)
    save(folder, data)
    cmd_history(None)
    print(f"{a.id}: nu v{data['version']:02d}")


def check_qc(folder, data):
    qc = data["qc"]
    if not qc or not qc["passed"] or qc["version"] != data["version"]:
        die("geen geslaagde kwaliteitscontrole voor de huidige versie")
    stl = folder / qc["stl"]
    if not stl.exists() or sha(stl) != qc["stl_sha256"]:
        die("STL is gewijzigd na de kwaliteitscontrole; controleer opnieuw")


def cmd_status(a):
    status, folder, data = find(a.id)
    if a.status not in ALLOWED[status]:
        die(f"{status} -> {a.status} is niet toegestaan")
    bad = frozen_problems(folder, data)
    if bad:
        die("; ".join(bad))
    if a.status in ("Approved", "Published"):
        if data["kind"] == "test":
            die("dit is een technische test en geen product voor publicatie")
        if not (a.approval or "").strip():
            die("--approval met het letterlijke akkoord van de gebruiker is verplicht")
        check_qc(folder, data)
        if str(data["version"]) not in data["frozen"]:
            die("bevries de versie eerst (freeze)")
    if a.status == "Published":
        need = load_config()["min_real_photos"]
        n = len({sha(p) for p in (folder / "photos").iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")})
        if n < need:
            die(f"{n} echte printfoto's in photos/, minimaal {need} nodig")
        if physical_label(data) != "Fysiek getest: geslaagd":
            die("geen geslaagde fysieke test door de gebruiker voor deze versie")
        if pubcheck_problems(folder, data):
            die("; ".join(pubcheck_problems(folder, data)))
        if not re.match(r"https://(www\.)?makerworld\.com/", a.url or ""):
            die("--url van de MakerWorld-pagina is verplicht")
        data["url"] = a.url
    if a.approval:
        data["approval"] = {"at": now(), "for": a.status, "version": data["version"], "quote": a.approval}
    target = ROOT / "products" / a.status / folder.name
    if target.exists():
        die(f"{target} bestaat al")
    os.rename(folder, target)
    log(data, f"{status} -> {a.status}")
    save(target, data)
    cmd_history(None)
    print(target)


def cmd_list(a):
    for status, _, d in products():
        print(f"{d['id']}  v{d['version']:02d}  {status}  {technical_label(d)}  {physical_label(d)}  {d['kind']}  {d['title']}")


def cmd_verify(a):
    items = products()
    bad = [b for _, f, d in items for b in frozen_problems(f, d)]
    ids = [d["id"] for _, _, d in items]
    bad += [f"DUBBEL ID {i}" for i in sorted(set(ids)) if ids.count(i) > 1]
    print("\n".join(bad) or f"OK: {len(items)} product(en), alle bevroren bestanden ongewijzigd")
    sys.exit(bool(bad))


def cmd_history(a):
    path = ROOT / "PROJECT_HISTORY.md"
    text = path.read_text(encoding="utf-8")
    if text.count(BEGIN) != 1 or text.count(END) != 1:
        die("AUTO-markeringen ontbreken in PROJECT_HISTORY.md")
    esc = lambda s: str(s).replace("|", "\\|").replace("\n", " ")
    rows = ["| ID | Product | Soort | Versie | Status | Technisch | Fysiek | Filament | Printtijd | Aangemaakt | MakerWorld |",
            "|---|---|---|---|---|---|---|---|---|---|---|"]
    events = []
    for status, folder, d in products():
        qc = d["qc"] or {}
        grams = f"{qc['filament_g']} g" if qc.get("filament_g") is not None else "-"
        minutes = f"{qc['print_minutes']} min" if qc.get("print_minutes") is not None else "-"
        link = folder.relative_to(ROOT).as_posix()
        rows.append(f"| [{d['id']}]({link}/) | {esc(d['title'])} | {d['kind']} | v{d['version']:02d} | {status} "
                    f"| {technical_label(d)} | {physical_label(d)} | {grams} | {minutes} | {d['created'][:10]} | {d['url'] or '-'} |")
        events += [(e["at"], f"- {e['at'][:16].replace('T', ' ')} {d['id']} v{e['version']:02d}: {esc(e['text'])}")
                   for e in d["events"]]
    body = "\n".join(rows + ["", "### Logboek", ""] + [t for _, t in sorted(events)])
    head, rest = text.split(BEGIN)
    write_atomic(path, head + BEGIN + "\n" + body + "\n" + END + rest.split(END)[1])


def main():
    global ROOT
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--root", type=Path, help="andere projectmap (voor tests)")
    s = p.add_subparsers(dest="cmd", required=True)
    c = s.add_parser("new"); c.add_argument("slug"); c.add_argument("--title", required=True); c.add_argument("--idea", required=True)
    c.add_argument("--category", required=True); c.add_argument("--difference"); c.add_argument("--test", action="store_true")
    for n in ("list", "verify", "history"):
        s.add_parser(n)
    for n in ("freeze", "originality", "pubcheck"):
        c = s.add_parser(n); c.add_argument("id")
    c = s.add_parser("physical"); c.add_argument("id"); c.add_argument("--quote", required=True)
    c.add_argument("--result", choices=["geslaagd", "mislukt"], required=True)
    c = s.add_parser("newversion"); c.add_argument("id"); c.add_argument("--reason", required=True)
    c = s.add_parser("status"); c.add_argument("id"); c.add_argument("status", choices=STATUSES)
    c.add_argument("--approval"); c.add_argument("--url")
    a = p.parse_args()
    if a.root:
        ROOT = a.root.resolve()
    globals()["cmd_" + a.cmd](a)


if __name__ == "__main__":
    main()
