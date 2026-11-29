#!/usr/bin/env python3
"""Affiche une valeur d'un manifest JSON (chemin pointe).  Usage : manifest_get.py manifest.json counts.N_products_with_tokens"""
import json, sys

with open(sys.argv[1], encoding="utf-8") as f:
    v = json.load(f)
for part in sys.argv[2].split("."):
    v = v[part]
print(v)
