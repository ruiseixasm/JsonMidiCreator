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


def test_element_equal():
    
    settings << None    # Reset the settings

    assert Note(1/1) == Note(1/1)
    assert Note(1/1) != Note(1/4)
    assert Note(1/1) != Rest(1/1)
    assert Rest(1/1) != Note(1/1)

    assert Note() == OperandType(Note)
    assert Rest() != OperandType(Note)



def test_note_mod():

    # Perform the operation
    note = Note("F")
    assert note % Key() % str() == "F"

    settings << Tempo(110)

    playlist: list = [    
        {
            "position_beats": [7, 2],
            "midi_message": {
                "status_byte": 144,
                "data_byte_1": 60,
                "data_byte_2": 100,
                "device": [
                    "loopMIDI",
                    "Microsoft"
                ]
            }
        },
        {
            "position_beats": [9, 2],
            "midi_message": {
                "status_byte": 128,
                "data_byte_1": 60,
                "data_byte_2": 0,
                "device": [
                    "loopMIDI",
                    "Microsoft"
                ]
            }
        }
    ]

    # Only in a Clip is an Element positioned
    first_note = Clip() + Note(Position(Steps(3*4 + 2)))
    first_note_playlist = playlist_position_beats( first_note.getPlaylist() )
    print(first_note_playlist)

    # Sets the common device as that isn't being check
    first_note_playlist[0]["midi_message"]["device"] = playlist[0]["midi_message"]["device"]
    first_note_playlist[1]["midi_message"]["device"] = playlist[0]["midi_message"]["device"]

    assert first_note_playlist[0] == playlist[0]    # Position kind of error
    assert first_note_playlist[1] == playlist[1]    # Duration kind of error
    assert first_note_playlist == playlist

    # Resets changed Tempo to the default value of 120 bpm
    settings << Tempo(120)

    note.clear()

    assert note % Measure() == 0
    assert note == Measure(0)
    note += Measure(1)  # Measure and NOT Measures is what changes Position
    assert note % Measure() == 1
    assert note == Measure(1)

# test_note_mod()


def test_mote_mul():
    note = Note(1/1)

    assert note * Fraction(2.0)         == 1.0 * 2
    assert note * Length(Fraction(2))   == 1.0 * 2
    assert note * Fraction(2)           == 1.0 * 2
    assert note * Duration(Fraction(2)) == 1.0 * 2

# test_mote_mul()


def test_mote_div():
    note = Note(1/1)

    assert note / Fraction(2.0)         == 1.0 / 2
    assert note / Length(Fraction(2))   == 1.0 / 2
    assert note / Fraction(2)           == 1.0 / 2
    assert note / Duration(Fraction(2)) == 1.0 / 2

# test_mote_div()


def test_note_lshift():
    
    note: Note = Note()

    assert note % Position() == 0.0
    note += Measure(1)
    assert note % Position() == 1.0
    note += Beat(2)
    print(f"Position: {note % Position() % float()}")
    assert note % Position() == 1.5
    assert note % Beat() == 2
    note << Beat(0)
    print(note % Position() % float())
    assert note % Position() == 1.0
    assert note % Beat() == 0

    note << Measure(0)
    print(note % Position() % float())
    assert note % Position() == 0.0
    assert note % Beat() == 0

# test_note_lshift()


def test_note_length():

    note: Note = Note()
    assert note % Length() == 1.0 / 4   # NoteValue

    rest: Rest = Rest()
    assert rest % Length() == 1.0 / 4   # NoteValue

    eight_note = Note(1/8)
    assert eight_note % Length() == 0.5 / 4 # NoteValue

    half_note = Note(NoteValue(1/2))
    assert half_note % Length() == 2.0 / 4  # NoteValue

# test_note_length()


