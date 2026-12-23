import unittest
from app.core.audio_processor import silence_cuts


class PauseTests(unittest.TestCase):
    def test_long_pauses_only_preserve_both_edges(self):
        log='silence_start: 1.0\nsilence_end: 2.6\nsilence_start: 4.0\nsilence_end: 4.5\n'
        cuts=silence_cuts(log,1000,6000,.35)
        self.assertEqual(cuts,[(1175,2425)])
        pcm=bytes(range(250))*24
        left,right=cuts[0]
        result=pcm[:left]+pcm[right:]
        self.assertEqual(result[:1000],pcm[:1000])
        self.assertEqual(result[1350:],pcm[2600:])

    def test_no_silence_no_changes(self):
        self.assertEqual(silence_cuts('',24000,240000),[])
