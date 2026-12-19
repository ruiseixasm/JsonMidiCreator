from jsonmidicreator import *

clip_note = Note() * 1 << Title("Clip Note")
# clip_note >> Plot(block=False)

clip_subclip = Subclip(clip_note) * 1 << Title("Clip Subclip") << Beat(1)
# clip_subclip >> Plot()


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

settings << Tempo(80) << Device("Loop") << ClockedDevices("Loop")


single_trigger = Trigger(8, 1/4)
single_cc_12 = ControlChange(Number(19), 14, Channel(8)) - Step(1)
# The Drum Kit in this case must be in the Subclips
subclip = Subclip(single_trigger + single_cc_12) << digitakt_drum_kit
four_subclips = subclip * 4 << Even()**Value(5) << Title("Subclip CC and Trigger")
four_subclips * 4 >> Plot()