def test_note_mul():

    single_note: Note = Note()
    assert single_note * 2 % Net(Duration()) == Beats(2)   # Results in a Clip of 2 Notes
    assert type(single_note * 2) == Clip
    assert single_note * Fraction(2) % Net(Duration()) == Beats(2) # Multiplies the Duration instead, still a single Note, NOT a Clip!
    assert type(single_note * Fraction(2)) == Note
    assert single_note / Beat(6) % Net(Finish()) == Beats(6)

    rest = Rest()
    clip = Rest() * 1

    assert clip[0] == Position(0)
    rest_clip = rest * clip
    assert rest_clip.len() == 2
    rest_clip[0] % Position() % float() >> Print()
    assert rest_clip[0] == Position(0)
    rest_clip[1] % Position() % float() >> Print()
    assert rest_clip[1] == Position(0.25)

    rest_note_clip = Note() * 3 + Rest() * 3

    assert rest_note_clip.len() == 2*3
    assert type(rest_note_clip[0]) == type(Note())
    assert type(rest_note_clip[1]) == type(Rest())

    mul_clip = rest * rest_note_clip

    assert mul_clip.len() == 1 + 2*3
    assert type(mul_clip[0]) == type(Rest())
    assert type(mul_clip[1]) == type(Note())
    assert type(mul_clip[2]) == type(Rest())

# test_note_mul()


def test_note_shift():

    note: Note = Note("A")
    assert note % Position() == 0.0 # Measures
    note += Beat(2)
    print(f"Position: {note % Position() % float()}")
    assert note % Position() == 0.5 # Measures (4 Beats per Measure)

    second_note: Note = Note("G")
    assert second_note % Position() == 0.0 # Measures
    two_notes: Clip = note + second_note   # Must be a Clip!
    assert two_notes.len() == 2
    print(f"Position: {two_notes[0] % Position() % float()}")
    assert two_notes[0] % Position() == 0.0 # Measures
    assert two_notes[0] == second_note
    print(f"Position: {two_notes[1] % Position() % float()}")
    assert two_notes[1] % Position() == 0.5 # Measures
    assert two_notes[1] == note

# test_note_shift()


def test_note_scale():

    settings << None
    major_note: Note = Note()

    assert major_note % Pitch() % Key() == "C"
    major_note << Degree(2)
    assert major_note % Pitch() % Key() == "D"
    major_note += Degree(1)
    assert major_note % Pitch() % Key() == "E"
    major_note += Degree(1)    # Deg alias to Degree
    assert major_note % Pitch() % Key() == "F"

    settings << Minor() << KeySignature()
    minor_note: Note = Note()

    assert minor_note % Pitch() % Key() == "A"
    minor_note << Degree(2)
    assert minor_note % Pitch() % Key() == "B"
    minor_note += Degree(1)
    assert minor_note % Pitch() % Key() == "C"
    minor_note += Degree(1)    # Deg alias to Degree
    assert minor_note % Pitch() % Key() == "D"

    settings << Major()

# test_note_scale()


def test_keyscale_mod():

    # Perform the operation
    key_scale = KeyScale("Major")
    key_scale_string = key_scale % Scale() % str()

    assert key_scale_string == "Major"

    key_scale << Scale("minor")
    key_scale_string = key_scale % Scale() % str()

    assert key_scale_string == "minor"

    key_scale_list = key_scale % Scale() % list()

    assert key_scale_list == [1, 0, 1, 1, 0, 1, 0, 1, 1, 0, 1, 0]

# test_keyscale_mod()


