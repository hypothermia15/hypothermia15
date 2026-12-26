#!/usr/bin/env python3
"""Cevrimdisi profil, SVG, README, CITATION.cff ve Copilot sema dogrulayicisi.

Kullanim: python3 tools/profil_kontrol.py [depo_koku]

Dis ag erisimi gerektirmez; hem GitHub Actions PR CI hem GitHub Copilot Coding
Agent (guvenlik duvarli bulut ortami) icinde guvenle calisir.
"""
import pathlib
import re
import sys
import xml.etree.ElementTree as ET

EXPECTED_SVGS = {
    "hero-light.svg": 256,
    "hero-dark.svg": 256,
    "doctor-guide-light.svg": 96,
    "doctor-guide-dark.svg": 96,
    "ecosystem-map-light.svg": 448,
    "ecosystem-map-dark.svg": 448,
    "section-klinik-light.svg": 62,
    "section-klinik-dark.svg": 62,
    "section-asistan-light.svg": 62,
    "section-asistan-dark.svg": 62,
    "section-modeller-light.svg": 62,
    "section-modeller-dark.svg": 62,
    "section-aile-light.svg": 62,
    "section-aile-dark.svg": 62,
    "section-research-light.svg": 62,
    "section-research-dark.svg": 62,
}

PRIVATE_REPOS = {
    "ameliyat-sabahi",
    "brain-rot-mu",
    "cocuk-istismari-bildirim",
    "cocuk-psikiyatrisi-sanati",
    "crs-ai-prompt-rehberi",
    "crs-makale-kulubu",
    "crs-soru-bankasi",
    "davranisin-biyolojisi",
    "dehb-katmanlari",
    "hickam-dusturu",
    "kendini-test-et",
    "miracbarisusta-site",
    "neurodiversity",
    "ocy-katmanlari",
    "olcek-puanlama",
    "osb-erken-mudahale-atlasi",
    "psikodinamik-okuma-rehberi",
    "ruhsal-gelisim-atlasi",
}

FORBIDDEN_SVG = ("<script", "<foreignObject", "@import", "fonts.googleapis", "fonts.gstatic")
STALE_SVG = (
    "30 ücretsiz",
    "29 çevrimdışı",
    "29/29",
    "30 Araç",
    "27 çalışma",
    "14 Açık Kaynak",
    "27 Açık Erişimli",
    "Aralık 2026",
    "31 Etkileşimli",
    "31 Araç",
    "31 Açık Erişimli",
    "14 Açık Depo",
    "30'u internetsiz",
    "30 rehber",
    "32 Etkileşimli",
    "32 Araç",
    "32 Açık Erişimli",
    "15 Açık Depo",
    "31'i internetsiz",
    "31 rehber",
)
CLINICIAN_JARGON = ("PWA", "XML", "CODEOWNERS", "dogrulama.yml", "copilot-instructions", "SM-2")


def _check_svgs(root: pathlib.Path, errors: list[str]) -> None:
    assets_dir = root / "assets"
    for fname, expected_h in EXPECTED_SVGS.items():
        path = assets_dir / fname
        if not path.is_file():
            errors.append(f"svg: eksik dosya assets/{fname}")
            continue
        raw = path.read_text(encoding="utf-8")
        try:
            el = ET.fromstring(raw)
        except ET.ParseError as exc:
            errors.append(f"svg: assets/{fname} gecersiz XML: {exc}")
            continue

        expected_vb = f"0 0 920 {expected_h}"
        if el.attrib.get("viewBox") != expected_vb:
            errors.append(f"svg: assets/{fname} viewBox={el.attrib.get('viewBox')} != {expected_vb}")
        if el.attrib.get("width") != "920" or el.attrib.get("height") != str(expected_h):
            errors.append(f"svg: assets/{fname} width/height 920x{expected_h} olmali")
        if el.attrib.get("role") != "img" or not el.attrib.get("aria-label", "").strip():
            errors.append(f"svg: assets/{fname} role='img' ve aria-label zorunlu")

        low = raw.lower()
        for bad in FORBIDDEN_SVG:
            if bad.lower() in low:
                errors.append(f"svg: assets/{fname} yasak yapi iceriyor: {bad}")
        if "@keyframes" in raw and "prefers-reduced-motion" not in raw:
            errors.append(f"svg: assets/{fname} @keyframes icin prefers-reduced-motion eksik")
        for stale in STALE_SVG:
            if stale in raw:
                errors.append(f"svg: assets/{fname} eski/sabit ifade iceriyor: {stale}")
        if "GitHub Pro CI" in raw:
            errors.append(f"svg: assets/{fname} yasak pazarlama/jargon ifadesi iceriyor: GitHub Pro CI")
        if not fname.startswith("section-research-"):
            for jargon in CLINICIAN_JARGON:
                if jargon in raw:
                    errors.append(f"svg: assets/{fname} hekim vitrininde teknik jargon iceriyor: {jargon}")
        if fname.startswith("ecosystem-map-"):
            for node in el.iter():
                if node.tag.endswith("text") and node.attrib.get("font-size") == "11.8":
                    line_txt = (node.text or "").strip()
                    if len(line_txt) > 66:
                        errors.append(
                            f"svg: assets/{fname} kart satiri cok uzun (>66 karakter, DejaVu Sans sag bosluk <16px riski): {line_txt}"
                        )


