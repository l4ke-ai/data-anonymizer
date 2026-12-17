#!/usr/bin/env python3
"""Точка входа: python anonymize.py input output. Логика находится в пакете anonymizer."""

import sys

from anonymizer.cli import main

if __name__ == "__main__":
    sys.exit(main())
