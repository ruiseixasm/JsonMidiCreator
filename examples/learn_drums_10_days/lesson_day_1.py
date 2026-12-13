# From: https://www.youtube.com/playlist?list=PLfiO8vWerJLM
# Command line: python -i
# Import: import examples.learn_drums_10_days.lesson_day_1 as day1

from jsonmidicreator import *

settings << Tempo(80) << Device("Digitakt")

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

money_beat = Clip(digitakt_drum_kit, Name("The Money Beat"))
money_beat += Line("t::Kick, :_8")
money_beat += Line("t:_4:Snare, :_12")
money_beat += Trigger(1/8, 3) * 8   # In a Trigger an integer is the Sample id and NOT the octave like in a Note
money_beat *= 2

# Simple replacement on the 2nd Measure (0 based)
ride_groove = ~money_beat << Equal(3, Measure(1))**4 << Name("Ride Groove")

# The first `* 1` makes it a Clip instead of a single Element
crash_transitioning = ride_groove + Trigger(8) * 1 * 2 << Name("Crash Transitioning")

