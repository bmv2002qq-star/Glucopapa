"""Run the standalone Q16 approval preview against Chromium with synthetic data."""
import argparse
import hashlib
import json
import re
from pathlib import Path

from playwright.sync_api import sync_playwright


PREVIEW = Path(__file__).with_name("Q16-preview.html").resolve()
PREVIEW_URL = "https://q16-preview.invalid/"
WINDOWS = {
    "00-06": (("14", "3,2"), ("Ручной", "Ручной"), ("15", "3")),
    "06-12": (("—", "2,8"), ("Авто · ожидает Q16", "Ручной"), ("13", "2,9")),
    "12-18": (("13", "—"), ("Ручной", "Авто · ожидает Q16"), ("14", "3,1")),
    "18-00": (("—", "—"), ("Авто · ожидает Q16", "Авто · ожидает Q16"), ("16", "3,4")),
}
STATES = {
    "no-data": ("Недоступны", "История отсутствует"),
    "partial": ("Недоступны", "Условное покрытие · 2 суток"),
    "stale": ("Снимок устарел", "Покрытие требует повторной проверки"),
}


def audit_width(browser, width, screenshot_dir=None):
    context = browser.new_context(viewport={"width": width, "height": 900}, offline=True)
    page = context.new_page()
    requests, errors, violations = [], [], []
    page.on("request", lambda request: requests.append(request.url))
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("console", lambda message: violations.append(message.text) if message.type == "error" else None)
    page.add_init_script("""
        window.previewAccess = [];
        const audit = (target, names) => {
          for (const name of names) {
            if (typeof target[name] !== 'function') continue;
            const original = target[name];
            target[name] = function (...args) {
              window.previewAccess.push(name);
              return original.apply(this, args);
            };
          }
        };
        audit(window, ['fetch', 'WebSocket', 'EventSource']);
        audit(XMLHttpRequest.prototype, ['open']);
        audit(Storage.prototype, ['getItem', 'setItem', 'removeItem', 'clear']);
        audit(IDBFactory.prototype, ['open']);
        audit(navigator, ['sendBeacon']);
    """)
    # Serve the exact standalone HTML to an offline browser. The managed
    # Chromium policy blocks file navigation and stays enabled during this QA.
    context.route(PREVIEW_URL, lambda route: route.fulfill(path=PREVIEW, content_type="text/html; charset=utf-8"))
    page.goto(PREVIEW_URL)
    cases = []

    def by_id(name):
        return page.locator(f"#{name}")

    def check(name, actual, expected):
        assert actual == expected, (width, name, actual, expected)
        cases.append({"id": f"Q16-HTML-{width}-{name}", "expected": expected, "actual": actual})

    def text(name):
        return by_id(name).text_content()

    def pair(prefix):
        return [text(prefix + "Carb"), text(prefix + "Isf")]

    def no_overflow():
        return page.evaluate("document.documentElement.scrollWidth === innerWidth")

    check("initial", [by_id("samplePanel").is_visible(), pair("active"), by_id("proposalValues").is_visible()],
          [False, ["—", "—"], False])
    check("initial-layout", no_overflow(), True)
    check("initial-data", [text("zone"), text("coverage"), text("previewSource")],
          ["Часовой пояс профиля пока неизвестен", "Покрытие неизвестно", "Пример выключен"])
    page.keyboard.press("Tab")
    check("focus", page.evaluate("document.activeElement.id"), "sampleToggle")
    page.keyboard.press("Enter")
    check("sample-switch", [by_id("sampleToggle").get_attribute("aria-pressed"), by_id("samplePanel").is_visible(),
                            page.get_by_label("Состояние примера").input_value()],
          ["true", True, "ready"])
    check("sample-marked", "QA_SYNTHETIC" in text("previewSource"), True)
    check("ready-stages", [text("initial"), text("refined")],
          ["Показан пример записи на 4-е сутки", "Показан пример записи на 7-е сутки"])
    for pos, (slot, (active, modes, proposal)) in enumerate(WINDOWS.items()):
        button = page.locator(f'[data-slot="{slot}"]')
        if pos % 2:
            button.press("Space")
        else:
            button.click()
        check(f"{slot}-selection", page.locator('[data-slot][aria-pressed="true"]').get_attribute("data-slot"), slot)
        check(f"{slot}-split-values", [pair("active"), pair("proposal")], [list(active), list(proposal)])
        check(f"{slot}-modes", [text("activeCarbMode"), text("activeIsfMode")], list(modes))
        check(f"{slot}-layout", no_overflow(), True)
    check("units", page.locator(".values .unit").all_text_contents(),
          ["г/ЕД", "ммоль/л на ЕД", "г/ЕД", "ммоль/л на ЕД"])
    page.get_by_text("История изменений и предложений", exact=True).click()
    check("separate-histories", [by_id("changes").locator("li").count(), by_id("proposals").locator("li").count()],
          [1, 2])
    check("history-explicit-provenance", ["Предыдущая ручная запись" in text("changes"),
                                        "синтетическое значение" in text("proposals")], [True, True])
    check("history-layout", no_overflow(), True)
    page.get_by_text("Связи с модулями", exact=True).click()
    check("approved-input-map",
          [item.split(" ")[0] for item in page.locator(".links li").filter(has_text="Вход ·").locator("strong").all_text_contents()],
          ["Q01", "Q04", "Q05", "Q07", "Q09", "Q10", "Q13"])
    check("future-ret011",
          page.locator(".links li").filter(has_text="Q17 · GFMealCalc").get_by_text(
              re.compile("Будущий потребитель.*RET-011 остаётся частичной")).count(), 1)
    check("q14-q15-open", page.locator(".links li").filter(has_text="Q14").get_by_text(
          re.compile("Этапы открыты")).count(), 1)
    page.get_by_text("Источник и расчёт", exact=True).click()
    check("no-active-method", page.get_by_text("Формулы, пороги отбора и независимые эталоны ждут согласования.").is_visible(), True)
    page.locator('[data-slot="00-06"]').click()
    for name, (state, coverage) in STATES.items():
        by_id("scenario").select_option(name)
        check(f"{name}-status", [text("proposalState"), text("coverage")], [state, coverage])
        check(f"{name}-proposal-withdrawn",
              [by_id("proposalValues").is_visible(), pair("proposal"), text("proposals")],
              [False, ["—", "—"], "Предложений для просмотра нет."])
        check(f"{name}-active-snapshot", pair("active"), ["—", "—"] if name == "no-data" else ["14", "3,2"])
        check(f"{name}-layout", no_overflow(), True)
    by_id("scenario").select_option("ready")
    page.locator('[data-slot="06-12"]').click()
    if screenshot_dir:
        page.screenshot(path=screenshot_dir / f"q16-ready-{width}.png", full_page=True)
    by_id("sampleToggle").click()
    check("clear-values", [pair("active"), pair("proposal"), by_id("samplePanel").is_visible(), text("previewSource")],
          [["—", "—"], ["—", "—"], False, "Пример выключен"])
    check("clear-history", [text("changes"), text("proposals")],
          ["История не загружена.", "Предложений для просмотра нет."])
    check("clear-controls", [by_id("scenario").input_value(), page.locator('[data-slot][aria-pressed="true"]').get_attribute("data-slot")],
          ["ready", "00-06"])
    check("no-false-approvals", re.search(r"\bPASS\b|клинически подтвержден|этап принят", page.locator("body").inner_text(), re.I) is None, True)
    check("control-targets", min(page.locator("button").evaluate_all("(buttons) => buttons.map(b => b.getBoundingClientRect().height)")) >= 44, True)
    check("access-annotations", [by_id("proposalState").get_attribute("role"), by_id("sampleToggle").get_attribute("aria-controls")],
          ["status", "samplePanel"])
    check("no-network", [r for r in requests if r != PREVIEW_URL], [])
    check("no-storage-or-network-calls", page.evaluate("window.previewAccess"), [])
    check("no-script-or-console-errors", errors + violations, [])
    page.reload()
    check("reload-clears-preview", [by_id("samplePanel").is_visible(), pair("active"), pair("proposal")],
          [False, ["—", "—"], ["—", "—"]])
    context.close()
    return cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", default="/usr/bin/chromium")
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("chromium-results.json"))
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.browser, chromium_sandbox=True)
        results = {str(width): audit_width(browser, width, args.screenshots) for width in (320, 360, 412, 768)}
        evidence = {
            "scope": "Chromium standalone synthetic interface preview",
            "clinical_status": "CLINICAL_NOT_VALIDATED",
            "artifact": PREVIEW.name,
            "sha256": hashlib.sha256(PREVIEW.read_bytes()).hexdigest(),
            "browser": browser.version,
            "passed": sum(map(len, results.values())),
            "viewports": results,
        }
        browser.close()
    args.output.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"PASS {evidence['passed']} Chromium preview assertions")


if __name__ == "__main__":
    main()