def test_chord_mod():

    settings << None

    # Perform the operation
    chord = Chord("A") << Scale("minor") << Size("7th") << Duration(1/2)
    chord_string = chord % Degree()
    # chord >> Plot()

    assert chord_string == "6"

    triad_c_major: Chord = Chord()  # C Major scale
    three_notes: list[Note] = triad_c_major.get_elementary_components()
    print(f"Key: {three_notes[0] % TargetKey() % str()}")
    assert three_notes[0] % TargetKey() == "C"
    print(f"Key: {three_notes[1] % TargetKey() % str()}")
    assert three_notes[1] % TargetKey() == "E"
    print(f"Key: {three_notes[2] % TargetKey() % str()}")
    assert three_notes[2] % TargetKey() == "G"

    settings << Minor()    # E minor scale
    settings << KeySignature(1)    # E minor scale
    triad_e_minor: Chord = Chord("minor")
    settings << KeySignature()

    three_notes = triad_e_minor.get_elementary_components()
    print(f"Key: {three_notes[0] % TargetKey() % str()}")
    assert three_notes[0] % TargetKey() == "E"
    print(f"Key: {three_notes[1] % TargetKey() % str()}")
    assert three_notes[1] % TargetKey() == "G"
    print(f"Key: {three_notes[2] % TargetKey() % str()}")
    assert three_notes[2] % TargetKey() == "B"

    print("------")
    settings << KeySignature(1, Minor())    # E minor scale
    triad_e_minor: Chord = Chord()
    settings << KeySignature() # Resets the default Key Scale to C Major being used by the triad (unowned by any clip)

    three_notes = triad_e_minor.get_elementary_components()
    print(f"Key: {three_notes[0] % TargetKey() % str()}")
    assert three_notes[0] % TargetKey() == "E"
    print(f"Key: {three_notes[1] % TargetKey() % str()}")
    assert three_notes[1] % TargetKey() == "G"
    print(f"Key: {three_notes[2] % TargetKey() % str()}")
    assert three_notes[2] % TargetKey() == "B"

    # KeySignature is also a Pitch parameter, NOT just a settings one!
    settings << KeySignature(+1, Minor())  # Sets the default Key Signature configuration as E minor
    E_minor_triad: Chord = Chord()  # As is it has no Scale, so, it uses the KeySignature
    settings << KeySignature() # Resets the default Key Scale to C Major being used by the triad (unowned by any clip)
    # Now we are using the E Major given the C Major Key Signature by changing the triad KeyScale itself
    E_minor_triad <<= Major()   # This change the scale to Major!
    print("------")
    three_notes = E_minor_triad.get_elementary_components()
    print(f"Key: {three_notes[0] % TargetKey() % str()}")
    assert three_notes[0] % TargetKey() == "E"
    print(f"Key: {three_notes[1] % TargetKey() % str()}")
    assert three_notes[1] % TargetKey() == "G#"   # Because defaults Chord is now using the E Major scale
    print(f"Key: {three_notes[2] % TargetKey() % str()}")
    assert three_notes[2] % TargetKey() == "B"

# test_chord_mod()


def test_retrigger_mod():

    # Perform the operation
    retrigger = Tuplet("G") << Count(32)
    retrigger_int = retrigger % Count() % int()

    assert retrigger_int == 32


def test_modulation_mod():

    # Perform the operation
    controller = Controller("Modulation")
    controller_int = controller % Number() % int()

    assert controller_int == 1


def test_pitchbend_mod():

    pitch_bend = PitchBend(int(8190 / 2 + 1))
    print(f"pitch_bend % int(): {pitch_bend % int()}")
    assert pitch_bend == 4096

    pitch_bend << 64
    assert pitch_bend == 64

    pitch_bend << 64.50
    assert pitch_bend == 64.50

# test_pitchbend_mod()


def test_aftertouch_mod():

    aftertouch = Aftertouch(2) << Pressure(128 / 2)
    aftertouch_int = aftertouch % Pressure() % int()

    assert aftertouch_int == 64


def test_poly_aftertouch_mod():

    # Perform the operation
    poly_aftertouch = PolyAftertouch("E") << Pressure(128 / 2)
    poly_aftertouch_int = poly_aftertouch % Channel() % int()

    assert poly_aftertouch_int == 1


def test_program_change_mod():

    # Perform the operation
    program_change = ProgramChange(12)
    program_change_int = program_change % Program() % int()

    assert program_change_int == 12


def test_trigger_int():
    triggers = Trigger("Kick") * 2 << DrumKit("808") << Name("808 Drum Kit")
    assert triggers[0] % int() == 2 # in the 808 Kick is the 2nd one
    assert triggers[0] % str() == "Kick"
    triggers -= 1
    assert triggers[0] % int() == 1
    assert triggers[0] % str() == "Side Stick"
    triggers << 2
    assert triggers[0] % int() == 2
    assert triggers[0] % str() == "Kick"

