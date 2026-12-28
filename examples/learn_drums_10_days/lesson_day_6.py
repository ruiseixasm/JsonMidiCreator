# From: https://www.youtube.com/playlist?list=PLfiO8vWerJLM
# Command line: python -i
# Import: import examples.learn_drums_10_days.lesson_day_6 as day6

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

november_rain = core.every_breath_you_take + core.straight_eighths + Trigger("p_3.5b") << Name("November Rain")
november_rain += core.pre_roll
# november_rain * 4 >> Plot()

multi_tom_pat_boone_debby_boone = ~core.pat_boone_debby_boone << Equal(3)**First()**core.trigger_digitakt_ht << Equal(3)**Last()**core.trigger_digitakt_mt
transition_4 = (multi_tom_pat_boone_debby_boone * 2 - First(Measure())**Measure(1)) * 2    # Adds transition and sets the first as pre-roll
final_4 = core.november_rain * 4 + (core.straight_eighths * 4 << AtMeasure(2, 3)**7 << Odd(Measure())**First(Step())**8) << ReplaceBeat(transition_4)
# final_4 >> Plot()

