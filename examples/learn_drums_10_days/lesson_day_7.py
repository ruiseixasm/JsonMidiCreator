# From: https://www.youtube.com/playlist?list=PLfiO8vWerJLM
# Command line: python -i
# Import: import examples.learn_drums_10_days.lesson_day_7 as day7

from jsonmidicreator import *
import examples.learn_drums_10_days.core_patterns as core

# DIGITAKT CONTROLS
# MIDI NOTES
# Of the 128 notes in the standard MIDI range, Note numbers 0–7 correspond to notes C0 through to G0, the
# leftmost octave (which is sometimes called C-2–G-2 in certain applications). These notes will trigger the
# Sound of track 1 through track 8, respectively (provided they are set to their default channels 1-8). These
# notes values map to each of the eight tracks, regardless of which track is active.
digitakt_drum_kit: dict[str, int] = {
    "KICK":         0,
    "SNARE":        1,
    "TOM":          2,
    "CLAP":         3,
    "COWBELL":      4,
    "CLOSE HAT":    5,
    "OPEN HAT":     6,
    "CYMBAL":       7
}


settings << Tempo(80)
settings << Devices("Digitakt") << ClockedDevices("Digitakt")

boots_and_cats = Clip(digitakt_drum_kit, Name("Every Breath You Take"))
boots_and_cats += (Trigger(1/4) + Trigger(1/4, 2, Beat(1))) / 2 << Steps(1)
# boots_and_cats >> Plot()

hats_on_and = core.empty_pattern + AtMeasure(0)**OffBeat()**Trigger(6)
# hats_on_and >> Plot()

# boots_and_cats // hats_on_and * 8 >> Export("boots_and_caps.json")
# Import("boots_and_caps.json") >> Play()


final_4 = core.boots_and_hats * 4 + core.off_quarters * 2 * (core.on_quarters * 2)
# final_4 >> Plot()

