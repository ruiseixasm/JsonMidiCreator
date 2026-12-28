'''
JsonMidiCreator - Json Midi Creator is intended to be used
in conjugation with the Json Midi Player to Play composed Elements
Original Copyright (c) 2024 Rui Seixas Monteiro. All right reserved.
This library is free software; you can redistribute it and/or
modify it under the terms of the GNU Lesser General Public
License as published by the Free Software Foundation; either
version 2.1 of the License, or (at your option) any later version.
This library is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU
Lesser General Public License for more details.
https://github.com/ruiseixasm/JsonMidiCreator
https://github.com/ruiseixasm/JsonMidiPlayer
'''
import sys
import os
src_path = os.path.join(os.path.dirname(__file__), '..', 'src')
if src_path not in sys.path:
    sys.path.append(src_path)

from jsonmidicreator import *


# Run the tests with 'pytest tests\python_functions.py' on windows
# Run the tests with 'pytest tests/python_functions.py' on linux

from io import StringIO
import pytest     # pip install pytest
import sys

def test_clip_equal():
    single_element = Note(1/1) * 1
    other_element = single_element * 1
    assert other_element == single_element
    other_element << Rest() # Replaces elements with Rest
    # single_element + other_element >> Plot()
    assert other_element[0] % Duration() == 1/1
    assert other_element != single_element

# test_clip_equal()


def test_staff_parameters():

    # Resets the defaults
    settings << None

    four_notes = Note() * 4
    # Tempo is centralized in defaults
    assert settings % Tempo() == 120.0
    settings << Tempo(145)
    assert settings % Tempo() == 145.0
    settings << Tempo(120)  # resets to the default

    # KeySignature is an Element parameter, NOT a Clip one
    assert four_notes[0] % KeySignature() == 0
    four_notes << KeySignature(2)
    assert four_notes[0] % KeySignature() == 2

# test_staff_parameters()


def test_container_content():

    container = Container(["String"])
    assert container.len() == 1
    assert isinstance(container[0], str)

    clip = Clip() + Chord()
    assert clip.len() == 1
    assert isinstance(clip[0], Element)

    block = Section() + clip
    assert block.len() == 1
    assert isinstance(block[0], Clip)

    part = Part() + block
    assert part.len() == 1
    assert isinstance(part[0], Section)

# test_container_content()


def test_container_mod():

    keys_container: Clip = Clip([Note(), Note(), Note(), Note(), Note(), Note(), Note()])
    assert keys_container.len() == 7
    for single_item in keys_container:
        assert single_item % Key() == "C"
    
    keys_container += Iterate()**Degree()
    keys: list = ["C", "D", "E", "F", "G", "A", "B"]
    for degree in range(7):
        keys_container[degree] % Pitch() % str() >> Print()
        assert keys_container[degree] % Pitch() % Key() == keys[degree]

    two_notes = Note() * 2
    one_note = two_notes & First()
    assert one_note % int() == 1
    assert two_notes % int() == 2
    filtered_notes = two_notes & First()**Last()
    assert filtered_notes % int() == 1
    assert two_notes % int() == 2
    locus_notes = two_notes & Equal(Position(0))**Equal(Duration(1/4))
    assert locus_notes % int() == 1
    assert two_notes % int() == 2

# test_container_mod()


def test_clip_mod():

    settings << None

    # Perform the operation
    clip_1 = Clip([Note("A"), Note("B")])
    clip_2 = Note("A") + Note("B")

    clip_1 % Position() % Fraction() >> Print() # 0
    assert clip_1 == Position(0.0)
    assert clip_1 % Position() == Position(0.0)
    assert clip_1 % Position() % Fraction() == 0

    assert clip_1 == clip_2

    clip_1 << Stack()
    clip_2 << Stack()

    assert clip_1 == clip_2

    chords_clip: Clip = Clip([Chord(), Chord(), Chord(), Chord(), Chord(), Chord(), Chord()])
    assert chords_clip.len() == 7
    for single_item in chords_clip:
        assert single_item % Key() == "C"
    
    chords_clip += Iterate()**Degree()
    keys: list[str] = ["C", "D", "E", "F", "G", "A", "B"]
    for degree in range(7):
        chords_clip[degree] % str() >> Print()
        assert chords_clip[degree] % Key() == keys[degree]

    print("------")
    keys_float: list[int] = [60, 62, 64, 65, 67, 69, 71]
    for degree in range(7):
        chords_clip[degree] % Pitch() % int() >> Print()
        assert chords_clip[degree]._root_note._pitch.get_absolute_pitch() == keys_float[degree]

    single_note = Note()
    note_clip = Clip() + single_note

    assert note_clip.len() == 1

    four_notes = Note() * 4
    four_beats = [Fraction(1)] * 4
    assert four_notes % [Fraction()] == four_beats

# test_clip_mod()


def test_owner_clip():

    clip_add: Clip = Note() + Note()
    assert clip_add._test_owner_clip()

    clip_mul: Clip = Note() * 1
    assert clip_mul._test_owner_clip()

    assert (clip_add + Note())._test_owner_clip()
    assert (Note() + clip_add)._test_owner_clip()
    assert (clip_add + clip_mul)._test_owner_clip()
    assert (clip_add * clip_mul)._test_owner_clip()

# test_owner_clip()


def test_element_replacement():

    triplet = Note(Beats(1/3)) * 3
    assert triplet.net_duration() == Beats(1)

    four_notes = Note(1/4) * 4
    assert four_notes.net_duration() == Beats(4)

    four_notes << Odd()**Triplet()
    print(f"four_notes.len(): {four_notes.len()}")
    assert four_notes.len() == 4
    # four_notes >> Plot()

# test_element_replacement()


def test_time_signature():

    settings << None

    four_notes: Note = Note() * 4
    print(four_notes[2] % Position() % float())
    assert four_notes[2] % Position() == 0.5    # NoteValue
    four_notes << Pipe(TimeSignature(2, 4))
    print(four_notes[2] % Position() % float())
    assert four_notes[2] % Position() == 0.5    # NoteValue

    four_notes << "ts_4_4"  # Isn't a Pipe!
    # four_notes >> Plot()
    print(four_notes[2] % Position() % float())
    assert four_notes[2] % Position() == 1.0    # NoteValue

# test_time_signature()


def test_measurements_composition():

    clip_2_4 = Clip() << Pipe(TimeSignature(2, 4))

    # Here the measurements still use the default staff 4/4
    assert Measures(1) == Beats(4)
    assert Measure(1) == Beats(4)
    assert Measure(1) == Beat(4)

    # Here the measurements are being set as clip_2_4 measurements
    assert Measures(clip_2_4, 1) == Beats(2)
    assert Measure(clip_2_4, 1) == Beats(2)
    assert Measure(clip_2_4, 1) == Beat(2)

# test_measurements_composition()


def test_mod_clip():
    four_notes = Note() * 4
    four_lengths = four_notes % [Fraction()]
    assert len(four_lengths) == 4
    assert sum(four_lengths) == 4   # Beats

    two_notes = four_notes % Bellow(Beat(2))
    print(f"two_notes % int(): {two_notes % int()}")
    assert two_notes % int() == 2

# test_mod_clip()


def test_or_clip():

    # A Clip with a Measure of only 2 Beats
    four_notes: Clip = Note(1/8) * 4 << Pipe(TimeSignature(2, 4))

    assert four_notes.len_unmasked() == 4
    four_notes << Select(Equal(Or(Step(2), Step(4))))
    print(four_notes.len_unmasked())
    assert four_notes.len_unmasked() == 2

# test_or_clip()


def test_copy_container():

    clip = Clip() + Note()
    assert clip.len() == 1
    assert clip.copy() == clip

    block = Section() + clip
    assert block.len() == 1
    assert block.copy() == block

    part = Part() + block
    assert part.len() == 1
    assert part.copy() == part

    clip << TimeSignature(3, 4)
    assert clip.copy() == clip

# test_copy_container()


