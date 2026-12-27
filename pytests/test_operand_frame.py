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



def test_foreach_mod():

    settings << None

    frame = Foreach([1, 2, 3, 4, 5])**Degree()   # ints represent Degrees
    notes = Note() * 7  # default degree 1 relative to the note C
    notes += frame  # Increases the Degree for each **stacked** element

    clip = Clip() * Note("D") * Note("E") * Note("F") * Note("G") * Note("A") * Note("D") * Note("E")  # Makes sure the notes are **staked**
              #       1      2      3      4      5      1      2
              # +     1      1      1      1      1      1      1
              # =     2      3      4      5      6      2      3
    
    assert notes.len() == clip.len()
    clip[0] % Pitch() % Degree() % int() >> Print()
    clip[1] % Pitch() % Degree() % int() >> Print()
    clip[2] % Pitch() % Degree() % int() >> Print()
    clip[3] % Pitch() % Degree() % int() >> Print()
    clip[4] % Pitch() % Degree() % int() >> Print()
    clip[5] % Pitch() % Degree() % int() >> Print()
    clip[6] % Pitch() % Degree() % int() >> Print()
    assert notes[0] == clip[0]
    assert notes[1] == clip[1]
    assert notes[2] == clip[2]
    assert notes[3] == clip[3]
    assert notes[4] == clip[4]
    assert notes[5] == clip[5]
    assert notes[6] == clip[6]
    assert notes == clip

    # Beats are for Duration while Beat is for Position, so, it should be used Beat
    four_notes = Note() * 4
    assert four_notes[0] == Beat(0)
    assert four_notes[1] == Beat(1)
    assert four_notes[2] == Beat(2)
    assert four_notes[3] == Beat(3)

    # Steps are for Duration while Step is for Position, so, it should be used Step
    four_notes << Foreach([0, 1, 2, 3])**Step()
    assert four_notes[0] == Step(0)
    assert four_notes[1] == Step(1)
    assert four_notes[2] == Step(2)
    assert four_notes[3] == Step(3)

    four_notes << Foreach([Beat(0), Beat(1), Beat(2), Beat(3)])
    assert four_notes[0] == Beat(0)
    assert four_notes[1] == Beat(1)
    assert four_notes[2] == Beat(2)
    assert four_notes[3] == Beat(3)
    
    assert four_notes[0] == quarter
    assert four_notes[1] == quarter
    assert four_notes[2] == quarter
    assert four_notes[3] == quarter

    four_notes << Foreach([whole, half, quarter, eight])
    assert four_notes[0] == whole
    assert four_notes[1] == half
    assert four_notes[2] == quarter
    assert four_notes[3] == eight

    # Test Stacking
    four_notes << Stack()
    assert four_notes[0] == Position(Beats(0))
    assert four_notes[1] == Position(Beats(4))
    assert four_notes[2] == Position(Beats(6))
    assert four_notes[3] == Position(Beats(7))

    four_notes << Nth(1, 4)**Foreach([quarter])
    assert four_notes[0] == quarter
    assert four_notes[1] == half
    assert four_notes[2] == quarter
    assert four_notes[3] == quarter

    print(f"Position[1]: {four_notes[1] % Position() % Fraction()}")
    four_notes << Foreach([*range(2,6)])**Beat()
    print(f"Position[0]: {four_notes[0] % Position() % Fraction()}")
    assert four_notes[0] == Position(Beats(2))
    print(f"Position[1]: {four_notes[1] % Position() % Fraction()}")
    assert four_notes[1] == Position(Beats(3)) + Measures(1)
    assert four_notes[2] == Position(Beats(4)) + Measures(1)
    assert four_notes[3] == Position(Beats(5)) + Measures(1)

# test_foreach_mod()


def test_every():

    many_notes = Note() * 4 * 4 # 4 Measures long
    assert many_notes % Duration() == Measures(4)
    assert many_notes[2] == Octave(4)

    many_notes << Every(3)**Octave(6)
    for measure in range(4):
        measure_notes = many_notes * [measure]
        print(f"measure_notes[0] % Octave(): {measure_notes[0] % Octave() % int()}")
        assert measure_notes[0] == Octave(4)    # 1st
        assert measure_notes[1] == Octave(4)    # 2nd
        assert measure_notes[2] == Octave(6)    # 3rd
        assert measure_notes[3] == Octave(4)    # 4th

# test_every()


def test_each():

    many_notes = Note() * 4 * 4 # 4 Measures long
    assert many_notes % Duration() == Measures(4)
    assert many_notes[2] == Octave(4)

    many_notes << Each(2)**Octave(6)
    for measure in range(4):
        measure_notes = many_notes * [measure]
        print(f"measure_notes[0] % Octave(): {measure_notes[0] % Octave() % int()}")
        assert measure_notes[0] == Octave(4)    # index 0
        assert measure_notes[1] == Octave(4)    # index 1
        assert measure_notes[2] == Octave(6)    # index 2
        assert measure_notes[3] == Octave(4)    # index 3

# test_each()


def test_conditional_clip_note():
    
    clip_note: Clip = Note() * 1

    assert clip_note[0] % Octave() == 4
    clip_note -= Equal(Step(0))**Octave(1)
    assert clip_note[0] % Octave() == 3
    clip_note += Equal(Step(0))**Octave(1)
    assert clip_note[0] % Octave() == 4

    four_notes: Clip = Note() * 4
    
    assert four_notes[0] % Octave() == 4
    assert four_notes[1] % Octave() == 4
    four_notes -= NotEqual(Step(0))**Octave(1)
    assert four_notes[0] % Octave() == 4
    assert four_notes[1] % Octave() == 3
    four_notes += NotEqual(Step(0))**Octave(1)
    assert four_notes[0] % Octave() == 4
    assert four_notes[1] % Octave() == 4

    four_notes << 1/1   # Each note is now one measure long (1 note = 1 measure)
    four_notes << Stack()
    assert four_notes % Duration() == Measures(4)

    assert four_notes[0] % Octave() == 4
    assert four_notes[1] % Octave() == 4
    four_notes -= NotEqual(Measure(0))**Octave(1)
    assert four_notes[0] % Octave() == 4
    assert four_notes[1] % Octave() == 3
    four_notes += NotEqual(Measure(0))**Octave(1)
    assert four_notes[0] % Octave() == 4
    assert four_notes[1] % Octave() == 4

