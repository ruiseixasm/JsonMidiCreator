# From: https://www.youtube.com/playlist?list=PLfiO8vWerJLM
# Command line: python -i
# Import: import examples.learn_drums_10_days.lesson_day_5 as day5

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


settings << Tempo(80) << Devices("Digitakt") << ClockedDevices("Digitakt")

every_breath_you_take = Clip(digitakt_drum_kit, Name("Every Breath You Take"))
every_breath_you_take = (core.money_beat + Trigger(":1/8_6") + core.straight_eighths) * 2

transition = core.every_breath_you_take * core.boom_boom_crack
transition += Trigger(1/8, 6) * 8 * (Trigger(1/8, 7) * 8) << 1/16
# transition >> Plot()


transition_with_crash = ~transition << Either(6, 7)**AtStep(0)**8
transition_with_crash >> Plot()