def test_add_container():

    clip = Clip() + Note()
    assert type(clip) is Clip
    assert clip.len() == 1

    part = Section() + clip
    assert type(part) is Section
    assert part.len() == 1
    part = Section() + Note()
    assert type(part) is Section
    assert part.len() == 1

    song = Part() + part
    assert type(song) is Part
    assert song.len() == 1
    song = Part() + clip
    assert type(song) is Part
    assert song.len() == 1
    song = Part() + Note()
    assert type(song) is Part
    assert song.len() == 1

    empty_clip = Clip()
    two_notes = Note() * 2 + Beat(1) << Iterate(2)**Degree()
    assert empty_clip.len() == 0
    empty_clip += two_notes
    # empty_clip >> Plot()
    assert empty_clip.len() == 2

    two_measures = Note(2/1) * 1
    assert two_measures % Duration() == Measures(2)
    two_measures += Locus("1M", "1m")
    print(f"two_measures % Duration(): {two_measures % Duration() % float()}")
    # two_measures >> Plot()
    assert two_measures % Duration() == Measures(3)

# test_add_container()


def test_new_container():

    clip = Clip() + Note()
    assert clip.len() == 1

    part = Section() + clip
    assert part.len() == 1
    part = Section() + Note()
    assert part.len() == 1

    song = Part(part)   # Works as a copy of part
    assert song.len() == 1
    song = Part() + clip
    assert song.len() == 1
    song = Part() + Note()
    assert song.len() == 1

# test_new_container()


def test_item_add():
    clip = Note() * 4
    assert clip.len() == 4
    existing_item = clip[0]
    clip.append(existing_item)
    assert clip.len() == 4
    clip.append(Note())
    assert clip.len() == 5

    on_beat = Clip() + OnBeat()**Note(1/16)
    # on_beat >> Plot()
    assert on_beat % int() == 4 * 4

# test_item_add()


def test_locus_stacking():
    
    settings << None

    eight_wholes = Note(1/1) * 8 + Iterate()**Degree()
    assert eight_wholes % Length() == 8.0   # NoteValue

    locus_notes = eight_wholes * [0, 1, 2, 0, 3, 5]
    assert locus_notes.len() == 6
    # locus_notes >> Plot()
    assert locus_notes[First()] == Degree(1)
    assert locus_notes[Last()] == Degree(5 + 1)

# test_locus_stacking()


def test_rshift_container():

    # Clip testing ###################################################
    note_clip = Clip() + Note()
    assert note_clip[0] % Position() == 0.0

    note_clip *= Note("E") * 1
    assert note_clip[0] % Key() != "E"
    assert note_clip[1] % Key() == "E"
    assert note_clip[1] % Position() == Measures(1)


    # Part testing ###################################################
    # Beat sets Position while Beats set Duration
    note_clip = Clip() + Note() + Note("E") << Iterate()**Beat() # A single Measure clip long!
    note_clip % Length() % float() >> Print()
    clip_section = Section() + note_clip
    assert clip_section % Position() == Beats(0)

    clip_section *= note_clip  # Moves to the next Measure
    assert clip_section.len() == 2

    # Occupies two Measures
    assert clip_section[0] % Position() == Measures(0)
    assert clip_section[0] % Position() == Measures(0)
    assert clip_section[0][0] % Position() == Beats(0)
    assert clip_section[0][1] % Position() == Beats(1)
    assert clip_section[1] % Position() == Measures(1)
    assert clip_section[1] % Position() == Measures(1)
    assert clip_section[1][0] % Position() == Beats(0)
    assert clip_section[1][1] % Position() == Beats(1)

    new_song = clip_section * clip_section
    assert new_song.len() == 2
    print(f"new_song[1][0] % Position(): {new_song[1] % Position() % str()}")
    assert new_song[0] % Position() == Measures(0) + Beats(0)
    assert new_song[1] % Position() == Measures(2) + Beats(0)

    elements_part = Section() + Note() + Note("A")
    assert elements_part.len() == 2
    assert elements_part[0][0] % Key() == "C"
    assert elements_part[1][0] % Key() == "A"
    # Part stacks by Measure
    assert elements_part[0][0] % Position() == Measures(0) + Beats(0)
    assert elements_part[1][0] % Position() == Measures(0) + Beats(0)


    # Part testing ###################################################
    part_song = Part(clip_section) # Works as a copy
    assert part_song.len() == 1
    assert part_song[0] % Position() == Measures(0) + Beats(0)
    assert part_song._test_owner_part()

    print(f"Has Part Length: {part_song.__mod__(od.Pipe( Length() )) is not None}")
    print(f"Length['part_song']: {part_song % Length() % float()}")
    part_song *= clip_section
    assert part_song.len() == 2
    
    print(f"Length[0]: {part_song[0] % Length() % float()}")
    print(f"Length[1]: {part_song[1] % Length() % float()}")
    print(f"Length: {part_song % Length() % float()}")
    # It's a Part and NOT a Part, thus, it's the Part position that is being returned
    print(f"Position[0]: {part_song[0] % Position() % float()}")
    assert part_song[0] % Position() == Measures(0) + Beats(0)
    # The second clip_part occupies two Measures, so, the next Part Measure sets at Position 2 (3rd one)
    print(f"Position[1]: {part_song[1] % Position() % float()}")
    assert part_song[1] % Position() == Measures(2) + Beats(0)
    assert part_song._test_owner_part()

    part_song *= part_song
    assert part_song.len() == 4
    assert part_song[0] % Position() == Measures(0) + Beats(0)
    # clip_part occupies two Measures, so, the next Part Measure Position is the 2 (3rd one)
    assert part_song[1] % Position() == Measures(2) + Beats(0)
    # The two first parts are repeated at the Measure 4 and 6 respectively
    assert part_song[2] % Position() == Measures(4) + Beats(0)
    assert part_song[3] % Position() == Measures(6) + Beats(0)
    assert part_song._test_owner_part()


    all_chords = Chord(1/4) * 7 << Size("7th")
    assert not all_chords.is_masked()
    assert all_chords[0].access(Pitch()).get_absolute_pitch() == 60
    first_chords = all_chords @ Filter(Beat(0))
    # assert not first_chords.is_masked()
    assert all_chords._test_owner_clip()
    assert first_chords._test_owner_clip()
    assert first_chords is not all_chords
    assert first_chords[0].access(Pitch()).get_absolute_pitch() == 60 # C4
    first_chords << Degree(5)
    assert first_chords is not all_chords
    assert all_chords._test_owner_clip()
    assert first_chords._test_owner_clip()
    # assert first_chords[0] is not all_chords[0]
    assert first_chords[0].access(Pitch()).get_absolute_pitch() == 67 # G4
    # assert all_chords[0].access(Pitch()).pitch_int() == 60
    first_chords << Degree(1) << Mode(5)    # Mode 5 is the G, Mixolydian
    assert first_chords is not all_chords
    assert all_chords._test_owner_clip()
    assert first_chords._test_owner_clip()
    assert first_chords[0].access(Pitch()).get_absolute_pitch() == 67 # G4

# test_rshift_container()


def test_rrshift_clip():

    two_notes: Clip = Note() * 2
    assert two_notes.len() == 2
    # Checks each note position
    two_notes % Position() % Fraction() >> Print()      # 0
    assert two_notes == Position(0)

    print("------")
    moved_two_notes = two_notes.copy()
    moved_two_notes += Measure(1)   # Measure is for Position while Measures is for Duration
    moved_two_notes % Position() % Fraction() >> Print()    # 0
    assert moved_two_notes == Position(0)
    moved_two_notes[0] % Position() % Fraction() >> Print() # 1
    assert moved_two_notes[0] == Position(1.0)
    moved_two_notes[1] % Position() % Fraction() >> Print() # 1 + 1/4 = 5/4
    assert moved_two_notes[1] == Position(5/4)

    print("------")
    two_notes_original = two_notes.copy()
    four_notes = two_notes * two_notes     # moves the second pair of notes to the next measure (1)!
    assert two_notes == two_notes_original  # Original two_notes is not changed!
    assert four_notes.len() == 4
    # Last two notes change position, but the clip position remains the same, Element Stacking!
    four_notes % Position() % Fraction() >> Print()     # 0
    assert four_notes == Position(0)
    four_notes[0] % Position() % Fraction() >> Print()  # 0
    assert four_notes[0] == Position(0)
    four_notes[1] % Position() % Fraction() >> Print()  # 1/4
    assert four_notes[1] == Position(1/4)
    four_notes[2] % Position() % Fraction() >> Print()  # 1
    assert four_notes[2] == Position(1.0)
    four_notes[3] % Position() % Fraction() >> Print()  # 5/4
    assert four_notes[3] == Position(1 + 1/4)

    print("------")
    note_clip = Note() * 1
    note: Note = Note()
    assert note_clip % Position() == 0.0 # NoteValue
    assert note_clip.len() == 1
    two_notes = note_clip * note
    assert two_notes.len() == 2
    print(f"Position: {two_notes % Position() % float()}")
    assert two_notes % Position() == 0.0 # NoteValue
    print(f"Position: {two_notes[0] % Position() % float()}")
    assert two_notes[0] % Position() == 0.0 # NoteValue
    print(f"Position: {two_notes[1] % Position() % float()}")
    assert two_notes[1] % Position() == 0.25 # NoteValue

