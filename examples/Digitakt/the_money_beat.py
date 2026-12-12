from jsonmidicreator import *

settings << Tempo(80) << Device("Digitakt")

money_beat = Clip(DrumKit("Digitakt"), Name("The Money Beat"))
money_beat += Line("t::Kick, :_8")
money_beat += Line("t:_4:Snare, :_12")
money_beat += Trigger(1/8, 3) * 8
money_beat *= 2

money_beat >> Plot()