# test_trigger_int()


def test_default_trigger():
    bare_trigger = Trigger()
    assert bare_trigger % int() == 1    # Sample ID
    print(f"bare_trigger % str(): {bare_trigger % str()}")
    assert bare_trigger % str() == "Acoustic Bass Drum"

# test_default_trigger()


def test_note3_element():

    triplet_note = Triplet("C")
    assert triplet_note % NoteValue() == Duration(1/4)
    assert triplet_note % od.Pipe( Duration() ) == NoteValue(1/4)
    assert triplet_note % Position() == 0.0
    triplet_note << NoteValue(1/8)
    assert triplet_note % NoteValue() == Duration(1/8)
    assert triplet_note % od.Pipe( Duration() ) == NoteValue(1/8)
    assert triplet_note % Position() == 0.0
    triplet_note << NoteValue(1/16)
    assert triplet_note % NoteValue() == Duration(1/16)
    assert triplet_note % od.Pipe( Duration() ) == NoteValue(1/16)
    assert triplet_note % Position() == 0.0

    assert (Triplet() << (NoteValue() << Duration(1/16))) % NoteValue() == Duration(1/16)
    assert (Triplet() << (NoteValue() << Duration(1/16))) % od.Pipe( Duration() ) == NoteValue(1/16)
    assert (Triplet() << (NoteValue() << Duration(1/16))) % Position() == 0.0

# test_note3_element()


def test_broken_triplet():
    broken_triplet = Broken()
    # broken_triplet >> Plot()
    element_components = broken_triplet.get_elementary_components()
    assert len(element_components) == 3
    assert element_components[1] == OperandType(Rest)

# test_broken_triplet()


def test_note_position():

    note: Note = Note() # 1 beat length
    assert note % Position() == 0.0

    note << Position(1.0)
    assert note % Position() == 1.0

    measure_length: Length = Length(4 * 4)  # 16 steps = 4 beats == 1 Measure
    note += measure_length
    assert note % Position() == 1.0
    assert note % Length() == (4.0 + 1.0) / 4   # in NoteValue

# test_note_position()


def test_note_duration():

    settings << None

    note = Note()
    assert note % Position() == 0.0

    note << Duration(1/2)
    assert note % Position() == 0.0
    # note >> Plot()
    note << Duration(1/4)

    note << LeftDuration(1/2)  # Can expand negatively
    assert note % Position() == -NoteValue(1/4)
    # note >> Plot()
    note -= LeftDuration(1/4)
    assert note % Position() == 0.0

# test_note_duration()


def test_note_pitch():

    settings << None

    note: Note = Note()
    assert note % Key() % str() == "C"
    assert (note + 0.0) % Key() % str() == "C"

    note_e: Note = Note("E")
    assert note_e % Key() % str() == "E"

    # Test all semitones from 0 to 11
    expected_keys: list[str] = ["C",  "C#", "D", "D#", "E",  "F",  "F#", "G", "G#", "A", "A#", "B"]

    for key_i in range(12):
        note % Key() % str() >> Print()
        assert note % Key() % str() == expected_keys[key_i]
        note += Semitone(1)

    print("------")
    note << Degree(0)  # Tonic key again
    keys: list = ["C", "D", "E", "F", "G", "A", "B"]
    for degree in range(7):
        (note + Degree(degree)) % Key() % str() >> Print()
        assert (note + Degree(degree)) % Key() == keys[degree]

    print("------")
    note << None    # Tonic key again and resets the degree to 1
    note << Octave(4)           # Makes sure it's C4 again
    note_copy_2 = note.copy()
    note_copy_2 += Degree(2)
    print(f"Key: {(note_copy_2) % str()}, \
            tone: {note_copy_2 % Pitch() % Pipe(Key()) % int()}, degree: {(note_copy_2) % Degree() % int()}")
    assert note + Degree(2) == Note("E")    # C - D - E

    
    note.clear()    # Becomes like a new note

    print(note._pitch.get_absolute_pitch())
    assert note._pitch.get_absolute_pitch() == 60  # White Key
    note << Pitch().set_absolute_pitch(35)
    print(note._pitch.get_absolute_pitch())
    assert note._pitch.get_absolute_pitch() == 35  # White Key
    note << Pitch().set_absolute_pitch(42)
    print(note._pitch.get_absolute_pitch())
    assert note._pitch.get_absolute_pitch() == 42  # Black Key
    note << Pitch().set_absolute_pitch(39)
    print(note._pitch.get_absolute_pitch())
    assert note._pitch.get_absolute_pitch() == 39  # Black Key

    note.clear()

    assert note % Octave() == 4
    note -= Octave()
    assert note % Octave() == 3
    note += Octave()
    assert note % Octave() == 4

