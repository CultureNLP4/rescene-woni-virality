"""H2 변경의 회귀 테스트. API 호출 없이 python -m unittest discover -s tests -v"""
import argparse
import csv
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

import h2_context as h2
from rescene_analysis import KEYS


def row(cid, text, stamp="2026-05-02T00:00:00Z", author="same"):
    return {"comment_id": cid, "text_norm": text, "published_at": stamp,
            "author_hash": author, "collected_at": "2026-05-16T12:00:00Z"}


def label(text, **overrides):
    value = {"woni": False, "group": False, "music": True,
             "evidence": {"woni": "", "group": "", "music": text},
             "route": "none", "route_evidence": "", "uncertain": False}
    value.update(overrides)
    return value


class H2Tests(unittest.TestCase):
    def test_official_openai_request_parameters(self):
        from unittest.mock import MagicMock
        from sentiment_analysis import chat

        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps({
            "choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}], "model": "test"
        }).encode()
        for base, modern in (("https://api.openai.com/v1", True), ("https://example.invalid/v1", False)):
            with patch("urllib.request.urlopen", return_value=response) as request:
                chat({"LLM_BASE_URL": base, "LLM_MODEL": "gpt-6-luna", "LLM_API_KEY": "test"}, "s", "u")
                body = json.loads(request.call_args.args[0].data)
                self.assertEqual("max_completion_tokens" in body, modern)
                self.assertEqual("max_tokens" in body, not modern)
                self.assertEqual("temperature" in body, not modern)
                if modern:
                    self.assertEqual(body["reasoning_effort"], "none")

    def test_song_names_and_variants(self):
        for text in ("러브 어택 좋아", "LOVE ATTACK", "프리티걸", "Pretty Girl",
                     "블룸", "요요", "YoYo", "위드 노래 좋다", "With is a great song",
                     "Bloom track is great"):
            with self.subTest(text=text):
                self.assertTrue(h2.dictionary_labels(text)["music"])

    def test_ambiguous_titles_and_word_boundaries(self):
        for text in ("I am with you", "flowers bloom in spring", "위드",
                     "everybody", "lovelyattack", "songwriter", "company"):
            with self.subTest(text=text):
                self.assertFalse(h2.dictionary_labels(text)["music"])
        self.assertTrue(h2.dictionary_labels("I am with you")["ambiguous_title"])

    def test_independent_mentions(self):
        values = h2.dictionary_labels("원이 리센느 러브어택 좋다")
        self.assertTrue(all(values[f] for f in h2.FIELDS))
        self.assertFalse(h2.dictionary_labels("병원이 만원이 1000원이")["woni"])

    def test_evidence_and_route_validation(self):
        text = "원이 보고 러브어택 찾아왔어요"
        good = label(text, woni=True, route="person_to_group_music",
                     route_evidence=text, evidence={"woni": "원이", "group": "", "music": "러브어택"})
        self.assertEqual(h2.check_context(good, text)["status"], "ok")
        bad = {**good, "evidence": {**good["evidence"], "music": "없는인용"}}
        self.assertEqual(h2.check_context(bad, text)["status"], "invalid_evidence")
        self.assertEqual(h2.check_context({**good, "woni": 1}, text)["status"], "invalid_fields")
        self.assertEqual(h2.check_context({**good, "route_evidence": ""}, text)["status"], "invalid_route")

    def test_no_music_for_inconsistent_route(self):
        value = label("원이", music=False, woni=True,
                      evidence={"woni": "원이", "music": "", "group": ""},
                      route="person_to_group_music", route_evidence="원이")
        self.assertEqual(h2.check_context(value, "원이")["status"], "invalid_route")

    def test_music_to_group_is_not_person_to_music(self):
        text = "이 노래땜에 리센느 알게됐다"
        value = label(text, group=True, evidence={"woni": "", "group": "리센느", "music": "노래"},
                      route="person_to_group_music", route_evidence=text)
        self.assertEqual(h2.check_context(value, text)["status"], "invalid_route")

    def test_omitted_false_evidence_is_empty(self):
        value = label("노래", evidence={"music": "노래"})
        checked = h2.check_context(value, "노래")
        self.assertEqual(checked["status"], "ok")
        self.assertEqual(checked["evidence"], {"woni": "", "group": "", "music": "노래"})
        self.assertEqual(h2.check_context({**value, "music": True, "evidence": {}}, "노래")["status"],
                         "invalid_evidence")

    def test_cache_requires_current_text_prompt_and_video(self):
        r = row("id", "노래 좋다")
        entry = {**h2.check_context(label(r["text_norm"]), r["text_norm"]),
                 "video": "B2", "text_sha256": h2.text_hash(r["text_norm"]), "prompt_sha256": h2.PROMPT_SHA}
        self.assertTrue(h2.usable(entry, "B2", r))
        self.assertFalse(h2.usable(entry, "B3", r))
        self.assertFalse(h2.usable(entry, "B2", {**r, "text_norm": "다른 말"}))
        self.assertFalse(h2.usable({**entry, "prompt_sha256": "old"}, "B2", r))

    def test_context_denominator_and_repeated_author(self):
        rows = [("B2", row(str(i), "노래")) for i in range(4)]
        records = {("B2", "0"): {"status": "unclassified"},
                   ("B2", "1"): {**label("노래"), "status": "ok", "uncertain": True},
                   ("B2", "2"): {**label("노래"), "status": "ok"},
                   ("B2", "3"): {**label("노래"), "status": "ok"}}
        counts, authors = h2.summarize_rows(rows, records)
        self.assertEqual((counts["total"], counts["classified"], counts["included"]), (4, 3, 2))
        self.assertEqual(counts["music_count"], 2)
        self.assertEqual(len(authors["music"]), 1)

    def setup_files(self, root, videos):
        data, out = root / "data", root / "out"
        data.mkdir()
        out.mkdir()
        for key, rows in videos.items():
            with (data / f"{key}comments.csv").open("w", encoding="utf-8-sig", newline="") as f:
                fields = list(rows[0]) if rows else list(row("", ""))
                writer = csv.DictWriter(f, fields)
                writer.writeheader()
                writer.writerows(rows)
        return argparse.Namespace(data=data, out=out, targets=list(videos),
                                  viral_date=date(2026, 5, 2), bin_days=7, context_log=None)

    def test_timeline_kst_zero_bins_and_single_target(self):
        with tempfile.TemporaryDirectory() as directory:
            videos = {"B2": [row("before", "원이", "2026-05-01T14:59:59Z"),
                             row("on", "러브어택", "2026-05-01T15:00:00Z")]}
            args = self.setup_files(Path(directory), videos)
            h2.analyze_timeline(videos, args)
            output = next(args.out.glob("h2_timeline_*.csv"))
            with output.open(encoding="utf-8-sig", newline="") as f:
                results = list(csv.DictReader(f))
            self.assertEqual(len(results), 6)  # three periods, B2 and ALL
            self.assertEqual([r["total_comments"] for r in results if r["period"] == "0"], ["1", "1"])
            self.assertEqual([r["music_pct"] for r in results if r["period"] == "0"], ["100.0", "100.0"])
            self.assertEqual(results[-1]["music_pct"], "")
            self.assertEqual(results[-1]["partial_period"], "1")
            self.assertEqual(results[-1]["explicit_path_pct"], "")
            self.assertEqual(sum(int(results[0][f"pattern_{p}"]) for p in h2.COMBINATIONS), 1)

    def test_no_labels_never_falls_back_to_dictionary(self):
        with tempfile.TemporaryDirectory() as directory:
            videos = {"B2": [row("one", "원이 노래")]}
            args = self.setup_files(Path(directory), videos)
            args.context_log = Path(directory) / "labels.jsonl"
            args.context_log.write_text("", encoding="utf-8")
            h2.analyze_timeline(videos, args)
            with next(args.out.glob("h2_timeline_*.csv")).open(encoding="utf-8-sig", newline="") as f:
                first = next(csv.DictReader(f))
            self.assertEqual(first["total_comments"], "1")
            self.assertEqual(first["included_comments"], "0")
            self.assertEqual(first["coverage_pct"], "0.0")
            self.assertEqual(first["woni_pct"], "")

    def test_duplicate_target_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            args = self.setup_files(Path(directory), {"B2": []})
            args.targets = ["B2", "B2"]
            with self.assertRaises(ValueError):
                h2.analyze_timeline({"B2": []}, args)

    def test_context_timeline_with_valid_missing_and_uncertain(self):
        with tempfile.TemporaryDirectory() as directory:
            text = "원이 보고 노래 찾아왔어요"
            videos = {"B2": [row("good", text), row("missing", "노래"), row("unclear", "노래")]}
            args = self.setup_files(Path(directory), videos)
            args.context_log = Path(directory) / "labels.jsonl"
            entries = []
            for r in (videos["B2"][0], videos["B2"][2]):
                value = label(r["text_norm"], uncertain=r["comment_id"] == "unclear")
                if r["comment_id"] == "good":
                    value.update(woni=True, route="person_to_group_music", route_evidence=text,
                                 evidence={"woni": "원이", "group": "", "music": "노래"})
                entries.append({**h2.check_context(value, r["text_norm"]), "video": "B2",
                                "comment_id": r["comment_id"], "text_sha256": h2.text_hash(r["text_norm"]),
                                "prompt_sha256": h2.PROMPT_SHA})
            args.context_log.write_text("\n".join(json.dumps(e) for e in entries), encoding="utf-8")
            h2.analyze_timeline(videos, args)
            with next(args.out.glob("h2_timeline_*.csv")).open(encoding="utf-8-sig", newline="") as f:
                first = next(csv.DictReader(f))
            self.assertEqual(first["total_comments"], "3")
            self.assertEqual(first["classified_comments"], "2")
            self.assertEqual(first["included_comments"], "1")
            self.assertEqual(first["coverage_pct"], "33.333")
            self.assertEqual(first["explicit_path_comments"], "1")
            self.assertEqual(first["music_pct"], "100.0")

    def test_log_recovery_and_offline_request_resume(self):
        with tempfile.TemporaryDirectory() as directory:
            videos = {key: [] for key in KEYS}
            videos["B2"] = [row("one", "노래 좋아")]
            args = self.setup_files(Path(directory), videos)
            args.targets = ["B2"]
            args.log = Path(directory) / "labels.jsonl"
            args.per_video, args.batch_size = 0, 10
            args.since, args.workers = None, 1
            args.log.write_text('{"comment_id":', encoding="utf-8")
            config = {"LLM_MODEL": "test", "LLM_API_KEY": "unused", "LLM_BASE_URL": "unused"}
            result = {**h2.check_context(label("노래 좋아"), "노래 좋아"), "model": "test"}
            with patch("sentiment_analysis.load_env", return_value=config), \
                 patch("sentiment_analysis.request_batch", return_value=[result]) as request:
                h2.classify(args)
                self.assertEqual(len(h2.read_log(args.log)), 1)
                sent = request.call_args.args[2]["items"][0]
                self.assertEqual(set(sent), {"id", "video", "comment"})
                h2.classify(args)
                self.assertEqual(request.call_count, 1)
                changed_config = {**config, "LLM_MODEL": "another"}
                with patch("sentiment_analysis.load_env", return_value=changed_config):
                    h2.classify(args)
                self.assertEqual(request.call_count, 2)

    def test_invalid_middle_log_line_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.jsonl"
            path.write_text('broken\n{"comment_id":"id"}\n', encoding="utf-8")
            with self.assertRaises(ValueError):
                h2.read_log(path)

    def test_classification_filters_kst_range_before_sampling(self):
        with tempfile.TemporaryDirectory() as directory:
            videos = {key: [] for key in KEYS}
            videos["B2"] = [row("before", "노래", "2026-05-01T14:59:59Z"),
                             row("on", "노래", "2026-05-01T15:00:00Z"),
                             row("after", "노래", "2026-05-17T00:00:00Z")]
            args = self.setup_files(Path(directory), videos)
            args.targets, args.since, args.workers = ["B2"], date(2026, 5, 2), 2
            args.log = Path(directory) / "labels.jsonl"
            args.per_video, args.batch_size = 0, 10
            config = {"LLM_MODEL": "test", "LLM_API_KEY": "unused", "LLM_BASE_URL": "unused"}
            result = {**h2.check_context(label("노래"), "노래"), "model": "test"}
            with patch("sentiment_analysis.load_env", return_value=config), \
                 patch("sentiment_analysis.request_batch", return_value=[result]) as request:
                h2.classify(args)
                self.assertEqual(request.call_count, 1)
                self.assertEqual(set(h2.read_log(args.log)), {"on"})
                meta = json.loads((args.log.parent / "run_metadata.json").read_text(encoding="utf-8"))
                self.assertEqual(meta["target_comments"], 1)
                self.assertNotIn("LLM_API_KEY", meta)


if __name__ == "__main__":
    unittest.main()
