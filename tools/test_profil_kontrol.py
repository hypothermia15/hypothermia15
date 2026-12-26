#!/usr/bin/env python3
"""Unit tests for tools/profil_kontrol.py."""
import pathlib
import tempfile
import unittest

try:
    from tools import profil_kontrol
except ImportError:
    import profil_kontrol


def _minimal_svg(height: int, body: str = "") -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 {height}" '
        f'width="920" height="{height}" role="img" aria-label="Test SVG">{body}</svg>\n'
    )


def _seed_valid_repo(root: pathlib.Path) -> None:
    (root / "assets" / "thumbs").mkdir(parents=True)
    (root / ".github" / "instructions").mkdir(parents=True)
    (root / ".github" / "agents").mkdir(parents=True)
    (root / ".github" / "prompts").mkdir(parents=True)
    (root / ".github" / "workflows").mkdir(parents=True)

    for fname, h in profil_kontrol.EXPECTED_SVGS.items():
        extra = ""
        if fname.startswith("hero-"):
            extra = (
                "<style>@keyframes p{0%{opacity:.5}100%{opacity:1}}"
                "@media (prefers-reduced-motion: reduce){*{animation:none}}</style>"
            )
        (root / "assets" / fname).write_text(_minimal_svg(h, extra), encoding="utf-8")

    (root / "assets" / "thumbs" / "sample.jpg").write_bytes(b"jpg")

    svg_refs = "\n".join(f'<img src="assets/{f}">' for f in profil_kontrol.EXPECTED_SVGS)
    readme = f"""<a id="rehberler"></a>
{svg_refs}
<img src="assets/thumbs/sample.jpg">
| Kapak | Rehber | Ne İşe Yarar? | Erişim |
| :---: | :--- | :--- | :---: |
| x | y | z | [**Aç&nbsp;→**](https://miracbarisusta.com/karar-algoritmalari/)<br><sub><a href="https://github.com/hypothermia15/karar-algoritmalari">kod</a></sub> |
<a id="research"></a>
<!-- BLOG-POST-LIST:START -->
- [Yazı](https://miracbarisusta.com/yazilar/ornek/)
<!-- BLOG-POST-LIST:END -->
<a id="atif"></a>
[![DOI](https://github.com/hypothermia15/hypothermia15/actions/workflows/profil-doi-kontrol.yml/badge.svg)](https://github.com/hypothermia15/hypothermia15/actions/workflows/profil-doi-kontrol.yml)
[CITATION.cff](CITATION.cff)
APA
```bibtex
@software{{test}}
```
<a href="#rehberler">Yukarı</a>
"""
    (root / "README.md").write_text(readme, encoding="utf-8")

    (root / "CITATION.cff").write_text(
        'cff-version: 1.2.0\n'
        'version: "2026.12"\n'
        'title: "Test"\n'
        'authors:\n'
        '  - family-names: "Usta"\n'
        '    given-names: "Miraç Barış"\n'
        '    orcid: "https://orcid.org/0000-0002-1573-3165"\n',
        encoding="utf-8",
    )

    (root / ".github" / "copilot-instructions.md").write_text("# Kurallar\n", encoding="utf-8")
    (root / ".github" / "instructions" / "svg-editorial.instructions.md").write_text(
        '---\napplyTo: "assets/**/*.svg"\n---\nKurallar\n', encoding="utf-8"
    )
    (root / ".github" / "agents" / "klinik-editor.agent.md").write_text(
        '---\nname: klinik-editor\ndescription: "Klinik editör"\n---\nTalimat\n',
        encoding="utf-8",
    )
    (root / ".github" / "prompts" / "yeni-arac-ekle.prompt.md").write_text(
        '---\ndescription: "Yeni araç ekle"\n---\nAdımlar\n', encoding="utf-8"
    )
    (root / ".github" / "workflows" / "copilot-setup-steps.yml").write_text(
        "name: Copilot Setup Steps\non:\n  workflow_dispatch:\npermissions:\n  contents: read\n"
        "jobs:\n  copilot-setup-steps:\n    runs-on: ubuntu-latest\n    steps:\n      - run: python3 tools/profil_kontrol.py\n",
        encoding="utf-8",
    )
    (root / ".github" / "workflows" / "profil-doi-kontrol.yml").write_text(
        "name: Profil DOI\non:\n  push:\n    branches: [main]\n  pull_request:\n    paths:\n      - 'README.md'\n"
        "  schedule:\n    - cron: '17 4 * * 1'\n  workflow_dispatch:\npermissions:\n  contents: read\njobs:\n  doi:\n    uses: hypothermia15/hypothermia15/.github/workflows/doi-kontrol.yml@main\n",
        encoding="utf-8",
    )


