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

boom_boom_crack = Clip(digitakt_drum_kit, Name("Boom Boom Crack"))
boom_boom_crack += Line("t::Kick, :_2, :_8, :_10")
boom_boom_crack += Line("t:_4:Snare, :_12") # No change here
boom_boom_crack += Trigger(1/8, 3) * 8   # Hi-Hat is being triggered on 3 (TOM)
boom_boom_crack += Trigger(8)
boom_boom_crack << Equal(3)**First()**Delete()  # Removes the first Hi-Hat (3)
boom_boom_crack *= 2

