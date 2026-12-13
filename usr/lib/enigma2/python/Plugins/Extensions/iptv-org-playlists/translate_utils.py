#!/usr/bin/env python
# -*- coding: UTF-8 -*-
# Copyright (c) @Lululla 2026
# Google Translate API for Foreca One Weather Plugin

import hashlib
import json
import re
import time
from json import JSONDecodeError, loads
from os import makedirs, remove, replace as _os_replace
from os.path import dirname, exists, join

from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from Components.config import config

from . import DEBUG, HEADERS, SYSTEM_DIR


TRANSLATE_API_URL = "https://translate.googleapis.com/translate_a/single"
REQUEST_TIMEOUT = 8
MAX_CHARS_PER_REQUEST = 2000
CACHE_SAVE_EVERY = 10

CACHE_FILE = join(SYSTEM_DIR, "translation_cache.json")
_translation_cache = {}
_cache_hits = 0
_cache_misses = 0
_cache_dirty = False
_cache_pending = 0

ENABLE_LOGGING = True


PYTHON_PLACEHOLDER_RE = re.compile(
    r"%(?:\([a-zA-Z_][a-zA-Z0-9_]*\)[diouxXeEfFgGcrs]|[diouxXeEfFgGcrs])"
)
CSHARP_PLACEHOLDER_RE = re.compile(r"\{[^{}]+\}")


def _protect_placeholders(text):
    if not text:
        return text, {}, {}
    python_placeholders = {}
    csharp_placeholders = {}
    protected = text
    matches = list(PYTHON_PLACEHOLDER_RE.finditer(protected))
    for index, match in enumerate(reversed(matches)):
        placeholder = match.group(0)
        token = "__PYPH_{}__".format(len(matches) - index - 1)
        start, end = match.span()
        protected = protected[:start] + token + protected[end:]
        python_placeholders[token] = placeholder
    matches = list(CSHARP_PLACEHOLDER_RE.finditer(protected))
    for index, match in enumerate(reversed(matches)):
        placeholder = match.group(0)
        token = "__CSH_{}__".format(len(matches) - index - 1)
        start, end = match.span()
        protected = protected[:start] + token + protected[end:]
        csharp_placeholders[token] = placeholder
    return protected, python_placeholders, csharp_placeholders


def _restore_placeholders(text, python_placeholders, csharp_placeholders):
    if not text:
        return text
    for token, value in csharp_placeholders.items():
        text = text.replace(token, value)
    for token, value in python_placeholders.items():
        text = text.replace(token, value)
    return text


def _ensure_cache_dir():
    cache_dir = dirname(CACHE_FILE)
    if not exists(cache_dir):
        try:
            makedirs(cache_dir)
        except Exception as e:
            _log("Error creating cache directory: {}".format(e))


def load_cache_from_disk():
    global _translation_cache
    _ensure_cache_dir()
    if exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                _translation_cache = json.load(f)
            _log("Cache loaded from disk ({} entries)".format(len(_translation_cache)))
        except Exception as e:
            _log("Error loading cache: {}".format(e))
            _translation_cache = {}
    else:
        _translation_cache = {}


def save_cache_to_disk():
    global _cache_dirty, _cache_pending
    if not _cache_dirty:
        return
    _ensure_cache_dir()
    try:
        tmp_file = CACHE_FILE + ".tmp"
        with open(tmp_file, "w", encoding="utf-8") as f:
            json.dump(_translation_cache, f, ensure_ascii=False, indent=2)
        _os_replace(tmp_file, CACHE_FILE)
        _log("Cache saved to disk ({} entries)".format(len(_translation_cache)))
        _cache_dirty = False
        _cache_pending = 0
    except Exception as e:
        _log("Error saving cache: {}".format(e))


def _log(message):
    if ENABLE_LOGGING and DEBUG:
        timestamp = time.time()
        print("[Foreca-1-Translate][{:.2f}] {}".format(timestamp, message))


def _get_system_language():
    try:
        lang = config.misc.language.value
        return lang.split("_")[0].lower()
    except Exception:
        lang = config.osd.language.value
        return lang.split("_")[0].lower()


def _to_unicode(text):
    if text is None:
        return ""
    if isinstance(text, str):
        return text
    if isinstance(text, bytes):
        try:
            return text.decode("utf-8", errors="ignore")
        except Exception:
            return str(text, errors="ignore")
    try:
        return str(text)
    except Exception:
        return ""


def _clean_whitespace(text):
    text_unicode = _to_unicode(text)
    while "  " in text_unicode:
        text_unicode = text_unicode.replace("  ", " ")
    return text_unicode.strip()


