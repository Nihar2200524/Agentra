"""Original local contract fixture. Not a standard benchmark task."""
class FixtureTask:
    viewport = {'width': 1280, 'height': 720}
    slow_mo = 0
    timeout = 10000
    locale = timezone_id = None

    def __init__(self, seed, start_url):
        self.start_url = start_url

    def setup(self, page):
        page.goto(self.start_url)
        return 'Enter Adapter Test in Name and submit the form.', {}

    def validate(self, page, chat_messages):
        success = page.locator('output').inner_text() == 'Saved Adapter Test successfully'
        return float(success), success, '', {}

    def teardown(self):
        pass
