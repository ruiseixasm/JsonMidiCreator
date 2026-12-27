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

main_4 = core.november_rain // core.straight_eighths * 4    # Full 4 measures Pattern
main_4 << Even(Measure())**AtBeat(2, 3)**Delete() << Equal(6)**AtMeasure(2, 3)**7   # Tailors out to make room to the transition
transition_2 = core.pat_boone_debby_boone * 2 - AtMeasure(0)**Measure(1)    # Adds transition and sets the first as pre-roll
transition_2 *= 2
final_4 = ~main_4 << BeatReplace(transition_2)
final_4 << AtMeasure(0, 2)**AtStep(0)**Either(6, 7)**8  # Replaces with the Crash Cymbal
final_4 >> Plot()

