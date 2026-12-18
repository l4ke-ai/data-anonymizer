"""Детекторы персональных данных."""

from anonymizer.detectors.base import Detector
from anonymizer.detectors.ipv6 import Ipv6Detector
from anonymizer.detectors.natasha_ner import NatashaDetector
from anonymizer.detectors.regex import RegexDetector
from anonymizer.detectors.rubert_ner import RubertDetector

__all__ = ["Detector", "Ipv6Detector", "NatashaDetector", "RegexDetector", "RubertDetector"]