# test_note_pitch()


def test_chord_element():

    settings << None

    triad: Chord = Chord()
    assert Note(triad) % Key() % str() == "C"
    triad_notes: list[Note] = triad.get_elementary_components()
    #                                +4   +3
    expected_keys: list[str] = ["C", "E", "G"]
    for key in range(3):
        triad_notes[key] % Key() % str() >> Print()
        assert triad_notes[key] % Key() % str() == expected_keys[key]

    # WITH DEGREE
    print("------")
    triad << Degree("ii") << Scale([])  # Uses the Staff signature (Major Scale)
    assert triad % Key() % str() == "D"
    triad_notes = triad.get_elementary_components()
    #                      +3   +4
    expected_keys = ["D", "F", "A"]
    
    print(f"triad_notes: {o.list_get(triad_notes, Key(), str())}")
    for key in range(3):
        triad_notes[key] % Key() % str() >> Print()
        assert triad_notes[key] % Key() % str() == expected_keys[key]

    # WITH ROOT NOTE
    print("------")
    triad << Degree("I") << "D" << Scale("Major")
    assert triad % Key() % str() == "D"
    triad_notes = triad.get_elementary_components()
    print(f"triad_notes: {o.list_get(triad_notes, Key(), str())}")
    #                      +4   +3
    expected_keys = ["D", "F#", "A"]
    for key in range(3):
        triad_notes[key] % Key() % str() >> Print()
        assert triad_notes[key] % Key() % str() == expected_keys[key]

# test_chord_element()


def test_chord_degree():
    
    settings << None

    chord_triad: Element = Chord()
    print(f"Semitone: {chord_triad % Semitone() % int()}")
    assert chord_triad % Semitone() == 0

    # Tests the setting of the Degree indirectly with strings
    chord_triad << Degree("I")
    assert chord_triad % Semitone() == 0
    chord_triad << Degree("ii")
    assert chord_triad % Semitone() == 2
    chord_triad << Degree("iii")
    assert chord_triad % Semitone() == 4
    chord_triad << Degree("IV")
    assert chord_triad % Semitone() == 5
    chord_triad << Degree("V")
    assert chord_triad % Semitone() == 7
    chord_triad << Degree("vi")
    assert chord_triad % Semitone() == 9
    chord_triad << Degree("vii")
    assert chord_triad % Semitone() == 11

    # Tests the setting of the Degree directly with strings
    chord_triad << "I"
    assert chord_triad % Semitone() == 0
    chord_triad << "ii"
    assert chord_triad % Semitone() == 2
    chord_triad << "iii"
    assert chord_triad % Semitone() == 4
    chord_triad << "IV"
    assert chord_triad % Semitone() == 5
    chord_triad << "V"
    assert chord_triad % Semitone() == 7
    chord_triad << "vi"
    assert chord_triad % Semitone() == 9
    chord_triad << "vii"
    assert chord_triad % Semitone() == 11

# test_chord_degree()


