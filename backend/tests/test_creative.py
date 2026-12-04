import unittest
from pipeline.creative import split_media, draft_plan, clean_plan


class CreativeTests(unittest.TestCase):
    def test_card_is_not_a_scene_even_when_uploaded_first(self):
        paths = ["001_Brand_End_Card(1).png", "002_first.mp4", "003_second.mp4"]
        self.assertEqual(split_media(paths), (paths[1:], paths[0]))

    def test_explicit_card_and_old_card_are_excluded_from_story(self):
        paths = ["logo.png", "end-card.jpg", "shot.mp4"]
        self.assertEqual(split_media(paths, "logo.png"), (paths[2:], paths[0]))

    def test_draft_uses_hook_and_keeps_directorial_text_off_screen(self):
        brief = ("Make an upbeat vertical teaser: What if your best idea sounds crazy? "
                 "Test it with real people; finish with the supplied brand end card.")
        plan = draft_plan(brief, ["one.mp4", "two.mp4"], {})
        self.assertEqual(plan["title"], "What if your best idea sounds crazy?")
        self.assertEqual(plan["script_segments"][1]["voiceover_text"], "Test it with real people")
        self.assertNotIn("end card", str(plan))

    def test_planner_cannot_render_literal_brief(self):
        brief = "Make a bright studio reel with onboarding scenes and close with the brand logo."
        plan = {"title": brief, "script_segments": [
            {"media_index": 0, "on_screen_text": brief, "voiceover_text": brief, "estimated_duration_seconds": 99}
        ]}
        result = clean_plan(plan, brief, ["clip.mp4"])
        self.assertEqual(result["title"], "Your reel")
        self.assertEqual(result["script_segments"][0]["on_screen_text"], "")
        self.assertEqual(result["script_segments"][0]["voiceover_text"], "")
        self.assertEqual(result["script_segments"][0]["media_ref"], "clip.mp4")
        self.assertEqual(result["script_segments"][0]["estimated_duration_seconds"], 6.0)


class AudioTailTests(unittest.TestCase):
    def test_voice_after_a_silent_scene_keeps_the_full_soundtrack(self):
        import shutil
        import tempfile
        from pathlib import Path
        from pipeline import video_engine
        if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
            self.skipTest("FFmpeg not available")
        with tempfile.TemporaryDirectory() as root:
            tone = str(Path(root) / "voice.wav")
            output = str(Path(root) / "output.aac")
            video_engine._run(["ffmpeg", "-y", "-f", "lavfi", "-i",
                               "sine=duration=0.4", tone])
            video_engine._mix_audio([(None, 0), (tone, 1)], None, 3, output)
            self.assertAlmostEqual(video_engine._probe_duration(output), 3, delta=0.12)