# test_conditional_clip_note()


def test_even_odd():

    two_notes = 2 * Note()

    two_notes << Even()**Velocity(40)
    print(two_notes[1] % Velocity() % int())
    assert two_notes[1] % Velocity() == 40
    two_notes << Odd()**Velocity(90)
    print(two_notes[0] % Velocity() % int())
    assert two_notes[0] % Velocity() == 90

    four_notes = 4 * Note()

    assert four_notes.len_unmasked() == 4
    four_notes << Select(Even())
    assert four_notes.len_unmasked() == 2
    four_notes << Select(Odd())
    assert four_notes.len_unmasked() == 2

# test_even_odd()


def test_input_clip():

    settings << None

    clip = Note() * 4
    clip_G = Note("G") * 4

    for note in clip:
        assert note % Key() == "C"
    
    for note in clip_G:
        assert note % Key() == "G"
    
    clip << Input(clip_G)**Get(Pitch())

    for note in clip:
        assert note % Key() == "G"
    
# test_input_clip()


def test_on_beat():
    single_element = Note(Beat(2)) * 1  # Frames ARE exclusive to Containers (Clip is a Container)
    assert single_element[OnBeat()]
    assert not single_element[OffBeat()]

# test_on_beat()


def test_off_beat():
    single_element = Note(Beat(2)) * 1 + Step(2)
    assert not single_element[OnBeat()]
    assert single_element[OffBeat()]

# test_off_beat()


def test_chained_operands():
    two_notes = Note() * 2
    channel_frame = Iterate(4, 2)**Pipe()**Channel()
    assert two_notes[0] % Channel() == 1
    two_notes << channel_frame
    print(f"two_notes[0] % Channel(): {two_notes[0] % Channel() % int()}")
    assert two_notes[0] % Channel() == 4 + 1    # + 1 because it's piped

# test_chained_operands()


def test_either_atm():
    two_measures = Note() * 8

    one_measure_equal = two_measures & Equal(Measure(1))
    one_measure = two_measures & AtMeasure(1)
    # one_measure >> Plot()
    assert two_measures % int() == 8
    assert one_measure % int() == 4
    assert one_measure == one_measure_equal

    not_one_measure_equal = two_measures & NotEqual(Measure(1))
    note_one_measure = two_measures & NAtMeasure(1)
    # note_one_measure >> Plot()
    assert two_measures % int() == 8
    assert note_one_measure % int() == 4
    assert note_one_measure == not_one_measure_equal

# test_either_atm()
    

def test_first_selector():
    four_notes = Note() * 4 + Iterate()**Degree()
    two_notes = four_notes % First(2)
    assert two_notes % int() == 2
    assert two_notes[0] == four_notes[0]

    last_of_two = four_notes % First(2)**Last()
    assert last_of_two[0] == four_notes[1]

    two_measures = four_notes * 2
    # two_measures >> Plot()
    assert two_measures % int() == 4 * 2
    first_two_beats = two_measures % First(2, Beat())
    # last_two_beats >> Plot()
    print(f"first_two_beats % int(): {first_two_beats % int()}")
    assert first_two_beats % int() == 2 * 2

    first_beat = two_measures % First(Beat())
    # first_beat >> Plot()
    print(f"first_beat % int(): {first_beat % int()}")
    assert first_beat % int() == 1 * 2

# test_first_selector()


def test_last_selector():
    four_notes = Note() * 4 + Iterate()**Degree()
    # four_notes >> Plot()
    two_notes = four_notes % Last(2)
    assert two_notes % int() == 2
    assert two_notes[0] == four_notes[2]

    two_measures = four_notes * 2
    # two_measures >> Plot()
    assert two_measures % int() == 4 * 2
    last_two_beats = two_measures % Last(2, Beat())
    # last_two_beats >> Plot()
    print(f"last_two_beats % int(): {last_two_beats % int()}")
    assert last_two_beats % int() == 2 * 2

    last_beat = two_measures % Last(Beat())
    # last_beat >> Plot()
    print(f"last_beat % int(): {last_beat % int()}")
    assert last_beat % int() == 1 * 2

# test_last_selector()


def test_at_selector():
    four_notes = Note() * 4 + Iterate()**Degree()
    two_notes = four_notes % At(2)
    assert two_notes % int() == 1
    assert two_notes[0] == four_notes[2]
    assert four_notes[At(2)] == four_notes[2]


def test_all_match():
    four_notes = Note() * 4 + Iterate()**Degree()
    assert four_notes == AllMatch(Duration())
    assert not four_notes == AllMatch(Degree())

# test_all_match()


def test_cross_element():
    four_notes = Note() * 4 + Iterate()**Degree()
    assert four_notes[Cross(Steps(2))]
    assert not four_notes[Cross(Steps(4))]


def test_chance_elements():
    elements_100 = Trigger() * 100 << DrumKit("808") << Channel(10)
    assert elements_100 % int() == 100
    elements_100 << Chance()**Keep()
    print(f"Total elements: {elements_100 % int()}")
    assert elements_100 % int() < 17
    assert elements_100 % int() > 3

