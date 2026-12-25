"""Проверка собранного index.html в Chrome. Запуск: python test-course.py"""
from pathlib import Path

from playwright.sync_api import Browser, Locator, Page, expect, sync_playwright


INDEX = Path(__file__).with_name("index.html").resolve()
URL = INDEX.as_uri()


def check_topics(page: Page, width: int) -> None:
    page.set_viewport_size({"width": width, "height": 800})
    result = page.evaluate("""() => {
      const failures = [];
      const tabs = [...document.querySelectorAll('#course-list .tab')];
      let total = 0;
      for (const tab of tabs) {
        tab.click();
        const panel = document.querySelector('.panel.active');
        const id = tab.dataset.tab;
        const diagrams = panel.querySelectorAll(':scope > .card > .course-diagram');
        total += diagrams.length;
        if (panel.id !== id || !diagrams.length) failures.push(id + ' / раздел или схема');
        const links = [...document.querySelectorAll('#course-toc a')];
        if (links.length !== diagrams.length || links.some(a => !panel.querySelector(a.hash)))
          failures.push(id + ' / ссылки на схемы');
        for (const link of panel.querySelectorAll('[data-goto]')) {
          if (!document.getElementById('course-tab-' + link.dataset.goto))
            failures.push(id + ' / нет раздела: ' + link.dataset.goto);
        }
        if (document.documentElement.scrollWidth > innerWidth)
          failures.push(id + ' / ширина страницы ' + document.documentElement.scrollWidth);
        for (const f of diagrams) {
          if (f.scrollWidth > f.clientWidth + 2 || !f.offsetWidth)
            failures.push(f.id + ' / ширина схемы ' + f.scrollWidth + ' из ' + f.clientWidth);
        }
        const nodes = document.querySelectorAll('#course-scene button[data-stage]');
        if (nodes.length !== 4) failures.push(id + ' / шаги');
        for (const node of nodes) {
          node.click();
          if (node.getAttribute('aria-pressed') !== 'true') failures.push(id + ' / пример');
        }
        for (const msg of panel.querySelectorAll('.cd-message')) {
          msg.click();
          if (msg.getAttribute('aria-pressed') !== 'true') failures.push(id + ' / стрелка');
        }
        for (const key of ['lab', 'quiz']) {
          const button = document.getElementById('course-' + key);
          button.click();
          if (!button.title || !panel.contains(document.activeElement))
            failures.push(id + ' / ' + key);
        }
      }
      return {tabs: tabs.length, total, failures};
    }""")
    assert result["tabs"] == 51 and result["total"] == 57 and not result["failures"], result
    print(width, "px:", result["tabs"], "раздел, схем внутри глав:", result["total"])


def check_navigation(page: Page) -> None:
    page.goto(URL + "#oauth")
    expect(page.locator("h1")).to_be_in_viewport()
    assert page.evaluate("Progress.data") == {}
    page.locator("#course-lab").click()
    enter = page.locator("#oax-ch6 > h2")
    expect(enter).to_be_in_viewport()
    page.locator("#oax-pk-next").click()
    expect(page.locator("#oax-pk-scene .oax-pk-mobile")).to_contain_text("открыть браузер")
    page.locator(".oax-pk-details").click()
    expect(page.locator("#oax-pk-scene-memory")).to_be_visible()
    assert page.locator("#oax-pk-scene").evaluate("el => el.scrollWidth <= el.parentNode.clientWidth")
    page.locator(".oax-pk-details").click()
    page.locator("#course-lab").click()
    page.locator("#nav-next").click()
    expect(page.locator(".panel.active")).to_have_id("lb")
    page.go_back()
    expect(enter).to_be_in_viewport()
    page.go_forward()
    expect(page.locator(".panel.active")).to_have_id("lb")
    page.go_back()
    page.reload()
    page.evaluate("document.fonts.ready")
    expect(enter).to_be_in_viewport()
    page.locator("#course-quiz").click()
    expect(page.locator("#oax-ch16 > h2")).to_be_in_viewport()
    page.locator("#course-plan").click()
    page.locator("#course-toc button").first.click()
    expect(page.locator("#oax-ch1 > h2")).to_be_in_viewport()
    page.locator("#course-plan").click()
    page.locator('#course-toc a[href="#scheme-oauth-2"]').click()
    expect(page.locator("#scheme-oauth-2 figcaption")).to_be_in_viewport()
    assert page.url.endswith("#scheme-oauth-2")
    page.go_back()
    expect(page.locator("#oax-ch1 > h2")).to_be_in_viewport()
    page.locator("#course-intro").click()
    expect(page.locator("#oax-map")).to_be_visible()
    page.locator("#course-intro").click()
    expect(page.locator("#oax-map")).to_be_hidden()
    page.locator("#nav-open").click()
    page.keyboard.press("Home")
    expect(page.locator("#course-tab-layers")).to_be_focused()
    page.keyboard.press("ArrowDown")
    expect(page.locator("#course-tab-zachem")).to_be_focused()
    search = page.locator("#nav-q")
    for term, topic in [("SQL", "db"), ("REST", "api"), ("КЭШ", "cache")]:
        search.fill(term)
        expect(page.locator("#course-tab-" + topic)).to_be_visible()
    search.fill("нетсовпадений")
    expect(page.locator("#nav-empty")).to_be_visible()
    page.locator("#course-clear").click()
    page.locator("#course-tab-practice").click()
    expect(page.locator(".panel.active")).to_have_id("practice")
    assert page.evaluate("Progress.data") == {}


