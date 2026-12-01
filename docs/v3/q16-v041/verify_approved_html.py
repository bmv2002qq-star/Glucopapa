"""Inspect the exact approved Q16 UI, including its isolated method fixtures."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright

source = Path(sys.argv[1]).resolve()
sha = sha256(source.read_bytes()).hexdigest()
assert sha == "73679763469b9639bdc91a0024beaa9bcfeae2e2ced41f19bb19345cf4683571"
url = "https://q16-approved.invalid/"
results = []
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/usr/bin/chromium", chromium_sandbox=True)
    for width in (320, 390, 768, 1280):
        context = browser.new_context(viewport={"width": width, "height": 900}, offline=True)
        context.route(url, lambda route: route.fulfill(path=source, content_type="text/html"))
        page = context.new_page()
        requests, errors = [], []
        page.on("request", lambda request: requests.append(request.url))
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(url)
        cases = page.evaluate("""() => {
            const tests = [];
            function check(id, actual, expected) {
                if (actual !== expected) throw Error(id + ': ' + actual + ' expected ' + expected)
                tests.push(id)
            }
            const available = (i,j,sc,k) => chooseMethod(i,j,sc,k).available;
            check('without-history', available(0,0,'initial','500'), false)
            check('q01-without-sample', document.querySelector('#qUk').textContent, '—')
            document.querySelector('#toggle').click()
            for (let i=0;i<4;i++) {
                document.querySelector('[data-slot="'+i+'"]').click()
                const rows=[...document.querySelectorAll('#methodEditors select')];
                check('uk-list-'+i,[...rows[0].options].map(x=>x.value).join(','),'auto,gf,nhs,diary,500')
                check('isf-list-'+i,[...rows[1].options].map(x=>x.value).join(','),'auto,gf,1800')
                check('auto-startup-uk-'+i,chooseMethod(i,0,'initial','auto').key,'500')
                check('auto-startup-isf-'+i,chooseMethod(i,1,'initial','auto').key,'1800')
                check('startup-uk-'+i,available(i,0,'initial','500'),true)
                check('startup-isf-'+i,available(i,1,'initial','1800'),true)
                check('late-500-'+i,available(i,0,'ready','500'),false)
                check('late-1800-'+i,available(i,1,'ready','1800'),false)
                check('diary-ref-'+i,chooseMethod(i,0,'ready','diary').descriptive,true)
                check('diary-not-proposal-'+i,available(i,0,'ready','diary'),false)
                check('gf-early-'+i,chooseMethod(i,0,'early','auto').key,'gf')
                check('nhs-fallback-'+i,chooseMethod(i,0,'ready','auto').key,'nhs')
                check('nhs-unavailable-no-substitute-'+i,available(i,0,'early','nhs'),false)
                check('gf-correction-'+i,chooseMethod(i,1,'ready','auto').key,'gf')
                check('no-correction-'+i,available(i,1,'partial','gf'),false)
                check('stale-'+i,available(i,0,'stale','auto'),false)
                check('conflict-local-'+i,available(i,0,'conflict','gf'),i!==0)
                check('conflict-other-coefficient-'+i,available(i,1,'conflict','gf'),true)
            }
            return tests
        }""")
        assert requests == [url] and not errors
        results.append({"width": width, "checks": len(cases) + 2, "ids": cases})
        context.close()
    browser.close()
print(json.dumps({"sha256": sha, "checks": sum(x["checks"] for x in results),
                  "scope": "approved HTML with its own synthetic display fixtures", "viewports": results}, indent=2))