class ProfilKontrolTest(unittest.TestCase):
    def test_valid_fixture_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _seed_valid_repo(root)
            self.assertEqual(profil_kontrol.validate_repo(root), [])

    def test_svg_rejects_script_foreignobject_reduced_motion_and_stale_date(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _seed_valid_repo(root)
            (root / "assets" / "hero-light.svg").write_text(
                _minimal_svg(
                    256,
                    "<script>alert(1)</script><style>@keyframes x{}</style>Aralık 2026 31 Etkileşimli 30'u internetsiz 14 Açık Depo 32 Etkileşimli 32 Araç 32 Açık Erişimli 15 Açık Depo 31'i internetsiz 31 rehber",
                ),
                encoding="utf-8",
            )
            (root / "assets" / "hero-dark.svg").write_text(
                _minimal_svg(198, "<foreignObject/>"),
                encoding="utf-8",
            )
            errs = "\n".join(profil_kontrol.validate_repo(root))
            self.assertIn("<script", errs)
            self.assertIn("prefers-reduced-motion", errs)
            self.assertIn("Aralık 2026", errs)
            self.assertIn("31 Etkileşimli", errs)
            self.assertIn("30'u internetsiz", errs)
            self.assertIn("14 Açık Depo", errs)
            self.assertIn("32 Etkileşimli", errs)
            self.assertIn("32 Araç", errs)
            self.assertIn("32 Açık Erişimli", errs)
            self.assertIn("15 Açık Depo", errs)
            self.assertIn("31'i internetsiz", errs)
            self.assertIn("31 rehber", errs)
            self.assertIn("viewBox", errs)
            self.assertIn("<foreignObject", errs)

    def test_readme_rejects_ozel_private_url_jargon_and_missing_blog_markers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _seed_valid_repo(root)
            readme_path = root / "README.md"
            txt = readme_path.read_text(encoding="utf-8")
            txt = txt.replace(
                "<!-- BLOG-POST-LIST:START -->\n- [Yazı](https://miracbarisusta.com/yazilar/ornek/)\n<!-- BLOG-POST-LIST:END -->",
                "<!-- BLOG-POST-LIST:START -->\n<!-- BLOG-POST-LIST:END -->",
            )
            txt = txt.replace(
                "| x | y | z |",
                "| x | y | 30 çevrimdışı PWA [link](https://github.com/hypothermia15/olcek-puanlama) <a href=\"#yok\">b</a> | özel |",
            )
            readme_path.write_text(txt, encoding="utf-8")
            errs = "\n".join(profil_kontrol.validate_repo(root))
            self.assertIn("özel", errs)
            self.assertIn("olcek-puanlama", errs)
            self.assertIn("PWA", errs)
            self.assertIn("BLOG-POST-LIST", errs)
            self.assertIn("#yok", errs)

    def test_citation_cff_and_copilot_schemas(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _seed_valid_repo(root)
            (root / "CITATION.cff").write_text('cff-version: 1.2.0\ntitle: "NoVersion"\n', encoding="utf-8")
            (root / ".github" / "agents" / "bozuk ajan.agent.md").write_text("no frontmatter", encoding="utf-8")
            (root / ".github" / "instructions" / "bad.instructions.md").write_text("# missing applyTo\n", encoding="utf-8")
            (root / ".github" / "prompts" / "bad.prompt.md").write_text("# missing description\n", encoding="utf-8")
            (root / ".github" / "workflows" / "copilot-setup-steps.yml").write_text(
                "jobs:\n  wrong-job:\n    steps:\n      - run: python3 tools/doi_kontrol.py .\n",
                encoding="utf-8",
            )
            errs = "\n".join(profil_kontrol.validate_repo(root))
            self.assertIn("version:", errs)
            self.assertIn("bozuk ajan.agent.md", errs)
            self.assertIn("applyTo", errs)
            self.assertIn("description", errs)
            self.assertIn("copilot-setup-steps", errs)
            self.assertIn("doi_kontrol.py", errs)

    def test_copilot_frontmatter_boundaries_empty_values_and_tools_guard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _seed_valid_repo(root)
            (root / ".github" / "instructions" / "spoof.instructions.md").write_text(
                '---\ntitle: "x"\n---\nBody mentions applyTo: "assets/**"\n',
                encoding="utf-8",
            )
            (root / ".github" / "instructions" / "empty.instructions.md").write_text(
                "---\napplyTo:\n---\nBody\n",
                encoding="utf-8",
            )
            (root / ".github" / "prompts" / "spoof.prompt.md").write_text(
                '---\ntitle: "x"\n---\nBody mentions description: "fake"\n',
                encoding="utf-8",
            )
            (root / ".github" / "prompts" / "empty.prompt.md").write_text(
                "---\ndescription:\n---\nBody\n",
                encoding="utf-8",
            )
            (root / ".github" / "agents" / "spoof-agent.agent.md").write_text(
                '---\ndescription: "mentions name: fake"\n---\nBody\n',
                encoding="utf-8",
            )
            (root / ".github" / "agents" / "restricted-agent.agent.md").write_text(
                '---\nname: restricted-agent\ndescription: "Restricted"\ntools: ["read"]\n---\nBody\n',
                encoding="utf-8",
            )
            errs = "\n".join(profil_kontrol.validate_repo(root))
            self.assertIn("spoof.instructions.md", errs)
            self.assertIn("empty.instructions.md", errs)
            self.assertIn("spoof.prompt.md", errs)
            self.assertIn("empty.prompt.md", errs)
            self.assertIn("spoof-agent.agent.md", errs)
            self.assertIn("restricted-agent.agent.md", errs)
            self.assertIn("tools:", errs)

    def test_secondary_svg_jargon_markdown_anchor_commented_pr_and_permissions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _seed_valid_repo(root)
            (root / "assets" / "doctor-guide-light.svg").write_text(
                _minimal_svg(96, "<text>PWA ve GitHub Pro CI</text>"),
                encoding="utf-8",
            )
            readme_path = root / "README.md"
            readme_path.write_text(
                readme_path.read_text(encoding="utf-8") + "\n[Kırık Markdown Çapası](#olmayan-capa)\n",
                encoding="utf-8",
            )
            (root / ".github" / "workflows" / "profil-doi-kontrol.yml").write_text(
                "name: Profil DOI\non:\n  push:\n    branches: [main]\n  # pull_request:\npermissions:\n  contents: read\njobs:\n  doi:\n    uses: x/y@main\n",
                encoding="utf-8",
            )
            (root / ".github" / "workflows" / "copilot-setup-steps.yml").write_text(
                "name: Copilot Setup Steps\non:\n  workflow_dispatch:\npermissions: write-all\n"
                "jobs:\n  copilot-setup-steps:\n    runs-on: ubuntu-latest\n    steps:\n      - run: python3 tools/profil_kontrol.py\n",
                encoding="utf-8",
            )
            errs = "\n".join(profil_kontrol.validate_repo(root))
            self.assertIn("PWA", errs)
            self.assertIn("GitHub Pro CI", errs)
            self.assertIn("#olmayan-capa", errs)
            self.assertIn("pull_request", errs)
            self.assertIn("contents: read", errs)
            self.assertIn("write-all", errs)

    def test_ecosystem_map_rejects_overlong_card_bullet_for_dejavu_margin(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _seed_valid_repo(root)
            overlong = "• Acil Konsültasyon (A4 güvenlik planı) &amp; ÇÖZGER / Adli ÇRS Pusulası"
            (root / "assets" / "ecosystem-map-light.svg").write_text(
                _minimal_svg(448, f'<text x="16" y="79" font-size="11.8">{overlong}</text>'),
                encoding="utf-8",
            )
            errs = "\n".join(profil_kontrol.validate_repo(root))
            self.assertIn("sag bosluk", errs)

    def test_real_repo_gitignore_covers_pycache(self) -> None:
        repo_root = pathlib.Path(__file__).resolve().parent.parent
        gitignore = repo_root / ".gitignore"
        self.assertTrue(gitignore.is_file(), ".gitignore eksik")
        txt = gitignore.read_text(encoding="utf-8")
        self.assertIn("__pycache__/", txt)


if __name__ == "__main__":
    unittest.main()
