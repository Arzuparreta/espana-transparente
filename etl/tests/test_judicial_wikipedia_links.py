from judicial.wikipedia import parse_annex_table

ROW = "<tr><td>{cell}</td><td>2010</td><td>Madrid</td><td>PP</td><td>Cohecho</td><td>Condena</td></tr>"
TABLE = "<table class='wikitable'><tr><th>Caso</th><th>Año</th><th>Lugar</th><th>Partido</th><th>Delito</th><th>Estado</th></tr>{rows}</table>"


def test_red_links_are_not_fetched_as_case_pages():
    html = TABLE.format(rows="".join([
        ROW.format(cell='<a href="/wiki/Caso_G%C3%BCrtel">Caso Gürtel</a>'),
        ROW.format(cell='<a class="new" href="/w/index.php?title=Caso_Bitel&action=edit&redlink=1">Caso Bitel</a>'),
    ]))
    cases = parse_annex_table(html)
    urls = {case.wiki_page_url for case in cases}
    assert "https://es.wikipedia.org/wiki/Caso_G%C3%BCrtel" in urls
    assert not any(url and "redlink" in url for url in urls)