# test_rrshift_clip()


def test_playlists():

    two_notes: Clip = Note() * 2
    playlist = playlist_position_beats( two_notes.getPlaylist() )
    midi_pitch_1 = playlist[0]["midi_message"]["data_byte_1"]   # Note 1 On     [0]
    midi_pitch_2 = playlist[3]["midi_message"]["data_byte_1"]   # Note 2 Off    [3]
    assert midi_pitch_1 == midi_pitch_2

    assert two_notes[0] % Pitch() == two_notes[1] % Pitch()     # Both are 60
    two_notes << Nth(1)**Sharp()    # Only the first note is sharpened
    assert two_notes[0] % Pitch() != two_notes[1] % Pitch() # Checked in isolation!
    playlist = playlist_position_beats( two_notes.getPlaylist() )
    midi_pitch_1 = playlist[0]["midi_message"]["data_byte_1"]
    midi_pitch_2 = playlist[3]["midi_message"]["data_byte_1"]
    print(f"First Pitch: {midi_pitch_1}")
    print(f"Second Pitch: {midi_pitch_2}")
    # assert midi_pitch_1 == midi_pitch_2    # Because both notes are in the same Measure, the sharp propagates (61)
    assert midi_pitch_1 != midi_pitch_2    # Abandoned the sharp propagation on same Measure (61)

    two_notes << Reverse()
    assert two_notes[0] % Pitch() != two_notes[1] % Pitch()
    playlist = playlist_position_beats( two_notes.getPlaylist() )
    midi_pitch_1 = playlist[0]["midi_message"]["data_byte_1"]
    midi_pitch_2 = playlist[3]["midi_message"]["data_byte_1"]
    assert midi_pitch_1 != midi_pitch_2

# test_playlists()


def test_add_clip():

    two_notes: Clip = Note() * 2
    four_notes: Clip = Note() * 4

    assert two_notes + two_notes << Stack() == four_notes
    assert two_notes != four_notes

    three_notes: Clip = Note() * 3
    three_notes_2 = two_notes + Note() << Stack()   # two_notes is NOT changed and thus remains of size 2
    assert three_notes == three_notes_2
    assert two_notes != three_notes_2               # two_notes remains unchanged, size 2!

    assert two_notes[0] % Octave() == 4
    two_notes -= Octave()
    assert two_notes[0] % Octave() == 3
    two_notes += Octave()
    assert two_notes[0] % Octave() == 4

    assert two_notes % Net(Duration()) == Beats(2)
    assert (two_notes + two_notes) % Net(Duration()) == Beats(2)
    four_measures: Clip = two_notes * 4
    assert four_measures % Net(Duration()) == Beats(3 * 4 + 2)
    assert (four_measures + four_measures) % Net(Duration()) == Beats(3 * 4 + 2)

# test_add_clip()


def test_sub_clip():

    four_notes: Clip = Note() * 4
    single_note: Element = four_notes[0]
    notes_to_remove: Clip = four_notes @ Select(Nth(1, 3))
    remaining_notes: Clip = four_notes @ Filter(Nth(2, 4))

    assert notes_to_remove.len_unmasked() < four_notes.len_unmasked()
    assert notes_to_remove.len_unmasked() == remaining_notes.len_unmasked()

    assert (four_notes - single_note).len_unmasked() == four_notes.len_unmasked() - 1
    assert (four_notes - notes_to_remove).len_unmasked() == four_notes.len_unmasked() - 2
    assert four_notes - notes_to_remove == remaining_notes

    whole_note = Note(1/1) * 1
    assert whole_note.len() == 1
    whole_note -= Locus("B1")
    # whole_note >> Plot()
    assert whole_note.len() == 2

# test_sub_clip()


def test_mul_clip():

    eight_notes = Note(1/8) * 8
    assert eight_notes.len_unmasked() == 8
    assert eight_notes[0] == Position(0)
    assert eight_notes % Duration() == 1.0  # 1 Measures

    eight_notes = Note(1/8, Position(1/8)) * 8
    assert eight_notes.len_unmasked() == 8
    print(f"eight_notes[0] % Position(): {eight_notes[0] % Position() % float()}")
    assert eight_notes[0] == Position(1/8)
    print(f"eight_notes % Length(): {eight_notes % Length() % float()}")
    assert eight_notes % Net(Finish()) == 1.0 + 1/8    # Duration in Measures

    two_notes: Clip = Note() * 2
    four_notes: Clip = Note() * 4

    # Checks if it's a mask
    # assert not two_notes % bool()
    # assert not four_notes % bool()
    assert two_notes * 2 << Stack() == four_notes
    assert two_notes != four_notes

    two_notes << Name("Two Notes")
    eight_notes: Clip = two_notes * 4
    print(f"Len: {eight_notes.len_unmasked()}")
    assert eight_notes.len_unmasked() == 8

    eight_notes_1: Clip = two_notes * 4
    assert eight_notes_1.len_unmasked() == 8
    first_note = eight_notes_1[0]
    third_note = eight_notes_1[2]
    fifth_note = eight_notes_1[4]
    # For Position MEasure shall be used instead of Measures
    first_note % Measure() % Fraction() >> Print()
    assert first_note % Measure() == 0.0   # in measures
    third_note % Measure() % Fraction() >> Print()
    assert third_note % Measure() == 1.0   # in measures
    fifth_note % Measure() % Fraction() >> Print()
    assert fifth_note % Measure() == 2.0   # in measures
    
    eight_notes_2 = four_notes * 2
    assert eight_notes_2.len_unmasked() == 8
    first_note = eight_notes_2[0]
    third_note = eight_notes_2[2]
    fifth_note = eight_notes_2[4]
    # For Position MEasure shall be used instead of Measures
    first_note % Measure() % Fraction() >> Print()
    assert first_note % Measure() == 0.0   # in measures
    third_note % Position() % Measures() % Fraction() >> Print()
    assert third_note % Position() % Measures() == 0.5   # in measures
    fifth_note % Measure() % Fraction() >> Print()
    assert fifth_note % Measure() == 1.0   # in measures

    assert eight_notes_1 != eight_notes_2

    assert two_notes % Net(Duration()) == Beats(2)
    assert two_notes * 2 % Net(Duration()) == Beats(6)
    settings << Quantization(1/2)   # Sets a Step as 2 Beats
    assert two_notes * Step(3) % Net(Duration()) == Measures(2) + Beats(2)
    print(f"Duration_/: {two_notes / Step(3) % Net(Duration()) % Beats() % float()}")
    assert two_notes / Step(3) % Net(Duration()) == Beats(6)
    settings << Quantization(1/16)   # 1/4 Beats again

    assert (two_notes * two_notes).len_unmasked() == 4
    assert two_notes * two_notes % Net(Duration()) == Measures(1.5) # Measures

    print("------")
    six_notes = 6 * Note()
    print(f"Length: {six_notes % Length() % float()}")
    assert six_notes % Net(Duration()) == Measures(1.5)  # Measures
    # six_notes << Length(six_notes, 1.0)
    # print(f"Length: {six_notes % Length() % float()}")
    # assert six_notes.__mod__(od.Pipe( Length() )) == 1.0  # Measures

    single_note = Note() * 1
    two_notes = single_note * single_note
    assert two_notes[0] % Position() == 0.0
    assert two_notes[1] % Position() == 1.0

    timed_rest = Rest(NoteValue(1/16 * (3*4 + 2)))  # 7/8 = 0.875
    # Step and NOT Steps is the one that set the Position
    timed_clip = Note(Step(3*4 + 2)) + Rest()       # Step(14) = 0.875 = 7/8

    assert type(timed_clip[0]) == type(Rest())
    assert type(timed_clip[1]) == type(Note())
    
    timed_clip *= 3

    assert type(timed_clip[0]) == type(Rest())
    assert type(timed_clip[1]) == type(Note())
    assert type(timed_clip[2]) == type(Rest())
    assert type(timed_clip[3]) == type(Note())
    assert type(timed_clip[4]) == type(Rest())
    assert type(timed_clip[5]) == type(Note())

    timed_rest_clip = timed_rest * timed_clip   # 7/8 + 0/1 + 7/8
                                                # Rest
                                                #       Rest
                                                #             Note
                                                # Rest + Rest + Note

    assert timed_rest_clip.len_unmasked() == 1 + 2*3
    assert type(timed_rest_clip[0]) == type(Rest())
    assert timed_rest_clip[0] % Position() == 0/1
    assert type(timed_rest_clip[1]) == type(Rest())
    assert timed_rest_clip[1] % Position() == 7/8
    assert type(timed_rest_clip[2]) == type(Note())
    assert timed_rest_clip[2] % Position() == 7/8 * 2

