"""A1: full text via Beautiful Soup. D1b: isolate the service portion of a page."""

from bs4 import BeautifulSoup


def parse_html(html: str) -> str:
    return BeautifulSoup(html, "html.parser").get_text(" ", strip=True)


def service_section(html: str) -> str:
    """Keep headings in the audit, not in the text a model can quote as evidence."""
    soup = BeautifulSoup(html, "html.parser")
    for element in reversed(soup.select("nav, header, footer, [role=navigation], h1, h2, h3, h4, h5, h6")):
        element.decompose()
    body = soup.find("main") or soup.find("body") or soup
    return body.get_text(" ", strip=True)
