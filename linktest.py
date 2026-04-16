from bs4 import BeautifulSoup
import requests
import os
import pytest
import re
from glob import glob
from urllib.parse import urlparse, unquote
import warnings
from time import time, sleep


# To rewrite urls from /3/library/asyncio.html to https://docs.python.org/3/library/asyncio.html ,
# set BASEURL to https://docs.python.org
BASEURL = ''

'''
To circumvent DoS protections on external websites, keep track of timestamp of latest
request for each hostname, and throttle requests to same hostname if they happen too fast.
'''
domain_last_contact_time = {}
throttle_period = 5  # seconds

# Popular domains returning 403 on automated requests
SKIP_DOMAINS = ['openai.com', 'npmjs.com', 'medium.com']

# All `.html` files in the given dir are (recursively) picked up for testing.
basedir = os.getenv('TEST_PATH', 'path/to/content')
filepaths = sorted(glob(
    os.path.join(basedir, '**/*.html'),
    recursive=True
))
print(f'Testing paths: {filepaths}')

'''
To circumvent DoS protections on external websites, keep track of timestamp of latest
request for each hostname, and throttle requests to same hostname if they happen too fast.
Needed for example for Go driver API docs, which returns 429 quite quickly otherwise.
'''
domain_last_contact_time = {}
throttle_period = 5  # seconds


@pytest.mark.parametrize('filepath', filepaths)  # each html file gets a separate class instance
class TestClass:
    def test_file(self, subtests, filepath):
        self.subtests = subtests
        self.filepath = filepath
        with self.subtests.test(file=filepath):
            self.validate_links(filepath)

    def validate_links(self, filepath):
        '''
        Pick up all links that have a) non empty href; b) non empty text.
        '''
        file_content = open(filepath).read()
        self.page = BeautifulSoup(file_content, features='lxml')
        if self.page == None:
            return
        def not_empty(text):
            return text and len(text) > 0
        links = self.page.find_all('a', string=not_empty, href=not_empty)
        for l in links:
            with self.subtests.test(file=filepath, link_href=l.get('href'), link_text=l.text):
                self.validate_link(l)

    def validate_link(self, l):
        '''
        Test a single link.
        A link works if:
        a) the destination is not 404
        b) if a hash is present, if an element with `id = anchor` exists in the destination page.
        If the destination hits a redirect, a warning is logged.
        '''
        href = l.get('href')
        href_parts = urlparse(href)

        if href_parts.scheme not in ['http', 'https']:
            return

        print(f'\n== Link href `{href}`')
        print(f'== Link text `{l.text}`')

        # Same-page hash:
        # ex. #yadayada
        if href.startswith('#'):
            res = self.check_section_exists(href[1:], self.page, href)

        # Absolute URL
        # ex. https://docs.python.org/3/library/asyncio.html
        else:
            self.check_external_link(href)

    def check_external_link(self, href):
        headers = {
            # fake-real user agent to avoid 403 from automated python requests.
            # works on sites with rudimentary scraping protections
            'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64; rv:136.0) Gecko/20100101 Firefox/136.0'
        }
        if href.startswith('/'):
            href = BASEURL + href
        elif not href.startswith('http'):
            href = BASEURL + '/' + href

        hostname = urlparse(href).hostname

        if domain_last_contact_time.get(hostname) != None and \
           time() - domain_last_contact_time[hostname] < 5:
            sleep(throttle_period)

        # extract top- and second- level domains
        if '.'.join(hostname.split('.')[-2:]) in SKIP_DOMAINS:
            pytest.skip(f'{hostname} returns 403 on automated requests, url {href}')

        if '#' not in href:
            '''
            Avoid downloading whole page if we don't need to look at the content.
            Necessary for links to large files that would timeout to download fully.
            Must set `allow_redirects`; in `.get()` it's set by default.

            If 404 on HEAD, try to GET just to make sure the 404 is not due to the target server disallowing HEAD requests.
            '''
            res = requests.head(href, headers=headers, allow_redirects=True)
            if res.status_code == 404:
                res = requests.get(href, headers=headers)
        else:
            res = requests.get(href, headers=headers)
        domain_last_contact_time[hostname] = time()

        # OBS: status_code holds the _final_ status, even if redirects were in between
        if res.status_code == 404:
            pytest.fail(f'Broken link\nURL: {href}\nHTTP status code: {res.status_code}')
        elif res.status_code != 200:
            # some sites return 429 or 403 or other codes for too many requests,
            # and headers can help troubleshooting.
            warnings.warn(f'''
URI: {href}
HTTP status code {res.status_code}
Request method {res.request.method}
Request headers: {res.request.headers}
Response headers: {res.headers}
            ''')

        # Verify section presence.
        # Github breaks the internet's expectations by using js to jump users into sections
        if '#' in href and 'github.com' not in hostname:
            _, section = href.split('#')
            self.check_section_exists(section, BeautifulSoup(res.text, features='lxml'), href)

        if len(res.history) > 0 and res.history[0].status_code in [301, 308]:
            warnings.warn(f'Destination was moved, update link\n{href}\nto {res.url}')

    def check_section_exists(self, section_name, content, href):
        # section could both be an id to a tag, as in:
        # <h2 id="boolean-operators">Boolean operators</h2>
        # or (deprecated, but found in many places) the name attribute to an anchor `a`:
        # <a name="Boolean operators"></a>
        section_name = unquote(section_name)  # Boolean%20operators -> Boolean operators
        res1 = content.find(attrs={'id': section_name})
        res2 = content.find(name='a', attrs={'name': section_name})
        if res1 is None and res2 is None:
            pytest.fail(f'Broken hash {section_name}\nURL: {href}')