def _check_readme(root: pathlib.Path, errors: list[str]) -> None:
    readme_path = root / "README.md"
    if not readme_path.is_file():
        errors.append("readme: README.md eksik")
        return
    txt = readme_path.read_text(encoding="utf-8")

    for fname in EXPECTED_SVGS:
        if f"assets/{fname}" not in txt:
            errors.append(f"readme: assets/{fname} referansi eksik")

    for asset_ref in sorted(set(re.findall(r"(?<![/\w])assets/[A-Za-z0-9._/-]+", txt))):
        if not (root / asset_ref).is_file():
            errors.append(f"readme: yerel dosya bulunamadi: {asset_ref}")

    if re.search(r"\|\s*özel\s*\|", txt):
        errors.append("readme: '| özel |' hucre etiketi kullanilamaz")
    if re.search(r"\|\s*Kod\s*\|", txt):
        errors.append("readme: eski '| Kod |' sutun basligi kullanilamaz")

    for priv in sorted(PRIVATE_REPOS):
        url = f"https://github.com/hypothermia15/{priv}"
        if url in txt:
            errors.append(f"readme: ozel depo 404 baglantisi tespit edildi: {url}")

    res_idx = txt.find('id="research"')
    clinician_body = txt[:res_idx] if res_idx != -1 else txt
    for jargon in CLINICIAN_JARGON:
        if jargon in clinician_body:
            errors.append(f"readme: #research ustunde teknik jargon bulundu: {jargon}")

    s_idx = txt.find("<!-- BLOG-POST-LIST:START -->")
    e_idx = txt.find("<!-- BLOG-POST-LIST:END -->")
    if s_idx == -1 or e_idx == -1 or e_idx <= s_idx:
        errors.append("readme: BLOG-POST-LIST isaretleri eksik veya bozuk")
    elif not txt[s_idx + len("<!-- BLOG-POST-LIST:START -->"):e_idx].strip():
        errors.append("readme: BLOG-POST-LIST icerigi bos")

    for req in (
        "https://github.com/hypothermia15/hypothermia15/actions/workflows/profil-doi-kontrol.yml/badge.svg",
        "CITATION.cff",
        "```bibtex",
        "APA",
    ):
        if req not in txt:
            errors.append(f"readme: eksik akademik/atif ogesi: {req}")

    ids = set(re.findall(r'id="([^"]+)"', txt))
    anchors = set(re.findall(r'href="#([^"]+)"', txt)) | set(re.findall(r"\]\(#([^)\s]+)\)", txt))
    for anchor in sorted(anchors):
        if anchor not in ids:
            errors.append(f"readme: kirik ic baglanti #{anchor}")

    for line in txt.splitlines():
        if "karar-algoritmalari" in line and line.startswith("|") and "açık kaynak" in line.lower():
            errors.append("readme: karar-algoritmalari satiri 'açık kaynak' olarak etiketlenemez")


