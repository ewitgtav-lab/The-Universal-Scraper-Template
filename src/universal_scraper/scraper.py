from __future__ import annotations

import csv
import logging
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

import httpx
from lxml import etree, html as lxml_html

from .config import AppConfig
from .utils import random_delay


logger = logging.getLogger("universal_scraper")


class UniversalScraper:
    def __init__(self, config: AppConfig):
        self.config = config
        self._http: httpx.Client | None = None

    def _get_http(self) -> httpx.Client:
        if self._http is None:
            headers = {"User-Agent": self.config.http.user_agent}
            self._http = httpx.Client(
                headers=headers,
                timeout=httpx.Timeout(self.config.http.timeout_seconds),
                follow_redirects=True,
            )
        return self._http

    def close(self) -> None:
        if self._http is not None:
            self._http.close()
            self._http = None

    def random_delay(self) -> float:
        seconds = random_delay(self.config.delay.min_seconds, self.config.delay.max_seconds)
        logger.info("Random delay: %.2fs", seconds)
        return seconds

    def fetch_static(self, url: str) -> str:
        logger.info("Fetching static: %s", url)
        self.random_delay()
        client = self._get_http()
        r = client.get(url)
        r.raise_for_status()
        logger.info("Static fetched (%s): %s", r.status_code, url)
        return r.text

    def fetch_dynamic(self, url: str) -> str:
        logger.info("Fetching dynamic (DrissionPage): %s", url)
        self.random_delay()

        try:
            from DrissionPage import ChromiumOptions, ChromiumPage
        except Exception as e:  # pragma: no cover
            raise RuntimeError(
                "DrissionPage is not installed or failed to import. "
                "Install it via: pip install drissionpage"
            ) from e

        co = ChromiumOptions()
        co.set_argument("--disable-blink-features=AutomationControlled")
        co.set_user_agent(self.config.http.user_agent)

        page = ChromiumPage(co)
        try:
            page.get(url)
            page.wait.doc_loaded()
            html = page.html
            logger.info("Dynamic fetched: %s", url)
            return html
        finally:
            try:
                page.quit()
            except Exception:
                logger.debug("Failed to quit DrissionPage cleanly.", exc_info=True)

    def extract_first_xpath(self, html_text: str, xpath: str | None) -> str | None:
        if not xpath:
            return None
        try:
            doc = lxml_html.fromstring(html_text)
            nodes = doc.xpath(xpath)
            if not nodes:
                return None
            node = nodes[0]
            if isinstance(node, etree._Element):
                return "".join(node.itertext()).strip() or None
            return str(node).strip() or None
        except Exception:
            logger.debug("XPath extraction failed: %s", xpath, exc_info=True)
            return None

    def save_to_csv(self, data: Sequence[Mapping[str, Any]] | Sequence[Sequence[Any]], filename: str | Path) -> Path:
        out_path = Path(filename)
        out_path.parent.mkdir(parents=True, exist_ok=True)

        logger.info("Saving CSV: %s", out_path)

        if not data:
            out_path.write_text("", encoding="utf-8", errors="replace")
            logger.info("CSV saved (empty): %s", out_path)
            return out_path

        first = data[0]

        try:
            if isinstance(first, Mapping):
                rows = list(data)  # type: ignore[assignment]
                fieldnames: list[str] = sorted({k for row in rows for k in row.keys()})
                with out_path.open("w", newline="", encoding="utf-8-sig", errors="replace") as f:
                    w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
                    w.writeheader()
                    for row in rows:
                        safe_row = {k: _safe_csv_value(v) for k, v in row.items()}
                        w.writerow(safe_row)
            else:
                rows2 = list(data)  # type: ignore[assignment]
                with out_path.open("w", newline="", encoding="utf-8-sig", errors="replace") as f:
                    w2 = csv.writer(f)
                    for row in rows2:
                        w2.writerow([_safe_csv_value(v) for v in row])
        except UnicodeEncodeError:
            logger.warning("UnicodeEncodeError encountered; retrying with error replacement.")
            with out_path.open("w", newline="", encoding="utf-8-sig", errors="replace") as f:
                w = csv.writer(f)
                for row in _coerce_rows(data):
                    w.writerow([_safe_csv_value(v) for v in row])

        logger.info("CSV saved: %s", out_path)
        return out_path


def _safe_csv_value(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, (str, int, float, bool)):
        return str(v)
    return str(v)


def _coerce_rows(data: Sequence[Mapping[str, Any]] | Sequence[Sequence[Any]]) -> Iterable[list[Any]]:
    if not data:
        return []
    first = data[0]
    if isinstance(first, Mapping):
        rows = list(data)  # type: ignore[assignment]
        fieldnames = sorted({k for row in rows for k in row.keys()})
        yield fieldnames
        for row in rows:
            yield [row.get(k) for k in fieldnames]
    else:
        for row in data:  # type: ignore[assignment]
            yield list(row)