def test_element_position():
    single_note = Note()

    single_note << Beat(0)
    assert single_note == Beat(0)
    assert single_note == Position(Beats(0))
    assert single_note == Measure(0)

    single_note << Beat(1)
    assert single_note == Beat(1)
    assert single_note == Position(Beats(1))
    assert single_note == Measure(0)

    single_note << Beat(2)
    assert single_note == Beat(2)
    assert single_note == Position(Beats(2))
    assert single_note == Measure(0)

    single_note << Beat(3)
    assert single_note == Beat(3)
    assert single_note == Position(Beats(3))
    assert single_note == Measure(0)

    # Because Beat(4) goes to the next Measure
    single_note << Beat(4)
    assert single_note == Beat(0)
    assert single_note == Position(Beats(4))
    assert single_note == Measure(1)

# test_element_position()


def test_checksum():
    
    settings << None

    quarter_note = Note()
    assert quarter_note.checksum() != 0
    half_note = Note(1/2)
    assert half_note.checksum() != 0
    assert half_note.checksum() != quarter_note.checksum()

    quarter_note_D = Note("D")
    assert quarter_note_D.checksum() != 0
    assert quarter_note_D.checksum() != quarter_note.checksum()

# test_checksum()


def test_chord_inversions():
    chord = Chord()
    print(f'chord.pitch_centroid(): {chord.pitch_centroid()}')

    chord_inverted = chord.copy().set(Inversion(3))
    print(f'chord_inverted.pitch_centroid(): {chord_inverted.pitch_centroid()}')

    assert chord.pitch_centroid() + 12 == chord.set(Inversion(3)).pitch_centroid()

# test_chord_inversions()


def test_center_pitch():
    chord = Chord()

    for _ in range(6):
        assert chord.pitch_centroid() < chord.increase_pitch_centroid().pitch_centroid()

    for _ in range(6):
        assert chord.pitch_centroid() > chord.decrease_pitch_centroid().pitch_centroid()

# test_center_pitch()


def test_element_token():

    settings << None

    assert oe._get_element_from_token("") == Null()
    assert oe._get_element_from_token(":") == Note()
    assert oe._get_element_from_token("N") == Note()
    assert oe._get_element_from_token("n:1/8") == Note(1/8)
    assert oe._get_element_from_token(":1/8::75") == Note(1/8, Velocity(75))
    assert oe._get_element_from_token("n_9:1/8::75") == Note(Channel(9), 1/8, Velocity(75))
    assert oe._get_element_from_token("._9::3n") == Note(Channel(9), Degree(3))
    assert oe._get_element_from_token("_9::5") == Note(Channel(9), Octave(5))
    assert oe._get_element_from_token(":1/8:D5") == Length(1/2 / 4) # 1/8 == 1/2 Beats

    subclip = oe._get_element_from_token("sc:1/2:(:1/4, :1/4, :1/4)") * 1 << Name("Subclip")
    clip = Note(1/6) * 3 << Name("Clip")
    # subclip >> Plot(block=False)
    # clip >> Plot()
    assert subclip << Decompose() == clip

# test_element_token()


def test_element_field():
    note = Note("_1b")
    assert note == Beat(1)
    note += "_0.9s"
    print(f"note % Position() % Steps() % float(): {note % Position() % Steps() % float()}")
    assert note % Position() == Steps(4.9)
    assert note == "_4.9s"

# test_element_field()


def test_channel_setting():
    single_note = Note(Channel(10))
    print(f"single_note % Channel(): {single_note % Channel() % int()}")
    print(f"single_note._channel_0: {single_note._channel_0}")
    assert single_note % Channel() % int() == 10
    assert single_note % Pipe(Channel()) % int() == 9
    
    single_note = Note(Pipe(Channel(10)))
    print(f"single_note % Channel(): {single_note % Channel() % int()}")
    print(f"single_note._channel_0: {single_note._channel_0}")
    assert single_note % Channel() % int() == 11
    assert single_note % Pipe(Channel()) % int() == 10

# test_channel_setting()