# test_mul_clip()


def test_mul_frame():
    chord_notes = Clip("n::A, :|:C, :|:E")
    assert chord_notes % Duration() == Beats(1)
    chord_notes *= All()**4
    # chord_notes >> Plot()
    assert chord_notes % Duration() == Beats(4)

# test_mul_frame()


def test_div_int():
    beat_notes = Note(Steps(1)) * 4
    assert beat_notes % Duration() == Beats(1)
    assert beat_notes / 4 % Duration() == Beats(4)

# test_mul_float()


def test_mul_element():
    four_notes = Note(1/8) * 2
    four_notes[-1] *= Note(Dotted(1/4)) * 2
    # four_notes >> Plot()
    assert four_notes.net_duration() == Measures(1)
    # Single line
    four_notes_single_line = (Note(1/8) * 2)[-1] * (Note(Dotted(1/4)) * 2)
    assert four_notes_single_line.net_duration() == Measures(1)

# test_mul_element()


def test_mul_section():
    first_clip = Note() * 1 << Measures(1)
    second_clip = ~first_clip
    first_section = Section([first_clip])
    second_section = ~first_section
    stacked_section = first_section * second_clip
    assert stacked_section % Length() == Beats(4) * 2
    stacked_part = first_section * second_section
    assert stacked_part % Length() == Beats(4) * 2
    third_clip = ~first_clip << TimeSignature(6) << Measures(1)
    assert first_section % Length() == Beats(4)
    assert third_clip % Length() == Beats(6)
    stacked_section = first_section * third_clip
    print(f"stacked_section % Length(): {stacked_section % Length() % Fraction()}")
    # stacked_section >> Plot()
    assert stacked_section % Length() == Beats(4) + Beats(6)
    stacked_section *= second_clip
    print(f"stacked_section % Length(): {stacked_section % Length() % Fraction()}")
    # stacked_section >> Plot()
    assert stacked_section % int() == 3
    assert stacked_section[0] == Position(0)
    assert stacked_section[1] == Position(0) + Beats(4)
    assert stacked_section[2] == Position(0) + Beats(4) + Beats(6)
    assert stacked_section % Length() == Beats(4) + Beats(6) + Beats(4)

# test_mul_section()


def test_element_stacking():

    settings << Quantization(1/16)   # 1/4 Beats again

    two_notes: Clip = Note() * 2
    assert two_notes[-1] == Beat(1)

    two_notes << 1/8    # Stacking is NOT included!
    assert two_notes[-1] == Beat(1)
    two_notes << Stack()
    assert two_notes[-1] == Step(2) # 2 Steps == 1/2 Beats

    single_note: Note = Note(Measure(1))
    print(f"Position: {single_note % Position() % Fraction()}")
    assert single_note % Position() == Beats(4)
    four_notes: Clip = single_note * 4
    print(f"Position: {four_notes[0] % Position() % Fraction()}")
    assert four_notes[0] % Position() == Beats(4)

# test_element_stacking()


