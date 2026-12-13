# From: https://www.youtube.com/playlist?list=PLfiO8vWerJLM
# Command line: python -i
# Import: import examples.learn_drums_10_days.lesson_day_1 as day1

from jsonmidicreator import *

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

settings << Tempo(73) << Device("Digitakt")

four_on_the_floor = Clip(digitakt_drum_kit, Name("Four-on-the-Floor"))
# This pattern is repetitive in a cyclic way, meaning it's ideal to use formulas instead of lines
four_on_the_floor += Trigger(1, 1/4) * 4   # Four on the floor for some reason... 4
four_on_the_floor += Trigger(2, 1/2) * 2 + Beat(1)  # Sample id 2 means the Track 2 on the Digitakt
four_on_the_floor += Trigger(3, 1/8) * 8   # Hi-Hat is being triggered on 3 (TOM)
four_on_the_floor << Steps(1)   # Just for looks, all triggers with a length of a single Step (plural for duration)
four_on_the_floor *= 2

# settings << Tempo(80)   # A more suitable tempo
boom_boom_crack = ~four_on_the_floor << Either(1, 2)**Delete()
boom_boom_crack += Trigger(1, 1/8) * 8 * 2 << Odd(Beat())**Keep()
boom_boom_crack += Trigger(2, 1/4) * 4 * 2 + Beat(1) << Even(Beat())**Keep()
boom_boom_crack << Equal(3, Step(0))**Delete() << Equal(3, Measure(1))**4
boom_boom_crack += Trigger(8) * 1 * 2 # The loud Crash
boom_boom_crack << Steps(1)
# Already 2 Measures long

will_rock_you = ~boom_boom_crack << Equal(1)**Every(2)**Delete()