def test_parameter_automation():
    control_change = ControlChange("Pan")
    assert control_change % Number() == 10
    parameter = Parameter(control_change)
    dots = Dots() + Dot(1.0, 100)
    automation = Automation(parameter, dots, Duration(1/32))
    print(f"automation.len(): {automation.len()}")
    # automation >> Plot(title="Automation of a ControlChange", block=False)
    assert automation.len() == 32 + 1

    parameter = Parameter(Aftertouch())
    dots = Dots() + Dot(1.0, 50)
    automation = Automation(parameter, dots, Duration(1/32))
    print(f"automation.len(): {automation.len()}")
    # automation >> Plot(title="Automation of an Aftertouch", block=False)
    assert automation.len() == 32 + 1

    parameter = Parameter(PitchBend())
    dots = Dots() + Dot(1.0, 20)
    automation = Automation(parameter, dots, Duration(1/32))
    print(f"automation.len(): {automation.len()}")
    # automation >> Plot(title="Automation of an PitchBend")
    assert automation.len() == 32 + 1

# test_parameter_automation()


def test_token_string():
    all_element_classes = list_all_operand_classes(Element)
    for element_class in all_element_classes:
        element = element_class(":1m")  # Token setting 1 Measures Duration
        if not isinstance(element, (Talkie, Tuplet, Subclip)):
            print(f"element_class: {element_class.__name__}")
            assert element == Measures(1)

    single_note = operand_element._get_element_from_token("n:")
    assert single_note == OperandType(Note)
    assert single_note % Duration() == 1/4
    single_note = operand_element._get_element_from_token(":")
    assert single_note == OperandType(Note)
    assert single_note % Duration() == 1/4
    
    single_trigger = operand_element._get_element_from_token("t::wewefs sfsdfwef")
    assert single_trigger == OperandType(Trigger)
    assert single_trigger % Duration() == 1/16
    assert single_trigger % str() == "wewefs sfsdfwef"

# test_token_string()


def test_element_tuple():
    delayed_note = Note(Beat(1))
    assert delayed_note % Position() == 1/4 # Measures
    assert delayed_note % Duration() == 1/4 # Note Value (default)
    delayed_note /= (Position(Fraction(2.0)), Fraction(2.0))
    assert delayed_note % Position() == 1/8 # Measures
    assert delayed_note % Duration() == 1/8 # Note Value (default)
    delayed_note *= (Position(Fraction(2.0)), Fraction(2.0))
    assert delayed_note % Position() == 1/4 # Measures
    assert delayed_note % Duration() == 1/4 # Note Value (default)

# test_element_tuple()


def test_element_stretch():
    delayed_note = Note(Beat(1))
    assert delayed_note % Position() == 1/4 # Measures
    assert delayed_note % Duration() == 1/4 # Note Value (default)
    delayed_note *= Stretch(2)
    assert delayed_note % Position() == 1/2 # Measures
    assert delayed_note % Duration() == 1/2 # Note Value (default)
    delayed_note /= Stretch(2)
    assert delayed_note % Position() == 1/4 # Measures
    assert delayed_note % Duration() == 1/4 # Note Value (default)
    delayed_note % Beat() >> Print()
    delayed_note % Beats() >> Print()

# test_element_stretch()


def test_absolute_pitch():
    
    settings << None

    default_pitch = Note()
    assert default_pitch % Semitone() == 0
    assert default_pitch % Pipe(Semitone()) == 60
    default_pitch << Pipe(Semitone(0))
    assert default_pitch % Semitone() == 0
    assert default_pitch % Pipe(Semitone()) == 0

    assert default_pitch % AbsolutePitch() == 0
    default_pitch << AbsolutePitch(60)
    assert default_pitch % AbsolutePitch() == 60


