import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect


async def test_reconnected_viewer_ignores_late_preview_and_keeps_answer():
    html = (Path(__file__).resolve().parents[1] / 'agentra/static/index.html').read_text(encoding='utf8')
    preview_started = asyncio.Event()
    release_preview = asyncio.Event()
    previews = []
    async def route(request):
        path = request.request.url.split('viewer.test')[-1]
        if path == '/':
            return await request.fulfill(content_type='text/html', body=html)
        if path == '/presentation':
            return await request.fulfill(json={'latest_task_id': 'job', 'sessions': [
                {'id': 'browser', 'lifecycle': 'ACTIVE', 'tabs': ['tab_0'], 'receipts': []}]})
        if path.startswith('/sessions/browser/preview'):
            previews.append(path)
            preview_started.set()
            await release_preview.wait()
            return await request.fulfill(content_type='image/jpeg', body=b'late frame')
        if path == '/tasks/job':
            done = preview_started.is_set()
            return await request.fulfill(json={'id': 'job', 'session_id': 'browser',
                'status': 'ANSWER_READY' if done else 'RUNNING', 'task_completed': done,
                'answer': 'Fetched result' if done else '', 'events': [], 'active_tab': 'tab_0',
                'evidence': [{'url': 'https://example.org', 'quote': 'source excerpt'}] if done else []})
        await request.abort()
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        try:
            page = await browser.new_page()
            await page.route('**/*', route)
            await page.goto('http://viewer.test/')
            await page.get_by_role('button', name='Connect', exact=True).click()
            await page.get_by_label('API token', exact=True).fill('test-token')
            await page.get_by_role('button', name='Connect live view').click()
            await asyncio.wait_for(preview_started.wait(), 10)
            await expect(page.locator('#task-answer')).to_have_text('Fetched result')
            release_preview.set()
            await expect(page.locator('#live-view')).to_be_hidden()
            await expect(page.locator('#task-sources')).to_contain_text('source excerpt')
            await page.wait_for_timeout(2300)
            assert len(previews) == 1
            assert await page.locator('#frame').get_attribute('src') is None
        finally:
            release_preview.set()
            await browser.close()
