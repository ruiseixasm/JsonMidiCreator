from jsonmidicreator import *

clip_note = Note() * 1 << Title("Clip Note")
clip_note >> Plot(block=False)

clip_subclip = Subclip(clip_note) * 1 << Title("Clip Subclip") << Beat(1)
clip_subclip >> Plot()
