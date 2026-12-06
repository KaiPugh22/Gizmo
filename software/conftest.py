"""Put software/ on sys.path so the tests import `crown` after the tree moved."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
