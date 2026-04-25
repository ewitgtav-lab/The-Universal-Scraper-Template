from __future__ import annotations

from pathlib import Path

from src.universal_scraper.config import load_config
from src.universal_scraper.logging_config import configure_logging
from src.universal_scraper.scraper import UniversalScraper


def main() -> None:
    config = load_config(Path("config.yaml"))
    configure_logging(config.logging_level)

    scraper = UniversalScraper(config=config)
    output_dir = Path("outputs")
    output_dir.mkdir(parents=True, exist_ok=True)

    all_rows: list[dict] = []
    for target in config.targets:
        row: dict = {"name": target.name, "url": target.url, "mode": target.mode}

        if target.mode == "static":
            html = scraper.fetch_static(target.url)
        else:
            html = scraper.fetch_dynamic(target.url)

        title = scraper.extract_first_xpath(html, target.selectors.get("title_xpath"))
        row["title"] = title
        all_rows.append(row)

    scraper.save_to_csv(all_rows, output_dir / "results.csv")


if __name__ == "__main__":
    main()
