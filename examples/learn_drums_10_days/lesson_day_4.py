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

settings << Tempo(55) << Device("Digitakt")

pat_boone_debby_boone = Clip(digitakt_drum_kit, Name("Pat Boone, Debby Boone"))
pat_boone_debby_boone << Line("t:1/8:4, :, :, :, ::2, ::3, :1/16:2, :, :1/8:3")
pat_boone_debby_boone << Equal(4)**Even()**Velocity(60)
pat_boone_debby_boone *= 2

pat_boone_debby_boone << [Trigger(0), Trigger(1)] >> Plot()
