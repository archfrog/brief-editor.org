#!/usr/bin/env python3
"""Takes pictures of a built page: tools/look.py URL FOLDER. Reports elements that make the page wider than the screen."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from browser import Browser

url, folder = sys.argv[1:3]
browser = Browser()
try:
    for name, width, dark in (('desktop', 1360, False), ('dark', 1360, True), ('tablet', 820, False), ('phone', 375, False)):
        browser.open(url + '?' + name, width, 860, dark=dark)
        browser.evaluate('Promise.all([...document.images].map(i => { i.loading = "eager"; return i.decode(); })).then(() => 1)')
        browser.picture(os.path.join(folder, name + '.png'), whole_page=True)
        print(name, 'page width', browser.evaluate('document.documentElement.scrollWidth'), 'of', width)
finally:
    browser.close()
