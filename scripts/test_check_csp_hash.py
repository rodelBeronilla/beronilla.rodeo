import shutil

import check_csp_hash as c

SITE = c.ROOT / "site"


def make(tmp_path):
    site = tmp_path / "site"
    site.mkdir(parents=True)
    for n in c.PAGES:
        shutil.copy(SITE / n, site / n)
    return site


def test_real_repo_passes():
    assert c.check(SITE, c.CADDYFILE) == []


def test_changed_script_fails_each_page(tmp_path):
    for name in c.PAGES:
        site = make(tmp_path / name.replace(".", "_"))
        p = site / name
        p.write_text(p.read_text().replace("'no-js'", "'no-jss'", 1), encoding="utf-8")
        errs = c.check(site, c.CADDYFILE)
        assert len(errs) == 1 and errs[0].startswith(name)


def test_changed_csp_hash_fails(tmp_path):
    site = make(tmp_path)
    cf = tmp_path / "Caddyfile"
    cf.write_text(c.CADDYFILE.read_text().replace("sha256-B/", "sha256-C/"), encoding="utf-8")
    assert len(c.check(site, cf)) == 3


def test_missing_script_or_page_or_csp_fails(tmp_path):
    site = make(tmp_path)
    (site / "404.html").unlink()
    (site / "sent.html").write_text("<html></html>", encoding="utf-8")
    errs = c.check(site, c.CADDYFILE)
    assert len(errs) == 2
    assert c.check(site, tmp_path / "nope") != []
    cf = tmp_path / "Caddyfile"
    cf.write_text("no csp here", encoding="utf-8")
    assert c.check(site, cf) != []


def test_extra_inline_script_fails(tmp_path):
    site = make(tmp_path)
    p = site / "index.html"
    p.write_text(p.read_text().replace("</head>", "<script>alert(1)</script></head>"), encoding="utf-8")
    assert len(c.check(site, c.CADDYFILE)) == 1


def test_data_blocks_and_external_ignored():
    html = '<script src="a.js"></script><script type="application/ld+json">{}</script><script>x</script>'
    assert c.inline_scripts(html) == ["x"]