def test_cluster_setting():
    cluster = Cluster()
    # cluster >> Plot()
    pitches: list[Pitch] = cluster % Pipe(list())
    assert len(pitches) == 3
    assert cluster.get_absolute_pitch() == 60
    assert pitches[0].get_absolute_pitch() == 60
    assert pitches[1].get_absolute_pitch() == 60 + 4
    cluster << "A"
    # cluster >> Plot()
    assert cluster.get_absolute_pitch() == 60 + 9
    assert pitches[0].get_absolute_pitch() == 60 + 9
    assert pitches[1].get_absolute_pitch() == 60 + 9 + 4
    cluster << "C"
    assert cluster.get_absolute_pitch() == 60
    assert pitches[0].get_absolute_pitch() == 60
    assert pitches[1].get_absolute_pitch() == 60 + 4
    cluster += Degree(5)
    # cluster >> Plot()
    assert cluster.get_absolute_pitch() == 60 + 9
    assert pitches[0].get_absolute_pitch() == 60 + 9
    assert pitches[1].get_absolute_pitch() == 60 + 9 + 3


def test_trigger_degrees():
    clip = Clip(DrumKit("808"))
    clip += Trigger("Kick") * 16 % OnBeat()**Odd()
    clip += Trigger("Snare") * 16 % OnBeat()**Even()
    clip += Trigger("Closed") * 16 % Odd()
    total_snare: int = (clip & "Snare") % int()
    print(f"total_snare: {total_snare}")
    clip << Channel(10)
    clip_degree = clip + Equal("Closed")**First()**Degree(1)
    # clip_degree >> Plot()
    total_degree: int = (clip_degree & "Snare") % int()
    print(f"total_degree: {total_degree}")
    assert (clip_degree & "Snare") % int() == total_snare + 1

# test_trigger_degrees()


def test_sub_clip():
    triad = Note("C") + Note("E") + Note("G")
    assert triad % Duration() == 1/4
    subclip = Subclip(triad)
    # subclip >> Plot()
    assert subclip % Duration() == 1/4
    subclip << 1/1
    # subclip >> Plot()
    assert subclip % Duration() == 1/1

    trigger_ht = Subclip(Steps(1), "cc:_-1:19:10, t:_0:3", Name("High Tom"), "ch_10")
    subclip_clip = trigger_ht % Clip()
    # subclip_clip >> Plot()
    assert subclip_clip % int() == 2
    assert subclip_clip[0] % Position() % Steps() == -1

# test_sub_clip()


def test_element_rhythm():
    # Default value of 1/4 with Note
    duple = Duple()
    assert duple.get_elementary_components() == Note(1/8) * 2 % []
    assert duple.get_elementary_components() != Trigger(1/8) * 2 % []
    # Still, the default value of 1/4 with Note, Trigger just gives the PairMessage element
    duple_trigger = Duple(Trigger())
    # duple_trigger >> Plot()
    assert duple_trigger.get_elementary_components() == Trigger(1/8) * 2 % []

    tuplet = Tuplet(16, 1/1)
    assert tuplet.get_elementary_components() == Note(1/16) * 16 % []

# test_element_rhythm()


def test_element_unison():
    unison_clip = Unison() * 1 << Name("Unison")
    notes_clip = Clip("::C, :_1/32:E, :_1/16:G") << Name("Notes")
    unison_clip << InElement([Note("C"), Note("p_1/32, pi_E"), Note("p_1/16, pi_G")])
    # notes_clip >> Plot(block=False)
    # unison_clip >> Plot()
    assert unison_clip << Decompose() == notes_clip

# test_element_unison()


def test_control_change():
    sample_select = ControlChange("::19:10")
    # sample_select >> Plot()
    assert sample_select % Number() == 19
    assert sample_select % Value() == 10

# test_control_change()


def test_element_multi():
    third_degree_1 = Note(Degree(3))
    third_degree_2 = Note(Pitch(3.0))
    third_degree_3 = Note(Token("::3n"))
    assert third_degree_1 == third_degree_2
    assert third_degree_1 == third_degree_3

    assert Note() % Length() == 1/4 # 1/4 NoteValue
    assert ControlChange() % Length() == 1/16
    assert Aftertouch() % Length() == 1/16
    assert PitchBend() % Length() == 1/16
    assert ControlChange(1/4) == 1/4

# test_element_multi()

