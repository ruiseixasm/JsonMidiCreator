# From: https://www.youtube.com/playlist?list=PLfiO8vWerJLM
# Command line: python -i
# Import: import examples.learn_drums_10_days.core_patterns as core

from jsonmidicreator import *

settings << Tempo(100)

####### CLIPS #######

nano = TalkieTrigger(1/8) * 8 << Gate(1/2) << Device("nano") << Name("Buzzing Nano")
nano >> Plot()

