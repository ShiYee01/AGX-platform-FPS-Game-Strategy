#!/bin/sh
# Rebuild figures and the PDF. Needs Python 3 with matplotlib/numpy, pandoc 3 and Node with Playwright.
set -e
cd "$(dirname "$0")"
python3 figures.py
node build.cjs