def _check_citation_and_copilot(root: pathlib.Path, errors: list[str]) -> None:
    cit_path = root / "CITATION.cff"
    if not cit_path.is_file():
        errors.append("citation: CITATION.cff eksik")
    else:
        cit = cit_path.read_text(encoding="utf-8")
        for req in ("cff-version: 1.2.0", "https://orcid.org/0000-0002-1573-3165"):
            if req not in cit:
                errors.append(f"citation: CITATION.cff icinde '{req}' eksik")
        if not re.search(r"^version:\s*", cit, flags=re.M):
            errors.append("citation: CITATION.cff icinde 'version:' alani eksik")

    gh_dir = root / ".github"
    if not (gh_dir / "copilot-instructions.md").is_file():
        errors.append("copilot: .github/copilot-instructions.md eksik")

    def _extract_frontmatter(text: str) -> str | None:
        m = re.match(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)", text, flags=re.S)
        return m.group(1) if m else None

    def _has_nonempty_key(fm: str, key: str) -> bool:
        return bool(
            re.search(
                rf'^{re.escape(key)}:[ \t]*(?:"[^"\r\n]+"|\'[^\'\r\n]+\'|[^\s"\'][^\r\n]*)',
                fm,
                flags=re.M,
            )
        )

    inst_dir = gh_dir / "instructions"
    inst_files = sorted(inst_dir.glob("*.instructions.md")) if inst_dir.is_dir() else []
    if not inst_files:
        errors.append("copilot: .github/instructions/*.instructions.md bulunamadi")
    for f in inst_files:
        fm = _extract_frontmatter(f.read_text(encoding="utf-8"))
        if fm is None or not _has_nonempty_key(fm, "applyTo"):
            errors.append(f"copilot: {f.name} frontmatter icinde gecerli applyTo eksik")

    agents_dir = gh_dir / "agents"
    agent_files = sorted(agents_dir.glob("*.agent.md")) if agents_dir.is_dir() else []
    if not agent_files:
        errors.append("copilot: .github/agents/*.agent.md bulunamadi")
    for f in agent_files:
        if not re.fullmatch(r"[a-zA-Z0-9._-]+\.agent\.md", f.name):
            errors.append(f"copilot: gecersiz ajan dosya adi: {f.name}")
        fm = _extract_frontmatter(f.read_text(encoding="utf-8"))
        if fm is None or not _has_nonempty_key(fm, "name") or not _has_nonempty_key(fm, "description"):
            errors.append(f"copilot: {f.name} frontmatter icinde gecerli name ve description zorunlu")
        elif re.search(r"^tools:[ \t]*", fm, flags=re.M):
            errors.append(f"copilot: {f.name} frontmatter icinde tools: kisitlamasi kullanilmamali")

    prompts_dir = gh_dir / "prompts"
    prompt_files = sorted(prompts_dir.glob("*.prompt.md")) if prompts_dir.is_dir() else []
    if not prompt_files:
        errors.append("copilot: .github/prompts/*.prompt.md bulunamadi")
    for f in prompt_files:
        fm = _extract_frontmatter(f.read_text(encoding="utf-8"))
        if fm is None or not _has_nonempty_key(fm, "description"):
            errors.append(f"copilot: {f.name} frontmatter icinde gecerli description eksik")

    setup_wf = gh_dir / "workflows" / "copilot-setup-steps.yml"
    if not setup_wf.is_file():
        errors.append("copilot: .github/workflows/copilot-setup-steps.yml eksik")
    else:
        cs = setup_wf.read_text(encoding="utf-8")
        if not re.search(r"^\s+copilot-setup-steps:\s*$", cs, flags=re.M):
            errors.append("copilot: copilot-setup-steps.yml icinde 'copilot-setup-steps' job adi zorunlu")
        if "doi_kontrol.py" in cs:
            errors.append("copilot: copilot-setup-steps.yml dis ag gerektiren doi_kontrol.py cagirmamali")
        if not re.search(r"^\s*contents:\s*read\s*$", cs, flags=re.M):
            errors.append("copilot: copilot-setup-steps.yml icinde 'contents: read' izni zorunlu")
        if "write-all" in cs:
            errors.append("copilot: copilot-setup-steps.yml icinde 'write-all' izni kullanilamaz")

    pdoi = gh_dir / "workflows" / "profil-doi-kontrol.yml"
    if not pdoi.is_file():
        errors.append("workflow: .github/workflows/profil-doi-kontrol.yml eksik")
    elif not re.search(r"^\s*pull_request:\s*$", pdoi.read_text(encoding="utf-8"), flags=re.M):
        errors.append("workflow: profil-doi-kontrol.yml icinde aktif pull_request tetikleyicisi eksik")


def validate_repo(repo_root: pathlib.Path) -> list[str]:
    errors: list[str] = []
    _check_svgs(repo_root, errors)
    _check_readme(repo_root, errors)
    _check_citation_and_copilot(repo_root, errors)
    return errors


def main() -> int:
    root = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(".")
    errors = validate_repo(root.resolve())
    if errors:
        print(f"HATA ({len(errors)} sorun):")
        for e in errors:
            print(f"  - {e}")
        return 1
    print("OK: Tum profil, SVG, README, CITATION.cff ve Copilot kontrolleri gecti.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