def solve(task: Locator) -> None:
    task.locator(".rb").first.click()
    correct = task.locator(".rb.correct").first.inner_text()
    if task.locator(".rb.wrong").count():
        task.locator(".course-again").click()
        task.get_by_text(correct, exact=True).first.click()
    expect(task.locator(".rb.wrong")).to_have_count(0)
    expect(task.locator(".rwhy")).to_contain_text("Верно")


def check_exercises(page: Page) -> None:
    tasks = page.locator("#prx-e1 .rtask")
    for item in tasks.all():
        solve(item)
    expect(page.locator("#pr-score")).to_have_text(str(tasks.count()))
    assert page.evaluate("Progress.data['pr-score']") == tasks.count()
    assert page.evaluate("'practice-start' in JSON.parse(localStorage['arch-bridge-v1']).done")
    page.reload()
    expect(page.locator("#prx-e1 .rwhy.show")).to_have_count(tasks.count())
    expect(page.locator("#pr-score")).to_have_text(str(tasks.count()))
    page.locator("#course-tab-layers").click()
    sort = page.locator("#lyx-roles .rtask").first
    solve(sort)
    page.reload()
    expect(sort.locator(".rwhy")).to_contain_text("Верно")
    expect(page.locator("#lyx-roles-score")).to_have_text("1")
    page.locator("#course-report").click()
    page.locator("#sub-name").fill("Анна")
    page.locator("#sub-go").click()
    with page.expect_download() as downloaded:
        page.locator("#sub-file").click()
    text = downloaded.value.path().read_text(encoding="utf-8-sig")
    assert "Анна" in text and "КОД ДЛЯ ОТПРАВКИ" in text
    before = page.evaluate("Progress.data")
    page.locator("#sub-clear").click()
    expect(page.locator("#sub-cancel")).to_be_focused()
    page.keyboard.press("Escape")
    expect(page.locator("#sub-reset")).to_be_hidden()
    assert page.evaluate("Progress.data") == before
    page.locator("#sub-clear").click()
    with page.expect_navigation():
        page.locator("#sub-delete").click()
    assert page.evaluate("Progress.data") == {}
    expect(page.locator("#prx-e1 .rwhy.show")).to_have_count(0)
    expect(page.locator("#lyx-roles .rwhy.show")).to_have_count(0)


def check_bridge(browser: Browser) -> None:
    """Локальная страница вместо AMP School: ни один результат не уходит на платформу."""
    page = browser.new_page(reduced_motion="reduce")
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(error.stack))
    host = """
      <script>
        window.events = [];
        addEventListener('message', e => {
          if (e.origin !== 'https://course.school.test' || e.data.protocol !== 'trainer/1') return;
          events.push(e.data);
          if (e.data.kind === 'ready')
            e.source.postMessage({protocol:'trainer/1',kind:'hello',solved:['practice-start']},e.origin);
          if (e.data.kind === 'solved')
            e.source.postMessage({protocol:'trainer/1',kind:'accepted',task:e.data.task},e.origin);
        });
      </script>
      <iframe width="1200" height="700" sandbox="allow-scripts allow-same-origin allow-forms allow-popups allow-downloads"
        src="https://course.school.test/#tenant"></iframe>
    """
    page.route("https://school.test/", lambda r: r.fulfill(content_type="text/html", body=host))
    page.route("https://course.school.test/", lambda r: r.fulfill(content_type="text/html", path=INDEX))
    page.goto("https://school.test/")
    frame = page.frame_locator("iframe")
    expect(frame.locator("#course-tab-practice[data-amp]")).to_have_count(1)
    tasks = frame.locator("#tnx-ctx .rtask")
    tasks.first.locator('[data-j="1"]').click()
    expect(tasks.first.locator(".rwhy")).to_contain_text("Выберите другой вариант")
    for task in tasks.all():
        task.locator('[data-j="0"]').click()
    expect(frame.locator("#course-tab-tenant[data-amp]")).to_have_count(1)
    assert page.evaluate("events.filter(e => e.kind === 'solved')") == [
        {"protocol": "trainer/1", "trainer": "arch", "kind": "solved",
         "task": "tenant-context", "attempts": 2, "hints": 0}
    ]
    frame.locator("#course-report").click()
    frame.locator("#sub-clear").click()
    expect(frame.locator("#sub-reset")).to_be_visible()
    frame.locator("#sub-cancel").click()
    expect(frame.locator("#sub-reset")).to_be_hidden()
    assert not errors, errors[:4]
    page.close()


def main(browser: Browser) -> None:
    page = browser.new_page(offline=True, reduced_motion="reduce", viewport={"width": 390, "height": 844})
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(error.stack))
    page.set_default_timeout(10000)
    page.set_default_navigation_timeout(30000)
    check_navigation(page)
    page.set_viewport_size({"width": 1366, "height": 800})
    check_exercises(page)
    for width in [1366, 820, 360]:
        check_topics(page, width)
    page.locator("#theme").click()
    page.locator("#course-reader").click()
    check_topics(page, 320)
    assert not errors, errors[:4]
    page.close()
    check_bridge(browser)
    print("Навигация, ответы, сдача результата, сброс и протокол AMP School: OK")


if __name__ == "__main__":
    with sync_playwright() as pw:
        with pw.chromium.launch(channel="chrome") as browser:
            main(browser)
