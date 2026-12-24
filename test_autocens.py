# -*- coding: utf-8 -*-
import os
import sys
import json
from types import SimpleNamespace
from core.profanity_filter import ProfanityFilter
from core.stats_manager import StatsManager

def test_profanity_filter():
    pf = ProfanityFilter()

    # Сварливые/Матерные слова (Должны быть True)
    assert pf.is_profane("пиздец") == True, "пиздец should be profane"
    assert pf.is_profane("нахуй") == True, "нахуй should be profane"
    assert pf.is_profane("блять") == True, "блять should be profane"
    assert pf.is_profane("сука") == True, "сука should be profane"
    assert pf.is_profane("заебал") == True, "заебал should be profane"
    assert pf.is_profane("долбоеб") == True, "долбоеб should be profane"
    assert pf.is_profane("пидор") == True, "пидор should be profane"
    assert pf.is_profane("fuck") == True, "fuck should be profane"

    # Обычные/Очищенные слова (Должны быть False)
    assert pf.is_profane("хлеб") == False, "хлеб should NOT be profane"
    assert pf.is_profane("страховка") == False, "страховка should NOT be profane"
    assert pf.is_profane("оскорблять") == False, "оскорблять should NOT be profane"
    assert pf.is_profane("педаль") == False, "педаль should NOT be profane"
    assert pf.is_profane("привет") == False, "привет should NOT be profane"

    print("✅ Тесты фильтра мата успешно пройдены!")

def test_kazakh_filter():
    pf = ProfanityFilter(language="kk")

    bad = ("қотақ қотағым қотақбас котак хотақ сік сіктір сиктир сіктім сігейін сігілген көт көті көтіңді "
           "көтіңе көтке ам амыңды жәлеп жалеп боқ боқтық қаншық сукалар блятьтар нахуйға пиздецке блять")
    for word in bad.split():
        assert pf.is_profane(word), f"{word} should be profane"

    good = ("себебі себеп есебі есебін себет себу көтеру көтерілді көтерме көтібар аман амал амин америка "
            "боқай боғда қотан сіз сіңлі епті ептеп қанша жала кот команда "
            "ама ахуал ахуалды веб вебсайт бейсебаев")
    for word in good.split():
        assert not pf.is_profane(word), f"{word} should NOT be profane"

    # Приглушается корень, окончание остаётся слышимым
    start, end = pf.find_root_bounds("қотағыңды", 0.0, 0.9)
    assert start == 0.0 and abs(end - 0.5) < 1e-6

    # Казахские правила не влияют на русский режим
    assert not ProfanityFilter().is_profane("ам")

def test_regressions():
    pf = ProfanityFilter()
    for word in ("ёпт", "ёпрст", "ётить"):
        assert pf.is_profane(word), f"{word} should be profane"

    # Объект faster-whisper со временем начала ровно 0.0
    word = SimpleNamespace(word=" блять", start=0.0, end=0.4, probability=0.9)
    found = pf.find_profanity_in_segments([SimpleNamespace(words=[word])], root_only=False)
    assert found[0]["start"] == 0.0 and found[0]["end"] == 0.4

def test_stats_manager(tmp_path):
    test_json = os.path.join(tmp_path, "test_stats.json")
    sm = StatsManager(stats_file_path=test_json)

    # Добавляем 1 сессию
    sm.add_processing_session(
        video_name="stream_part1.mp4",
        video_duration_sec=7200.0, # 2 часа
        profane_words_detected=[
            {"clean_word": "пиздец", "word": "пиздец"},
            {"clean_word": "пиздец", "word": "пиздец"},
            {"clean_word": "нахуй", "word": "нахуй"},
        ],
        censor_mode="volume_ducking"
    )

    summary1 = sm.get_summary()
    assert summary1["total_videos"] == 1
    assert summary1["total_profanities"] == 3
    assert summary1["top_words"][0] == ("пиздец", 2)
    assert summary1["top_words"][1] == ("нахуй", 1)

    # Добавляем 2 сессию (плюсуется!)
    sm.add_processing_session(
        video_name="stream_part2.mp4",
        video_duration_sec=3600.0, # 1 час
        profane_words_detected=[
            {"clean_word": "блять", "word": "блять"},
            {"clean_word": "нахуй", "word": "нахуй"},
        ],
        censor_mode="volume_ducking"
    )

    summary2 = sm.get_summary()
    assert summary2["total_videos"] == 2
    assert summary2["total_profanities"] == 5 # 3 + 2 = 5!
    assert summary2["top_words"][0] == ("пиздец", 2)
    assert summary2["top_words"][1] == ("нахуй", 2)

    print("✅ Тесты накопительной статистики успешно пройдены!")

if __name__ == "__main__":
    test_profanity_filter()
    test_kazakh_filter()
    test_regressions()
    import tempfile
    with tempfile.TemporaryDirectory() as tmpdir:
        test_stats_manager(tmpdir)
    print("\n🎉 Все модульные тесты AutoCens пройдены!")
