# Link checker

To my knowledge, this is the only link checker that:

* Validates URL hashes, such as http://example.com#url-hash. If a URL includes a hash, but the target page doesn't have a section named as such, the information the link wanted to point at is probably no longer there.
* Follows redirects (and logs warnings in case a URL implies a chain of redirects before landing on the final target).
* Uses a mix of `HEAD` and `GET` requests, to avoid downloading large files just to check for their existence.


## Usage

Install dependencies from `requirements.txt`.

From the root of this repo, run:

```shell
TEST_PATH=test python -m pytest linktest.py --tb=short
```

Output

```
==================================== test session starts =====================================
collected 1 item

linktest.py ,,uu,.                                                                     [100%]

========================================== FAILURES ==========================================
_ TestClass.test_file[test/test.html] (file='test/test.html', link_href='https://en.wikipedia.org/wiki/Zero-knowledge_proof#Disdefinition', link_text='Zero-knowledge proof -> Disdefinition') _
linktest.py:64: in validate_links
    self.validate_link(l)
linktest.py:91: in validate_link
    self.check_external_link(href)
linktest.py:147: in check_external_link
    self.check_section_exists(section, BeautifulSoup(res.text, features='lxml'), href)
linktest.py:161: in check_section_exists
    pytest.fail(f'Broken hash {section_name}\nURL: {href}')
E   Failed: Broken hash Disdefinition
E   URL: https://en.wikipedia.org/wiki/Zero-knowledge_proof#Disdefinition
------------------------------------ Captured stdout call ------------------------------------

== Link href `https://en.wikipedia.org/wiki/Zero-knowledge_proof#Disdefinition`
== Link text `Zero-knowledge proof -> Disdefinition`
------------------------------------- Captured log call --------------------------------------

_ TestClass.test_file[test/test.html] (file='test/test.html', link_href='https://en.wikipedia.org/wiki/Seven-knowledge_proof', link_text='Seven-knowledge proof') _
linktest.py:64: in validate_links
    self.validate_link(l)
linktest.py:91: in validate_link
    self.check_external_link(href)
linktest.py:131: in check_external_link
    pytest.fail(f'Broken link\nURL: {href}\nHTTP status code: {res.status_code}')
E   Failed: Broken link
E   URL: https://en.wikipedia.org/wiki/Seven-knowledge_proof
E   HTTP status code: 404
------------------------------------ Captured stdout call ------------------------------------

== Link href `https://en.wikipedia.org/wiki/Seven-knowledge_proof`
== Link text `Seven-knowledge proof`
------------------------------------- Captured log call --------------------------------------

================================== short test summary info ===================================
(file='test/test.html', link_href='https://en.wikipedia.org/wiki/Zero-knowledge_proof#Disdefinition', link_text='Zero-knowledge proof -> Disdefinition') SUBFAIL linktest.py::TestClass::test_file[test/test.html] - Failed: Broken hash Disdefinition
(file='test/test.html', link_href='https://en.wikipedia.org/wiki/Seven-knowledge_proof', link_text='Seven-knowledge proof') SUBFAIL linktest.py::TestClass::test_file[test/test.html] - Failed: Broken link
====================== 2 failed, 1 passed, 3 subtests passed in 12.93s =======================
```
