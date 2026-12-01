from jsonmidicreator import *

settings << Tempo(136)

clip = Clip(DrumKit("808"), Title("Bounced Snare"))
clip << Line("t::Snare:70, :_4, :_8::100, :::60, :1/32::40, :::20, :1/16::10")

clip * 4 << Channel(10) >> Plot()