def _is_arabic_char(char):
    try:
        code = ord(char)
        return (
            0x0600 <= code <= 0x06FF or
            0x0750 <= code <= 0x077F or
            0x08A0 <= code <= 0x08FF or
            0xFB50 <= code <= 0xFDFF or
            0xFE70 <= code <= 0xFEFF
        )
    except Exception:
        return False


def _is_text_arabic(text):
    text_unicode = _to_unicode(text)
    if not text_unicode:
        return False
    total_letters = 0
    arabic_letters = 0
    for char in text_unicode:
        if char.isalpha():
            total_letters += 1
            if _is_arabic_char(char):
                arabic_letters += 1
    if total_letters == 0:
        return False
    return float(arabic_letters) / float(total_letters) >= 0.6


def _get_cache_key(text, target_lang):
    key_string = "{}:{}".format(target_lang, text).encode("utf-8")
    return hashlib.md5(key_string).hexdigest()


def _cache_translation(text, target_lang, translated):
    global _cache_dirty, _cache_pending
    cache_key = _get_cache_key(text, target_lang)
    _translation_cache[cache_key] = translated
    _cache_dirty = True
    _cache_pending += 1
    if _cache_pending >= CACHE_SAVE_EVERY:
        save_cache_to_disk()
    return translated


def _get_cached_translation(text, target_lang):
    global _cache_hits, _cache_misses
    cache_key = _get_cache_key(text, target_lang)
    if cache_key in _translation_cache:
        _cache_hits += 1
        return _translation_cache[cache_key]
    _cache_misses += 1
    return None


def get_cache_stats():
    return {
        "hits": _cache_hits,
        "misses": _cache_misses,
        "size": len(_translation_cache),
        "hit_rate": _cache_hits / max(1, _cache_hits + _cache_misses),
    }


def clear_cache():
    global _cache_hits, _cache_misses, _cache_dirty, _cache_pending
    _translation_cache.clear()
    _cache_hits = 0
    _cache_misses = 0
    _cache_dirty = False
    _cache_pending = 0
    if exists(CACHE_FILE):
        try:
            remove(CACHE_FILE)
        except Exception as e:
            _log("Error deleting cache file: {}".format(e))
    _log("Cache cleared")


def translate_text(text, target_lang=None, use_cache=True):
    start_time = time.time()
    _log("Target language: '{}'".format(target_lang))
    if not text:
        return ""
    text_unicode = _to_unicode(text)
    if target_lang is None:
        target_lang = _get_system_language()
    target_lang = target_lang.lower()
    if _is_text_arabic(text_unicode):
        _log("Arabic text detected, not translated: '{}...'".format(text_unicode[:50]))
        return text_unicode
    protected_text, python_ph, csharp_ph = _protect_placeholders(text_unicode)
    if use_cache:
        cached = _get_cached_translation(protected_text, target_lang)
        if cached is not None:
            _log("Cache HIT: '{}...' -> '{}...'".format(text_unicode[:30], cached[:30]))
            return _restore_placeholders(cached, python_ph, csharp_ph)
    if len(protected_text) > MAX_CHARS_PER_REQUEST:
        _log("Text too long ({} chars), leaving it untranslated".format(len(protected_text)))
        return text_unicode
    params = {"client": "gtx", "sl": "auto", "tl": target_lang, "dt": "t", "q": protected_text}
    try:
        query_string = urlencode(params)
        url = "{}?{}".format(TRANSLATE_API_URL, query_string)
        _log("Translating: '{}...' -> {}".format(text_unicode[:40], target_lang))
        req = Request(url)
        for key, value in HEADERS.items():
            req.add_header(key, value)
        response = urlopen(req, timeout=REQUEST_TIMEOUT)
        raw_data = response.read()
        if isinstance(raw_data, bytes):
            raw_data = raw_data.decode("utf-8")
        data = loads(raw_data)
        translated_text = ""
        if isinstance(data, list) and data:
            for item in data[0]:
                if item and isinstance(item, list) and item[0]:
                    translated_text += item[0]
        if translated_text:
            translated_text = _clean_whitespace(translated_text)
            if use_cache:
                _cache_translation(protected_text, target_lang, translated_text)
            elapsed = time.time() - start_time
            _log("Translation completed in {:.2f}s: '{}...' -> '{}...'".format(
                elapsed, text_unicode[:30], translated_text[:30]))
            return _restore_placeholders(translated_text, python_ph, csharp_ph)
        else:
            _log("Empty API response for: '{}...'".format(text_unicode[:30]))
            return text_unicode
    except (URLError, HTTPError) as e:
        _log("HTTP error {}: {}".format(getattr(e, "code", "N/A"), e))
        return text_unicode
    except JSONDecodeError as e:
        _log("JSON error: {}".format(e))
        return text_unicode
    except Exception as e:
        _log("Error {}: {}".format(type(e).__name__, e))
        return text_unicode


