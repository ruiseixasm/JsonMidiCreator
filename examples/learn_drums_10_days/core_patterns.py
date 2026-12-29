# From: https://www.youtube.com/playlist?list=PLfiO8vWerJLM
# Command line: python -i
# Import: import examples.learn_drums_10_days.core_patterns as core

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

####### CLIPS #######

empty_pattern = Clip(digitakt_drum_kit)

pre_roll = Clip(digitakt_drum_kit, Name("Core Pre-Roll"))
pre_roll += Trigger(5, Beats(1/2)) * 4 - Beat(2) << Steps(1) << Even()**"v_50"
# pre_roll >> Plot()

money_beat = Clip(digitakt_drum_kit, Name("Core Money Beat"))
money_beat += Trigger(1/4) * 4 << Even()**2 << Steps(1)
# money_beat >> Plot()

straight_eighths = Clip(digitakt_drum_kit, Name("Core Straight Eights"))
straight_eighths += Trigger(6, 1/8) * 8 << Steps(1)
# straight_eighths >> Plot()

boom_boom_crack = Clip(digitakt_drum_kit, Name("Core Boom Boom Crack"))
boom_boom_crack += Clip("t:1/8, :, :_2b, :") + Clip("t:_1b:2, :_3b") << Steps(1)
# boom_boom_crack >> Plot()

four_on_the_floor = Clip(digitakt_drum_kit, Name("Core Four on the Floor"))
four_on_the_floor += Trigger(1/4) * 4 + Nth(5, 13)**Trigger(2) << Steps(1)
# four_on_the_floor >> Plot()

pat_boone_debby_boone = Clip(digitakt_drum_kit, Name("Core Pat Boone Debby Boone"))
pat_boone_debby_boone += AtMeasure(0)**AtStep(8, 12, 13)**Trigger(2)
pat_boone_debby_boone += AtMeasure(0)**AtStep(10,14)**Trigger(3)
# pat_boone_debby_boone >> Plot()

every_breath_you_take = Clip(digitakt_drum_kit, Name("Every Breath You Take"))
every_breath_you_take += money_beat + Trigger("p_6")
# every_breath_you_take >> Plot()

cymbal_hihat_transition_2m = Clip(digitakt_drum_kit, Name("Cymbal HiHat Transition"))
cymbal_hihat_transition_2m += Trigger(1/8, 6) * 8 * 2 << AtMeasure(1)**7 << AtStep(0)**8 << 1/16
# cymbal_hihat_transition_2 >> Plot()

november_rain = every_breath_you_take + Trigger("p_3.5b") << Name("November Rain")
# november_rain >> Plot()

boots_and_hats = Clip(digitakt_drum_kit, Name("Boots and Hats"))
boots_and_hats += (Trigger(1/4) + Trigger(1/4, 2, Beat(1))) / 2 << Steps(1)
# boots_and_hats >> Plot()

boots_and_hats_variation = boots_and_hats + AtMeasure(0)**WeakBeat()**Trigger() << Name("Boots and Hats Variation")
# boots_and_hats_variation >> Plot()

head_over_heels = boots_and_hats + Trigger("p_10")
# head_over_heels >> Plot()

off_quarters = empty_pattern + AtMeasure(0)**OffBeat()**Trigger(6) << Name("Off Quarters")
# off_quarters >> Plot()

on_quarters = off_quarters - Step(2) << Name("On Quarters")
# on_quarters >> Plot()


##### ELEMENTS ######
trigger_digitakt_ht = Subclip(Steps(1), "cc_3:_-1:19:10, t_1:_0:3", Name("High Tom"))
trigger_digitakt_mt = Subclip(Steps(1), "cc_3:_-1:19:12, t_1:_0:3", Name("Middle Tom"))