def test_lshift_clip():

    base_line: Clip = Note(dotted_eight) / Measure(4)
    print(f"Finish: {base_line % Net(Finish()) % float()}")
    assert base_line % Net(Finish()) == Measures(3 + 1/8+1/16)
    base_line += Step(1)
    print(f"Finish: {base_line % Net(Finish()) % float()}")
    assert base_line % Net(Finish()) == Measures(3 + 1/8+1/16) + Step(1)
    base_line -= Step(1)
    print(f"Finish: {base_line % Net(Finish()) % float()}")
    assert base_line % Net(Finish()) == Measures(3 + 1/8+1/16)
    base_line << 1/16
    print(f"Finish: {base_line % Net(Finish()) % float()}")
    assert base_line % Net(Finish()) == Measures(3 + 1/16)

    two_measures: Clip = Note() * 8
    two_measures << All()**Beat(0)
    assert two_measures.len_unmasked() == 8
    one_measure: Clip = two_measures << Select(Bellow(Measure(1)))
    assert one_measure.len_unmasked() == 4

    assert two_measures[0]._pitch.get_absolute_pitch() == 60
    # two_measures << Pipe(Key(30))
    two_measures << Octave(30 // 12 - 1) << Key(30 % 12)
    print(f"two_measures[0]._pitch.get_absolute_pitch(): {two_measures[0]._pitch.get_absolute_pitch()}")
    assert two_measures[0]._pitch.get_absolute_pitch() == 30
    # two_measures << Pipe(Key(60))
    two_measures << Octave(60 // 12 - 1) << Key(60 % 12)
    assert two_measures[0]._pitch.get_absolute_pitch() == 60


    eight_notes = Note() * 8

    filtered_notes = eight_notes << Select(Measure(1))

    assert filtered_notes.len_unmasked() == 4
    assert filtered_notes[At(0)] % Position() == 1.0
    assert filtered_notes[At(1)] % Position() == 1.25
    assert filtered_notes[At(2)] % Position() == 1.50
    assert filtered_notes[At(3)] % Position() == 1.75

    filtered_notes << Measure(0)

    assert filtered_notes.len_unmasked() == 4
    assert filtered_notes[At(0)] % Position() == 0.0
    assert filtered_notes[At(1)] % Position() == 0.25
    assert filtered_notes[At(2)] % Position() == 0.50
    assert filtered_notes[At(3)] % Position() == 0.75


    two_rests = Rest() * 2
    assert two_rests[0] % OperandType() == Rest()
    assert two_rests[0] % OperandType() != Note()
    two_rests << Note()
    assert two_rests[0] % OperandType() != Rest()
    assert two_rests[0] % OperandType() == Note()

# test_lshift_clip()



def test_clip_filter():

    four_notes: Clip = Note() * 4
    assert four_notes.len_unmasked() == 4
    single_note: Clip = four_notes << Select(Beat(2))
    assert single_note.len_unmasked() == 1

    eight_notes: Clip = Note() * 8
    assert eight_notes.len_unmasked() == 8
    single_note: Clip = eight_notes << Select(Beat(2))
    assert single_note.len_unmasked() == 2

    original_note: Clip = Note() * 1
    assert original_note.len_unmasked() == 1
    selected_note: Clip = original_note << Select(Nth(1))
    assert selected_note.len_unmasked() == 1
    selected_note += Note()
    assert selected_note.len_unmasked() == 2
    # Needs to be replicated upwards!
    # assert original_note.len_unmasked() == 2

    # Stacks to make Elements (Notes) different
    selected_note << Stack()
    second_note: Note = selected_note[1]
    selected_note -= second_note
    # Shall remove just one Element and become size 1, remove by id and not by data
    assert selected_note.len_unmasked() == 1
    # Needs to be replicated upwards!
    assert original_note.len_unmasked() == 1

    original_note: Clip = Note() * 1
    assert original_note.len_unmasked() == 1
    selected_note: Clip = original_note << Select(Nth(1))
    assert selected_note.len_unmasked() == 1
    selected_note[Last()] *= 2   # Here "/" results in one added element
    assert selected_note.len_unmasked() == 2
    # Needs to be replicated upwards!
    # assert original_note.len_unmasked() == 2

# test_clip_filter()


def test_clip_fitting():

    long_notes: Clip = Note(2/1) * Note(2.5)    # Last note equal to 2.0 + 2.5 Measures !!!
    assert long_notes.len() == 2
    assert long_notes % Net(Duration()) == 2.0 + 2.5    # For Non Stacking Length, the 0.5 Measures is included

    print(f"long_notes % Length() % Measures() % float() {long_notes % Length() % Measures() % float()}")
    assert long_notes % Length() == Measures(2.0 + 2.0 + 1.0)
    long_notes[0] << Duration(1/1)
    assert long_notes[0] % Duration() == 1/1
    assert long_notes[1] % Duration() == 2.5
    long_notes << Fit()
    assert long_notes.len() == 2
    assert long_notes % Net(Duration()) == 2.0 + 2.5
    assert long_notes[0] % Duration() == 1/1
    assert long_notes[1] % Duration() == 3.5

    two_elements = Clip() + Note() + Rest()
    assert isinstance(two_elements[0], Note)
    assert isinstance(two_elements[1], Rest)
    two_elements_copy = two_elements.copy()
    assert isinstance(two_elements_copy[0], Note)
    assert isinstance(two_elements_copy[1], Rest)
    assert two_elements_copy[0] % Duration() == 1/4
    two_elements_copy << Fit()
    assert isinstance(two_elements_copy[0], Note)
    assert isinstance(two_elements_copy[1], Rest)
    # two_elements_copy >> Plot()
    assert two_elements_copy[0] % Duration() == 1/4

# test_clip_fitting()


def test_clip_map():

    four_notes: Clip = Note() * 4
    four_notes += All()**Beat(1)    # Changes Position
    assert four_notes[0] % Beat() == 1
    assert four_notes[0] % Position() == Beats(1)
    assert four_notes[0] % Beats() == 1
    assert four_notes[1] % Beat() == 2
    assert four_notes[1] % Position() == Beats(2)
    assert four_notes[2] % Beat() == 3
    assert four_notes[2] % Position() == Beats(3)
    assert four_notes[3] % Beat() == 0
    assert four_notes[3] % Position() == Beats(4)


def test_clip_selectors():

    four_notes: Clip = Note() * 4
    four_notes += Beat(1)
    assert four_notes[0] % Beat() == 1
    assert four_notes[2] % Beat() == 3    # Middle uses nth, so, 2 means the 3rd element
    assert four_notes[-1] % Beat() == 0
    assert four_notes[-1] % Position() == Beats(4)

    # Test for bad input
    empty_clip: Clip = Clip()
    if empty_clip.len() >= 2:
        assert empty_clip[0] == Null()
        assert empty_clip[2] == Null()
        assert empty_clip[-1] == Null()

# test_clip_selectors()


def test_foreach_parameter():
    clip_1 = Note(1/8) * 8
    clip_2 = Note(1/4) * 8
    assert clip_2 == Duration(1 * 2 * 16)
    clip_2 << Foreach(clip_1 % [Locus()])
    assert clip_2 == Duration(1 * 1 * 16)

# test_foreach_parameter()


def test_set_list():
    clip_1 = Note(1/8) * 8
    clip_2 = Note(1/4) * 8
    assert clip_2 == Duration(1 * 2 * 16)
    clip_2 << clip_1 % [Locus()]
    assert clip_2 == Duration(1 * 1 * 16)

    four_notes = Note() * 4
    degrees = [Degree()] * 10
    setting_degrees = Modulo() % degrees
    four_notes_pitched = ~four_notes << Equal(Measure(0))**setting_degrees
    assert four_notes_pitched != four_notes

# test_set_list()


def test_set_item():
    single_note = Note()
    single_clip = single_note * 1
    assert single_clip._items[0] is not single_note
    single_clip[-1] = single_note   # Should make a copy too
    assert single_clip._items[0] is not single_note

# test_set_item()


def test_position_shift():

    # Integers set the Pitch
    chords: Clip = Chord() * 4 << Foreach([1, 5, 6, 4])

    assert chords % Position() == 0.0
    print(f"Position first [0]: {chords[0] % Position() % float()}")
    # To set ALL Chords into the SAME position, Steps need to be wrapped with Position
    All()**Position(Steps(3)) >> chords   # Step and NOT Steps is what changes Position
    print(f"Position first [0]: {chords[0] % Position() % float()}")
    assert chords % Position() == 0.0   # Clip has no Position on its own

    # To set ALL Chords into the SAME position, Steps need to be wrapped with Position
    All()**Position(Steps(-3)) >> chords # SETS, doesn't Move!! # All Element positions set at Step -3 (Measure -1)
    print(f"Position first [0]: {chords[0] % Position() % float()}")
    assert chords[0] % Position() == Steps(-3)
    fifth_measure_chords = chords.copy()
    # To set ALL Chords into the SAME position, Measures need to be wrapped with Position
    All()**Position(Measures(4)) >> fifth_measure_chords # SETS, doesn't Move, all at Position 4 measure !!
    print(f"Chords Position: {chords % Position() % float()}")
    assert chords % Position() == 0.0   # Clip has no Position on its own
    # chords has ALL notes at negative Measure, so, Length ends up being 0.0 !!
    print(f"Chords Length: {chords % Length() % float()}")
    assert chords % Length() == Measures(1.0) # Length is the rounded finish length, above 0 in this case
    print(f"Fifth Length: {fifth_measure_chords % Length() % float()}")
    print(f"Duration: {fifth_measure_chords % Duration() % float()}")
    assert fifth_measure_chords % Position() == 0.0 # Clip has no Position on its own
    assert fifth_measure_chords % Length() == 5.0   # NoteValue, all Elements became at the same position, 1.0 length each one
    assert fifth_measure_chords % Net(Duration()) == 1.0 # All Elements became at the same position, 1.0 length each one, so, Duration is 1.0 NoteValue

    # __add__ is clip position agnostic!
    aggregated_chords: Clip = chords + fifth_measure_chords
    print(f"Length: {aggregated_chords % Length() % float()}")
    print(f"Length ADD: {(Steps(3) + Measures(4) + Measures(1)) % Length() % float()}")
    print(f"Duration: {aggregated_chords % Duration() % float()}")
    assert aggregated_chords % Length() == 5.0  # NoteValue
    assert aggregated_chords % Net(Duration()) == Steps(3) + Measures(4) + Measures(1)   # 5.1875

# test_position_shift()


def test_clip_duration():

    four_notes_1: Clip = Note() * 4 << NoteValue(1/8)
    four_notes_2: Clip = Note() * 4

    Beat(2) >> four_notes_1 # SETS common Position!!
    assert four_notes_1 % Position() == Beat(0)    # Clip has no Position on its own
    Beat(-2) >> four_notes_1 # SETS common Position (NEGATIVE)!!
    assert four_notes_1 % Position() == Beat(0)    # Always is 0!

    print(four_notes_2[0] % Beat() % int())
    assert four_notes_2[0] % Beat() == 0

    eight_notes = four_notes_1 * four_notes_2  # * Moves four_notes_2 to the next Measure (THAT IS 0)
    print(eight_notes[0] % Position() % Beats() % int())
    assert eight_notes[0] % Position() == Beats(-2)
    print(eight_notes[4] % Position() % Beats() % int())
    assert eight_notes[4] % Position() == Beats(0)  # four_notes_1 is at Measure -1

    print(four_notes_2[0] % Beat() % int())
    assert four_notes_2[0] % Beat() == 0

    print(f"Duration_0: {four_notes_1 % Net(Duration()) % float()}")
    assert four_notes_1.len() == 4    # Total of 4 notes
    # Measures has to be wrapped with Position because by itself set the Duration!
    assert All()**Position(Measures(1)) >> four_notes_1 == Beats(4)  # Operator >> is a pass trough operator, sets all notes Position
    # All Notes are now at position Measure 1
    print(f"Duration_1: {four_notes_1 % Net(Duration()) % float()}")
    assert four_notes_1.len() == 4    # Total of 4 notes
    assert four_notes_1.net_duration() == Beats(1/2)    # All Elements became at the same position, NoteValue(1/8) length each one
    print(f"Net Finish: {four_notes_1 % Net(Finish()) % float()}")
    assert four_notes_1 % Net(Finish()) == Measures(1) + Beats(1/2)    # All Elements became at the same position, NoteValue(1/8) length each one

    single_beat_note = Clip() + Note(Beats(1))
    print(f"single_beat_note Length: {single_beat_note % Length() % float()}")
    assert single_beat_note % Length() == 1.0   # NoteValue

    two_notes = Note() * 2
    assert two_notes[1] % Duration() == 1/4
    two_notes << First()**LinkedDuration(Dotted(1/4))
    print(f"two_notes[1] % Duration(): {two_notes[1] % Duration() % float()}")
    assert two_notes[1] % Duration() == 1/8

    two_notes = Note() * 2
    assert two_notes[1] % Duration() == 1/4
    two_notes << Last()**LeftLinkedDuration(Dotted(1/4))
    print(f"two_notes[1] % Duration(): {two_notes[0] % Duration() % float()}")
    assert two_notes[0] % Duration() == 1/8

    # For a different Clip TimeSignature
    clip_6_8 = Clip(TimeSignature(6, 8), ":1/8, :1/16")
    assert clip_6_8[0] == Beats(1)
    assert clip_6_8[1] == Beats(1/2)

# test_clip_duration()


def test_clip_operations():

    straight_clip: Clip = Note(Semitone(0)) * 4 + Iterate()**Semitone() \
        << Foreach([eight, quarter, dotted_quarter, dotted_eight]) \
        << Stack() << Name("Straight")
    reversed_clip: Clip = Note(Semitone(3)) * 4 - Iterate()**Semitone() \
        << Foreach([dotted_eight, dotted_quarter, quarter, eight]) \
        << Stack() << Name("Reversed")
    # straight_clip >> Plot(block=False)
    # reversed_clip >> Plot()

    # 1/8 + 1/4 + 1/4 * 3/2 + 1/8 * 3/2 = 15/16 NoteValue = 4 * 15/16 = 15/4 = 3.75 Beats
    # 1/8 * 3/2 + 1/4 * 3/2 + 1/4 + 1/8 = 15/16 NoteValue = 4 * 15/16 = 15/4 = 3.75 Beats
    duration: float = 0.9375    # 15/16 Note

    # Starts at Position 0.0, so length == net_duration
    clip_duration: Duration = straight_clip % Net(Duration())
    print(clip_duration % float())
    assert clip_duration == duration

    # Starts at Position 0.0, so length == net_duration
    straight_net_length: Length = Length( straight_clip % Net(Duration()) )
    type(straight_net_length) >> Print()
    assert type(straight_net_length) == Length
    
    straight_serialization: dict = straight_net_length.getSerialization()
    straight_serialization % Data("float") >> Print()   # 3.75 Beats
    assert straight_serialization % Data("float") == 3.75

    # Starts at Position 0.0, so length == net_duration
    reversed_net_length: Length = Length( reversed_clip % Net(Duration()) )
    type(reversed_net_length) >> Print()
    assert type(reversed_net_length) == Length
    
    reversed_serialization: dict = reversed_net_length.getSerialization()
    reversed_serialization % Data("float") >> Print()   # 3.75 Beats
    assert reversed_serialization % Data("float") == 3.75

    assert straight_clip != reversed_clip
    # reversed_clip >> Plot(block=False)
    # straight_clip >> Reverse() >> Plot()
    assert ~straight_clip << Reverse() == reversed_clip


    three_notes = Note(1/4) + Note(1/2) + Note(1/2) << Stack()
    three_notes += Measure(1)

    # NOT at Position 0.0, so length != net_duration
    three_notes_net_length: Length = Length( three_notes.net_finish() - three_notes.net_start() )
    assert three_notes_net_length == 1.25   # NoteValue
    assert three_notes[0] % Position() == 1.0

    three_notes << Reverse()
    reversed_notes_net_length: Length = Length( three_notes.net_finish() - three_notes.net_start() )
    assert reversed_notes_net_length == 1.25    # NoteValue
    print(three_notes[0] % Position() % float())

# test_clip_operations()


def test_flip_operation():

    four_notes: Clip = Note() * 4
    four_notes << Iterate(0, 2)**Key()

    actual_pitch: int = 60
    for single_note in four_notes:
        single_note._pitch.get_absolute_pitch() >> Print()
        assert single_note._pitch.get_absolute_pitch() == actual_pitch
        actual_pitch += 2
    
    four_notes << Mirror(False)

    print("------")
    for single_note in four_notes:
        actual_pitch -= 2
        single_note._pitch.get_absolute_pitch() >> Print()
        assert single_note._pitch.get_absolute_pitch() == actual_pitch

# test_flip_operation()


def test_clip_content():

    clip_elements: Clip = Note() * 4

    for item in clip_elements:
        assert isinstance(item, Element)

    clip_items: Clip = Clip([Note(), Channel(1), Velocity(100), Rest()])
    assert clip_items.len() == 0    # All elements shall be of Element type
    for item in clip_items:
        assert isinstance(item, Element)

    clip_items = clip_items + Channel() + Velocity() + Chord()  # Only Elements are added, in this case Clock
    assert clip_items.len() == 1
    for item in clip_items:
        assert isinstance(item, Element)


def test_clip_set():
    non_empty_clip = Note() * 4
    assert non_empty_clip.len() == 4
    empty_clip = ~non_empty_clip << []
    assert empty_clip.len() == 0

# test_clip_set()


def test_part_operations():

    clip_1: Clip = Clip([ControlChange()])
    clip_2: Clip = Clip([Note()])

    section_1: Section = Section([clip_1, clip_2])
    section_2: Section = Section([clip_2, clip_1])

    # section_1 >> Plot()
    assert section_1.len() == 2
    assert section_2.len() == 2

    assert (section_1 + clip_2).len() == 3
    assert (section_1 - section_1[1]).len() == 1
    assert (section_1 + section_2).len() == 2 # Becomes a Part!

    # Becomes a Part of two Clips due to * operator
    assert (section_1 * clip_2).len() == 3
    section_1 *= clip_2
    assert section_1.len() == 3

# test_part_operations()


def test_clip_length():

    two_notes = Note() * 2
    assert two_notes % Net(Duration()) == Beats(2)
    two_notes << Length(1/4)    # Imposed Length in NoteValue
    assert two_notes % Length() == Beats(4)
    assert two_notes % Length() % Beats() % int() == 4

    assert two_notes * 2 % Length() == Beats(4) * 2
    assert two_notes * two_notes % Length() == Beats(4) * 2
    assert two_notes * 3 % Length() == Beats(4) * 3
    assert two_notes * two_notes * two_notes % Length() == Beats(4) * 3

    long_note = Note(2.5) * 1
    assert long_note % Duration() == 2.5
    print(f"long_note % Length(): {long_note % Length() % float()}")
    # long_note * 2 >> Plot()
    assert long_note % Length() == Measures(3)
    print(f"long_note * 2 % Length(): {long_note * 2 % Length() % float()}")
    assert long_note * 2 % Length() == Measures(5)

# test_clip_length()


def test_crop_clip():
    big_note = Note(2/1) * 1
    assert big_note.gross_length() == Measures(2)
    big_note *= Locus("1M", "2b")
    # big_note >> Plot()
    assert big_note.gross_length() == Measures(2)
    assert big_note.net_duration() == Beats(2)
    big_note /= Locus("1M", "1b")
    assert big_note.gross_length() == Measures(1)
    assert big_note.net_duration() == Beats(1)

# test_crop_clip()


def test_part_position():

    note_clip_120 = Note() * 1
    note_clip_60 = note_clip_120 * 1 * Fraction(2.0)  # Twice the duration

    part_120 = Section([note_clip_120]) << Measures(2)
    part_60 = Section([note_clip_60])

    assert part_120 % Position() != part_60 % Position()
    part_60 << Measures(2)
    assert part_120 % Position() == part_60 % Position()
    print(f"Part Duration: {part_120 % Duration() % Fraction()}")
    assert part_120 % Net(Duration()) == 1/4
    assert part_120 % Net(Duration()) == part_60 % Net(Duration()) * 1/2

# test_part_position()


def test_pitch_shifting():

    two_notes: Clip = Note() * 2
    
    # Asserts if it's in transpose mode, by default it is
    print(f"transpose bool True = {two_notes[0] % Pitch() % bool()}")
    assert two_notes[0] % Pitch() % bool()


# test_pitch_shifting()


def test_split_note():

    note_clip: Clip = Note(1/1) * 1
    assert note_clip.len() == 1

    # NoteValue split
    assert (note_clip // NoteValue(1/4)).len() == 4

    # Frame split
    assert (note_clip // NoteValue(1/4) // All()**NoteValue(1/8)).len() == 8

    # Steps split
    steps_16 = Note(Steps(1)) * 16
    steps_16 //= AboveOrEqual(Step(12))**Steps(1/2)
    assert steps_16.len() == 16 + 4

# test_split_note()


def test_process_mask():
    # It splits by 4 elements (notes)
    native_clip: Clip = Note(1/1) // 4 << All()**Position(0)
    copy_clip: Clip = ~native_clip << Stack()
    assert copy_clip != native_clip
    masked_native_clip: Clip = native_clip.select(All())
    assert not masked_native_clip.is_masked()   # Because all were selected
    assert not native_clip.is_masked()
    # masked_native_clip is native_clip
    assert masked_native_clip is native_clip
    # A >> from a Mask shall also result in a copy!
    same_mask: Clip = ~masked_native_clip << Stack()
    assert masked_native_clip is native_clip
    assert same_mask is not native_clip
    # Now by using the mask the native_copy was stacked changed
    assert same_mask == copy_clip
    
    long_clip: Clip = Note() * 16
    print(f"long_clip.len: {long_clip.len_unmasked()}")
    assert long_clip.len_unmasked() == 16
    # long_mask is still long_clip
    long_mask: Clip = long_clip.select(Last())
    print(f"long_mask.len_unmasked: {long_mask.len_unmasked()}")
    assert long_mask.len_unmasked() == 1

# test_process_mask()


def test_checksum():
    four_notes = Note() * 4
    assert four_notes.checksum() != 0

    part_notes = Section([four_notes])
    assert part_notes.checksum() != 0
    assert part_notes.checksum() == four_notes.checksum()

    song_notes = Part([part_notes])
    assert song_notes.checksum() != 0
    assert song_notes.checksum() == part_notes.checksum()


def test_mul_list():
    
    settings << None
    
    long_clip = Note(Velocity(100)) * 4 * 8 # 4 * 8 = 32
    assert long_clip.len() == 4 * 8
    long_clip -= Iterate()**Velocity()
    assert long_clip[32 - 1] % Velocity() == 100 - 32 + 1
    assert long_clip[2*4 - 1] % Velocity() == 100 - 2*4 + 1

    long_clip << Name("Long Clip")
    # long_clip >> Plot(block=False)
    new_clip = long_clip * [1, 0]   # Picks by Measure, where 0 is the first Measure
    new_clip << Name("New Clip")
    # new_clip >> Plot()
    assert new_clip.len() == 4 * 2
    print(f'new_clip[4 - 1] % Velocity(): {new_clip[4 - 1] % Velocity() % int()}')
    print(f'new_clip[8 - 1] % Velocity(): {new_clip[8 - 1] % Velocity() % int()}')
    assert new_clip[4 - 1] % Velocity() % int() == 100 - 8 + 1
    assert new_clip[8 - 1] % Velocity() % int() == 100 - 4 + 1

    same_as_long_clip = long_clip.select(Beat(3))
    assert same_as_long_clip.len_unmasked() == 1 * 8
    new_clip = same_as_long_clip * [1, 0]   # Picks by Measure, where 0 is the first Measure
    print(f'new_clip % At(0) % Velocity(): {new_clip[At(0)] % Velocity() % int()}')
    print(f'new_clip % At(1) % Velocity(): {new_clip[At(1)] % Velocity() % int()}')
    assert new_clip[At(0)] % Velocity() % int() == 100 - 8 + 1
    assert new_clip[At(1)] % Velocity() % int() == 100 - 4 + 1
    same_as_new_clip = new_clip.unmask()
    assert same_as_new_clip.len_unmasked() == 4 * 2

# test_mul_list()


def test_floordiv_clip():
    just_notes = Note() * 2
    just_rests = Rest() * 2
    
    assert just_notes != just_rests
    assert just_notes[0] == Note()
    assert just_rests[0] == Rest()

    just_rests /= just_notes

    # just_rests >> Plot()
    assert just_rests == Rest() * 2 * Note() * Note()

    clip1 = Note() * 4
    clip2 = clip1 * 2 << Key("E")
    clip3 = clip1 * 3 << Key("G")

    assert clip1 + clip2 * clip3 == clip1 // clip2 * clip3
    assert clip2 + clip1 * clip3 != clip2 // clip1 * clip3

# test_floordiv_clip()


def test_element_split():

    single_note = Note(1/1) * 1
    assert single_note.len() == 1
    assert single_note[0] % Duration() == 1/1
    single_note //= Position(1/2)
    # single_note >> Plot()
    assert single_note.len() == 2
    assert single_note[0] % Duration() == 1/2
    assert single_note[1] % Position() == 1/2
    single_note[0] //= Position(1/4)
    # single_note >> Plot()
    assert single_note.len() == 3
    assert single_note[0] % Duration() == 1/4
    assert single_note[1] % Position() == 1/4
    assert single_note[2] % Duration() == 1/2
    single_note[2] //= Duration(1/8)
    # single_note >> Plot()
    assert single_note.len() == 4
    single_note[3] //= NoteValue(1/8)
    # single_note >> Plot()
    assert single_note.len() == 6
    assert single_note[5] % Duration() == 1/8

    single_note //= 0   # Remove all splits
    # single_note >> Plot()
    assert single_note.len() == 1
    assert single_note[0] % Duration() == 1/1

    sixteenth_notes = Note(1/1) // 16
    assert sixteenth_notes.len() == 16
    assert sixteenth_notes % Duration() == 1.0
    assert sixteenth_notes[15] % Duration() == 1/16
    assert sixteenth_notes[15] % Position() == 1.0 - 1/16


def test_chord_smooth():
    
    settings << None
    
    chords_G_C = Clip("c::G, c::C")

    assert chords_G_C[1] == Inversion(0)
    chords_G_C << Smooth(4)
    assert chords_G_C[1] == Inversion(2)

    chords_F_C = Clip("c::F, c::C")

    assert chords_F_C[1] == Inversion(0)
    chords_F_C << Smooth(4)
    assert chords_F_C[1] == Inversion(1)

# test_chord_smooth()


def test_match_time_signature():
    three_quarters = Note() * 3
    stretched_triplets = Note(1/3) * 3
    assert three_quarters != stretched_triplets # Both have a Time Signature of 4/4

    time_signature_3_4 = Note() * 4
    assert time_signature_3_4 % Duration() == Beats(4)
    time_signature_3_4 <<= TimeSignature(3) # Only Clips have TimeSignature
    assert time_signature_3_4 % Duration() == Beats(4)
    assert time_signature_3_4 % Equal(Measure(0)) % list() == three_quarters % list()
    time_signature_3_4 << three_quarters % TimeSignature()
    # time_signature_3_4 >> Plot()
    assert time_signature_3_4 % Equal(Measure(0)) == stretched_triplets # Implicit resize (To avoid out of measure results)

# test_match_time_signature()


def test_clip_masking():
    all_chords = Chord(1/4) * 2
    assert all_chords.len_unmasked() > 0
    even_chords = all_chords << Mask(Even())
    assert even_chords.len_unmasked() > 0

# test_clip_masking()


def test_empty_clips():
    empty_clip = Clip()
    empty_clip >> Save("resources/diverse/empty_saved.json")
    empty_clip >> Export("resources/diverse/empty_exported.json")
    empty_clip >> Render("resources/diverse/empty_rendered.mid")


def test_clip_line():
    
    # Resets the defaults
    settings << None

    three_stem = Line("::C, :|:E, :|:G")
    stem_chord = Clip(three_stem)
    assert stem_chord % int() == 3
    for single_note in stem_chord:
        assert single_note % Beats() == 1.0
        assert single_note % Step() == 0


    cluster_line = Line("cl:3b:1n3m_3n3m_4n3m")
    single_cluster = Clip(cluster_line)
    print(f"Main pitch: {single_cluster[0]._root_note._pitch.get_absolute_pitch()}")
    assert single_cluster[0]._root_note._pitch.get_absolute_pitch() == 57    # A3
    # single_cluster >> Plot()
    assert single_cluster.len() == 1
    assert isinstance(single_cluster[0], Cluster)

    assert single_cluster.len() == 1
    single_cluster << Line(
        "cl_3:1m:_3n_5n"
    )
    # single_cluster >> Plot()
    print(f"Main pitch: {single_cluster[0]._root_note._pitch.get_absolute_pitch()}")
    assert single_cluster[0]._root_note._pitch.get_absolute_pitch() == 60    # C
    components: list[Note] = single_cluster[0].get_elementary_components()
    assert len(components) == 3
    print(f"Pitch 1: {components[0]._pitch.get_absolute_pitch()}")
    print(f"Pitch 2: {components[1]._pitch.get_absolute_pitch()}")
    print(f"Pitch 3: {components[2]._pitch.get_absolute_pitch()}")
    assert components[0]._pitch.get_absolute_pitch() == 60    # C
    assert components[1]._pitch.get_absolute_pitch() == 64    # E
    assert components[2]._pitch.get_absolute_pitch() == 67    # G
    assert single_cluster.len() == 1

    sixteen_steps = Clip() << Line("t::wewefs sfsdfwef:80," + ":," * 15)
    assert sixteen_steps % int() == 16
    assert sixteen_steps[0] % str() == "wewefs sfsdfwef"
    assert sixteen_steps[1] % str() == "wewefs sfsdfwef"

# test_clip_line()


def test_frame_masking():
    two_notes = Note(1/2) * 2
    assert not two_notes._items[0] % Masked()
    assert not two_notes._items[1] % Masked()

    two_notes << Select(Last())
    # two_notes >> Plot()
    assert two_notes._items[0] % Masked()
    assert not two_notes._items[1] % Masked()

    two_notes << Select(First())
    # two_notes >> Plot()
    assert not two_notes._items[0] % Masked()
    assert two_notes._items[1] % Masked()

# test_frame_masking()


def test_framed_element():
    notes = Note() * 4 << Iterate(1)**Degree()
    assert all(isinstance(element, Note) for element in notes)
    notes << All()**Rest()
    assert all(isinstance(element, Rest) for element in notes)
    eight_notes = Note() * 8
    assert all(note % Degree() == 1 for note in eight_notes)
    four_notes = Note(Degree(3)) * 4 << Measure(1)
    assert all(note % Degree() == 3 for note in four_notes)
    # Framed setting
    eight_notes << Equal(Measure(1))**(four_notes % list())
    assert all(note % Degree() == 1 for note in eight_notes & Measure(0))
    assert all(note % Degree() == 3 for note in eight_notes & Measure(1))
    eight_notes = Note() * 8
    eight_notes << Equal(Measure(1))**four_notes
    assert all(note % Degree() == 1 for note in eight_notes & Measure(0))
    assert all(note % Degree() == 3 for note in eight_notes & Measure(1))

    note = Note() * 1
    assert note[0] == OperandType(Note)
    assert (~note << Trigger())[0] == OperandType(Trigger)
    assert (~note << Subclip())[0] == OperandType(Subclip)
    assert (~note << First()**Trigger())[0] == OperandType(Trigger)
    assert (~note << First()**Subclip())[0] == OperandType(Subclip)

    subclip_trigger = Subclip(Steps(1), "cc_3:_-1:19:10, t_1:_0:3", Name("High Tom"))
    clip_subclip = ~note << First()**subclip_trigger
    # clip_subclip >> Plot()
    assert clip_subclip[0] == OperandType(Subclip)
    subclip_clip = clip_subclip[0] % Clip()
    assert subclip_clip == OperandType(Clip)
    assert subclip_clip % int() == 2
    assert subclip_clip[0] == OperandType(ControlChange)
    assert subclip_clip[1] == OperandType(Trigger)

# test_framed_element()


def test_subclip_bug():

    # Caused by restart on `Operand` and `__lshift__` of `Frame`

    subclip_trigger = Subclip(Steps(1), "cc_3:_-1:19:10, t_1:_0:3", Name("High Tom"))

    single_trigger = Trigger(3, 1/4, "ch_10", Name("Four Sticks")) * 4
    single_trigger << Equal(3)**First()**subclip_trigger
    # single_trigger >> Plot()
    assert single_trigger[0] == OperandType(Subclip)

# test_subclip_bug()


def test_framed_tuple():
    notes = Note() * 4 << All()**(Velocity(50), Degree(3))
    assert all(note % Velocity() == 50 for note in notes)
    assert all(note % Degree() == 3 for note in notes)


def test_filter_elements():
    four_measures = Note() * 4 * 4
    odd_elements = ~four_measures << Odd()**Key("E")
    # odd_elements >> Plot(title="Odd Elements")
    for index, single_element in enumerate(odd_elements):
        if index % 2 == 0:
            assert single_element % Key() == "E"
        else:
            assert single_element % Key() == "C"
            
    odd_measures = ~four_measures << Odd(Measure())**Key("E")
    # odd_measures >> Plot(title="Odd Measures")
    for single_element in odd_measures:
        measure: int = single_element % Measure() % int()
        if measure % 2 == 0:
            assert single_element % Key() == "E"
        else:
            assert single_element % Key() == "C"


def test_clip_track():
    new_track_clip = Clip()
    assert isinstance(new_track_clip % Devices(), Devices)
    assert new_track_clip % Devices() == settings % Devices()
    new_track_clip << Devices(["loop", "Digitakt"])
    assert new_track_clip % Devices() != settings % Devices()
    print(f"new_track_clip Devices: {new_track_clip % Devices() % list()}")
    assert new_track_clip % Devices() == ["loop", "Digitakt"]
    new_track_clip << Device("Digitakt")
    assert new_track_clip % Devices() != settings % Devices()
    print(f"new_track_clip Devices: {new_track_clip % Devices() % list()}")
    assert new_track_clip % Devices() == ["Digitakt"]

# test_clip_track()


def test_clip_setting():
    single_note = Clip([Note()])
    assert single_note[0] % Pitch() == "C4"
    single_note << "F"
    assert single_note[0] % Pitch() == "F4"


def test_clip_plotlist():
    single_note = Clip([Note()])
    plotlist = single_note.getPlotlist()
    assert len(plotlist) == 2

# test_clip_plotlist()


def test_clip_playlist():
    devices = settings % Devices()
    settings << ClockedDevices(devices)
    single_note = Clip([Note()])
    playlist = single_note.getPlaylist()
    assert len(playlist) == 3

    settings << None    # Reset Settings

# test_clip_playlist()


def test_clip_midilist():
    single_note = Clip([Note()])
    midilist = single_note.getMidilist()
    assert len(midilist) == 1

# test_clip_playlist()


def test_field_clip():
    four_notes = Note() * 4
    two_sets = ~four_notes << "ch_10" << "pi_B" << Name("Two Sets")
    single_set = ~four_notes << "ch_10, pi_B" << Name("Single Set")
    # two_sets * single_set >> Plot()
    assert two_sets == single_set

# test_field_clip()


def test_basic_patterns():
    son_clave_notes = Note(3/8) * 2 * Note() * Rest() * Note() * Note() * Rest() << Name("By Notes")
    son_clave_clip = Clip(":1/4d, :1/8, :1/4t, :1/4, r:, n:, :, r:") << Name("By Line")
    # son_clave_notes >> Plot(block=False)
    # son_clave_clip >> Plot()
    assert son_clave_clip == son_clave_notes
    son_clave_triggers = ~son_clave_notes << Trigger() << Nth(4, 7)**Rest() << Name("By Triggers")
    son_clave_clip = Clip("t:1/4d, :1/8, :1/4t, :1/4, r:, t:, :, r:") << Name("By Line")
    # son_clave_triggers >> Plot(block=False)
    # son_clave_clip >> Plot()
    assert son_clave_clip == son_clave_triggers

    triplet_rhythm_triplet = Triplet(1/2) * 2 << Name("By Triplet") << Channel(10)
    triplet_rhythm_clip = Clip("tr:1/2,") / 2 << Name("By Line") << Channel(10)
    # triplet_rhythm_triplet >> Plot(block=False)
    # triplet_rhythm_clip >> Plot()
    assert triplet_rhythm_clip == triplet_rhythm_triplet

    triplet_rhythm_clip << InElement(Trigger(Channel(10)))
    # triplet_rhythm_clip >> Plot(block=False)
    assert triplet_rhythm_clip % int() == 2
    assert triplet_rhythm_clip != triplet_rhythm_triplet
    triplet_rhythm_triplet << InElement(Trigger(Channel(10)))
    assert triplet_rhythm_triplet % int() == 2
    # triplet_rhythm_triplet >> Plot()
    assert triplet_rhythm_clip == triplet_rhythm_triplet

    plot_list = triplet_rhythm_clip.getPlotlist()
    print(f"len(plot_list): {len(plot_list)}")
    assert len(plot_list) > 1

# test_basic_patterns()


def test_clip_multi():
    pitch_bends = PitchBend() * 17
    assert pitch_bends.len() == 17
    print(f"pitch_bends % Steps(): {pitch_bends % Net(Finish()) % Steps() % int()}")
    assert pitch_bends % Net(Finish()) % Steps() == 16 + 1

    pitch_bends = PitchBend() * (2*16 + 1)
    print(f"pitch_bends % Steps(): {pitch_bends % Net(Finish()) % Steps() % int()}")
    assert pitch_bends % Net(Finish()) % Steps() == (2*16 + 1)

# test_clip_multi()