def translate_batch(texts, target_lang=None, use_cache=True):
    if not texts:
        return []
    if target_lang is None:
        target_lang = _get_system_language()
    results = []
    batch_text = []
    batch_indices = []
    for i, text in enumerate(texts):
        text_unicode = _to_unicode(text)
        if use_cache:
            cached = _get_cached_translation(text_unicode, target_lang)
            if cached is not None:
                results.append(cached)
                continue
        if _is_text_arabic(text_unicode):
            results.append(text_unicode)
            continue
        batch_text.append(text_unicode)
        batch_indices.append(i)
        results.append(None)
    if batch_text:
        try:
            separator = u" ||| "
            combined_text = separator.join(batch_text)
            combined_translated = translate_text(combined_text, target_lang, use_cache=False)
            if separator in combined_translated:
                translated_parts = combined_translated.split(separator)
                if len(translated_parts) == len(batch_text):
                    for idx, translated in zip(batch_indices, translated_parts):
                        results[idx] = translated
                        if use_cache and idx < len(texts):
                            _cache_translation(_to_unicode(texts[idx]), target_lang, translated)
                else:
                    for idx in batch_indices:
                        if idx < len(texts):
                            results[idx] = translate_text(texts[idx], target_lang, use_cache)
            else:
                for idx in batch_indices:
                    if idx < len(texts):
                        results[idx] = translate_text(texts[idx], target_lang, use_cache)
        except Exception as e:
            _log("Batch translation error: {}".format(e))
            for idx in batch_indices:
                if results[idx] is None and idx < len(texts):
                    results[idx] = translate_text(texts[idx], target_lang, use_cache)
    for i in range(len(results)):
        if results[i] is None:
            results[i] = _to_unicode(texts[i])
    return results


def safe_translate(text, fallback=None, **kwargs):
    try:
        translated = translate_text(text, **kwargs)
        if translated and translated.strip():
            return translated
        if fallback is not None:
            return _to_unicode(fallback)
        return _to_unicode(text)
    except Exception as e:
        _log("Error in safe_translate: {}".format(e))
        if fallback is not None:
            return _to_unicode(fallback)
        return _to_unicode(text)


def trans(text, target_lang=None):
    if target_lang is None:
        target_lang = _get_system_language()
    target_lang = target_lang.lower()
    if not text or not isinstance(text, str):
        return text or ""
    text = text.strip()
    if not text:
        return ""
    if _is_text_arabic(text):
        return text
    cached = _get_cached_translation(text, target_lang)
    if cached is not None:
        return cached
    translated = translate_text(text, target_lang, use_cache=True)
    if translated and translated != text:
        return translated
    return text


def translate_batch_strings(texts, target_lang=None):
    if not texts:
        return []
    valid_texts = [str(t).strip() for t in texts if t and str(t).strip()]
    if not valid_texts:
        return []
    return translate_batch(valid_texts, target_lang, use_cache=True)


def test_translation():
    test_cases = [
        ("Hello world", "it", "Ciao mondo"),
        ("Weather forecast", "es", "Pronostico del tiempo"),
        ("Temperature", "fr", "Temperature"),
    ]
    if DEBUG:
        print("=" * 60)
        print("Foreca One TRANSLATION TEST")
        print("=" * 60)
    all_passed = True
    for original, lang, expected in test_cases:
        result = translate_text(original, lang)
        if result and result.lower() == expected.lower():
            status = "PASS"
        else:
            status = "FAIL"
            all_passed = False
        if DEBUG:
            print("{}: '{}' -> '{}' (expected: '{}')".format(status, original, result, expected))
    if DEBUG:
        print("=" * 60)
        stats = get_cache_stats()
        print("Cache statistics: {} hits, {} misses, rate: {:.1%}".format(
            stats["hits"], stats["misses"], stats["hit_rate"]))
        print("=" * 60)
    return all_passed


load_cache_from_disk()

if __name__ == "__main__":
    if DEBUG:
        print("Google Translate API for Foreca")
        print("Enhanced custom version")
    if test_translation():
        print("All tests passed.")
    else:
        print("Some tests failed.")
else:
    _log("Foreca One translation module loaded")
    _log("System language: {}".format(_get_system_language()))
