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
# Example using typing.Union (compatible with Python < 3.10)
from typing import Union, TypeVar, TYPE_CHECKING, Type, Callable, List, Tuple, Optional, Any, Generic
from typing import Self

from fractions import Fraction
import json
import enum
import math
# Json Midi Creator Libraries
from . import creator as c
from . import operand as o

from . import operand_label as ol
from . import operand_data as od
from . import operand_unit as ou
from . import operand_rational as ra
from . import operand_generic as og
from . import operand_element as oe
from . import operand_container as oc
from . import operand_frame as of
from . import operand_chaos as ch
from . import operand_tamer as ot
from . import operand_action as oa

if TYPE_CHECKING:
    from operand_element import Element
    from operand_container import Clip



class Transformation(o.Operand):
    """`Transformation`

    `Transformation` is intended to manipulate a `Clip` based on a given transformation process.
    The `transform` method always returns the exact same inputted `Clip`.
    """
    def _single_transform(self, clip: 'Clip') -> 'Clip':
        return clip

    def transform(self, clip: 'Clip') -> 'Clip':
        self._single_transform(clip)
        if isinstance(self._chained_operand, Transformation):
            self._chained_operand.transform(clip)   # Recursive!
        return clip


    def new_iteration(self, iterations: list['oc.Clip']) -> Union['oc.Clip', 'ol.Null']:
        self._index += 1    # Starts at -1
        transform: Transformation = self
        for _ in range(self._index):
            if isinstance(transform._chained_operand, Transformation):
                transform = transform._chained_operand
            else:
                self._index -= 1    # Reverts the previous increment
                return ol.Null()
        return transform._single_transform(iterations[-1].copy()) # Decouples


    def __rrshift__(self, operand: o.T) -> o.T:
        # This works as a shortcut to `>> Plot(self)`, the typical use case!
        from . import operand_process as op
        return operand >> op.Plot(transformation=self)

    
    def copy(self, *parameters) -> Self:
        # Frame class IS a Read-only class
        return self



class Operate(Transformation):
    """`Transformation -> Operate`

    Accepts a `lambda` function to act as a generic transformation.

    Args:
        operator : A callable function that accepts a `Clip` and returns that same `Clip` \
        with the default as `lambda clip: clip`.
    """
    def __init__(self, operator: Callable[['oc.Clip'], 'oc.Clip'] = lambda clip: clip):
        super().__init__()
        self._operator: Callable[['oc.Clip'], 'oc.Clip'] = lambda clip: clip
        if callable(operator):
            self._operator = operator


    def _single_transform(self, clip: 'Clip') -> 'Clip':
        # `clip <<` Makes sure copies don't break changes
        clip << self._operator(clip)
        return clip._sort_items()



class Extend(Transformation):
    """`Transformation -> Extend`

    Extends (stretches) the given clip along a given length.

    Args:
        length(2.0) : The length along which the clip will be extended (stretched).
    """
    def __init__(self, length: 'ra.Length' = None):
        self._length: ra.Length = length
        super().__init__()

    def _single_transform(self, clip: 'Clip') -> 'Clip':
        if self._length is None:
            self._length = ra.Length(2.0)
        original_self: Clip = clip.shallow_copy()
        original_self_duration: ra.Duration = clip % ra.Duration()
        while clip % ra.Duration() + original_self_duration <= self._length:
            clip.__itruediv__(original_self)
        return clip._sort_items()



class Fill(Transformation):
    """`Transformation -> Fill`

    Adds up Rests to empty spaces (lengths) in a staff for each Measure.

    Args:
        None
    """
    def _single_transform(self, clip: 'Clip') -> 'Clip':
        shallow_copy: Clip = clip.shallow_copy()._sort_items()
        shallow_copy_len: int = shallow_copy.len_unmasked()
        for index in range(shallow_copy_len):
            current_element: oe.Element = shallow_copy._items[index]
            next_element: oe.Element = shallow_copy._items[index + 1]
            if current_element.finish() < next_element.start():
                rest_length: ra.Length = ra.Length( next_element.start() - current_element.finish() )
                rest_element: oe.Rest = \
                    oe.Rest()._set_owner_clip(clip) \
                    << rest_length
                clip += rest_element
        last_element: oe.Element = shallow_copy[shallow_copy_len - 1]
        staff_end: ra.Position = (last_element.finish() % ra.Length()).roundMeasures() % ra.Position()
        if last_element.finish() < staff_end:
            rest_length: ra.Length = ra.Length( staff_end - last_element.finish() )
            rest_element: oe.Rest = \
                oe.Rest()._set_owner_clip(clip) \
                << rest_length
            clip += rest_element
        return clip._sort_items()



class Fit(Transformation):
    """`Transformation -> Fit`

    Moves the `Position` of the following Elements to match the finish of the previous
    `Element` by keeping its finish Position, meaning, by changing its `Duration`.

    Args:
        None
    """
    def _single_transform(self, clip: 'Clip') -> 'Clip':
        for i, single_element in enumerate(clip._items):
            # Sets the Position and the Duration
            if i > 0:   # Not the first Element
                previous_element = clip._items[i - 1]
                previous_element_finish_beats = previous_element._position_beats + previous_element._duration_beats
                single_element_finish_beats = single_element._position_beats + single_element._duration_beats
                if previous_element_finish_beats < single_element_finish_beats:
                    single_element._duration_beats = single_element_finish_beats - previous_element_finish_beats
                    single_element._position_beats = previous_element_finish_beats
        return clip._sort_items()



class Link(Transformation):
    """`Transformation -> Link`

    Adjusts the `Duration` of each element to link its finish with the start of the next element.

    Args:
        None.
    """
    def _single_transform(self, clip: 'Clip') -> 'Clip':
        unmasked_elements: list[oe.Element] = clip.elements_unmasked()
        last_index: int = len(unmasked_elements) - 1
        for i, single_element in enumerate(unmasked_elements):
            # Sets the Duration
            if i < last_index:   # Not the last Element
                next_element = unmasked_elements[i + 1]
                if next_element._position_beats > single_element._position_beats:
                    single_element._duration_beats = next_element._position_beats - single_element._position_beats
        return clip._sort_items()



class Stack(Transformation):
    """`Transformation -> Stack`

    Moves each Element to start at the finish `Position` of the previous one.

    Args:
        None.
    """
    def _single_transform(self, clip: 'Clip') -> 'Clip':
        unmasked_elements: list[oe.Element] = clip.elements_unmasked()
        for index, single_element in enumerate(unmasked_elements):
            if index > 0:   # Not the first element
                duration_beats: Fraction = unmasked_elements[index - 1]._duration_beats
                single_element._position_beats = unmasked_elements[index - 1]._position_beats + duration_beats  # Stacks on Element Duration
        return clip._sort_items()



class Close(Transformation):
    """`Transformation -> Close`

    Sets the finish `Position` of the last `Element` to match the end if its occupying `Measure`.

    Args:
        None.
    """
    def _single_transform(self, clip: 'Clip') -> 'Clip':
        unmasked_elements: list[oe.Element] = clip.elements_unmasked()
        if unmasked_elements:
            last_index: int = len(unmasked_elements) - 1
            last_element: oe.Element = unmasked_elements[last_index]
            last_element._duration_beats = self.gross_length()._rational - last_element._position_beats
        return clip._sort_items()



class Tie(Transformation):
    """`Transformation -> Tie`

    Adjusts the pitch of successive notes to the previous one and sets all Notes as tied.

    Args:
        None.
    """
    def _single_transform(self, clip: 'Clip') -> 'Clip':
        clip_notes: list[oe.Note] = [
            single_note for single_note in clip.elements_unmasked() if type(single_note) is oe.Note
        ]
        remaining_notes: list[oe.Note] = []
        clip.delete(clip_notes, True)
        last_extended_notes: dict[int, oe.Note] = {}
        for single_note in clip_notes:
            note_channel_pitch: int = single_note._channel_0 << 8 | single_note._pitch.get_absolute_pitch()
            if note_channel_pitch in last_extended_notes:
                homologous_note: oe.Note = last_extended_notes[note_channel_pitch]
                homologous_note_finish_position_beats: Fraction = homologous_note.finish()._rational
                single_note_start_position_beats: Fraction = single_note._position_beats
                if single_note_start_position_beats == homologous_note_finish_position_beats:
                    homologous_note._duration_beats += single_note._duration_beats  # Tie previous Note
                else:
                    remaining_notes.append(single_note)
                    last_extended_notes[note_channel_pitch] = single_note   # Overrides previous existing notes (sorted by position)
        return clip.extend(remaining_notes)._sort_items()



class Merge(Transformation):
    """`Transformation -> Merge`

    Adjusts the pitch of successive notes to the previous one and sets all Notes as tied.

    Args:
        None.
    """
    def _single_transform(self, clip: 'Clip') -> 'Clip':
        previous_element: oe.Element | None = None
        elements_to_remove: list[oe.Element] = []
        for unmasked_element in clip.elements_unmasked():
            if previous_element is not None and unmasked_element.start() == previous_element.finish():
                elements_to_remove.append(unmasked_element)
                previous_element._duration_beats += unmasked_element._duration_beats
                continue
            previous_element = unmasked_element
        clip.delete(elements_to_remove, True)
        return clip._sort_items()



class Interpolate(Transformation):
    """`Transformation -> Interpolate`

    Interpolates the multiple values of a given `Automation` element by `Channel`.

    Args:
        None.
    """
    @staticmethod
    def _interpolate_list(known_indices, pattern_values) -> list:

        automation = pattern_values[:] # makes a copy of pattern_values
            
        for i in range(len(pattern_values)):
            if automation[i] is None:
                    # Find closest known values before and after
                left_idx = max([idx for idx in known_indices if idx < i], default=None)
                right_idx = min([idx for idx in known_indices if idx > i], default=None)
                    
                if left_idx is None:
                    automation[i] = automation[right_idx]   # Use the right value if no left
                elif right_idx is None:
                    automation[i] = automation[left_idx]    # Use the left value if no right
                else:
                        # Linear interpolation
                    left_val = automation[left_idx]
                    right_val = automation[right_idx]
                    step = (right_val - left_val) / (right_idx - left_idx)
                    automation[i] = int(left_val + step * (i - left_idx))

        return automation


    def _single_transform(self, clip: 'Clip') -> 'Clip':
        automation_clip: Clip = clip.select(of.ElementType(oe.Automatable))
        plotlist: list[dict] = automation_clip.getPlotlist()
        automation_channels: list[int] = plotlist[0]["channels"]["automation"]
        for channel_0 in automation_channels:
            channel_automation: Clip = automation_clip.select(ou.Channel(channel_0 + 1))
            if channel_automation.len_unmasked() > 1:
                element_template: oe.Element = channel_automation[0].copy()
                # Find indices of known values
                known_indices = [
                    element % ra.Position() % ra.Steps() % int() for element in channel_automation._items
                ]
                total_messages: int = known_indices[-1] - known_indices[0] + 1
                pattern_values = [ None ] * total_messages
                element_index: int = 0
                for index in range(total_messages):
                    if index in known_indices:
                        # Extracts int as what is being automated
                        pattern_values[index] = channel_automation[element_index] % int()
                        element_index += 1
                # Calls a static method
                automation = Interpolate._interpolate_list(known_indices, pattern_values)
                position_steps: ra.Steps = ra.Steps(0)
                for index, value in enumerate(automation):
                    if index not in known_indices:   # None adds no Element
                        channel_automation += element_template << value << position_steps
                    position_steps += 1
        return clip._sort_items()



class Monofy(Transformation):
    """`Transformation -> Monofy`

    Cuts out any part of an element Duration that overlaps with the next element.

    Args:
        None
    """
    def _single_transform(self, clip: 'Clip') -> 'Clip':
        if clip.len_unmasked() > 1:
            # Starts by sorting by Position
            shallow_copy: Clip = clip.shallow_copy()._sort_items()
            for index in range(shallow_copy.len_unmasked()):
                current_element: oe.Element = shallow_copy._items[index]
                next_element: oe.Element = shallow_copy._items[index + 1]
                if current_element.finish() > next_element.start():
                    new_length: ra.Length = ra.Length( next_element.start() - current_element.start() )
                    current_element << new_length
        return clip._sort_items()



class Reflect(Transformation):
    """`Transformation -> Reflect`

    `Reflect` is similar to `Mirror` but centered in the first note on which all notes are vertically mirrored.

    Args:
        by_degree (bool): If `True` an inversion by Degree accordingly to the Key Signature, similar to the typical Staff, if False, \
            does a chromatic inversion by pitch like in a piano roll. The default is `True`.
    """
    def __init__(self, by_degree: bool = True):
        self._by_degree: bool = by_degree
        super().__init__()


    def _single_transform(self, clip: 'Clip') -> 'Clip':
        if self._by_degree:
            center_degree_0: ou.Degree = None
            
            for note in clip.elements_unmasked():
                if isinstance(note, oe.Note):
                    center_degree_0 = note._pitch._absolute_degree_0()
                    break

            for note in clip.elements_unmasked():
                if isinstance(note, oe.Note):
                    note_degree_0: ou.Degree = note._pitch._absolute_degree_0()
                    degree_distance: ou.Degree = note_degree_0 - center_degree_0
                    # Removes twice, safer than removing 2x
                    note._pitch -= degree_distance  # Recenter position
                    note._pitch -= degree_distance  # Moves in opposite direction
        else:
            pitch_centroid: int = None
            for note in clip.elements_unmasked():
                if isinstance(note, oe.Note):
                    pitch_centroid = note._pitch.get_absolute_pitch()
                    break
            for note in clip.elements_unmasked():
                if isinstance(note, oe.Note):
                    note_pitch: int = note._pitch.get_absolute_pitch()
                    if note_pitch != pitch_centroid:
                        note._pitch << 2 * pitch_centroid - note_pitch
        return clip._sort_items()



class Mirror(Transformation):
    """`Transformation -> Mirror`

    `Mirror` is similar to reverse but instead of reversing the elements position it reverses the
    Note's respective Pitch, like vertically mirrored.

    Args:
        by_degree (bool): If `True` a mirror by Degree accordingly to the Key Signature, similar to the typical Staff, if False, \
            does a chromatic mirror by pitch like in a piano roll. The default is `True`.
    """
    def __init__(self, by_degree: bool = True):
        self._by_degree: bool = by_degree
        super().__init__()


    def _single_transform(self, clip: 'Clip') -> 'Clip':
        if self._by_degree:
            top_absolute_degree: ou.Degree | None = None
            base_absolute_degree: ou.Degree | None = None
            for element in clip.elements_unmasked():
                if isinstance(element, oe.Note):
                    note_absolute_degree: ou.Degree = element % od.Pipe(ou.Degree())
                    if top_absolute_degree is None:
                        top_absolute_degree = note_absolute_degree
                        base_absolute_degree = note_absolute_degree
                    elif note_absolute_degree > top_absolute_degree:
                        top_absolute_degree = note_absolute_degree
                    elif note_absolute_degree < base_absolute_degree:
                        base_absolute_degree = note_absolute_degree
            if top_absolute_degree is not None:
                for element in clip.elements_unmasked():
                    if isinstance(element, oe.Note):
                        note_absolute_degree: ou.Degree = element % od.Pipe(ou.Degree())
                        degree_from_top: ou.Degree = top_absolute_degree - note_absolute_degree
                        degree_from_base: ou.Degree = note_absolute_degree - base_absolute_degree
                        element += degree_from_top - degree_from_base
        else:
            higher_pitch: og.Pitch | None = None
            lower_pitch: og.Pitch | None = None
            for element in clip.elements_unmasked():
                if isinstance(element, oe.Note):
                    note_pitch: og.Pitch = element._pitch
                    if higher_pitch is None:
                        higher_pitch = note_pitch
                        lower_pitch = note_pitch
                    elif note_pitch > higher_pitch:
                        higher_pitch = note_pitch
                    elif note_pitch < lower_pitch:
                        lower_pitch = note_pitch
            if higher_pitch is not None:
                top_pitch_int: int = higher_pitch.get_absolute_pitch()
                bottom_pitch_int: int = lower_pitch.get_absolute_pitch()

                for element in clip.elements_unmasked():
                    if isinstance(element, oe.Note):
                        note_pitch: og.Pitch = element._pitch
                        note_pitch_int: int = note_pitch.get_absolute_pitch()
                        new_pitch: int = top_pitch_int - (note_pitch_int - bottom_pitch_int)
                        note_pitch.set_absolute_pitch(new_pitch)
        return clip._sort_items()



class Reverse(Transformation):
    """`Transformation -> Reverse`

    Reverses the sequence of the clip concerning the elements `Position`.

    Args:
        None
    """
    def __init__(self, amount: int = 1, reverse_duration = True):
        self._amount: int = amount
        self._move_duration: int = reverse_duration
        super().__init__()


    def _single_transform(self, clip: 'Clip') -> 'Clip':
        reversed_elements: list[oe.Element] = clip.elements_unmasked().copy()
        elements_locus: list[og.Locus] = [  # Decoupled data
            single_element % og.Locus() for single_element in reversed_elements
        ]
        reversed_elements = o.list_reverse(reversed_elements)
        if self._move_duration:
            remainder_duration_beats: Fraction = Fraction(0)
            for single_element, single_locus in zip(reversed_elements, elements_locus):  # Duration doesn't change
                single_element._position_beats = single_locus._position_beats + remainder_duration_beats
                remainder_duration_beats += single_element._duration_beats - single_locus._duration_beats
        else:
            for single_element, single_locus in zip(reversed_elements, elements_locus):
                single_element << single_locus
        return clip._sort_items()



class Clean(Transformation):
    """`Transformation -> Clean`

    With time a `Clip` may accumulate redundant Elements, this method removes all those elements.

    Args:
        None.
    """
    def _single_transform(self, clip: 'Clip') -> 'Clip':
        unique_items: list[oe.Element] = []
        remove_items: list[oe.Element] = []
        for single_element in clip._items:
            for unique_element in unique_items:
                if single_element == unique_element:
                    remove_items.append(single_element)
                    break
            unique_items.append(single_element)
        clip.delete(remove_items, True)
        return clip._sort_items()



class Edit(Transformation):
    """`Transformation -> Edit`

    Allows the application of an edition on a targeted `Clip`
        
    Parameters
    ----------
    Locus() : The locus on the targeted `Clip` where the editions happens.
    Clip() : The `Clip` to be used as the source of the edition.
    """
    def __init__(self, locus: og.Locus = None, clip: oc.Clip = None):
        super().__init__()
        self.locus = og.Locus(locus)
        self.clip = oc.Clip(clip)



class Replace(Edit):
    """`Transformation -> Edit -> Replace`

    Allows the substitution on a target `Clip` locus by the source `Clip` duration.
        
    Parameters
    ----------
    Locus() : The locus on the targeted `Clip` where the editions happens.
    Clip() : The `Clip` to be used as the source of the edition.
    """
    def _single_transform(self, clip: 'Clip') -> 'Clip':
        clip //= self.locus
        clip += self.clip + self.locus % ra.Position(clip)
        return clip._sort_items()



class Insert(Edit):
    """`Transformation -> Edit -> Insert`

    Allows the insertion on a target `Clip` a locus defined by a source `Clip` duration.
        
    Parameters
    ----------
    Locus() : The locus on the targeted `Clip` where the editions happens.
    Clip() : The `Clip` to be used as the source of the edition.
    """
    def _single_transform(self, clip: 'Clip') -> 'Clip':
        clip += self.locus
        clip += self.clip + self.locus % ra.Position(clip)
        return clip._sort_items()



class Overlap(Edit):
    """`Transformation -> Edit -> Overlap`

    Allows the placing over a target `Clip` with a source `Clip` at a given position.
        
    Parameters
    ----------
    Locus() : The locus on the targeted `Clip` where the editions happens.
    Clip() : The `Clip` to be used as the source of the edition.
    """
    def _single_transform(self, clip: 'Clip') -> 'Clip':
        clip += self.clip + self.locus % ra.Position(clip)
        return clip._sort_items()
    


class Filter(Transformation):
    """`Transformation -> Filter`

    A `Filter` works exactly like a `Mask` with the difference of keeping just \
        the matching items and deleting everything else.

    Args:
        condition (Any): Sets a condition to be compared with `==` operator.
    """
    def __init__(self, *conditions):
        super().__init__()
        self.conditions = conditions


    def _single_transform(self, clip: 'Clip') -> 'Clip':
        clip.filter(*self.conditions)
        return clip._sort_items()



class Sort(Transformation):
    """`Transformation -> Sort`

    Sorts the contained items by a given parameter type.

    Args:
        parameter (type): Defines the given parameter type to sort by.
        reverse (bool): Reverses the sorting if `True`.
    """
    def __init__(self, parameter: type = og.Pitch, reverse: bool = False):
        super().__init__()
        self.parameter = parameter
        self.reverse = reverse


    def _single_transform(self, clip: 'Clip') -> 'Clip':
        original_positions: list[Fraction] = [
            element._position_beats for element in clip.elements_unmasked()
        ]
        compare = self.parameter()
        sorted_items: list = self._items.copy().sort(
            key=lambda x: x % compare
        )
        self << od.Pipe( sorted_items )
        if self.reverse:
            self._items.reverse()
        for index, element in enumerate(clip.elements_unmasked()):
            element._position_beats = original_positions[index]
        return clip._sort_items()



class Smooth(Transformation):
    """`Transformation -> Smooth`

    Adjusts each `Note` octave to have the closest pitch to the first, previous one or both.

    Args:
        algorithm_type (int): Sets the type of algorithm to be used accordingly to the next table:
            +------+---------------------------------------------------------------------------+
            | Type | Description                                                               |
            +------+---------------------------------------------------------------------------+
            | 1    | Considers both pitch distances, from the first note and the previous one. |
            | 2    | Considers only the previous note pitch distance.                          |
            | 3    | Considers only the first note pitch distance.                             |
            | 4    | Considers the middle_pitch in relation to the previous one.               |
            | 5    | Considers the middle_pitch in relation to the first note. (default)       |
            +------+---------------------------------------------------------------------------+
    """
    def __init__(self, algorithm_type: int = 5):
        super().__init__()
        self.algorithm_type = algorithm_type


    def _single_transform(self, clip: 'Clip') -> 'Clip':
        first_pitch: int | None = None
        previous_pitch: int | None = None
        for note in clip.elements_unmasked():
            if isinstance(note, (oe.Note, oe.Polyphony, oe.Polyrhythm)):    # Only Notes have Pitch
                if self.algorithm_type < 4:
                    note_pitch: int = note._pitch.get_absolute_pitch()
                    if first_pitch is None:
                        previous_pitch = first_pitch = note_pitch
                    else:
                        delta_pitch: int = note_pitch
                        if self.algorithm_type == 3:
                            delta_pitch -= first_pitch
                        else:
                            delta_pitch -= previous_pitch
                        octave_offset: int = delta_pitch // 12
                        remaining_delta: int = delta_pitch % 12
                        if remaining_delta > 6:
                            octave_offset += 1
                        elif remaining_delta < -6:
                            octave_offset -= 1
                        if self.algorithm_type == 1:
                            expected_pitch: int = note_pitch - octave_offset * 12
                            alternative_pitch: int = expected_pitch
                            if first_pitch > expected_pitch:
                                alternative_pitch += 12
                            else:
                                alternative_pitch -= 12
                            delta_expected_pitch: int = abs(expected_pitch - first_pitch) + abs(expected_pitch - previous_pitch)
                            delta_alternative_pitch: int = abs(alternative_pitch - first_pitch) + abs(alternative_pitch - previous_pitch)
                            if delta_alternative_pitch < delta_expected_pitch:
                                octave_offset -= (alternative_pitch - expected_pitch) // 12
                        note -= ou.Octave(octave_offset)
                        previous_pitch = note_pitch - octave_offset * 12
                else:   # center pitch based
                    note_pitch: int = note.pitch_centroid()
                    if note_pitch >= 0:
                        if first_pitch is None:
                            previous_pitch = first_pitch = note_pitch
                        else:
                            if note_pitch > previous_pitch:
                                above_pitch: int = note_pitch
                                while note_pitch > previous_pitch:
                                    above_pitch = note_pitch
                                    note_pitch = note.decrease_pitch_centroid().pitch_centroid()
                                if above_pitch - previous_pitch <= previous_pitch - note_pitch:
                                    note_pitch = note.increase_pitch_centroid().pitch_centroid()
                            elif note_pitch < previous_pitch:
                                below_pitch: int = note_pitch
                                while note_pitch < previous_pitch:
                                    below_pitch = note_pitch
                                    note_pitch = note.increase_pitch_centroid().pitch_centroid()
                                if previous_pitch - below_pitch <= note_pitch - previous_pitch:
                                    note_pitch = note.decrease_pitch_centroid().pitch_centroid()
                        if self.algorithm_type == 4:
                            previous_pitch = note_pitch
        return clip._sort_items()



class Slur(Transformation):
    """`Transformation -> Slur`

    Changes the note `Gate` in order to crate a small overlap.

    Args:
        gate (float): Can be given a different gate from 1.05, de default.
    """
    def __init__(self, gate: float = 1.05):
        super().__init__()
        self.gate = gate


    def _single_transform(self, clip: 'Clip') -> 'Clip':
        last_element = None
        for item in clip.elements_unmasked():
            if isinstance(item, oe.Note):
                if last_element is not None:
                    last_element << ra.Gate(self.gate)
                last_element = item
        return clip._sort_items()



class Join(Transformation):
    """`Transformation -> Join`

    Joins all same type notes with the same `Pitch` as a single `Note`, from left to right.

    Args:
        decompose (bool): If `True`, decomposes elements derived from `Note` first (the default).
        strict (bool): If `True`, the finish position of the previous note has to match the start position
        of the next one (the default).
    """
    def __init__(self, decompose: bool = True, strict: bool = True):
        super().__init__()
        self.decompose = decompose
        self.strict = strict


    def _single_transform(self, clip: 'Clip') -> 'Clip':
        if self.decompose: clip << oa.Decompose()
        clip_notes: list[oe.Note] = [
            single_note for single_note in clip.elements_unmasked() if type(single_note) is oe.Note
        ]
        joined_notes: list[oe.Note] = []
        last_extended_notes: dict[int, oe.Note] = {}
        for single_note in clip_notes:
            note_channel_pitch: int = single_note._channel_0 << 8 | single_note._pitch.get_absolute_pitch()
            if note_channel_pitch in last_extended_notes:
                homologous_note: oe.Note = last_extended_notes[note_channel_pitch]
                homologous_note_finish_position_beats: Fraction = homologous_note.finish()._rational
                single_note_start_position_beats: Fraction = single_note._position_beats
                single_note_finish_position_beats: Fraction = single_note.finish()._rational
                if single_note_start_position_beats == homologous_note_finish_position_beats:
                    homologous_note._duration_beats += single_note._duration_beats
                    joined_notes.append(single_note)
                elif not self.strict and single_note_finish_position_beats > homologous_note_finish_position_beats:
                    homologous_note._duration_beats += single_note_finish_position_beats - homologous_note_finish_position_beats
                else:
                    last_extended_notes[note_channel_pitch] = single_note
            else:
                last_extended_notes[note_channel_pitch] = single_note   # Overrides previous existing notes (sorted by position)
        clip.delete(joined_notes)
        return clip._sort_items()



class Oscillate(Transformation):
    """`Transformation -> Oscillate`

    Applies for each item element the value at the given position given by the oscillator function at
    that same position.

    Args:
        amplitude (int): Amplitude of the wave.
        wavelength (float): The length of the wave in note value.
        offset (int): Sets the horizontal axis of the wave.
        phase (int): Sets the starting degree of the wave.
        parameter (type): The parameter used as the one being automated by the wave.
    """
    def __init__(self, amplitude: int = 63, wavelength: float = 1/1, offset: int = 0, phase: int = 0,
                 parameter: type = None):
        super().__init__()
        self.amplitude = amplitude
        self.wavelength = wavelength
        self.offset = offset
        self.phase = phase
        self.parameter = parameter


    def _single_transform(self, clip: 'Clip') -> 'Clip':
        amplitude = self.amplitude
        wavelength = self.wavelength
        offset = self.offset
        phase = self.phase
        parameter = self.parameter
        for single_element in clip.elements_unmasked():
            element_position: ra.Position = single_element % ra.Position()
            wavelength_duration: Fraction = ra.Duration(wavelength)._rational
            wavelength_position: Fraction = element_position % ra.Duration() % Fraction()
            wavelength_ratio: Fraction = wavelength_position / wavelength_duration
            # The default unit of measurement of Position and Length is in Measures !!
            wave_phase: float = float(wavelength_ratio * 360 + phase)   # degrees
            # int * float results in a float
            # Fraction * float results in a float
            # Fraction * Fraction results in a Fraction
            value: int = int(amplitude * math.sin(math.radians(wave_phase)))
            value += offset
            if parameter is not None:
                single_element << parameter(value)
            else:
                single_element << value # Most of the time
        return clip._sort_items()



class Automate(Transformation):
    """`Transformation -> Automate`

    Distributes the values given by the Steps pattern in a way very like the stepper Drum Machine fashion.

    Args:
        values (list[int]): The automation values at the triggered steps.
        pattern (str): A string where the 1s in it are where the triggered midi messages are.
        automation (Any): The type of automation wanted, like, Aftertouch, PitchBend or ControlChange,
        the last one being the default.
        interpolate (bool): Does an interpolation per `Step` between the multiple triggered steps.
    """
    def __init__(self, values: list[int] = [100, 70, 30, 100],
                 pattern: str = "1... 1... 1... 1...", automation: Any = "Modulation", interpolate: bool = True):
        super().__init__()
        self.values = values
        self.pattern = pattern
        self.automation = automation
        self.interpolate = interpolate


    def _single_transform(self, clip: 'Clip') -> 'Clip':
        values = self.values
        pattern = self.pattern
        automation = self.automation
        interpolate = self.interpolate
        if isinstance(pattern, str):
            # ControlChange, PitchBend adn Aftertouch Elements have already 1 Step of Duration
            if isinstance(automation, oe.Aftertouch):
                automate_element: oe.Element = \
                    oe.Aftertouch()._set_owner_clip(clip) \
                    << automation
                # Ensure values is a non-empty list with only integers ≥ 0
                if not (isinstance(values, list) and values and all(isinstance(v, int) for v in values)):
                    values = [30, 70, 50, 0]
            elif isinstance(automation, oe.PitchBend) or automation is None:  # Pitch Bend, special case
                automate_element: oe.Element = \
                    oe.PitchBend()._set_owner_clip(clip) \
                    << automation
                # Ensure values is a non-empty list with only integers ≥ 0
                if not (isinstance(values, list) and values and all(isinstance(v, int) for v in values)):
                    values = [-20*64, -70*64, -50*64, 0*64]
            else:
                automate_element: oe.Element = \
                    oe.ControlChange()._set_owner_clip(clip) \
                    << automation
                # Ensure values is a non-empty list with only integers ≥ 0
                if not (isinstance(values, list) and values and all(isinstance(v, int) and v >= 0 for v in values)):
                    values = [80, 50, 30, 100]
            pattern_values = []
            value_index = 0  # Keep track of which value to use
            for char in pattern.replace(" ", "").replace("-", ""):
                if char == "1":
                    pattern_values.append(values[value_index])
                    value_index = (value_index + 1) % len(values)  # Cycle through values
                else:
                    pattern_values.append(None)  # Empty slots
            automation = pattern_values[:] # makes a copy of pattern_values
            if interpolate:
                # Find indices of known values
                known_indices = [i for i, val in enumerate(pattern_values) if val is not None]
                if not known_indices:
                    raise ValueError("List must contain at least one integer.")
                else:
                    automation = clip._interpolate_list(known_indices, pattern_values)
            position_steps: ra.Steps = ra.Steps(0)
            for value in automation:
                if value is not None:   # None adds no Element
                    clip += automate_element << value << position_steps
                position_steps += 1
        return clip._sort_items()



class Stepper(Transformation):
    """`Transformation -> Stepper`

    Sets the steps in a Drum Machine for a given `Element`. The default element is `Note()` for None.

    Args:
        pattern (str): A string where the 1s in it set where the triggered steps are.
        element (Element): A element or any respective parameter that sets each element.
    """
    def __init__(self, pattern: str = "1... 1... 1... 1...", element: 'Element' = None):
        super().__init__()
        self.pattern = pattern
        self.element = element


    def _single_transform(self, clip: 'Clip') -> 'Clip':
        if isinstance(self.pattern, str):
            # Fraction sets the Duration in Steps
            element_element: oe.Note = \
                oe.Note()._set_owner_clip(clip) \
                << Fraction(1) << self.element 
            steps_place = o.string_to_list(self.pattern)
            position_steps: ra.Steps = ra.Steps(0)
            for single_step in steps_place:
                if single_step == 1:
                    clip += element_element << position_steps
                position_steps += 1
        return clip._sort_items()



class Quantize(Transformation):
    """`Transformation -> Quantize`

    Quantizes a `Clip` by a given amount from 0.0 to 1.0.

    Args:
        amount (float): The amount of quantization to apply from 0.0 to 1.0.
        quantize_duration (bool): Includes the quantization of the `Duration` too.
    """
    def __init__(self, amount: float = 1.0, quantize_duration: bool = False):
        super().__init__()
        self.amount = amount
        self.quantize_duration = quantize_duration


    def _single_transform(self, clip: 'Clip') -> 'Clip':
        quantization_beats: Fraction = og.settings._quantization    # Quantization is a Beats value already
        amount_rational: Fraction = ra.Amount(self.amount) % Fraction()
        for single_element in clip.elements_unmasked():
            # Position On
            element_position_on: Fraction = single_element._position_beats
            unquantized_amount: Fraction = element_position_on % quantization_beats
            quantization_limit: int = round(unquantized_amount / quantization_beats)
            position_on_offset: Fraction = (quantization_limit * quantization_beats - unquantized_amount) * amount_rational
            single_element._position_beats += position_on_offset
            # Position Off
            if self.quantize_duration:
                element_position_off: Fraction = single_element._position_beats + single_element._duration_beats
                unquantized_amount = element_position_off % quantization_beats
                quantization_limit = round(unquantized_amount / quantization_beats)
                position_off_offset: Fraction = (quantization_limit * quantization_beats - unquantized_amount) * amount_rational
                single_element._duration_beats += position_off_offset
                while single_element._duration_beats <= Fraction(0):
                    single_element._duration_beats += quantization_beats
        return clip._sort_items()



class IteratedTransformation(Transformation):
    """`Transformation -> IteratedTransformation`

    This class allows the transformation of the `Clip` based on chaotic input in an iterative fashion.

    Args:
        pre_filter (Callable[['oc.Clip', 'oc.Clip'], bool]) : Function that selects the input clips.
        post_process (Callable[['oc.Clip'], 'oc.Clip']) : Function that manipulates the output solution.
        max_tries (int) : The maximum amount of tries to find a `Clip` solution.
        no_repeats (bool): Doesn't let repetitions of past outputted solutions.
        freeze_at (int): Keeps a given solution at `i` as the only outputted solution.
    """
    def __init__(self,
                 no_repeats: bool = False,
                 pre_filter: Optional[Callable[['oc.Clip', 'oc.Clip'], bool]] = None,
                 post_process: Optional[Callable[['oc.Clip'], 'oc.Clip']] = None,
                 max_tries: int = 4, freeze_at: int = -1):
        self._iterations: list[oc.Clip] = []
        self.no_repeats: bool = no_repeats
        self.pre_filter: Callable[['oc.Clip', 'oc.Clip'], bool] | None = pre_filter
        self.post_process: Callable[['oc.Clip'], 'oc.Clip'] | None = post_process
        self.max_tries: int = max_tries
        self.freeze_at: int = freeze_at
        super().__init__()

        
    def new_iteration(self, iterations: list['oc.Clip']) -> Union['oc.Clip', 'ol.Null']:
        """`IteratedTransformation` uses the same starting clip as seed"""
        transform: oc.Clip = self.transform(iterations[0].copy()) # Decouples
        if isinstance(transform, ol.Null):
            return ol.Null()
        return transform


    def restart(self, *parameters) -> Self:
        self._iterations = []
        return super().restart(*parameters)

    
    def reset(self, *parameters) -> Self:
        self._iterations = []
        return super().reset(*parameters)
    
    
    def transform(self, clip: 'oc.Clip') -> Union['oc.Clip', 'ol.Null']:
        self._index += 1    # Each new_composition is added to the list, so, the index has to increase
        for _ in range(self.max_tries):        # Seeks a non-empty iteration
            candidate: oc.Clip = clip.copy()    # Decouples from clip
            candidate = self._single_transform(candidate)
            if not isinstance(candidate, ol.Null): # Only valid candidates can be considered as solutions
                if not callable(self.pre_filter) or self.pre_filter(candidate, clip):
                    if callable(self.post_process):
                        candidate = self.post_process(candidate)
                    if not self.no_repeats or not candidate in self._iterations:
                        if isinstance(self._chained_operand, Transformation):
                            candidate = self._chained_operand.transform(candidate)   # Recursive!
                        if isinstance(candidate, ol.Null):
                            continue
                        self._iterations.append(candidate)
                        return clip << candidate
        self._iterations.append(clip.copy()) # Adds the original clip
        return ol.Null()



class ISweep(IteratedTransformation):
    """`Transformation -> IteratedTransformation -> ISweep`
    
    Exhaustively sweeps a function across a sequence of integer indices.

    The current index is passed to the function together with the original
    Clip, producing a successive variation.

    Args:
        Callable[[Clip, int], Clip]: Function receiving the original Clip
            and the current sweep index, returning a varied Clip.
        pre_filter (Callable[['oc.Clip', 'oc.Clip'], bool]) : Function that selects the input clips.
        post_process (Callable[['oc.Clip'], 'oc.Clip']) : Function that manipulates the output solution.
        max_tries (int) : The maximum amount of tries to find a `Clip` solution.
        no_repeats (bool): Doesn't let repetitions of past outputted solutions.
        freeze_at (int): Keeps a given solution at `i` as the only outputted solution.
    """
    def __init__(self, sweeper: Callable[['Clip', int], 'Clip'] = None,
                 no_repeats: bool = False,
                 pre_filter: Optional[Callable[['oc.Clip', 'oc.Clip'], bool]] = None,
                 post_process: Optional[Callable[['oc.Clip'], 'oc.Clip']] = None,
                 max_tries: int = 20, freeze_at: int = -1):
        super().__init__(no_repeats, pre_filter, post_process, max_tries, freeze_at)
        self.sweeper: Callable[[Clip, int], Clip] = sweeper


    def _single_transform(self, clip: 'oc.Clip') -> Union['oc.Clip', 'ol.Null']:
        if self.sweeper is not None:
            return clip << self.sweeper(clip, self._index)
        return ol.Null()    # No function no result



class IMultiFrame(IteratedTransformation):
    """`Transformation -> IteratedTransformation -> IMultiFrame`

    This class allows the setting of the `Clip` with multiple frames at once.

    Args:
        frames (list[Frame]) : A list of frames to be applied in one go. These frames should represent chaotic data.
        pre_filter (Callable[['oc.Clip', 'oc.Clip'], bool]) : Function that selects the input clips.
        post_process (Callable[['oc.Clip'], 'oc.Clip']) : Function that manipulates the output solution.
        max_tries (int) : The maximum amount of tries to find a `Clip` solution.
        no_repeats (bool): Doesn't let repetitions of past outputted solutions.
        freeze_at (int): Keeps a given solution at `i` as the only outputted solution.
    """
    def __init__(self, frames: list[of.Frame] = [of.Chance()**ou.Degree(1)],
                 no_repeats: bool = False,
                 pre_filter: Optional[Callable[['oc.Clip', 'oc.Clip'], bool]] = None,
                 post_process: Optional[Callable[['oc.Clip'], 'oc.Clip']] = None,
                 max_tries: int = 20, freeze_at: int = -1):
        super().__init__(no_repeats, pre_filter, post_process, max_tries, freeze_at)
        self.frames: list[ot.Tamer] = frames


    def _single_transform(self, clip: 'oc.Clip') -> Union['oc.Clip', 'ol.Null']:
        for single_frame in self.frames:
            clip << single_frame
        return clip


    def restart(self, *parameters) -> Self:
        for single_frame in self.frames:
            single_frame.restart()
        return super().restart(*parameters)

    
    def reset(self, *parameters) -> Self:
        for single_frame in self.frames:
            single_frame.reset()
        return super().reset(*parameters)



class IFrame(IteratedTransformation):
    """`Transformation -> IteratedTransformation -> IFrame`

    This class uses a framed Chaos to the iterated transformation.

    Args:
        frame (Frame) : A Frame with a chaotic component like `Chance` or `Generate` among others that change per call.
        pre_filter (Callable[['oc.Clip', 'oc.Clip'], bool]) : Function that selects the input clips.
        post_process (Callable[['oc.Clip'], 'oc.Clip']) : Function that manipulates the output solution.
        max_tries (int) : The maximum amount of tries to find a `Clip` solution.
        no_repeats (bool): Doesn't let repetitions of past outputted solutions.
        freeze_at (int): Keeps a given solution at `i` as the only outputted solution.
    """
    def __init__(self, frame: of.Frame = of.Chance()**ou.Degree(1),
                 no_repeats: bool = False,
                 pre_filter: Optional[Callable[['oc.Clip', 'oc.Clip'], bool]] = None,
                 post_process: Optional[Callable[['oc.Clip'], 'oc.Clip']] = None,
                 max_tries: int = 50, freeze_at: int = -1):
        super().__init__(no_repeats, pre_filter, post_process, max_tries, freeze_at)
        self.frame: ot.Tamer = frame


    def restart(self, *parameters) -> Self:
        self.frame.restart()
        return super().restart(*parameters)

    
    def reset(self, *parameters) -> Self:
        self.frame.reset()
        return super().reset(*parameters)



class ISet(IFrame):
    """`Transformation -> IteratedTransformation -> IFrame -> ISet`

    This class *sets* a framed Chaos to the given `Clip` to be transformed.

    Args:
        frame (Frame) : A Frame with a chaotic component like `Chance` or `Generate` among others that change per call.
        pre_filter (Callable[['oc.Clip', 'oc.Clip'], bool]) : Function that selects the input clips.
        post_process (Callable[['oc.Clip'], 'oc.Clip']) : Function that manipulates the output solution.
        max_tries (int) : The maximum amount of tries to find a `Clip` solution.
        no_repeats (bool): Doesn't let repetitions of past outputted solutions.
        freeze_at (int): Keeps a given solution at `i` as the only outputted solution.
    """
    def _single_transform(self, clip: 'oc.Clip') -> Union['oc.Clip', 'ol.Null']:
        return clip.__lshift__(self.frame)  # The Clip is already decoupled



class IAdd(IFrame):
    """`Transformation -> IteratedTransformation -> IFrame -> IAdd`

    This class *adds* a framed Chaos to the given `Clip` to be transformed.

    Args:
        frame (Frame) : A Frame with a chaotic component like `Chance` or `Generate` among others that change per call.
        pre_filter (Callable[['oc.Clip', 'oc.Clip'], bool]) : Function that selects the input clips.
        post_process (Callable[['oc.Clip'], 'oc.Clip']) : Function that manipulates the output solution.
        max_tries (int) : The maximum amount of tries to find a `Clip` solution.
        no_repeats (bool): Doesn't let repetitions of past outputted solutions.
        freeze_at (int): Keeps a given solution at `i` as the only outputted solution.
    """
    def _single_transform(self, clip: 'oc.Clip') -> Union['oc.Clip', 'ol.Null']:
        return clip.__iadd__(self.frame)    # The Clip is already decoupled



class ISub(IFrame):
    """`Transformation -> IteratedTransformation -> IFrame -> ISub`

    This class *subtracts* a framed Chaos to the given `Clip` to be transformed.

    Args:
        frame (Frame) : A Frame with a chaotic component like `Chance` or `Generate` among others that change per call.
        pre_filter (Callable[['oc.Clip', 'oc.Clip'], bool]) : Function that selects the input clips.
        post_process (Callable[['oc.Clip'], 'oc.Clip']) : Function that manipulates the output solution.
        max_tries (int) : The maximum amount of tries to find a `Clip` solution.
        no_repeats (bool): Doesn't let repetitions of past outputted solutions.
        freeze_at (int): Keeps a given solution at `i` as the only outputted solution.
    """
    def _single_transform(self, clip: 'oc.Clip') -> Union['oc.Clip', 'ol.Null']:
        return clip.__isub__(self.frame)    # The Clip is already decoupled



class ITame(IteratedTransformation):
    """`Transformation -> IteratedTransformation -> ITame`

    This class adds a tamed Chaos to the iterated transformation.

    Args:
        tamer (Tamer) : The chaotic operand that will be the source if information for each iteration,
            its default value is `ot.Untamed(ra.Seed(340))`
        pre_filter (Callable[['oc.Clip', 'oc.Clip'], bool]) : Function that selects the input clips.
        post_process (Callable[['oc.Clip'], 'oc.Clip']) : Function that manipulates the output solution.
        max_tries (int) : The maximum amount of tries to find a `Clip` solution.
        no_repeats (bool): Doesn't let repetitions of past outputted solutions.
        freeze_at (int): Keeps a given solution at `i` as the only outputted solution.
    """
    def __init__(self,
                 tamer: ot.Tamer | None = None,
                 no_repeats: bool = False,
                 pre_filter: Optional[Callable[['oc.Clip', 'oc.Clip'], bool]] = None,
                 post_process: Optional[Callable[['oc.Clip'], 'oc.Clip']] = None,
                 max_tries: int = 4, freeze_at: int = -1):
        super().__init__(no_repeats, pre_filter, post_process, max_tries, freeze_at)
        self.tamer: ot.Tamer = tamer
        if tamer is None:
            self.tamer = ot.Untamed(ra.Seed(340))


    def restart(self, *parameters) -> Self:
        self.tamer.restart(*parameters)
        return super().restart(*parameters)

    
    def reset(self, *parameters) -> Self:
        self.tamer.reset(*parameters)
        return super().reset(*parameters)
    

    def __imul__(self, value: Any) -> Self:
        match value:
            case int():
                self.tamer.__imul__(value)
            case _:
                super().__imul__(value)
        return self



class IVariate(ITame):
    """`Transformation -> IteratedTransformation -> ITame -> IVariate`

    This transformation respects the topology. The note count and relationships stay untouched;
    it only changes continuous space (pitch, timing, velocity), **only** the `Element` parameters.

    Args:
        tamer (Tamer) : The chaotic operand that will be the source if information for each iteration,
            its default value is `ot.Untamed(ra.Seed(340))`
        pre_filter (Callable[['oc.Clip', 'oc.Clip'], bool]) : Function that selects the input clips.
        post_process (Callable[['oc.Clip'], 'oc.Clip']) : Function that manipulates the output solution.
        max_tries (int) : The maximum amount of tries to find a `Clip` solution.
        no_repeats (bool): Doesn't let repetitions of past outputted solutions.
        freeze_at (int): Keeps a given solution at `i` as the only outputted solution.
    """
    pass



class ISplitDuration(IVariate):
    """`Transformation -> IteratedTransformation -> ITame -> IVariate -> ISplitDuration`

    Adds splits to the `Clip` elements resulting in the given amount of durations (elements).

    Args:
        durations (int) : The amount of durations, or elements, the splitting will result in.
        tamer (Tamer) : The chaotic operand that will be the source if information for each iteration,
            its default value is `ot.Untamed(ra.Seed(340))`
        pre_filter (Callable[['oc.Clip', 'oc.Clip'], bool]) : Function that selects the input clips.
        post_process (Callable[['oc.Clip'], 'oc.Clip']) : Function that manipulates the output solution.
        max_tries (int) : The maximum amount of tries to find a `Clip` solution.
        no_repeats (bool): Doesn't let repetitions of past outputted solutions.
        freeze_at (int): Keeps a given solution at `i` as the only outputted solution.
    """
    def __init__(self, durations: int = 8,
                 tamer: ot.Tamer | None = None,
                 no_repeats: bool = False,
                 pre_filter: Optional[Callable[['oc.Clip', 'oc.Clip'], bool]] = None,
                 post_process: Optional[Callable[['oc.Clip'], 'oc.Clip']] = None,
                 max_tries: int = 100, freeze_at: int = -1):
        super().__init__(tamer, no_repeats, pre_filter, post_process, max_tries, freeze_at)
        self.durations: int = durations


    def _single_transform(self, clip: 'oc.Clip') -> Union['oc.Clip', 'ol.Null']:
        quantization_beats: Fraction = og.settings._quantization    # Quantization is a Beats value already
        total_duration_beats = Fraction(0)
        for single_element in clip.elements_unmasked():
            total_duration_beats += single_element._duration_beats
        if total_duration_beats > 0:
            try_i: int = 0
            while try_i < 100:
                iteration_clip: oc.Clip = clip.copy()  # Decouples from the `clip`
                try_j: int = 0
                while iteration_clip.len() < self.durations and try_j < 100 * 2:
                    continuous_split_step: int = self.tamer % int()
                    continuous_split_beat: Fraction = quantization_beats * continuous_split_step % total_duration_beats
                    continuous_start_beat = Fraction(0)
                    for single_element in iteration_clip.elements_unmasked():
                        continuous_finish_beat = continuous_start_beat + single_element._duration_beats
                        if continuous_split_beat < continuous_finish_beat:
                            if continuous_split_beat > continuous_start_beat:
                                element_split_position: ra.Position = single_element % ra.Position()
                                element_split_position += continuous_split_beat - continuous_start_beat
                                single_element //= element_split_position
                            break
                        continuous_start_beat = continuous_finish_beat
                    if iteration_clip.len() == self.durations:
                        clip << iteration_clip  # `clip` has to carry the solution
                        return clip._sort_items() # Safe code
                    try_j += 1
                try_i += 1
        return ol.Null()    # Tags as solution not found



class IShuffleLocus(IVariate):
    """`Transformation -> IteratedTransformation -> ITame -> IVariate -> IShuffleLocus`

    This class shuffles the multiple locus around.

    Args:
        tamer (Tamer) : The chaotic operand that will be the source if information for each iteration,
            its default value is `ot.Untamed(ra.Seed(340))`
        pre_filter (Callable[['oc.Clip', 'oc.Clip'], bool]) : Function that selects the input clips.
        post_process (Callable[['oc.Clip'], 'oc.Clip']) : Function that manipulates the output solution.
        max_tries (int) : The maximum amount of tries to find a `Clip` solution.
        no_repeats (bool): Doesn't let repetitions of past outputted solutions.
        freeze_at (int): Keeps a given solution at `i` as the only outputted solution.
    """
    def _single_transform(self, clip: 'oc.Clip') -> Union['oc.Clip', 'ol.Null']:
        unmasked_element: list[oe.Element] = clip.elements_unmasked()
        original_loci: list[og.Locus] = [
            single_element % og.Locus() for single_element in unmasked_element
        ]
        shuffled_loci: list[og.Locus] = []
        while original_loci:
            pick_index: int = self.tamer % int() % len(original_loci)
            shuffled_loci.append(
                original_loci.pop(pick_index)
            )
        for single_element, locus in zip(unmasked_element, shuffled_loci):
            single_element << locus
        return clip._sort_items()



class IShuffleDuration(IVariate):
    """`Transformation -> IteratedTransformation -> ITame -> IVariate -> IShuffleDuration`

    Moves the existent durations around while preserving the relative positions to them.

    Args:
        tamer (Tamer) : The chaotic operand that will be the source if information for each iteration,
            its default value is `ot.Untamed(ra.Seed(340))`
        pre_filter (Callable[['oc.Clip', 'oc.Clip'], bool]) : Function that selects the input clips.
        post_process (Callable[['oc.Clip'], 'oc.Clip']) : Function that manipulates the output solution.
        max_tries (int) : The maximum amount of tries to find a `Clip` solution.
        no_repeats (bool): Doesn't let repetitions of past outputted solutions.
        freeze_at (int): Keeps a given solution at `i` as the only outputted solution.
    """
    def _get_durations_beats(self, clip: 'oc.Clip') -> list[Fraction]:
        choosable_durations_beats: list[Fraction] = []
        for single_element in clip.elements_unmasked():
            choosable_durations_beats.append(single_element._duration_beats)
        return choosable_durations_beats

    
    def _shuffle_durations_beats(self, clip: 'oc.Clip') -> list[Fraction]:
        durations_beats: list[Fraction] = []
        pickable_durations_beats: list[Fraction] = self._get_durations_beats(clip)
        while pickable_durations_beats:
            pick_index: int = self.tamer % int() % len(pickable_durations_beats)
            durations_beats.append(
                pickable_durations_beats.pop(pick_index)
            )
        return durations_beats


    def _single_transform(self, clip: 'oc.Clip') -> Union['oc.Clip', 'ol.Null']:
        shuffled_durations_beats: list[Fraction] = self._shuffle_durations_beats(clip)
        if shuffled_durations_beats:
            iteration_clip: oc.Clip = clip.copy()
            position_offset: Fraction = Fraction(0)
            durations_index: int = 0
            for single_element in iteration_clip._items:
                single_element._position_beats += position_offset   # Moves masked elements
                if not single_element._masked:
                    duration_beats: Fraction = shuffled_durations_beats[durations_index]
                    position_offset += duration_beats - single_element._duration_beats
                    single_element._duration_beats = duration_beats
                    durations_index += 1
            clip << iteration_clip
            return clip._sort_items()
        return ol.Null()    # Tags as invalid
    


class IChooseDuration(IShuffleDuration):
    """`Transformation -> IteratedTransformation -> ITame -> IVariate -> IShuffleDuration -> IChooseDuration`

    Chooses durations from a given list and sets the element durations with it while preserving the relative positions.

    Args:
        durations (list) : A given list of durations to pick from.
        tamer (Tamer) : The chaotic operand that will be the source if information for each iteration,
            its default value is `ot.Untamed(ra.Seed(340))`
        pre_filter (Callable[['oc.Clip', 'oc.Clip'], bool]) : Function that selects the input clips.
        post_process (Callable[['oc.Clip'], 'oc.Clip']) : Function that manipulates the output solution.
        max_tries (int) : The maximum amount of tries to find a `Clip` solution.
        no_repeats (bool): Doesn't let repetitions of past outputted solutions.
        freeze_at (int): Keeps a given solution at `i` as the only outputted solution.
    """
    def __init__(self,
                 durations: list[Any] = [1/2, 1/4, 1/8, 1/16],
                 tamer: ot.Tamer | None = None,
                 no_repeats: bool = False,
                 pre_filter: Optional[Callable[['oc.Clip', 'oc.Clip'], bool]] = None,
                 post_process: Optional[Callable[['oc.Clip'], 'oc.Clip']] = None,
                 max_tries: int = 20, freeze_at: int = -1):
        super().__init__(tamer, no_repeats, pre_filter, post_process, max_tries, freeze_at)
        self.durations: list[Any] = durations


    def _get_durations_beats(self, clip: 'oc.Clip') -> list[Fraction]:
        choosable_durations_beats: list[Fraction] = []
        for duration in self.durations:
            duration_beats: Fraction = ra.Duration(clip, duration)._rational
            if duration_beats > 0:
                choosable_durations_beats.append(duration_beats)
        return choosable_durations_beats
    
    
    def _shuffle_durations_beats(self, clip: 'oc.Clip') -> list[Fraction]:
        shuffled_durations_beats: list[Fraction] = []
        if self.durations:
            available_durations_beats: list[Fraction] = self._get_durations_beats(clip)
            if available_durations_beats:
                clip_unmasked_durations_beats: list[Fraction] = clip % [Fraction()]
                clip_unmasked_durations_len = len(clip_unmasked_durations_beats)
                clip_unmasked_durations_sum_beats: Fraction = sum(clip_unmasked_durations_beats)
                max_tries: int = 100
                while not shuffled_durations_beats and max_tries > 0:
                    fitting_durations_beats: list[Fraction] = available_durations_beats.copy()
                    remaining_duration_beats: Fraction = clip_unmasked_durations_sum_beats
                    for duration_i in range(clip_unmasked_durations_len):
                        if duration_i < clip_unmasked_durations_len - 1:
                            fitting_durations_beats = [
                                single_duration_beats for single_duration_beats in fitting_durations_beats
                                if single_duration_beats < remaining_duration_beats
                            ]
                            if fitting_durations_beats:  # Fitting lengths available
                                duration_index: int = self.tamer % int() % len(fitting_durations_beats)
                                duration_beats: Fraction = fitting_durations_beats[duration_index]
                                shuffled_durations_beats.append(duration_beats)
                                remaining_duration_beats -= duration_beats
                                continue
                        elif remaining_duration_beats in fitting_durations_beats:
                            # Found `single_duration_beats == remaining_duration_beats`
                            shuffled_durations_beats.append(remaining_duration_beats)
                            break
                        shuffled_durations_beats = []    # Clears cumulated durations_beats
                        break   # Couldn't generate a durations list, try again
                    max_tries -= 1  # Avoids endless loop
        return shuffled_durations_beats
        
    

class ISwapDuration(IVariate):
    """`Transformation -> IteratedTransformation -> ITame -> IVariate -> ISwapDuration`

    Swaps subsequent elements durations but it doesn't necessarily preserve all relative positions.

    Args:
        tamer (Tamer) : The chaotic operand that will be the source if information for each iteration,
            its default value is `ot.Untamed(ra.Seed(340))`
        pre_filter (Callable[['oc.Clip', 'oc.Clip'], bool]) : Function that selects the input clips.
        post_process (Callable[['oc.Clip'], 'oc.Clip']) : Function that manipulates the output solution.
        max_tries (int) : The maximum amount of tries to find a `Clip` solution.
        no_repeats (bool): Doesn't let repetitions of past outputted solutions.
        freeze_at (int): Keeps a given solution at `i` as the only outputted solution.
    """
    def _single_transform(self, clip: 'oc.Clip') -> Union['oc.Clip', 'ol.Null']:
        clip_elements: list[oe.Element] = clip.elements_unmasked()
        clip_total_elements: int = len(clip_elements)
        if clip_total_elements > 1: # Need at least two in order to do the swapping
            indexes: list[int] = [
                i for i in range(clip_total_elements - 1)  # Has to be paired, last index not considered
            ]
            index_picks: list[int] = []
            for available_indexes in range(clip_total_elements - 1, 0, -1):
                index: int = self.tamer % int() % available_indexes
                index_picks.append(indexes.pop(index))
            for left_element_i in index_picks:
                if left_element_i + 1 < clip_total_elements:
                    do_swap: int = self.tamer % int() % 2  # Decides the swapping
                    if do_swap:
                        left_duration = clip_elements[left_element_i] % ra.Duration()
                        right_duration = clip_elements[left_element_i + 1] % ra.Duration()
                        # Direct setting on `seed_copy` elements
                        clip_elements[left_element_i] << right_duration
                        clip_elements[left_element_i + 1] << ra.LeftDuration(left_duration)
        return clip._sort_items()
    


class IShuffleParameter(IVariate):
    """`Transformation -> IteratedTransformation -> ITame -> IVariate -> IShuffleParameter`

    Shuffles a given parameter among the multiple elements in the clip.

    Args:
        parameter (Any) : The given parameter to shuffle around.
        tamer (Tamer) : The chaotic operand that will be the source if information for each iteration,
            its default value is `ot.Modulo(7, ch.SinX(340))**ot.Increase(1)`
        pre_filter (Callable[['oc.Clip', 'oc.Clip'], bool]) : Function that selects the input clips.
        post_process (Callable[['oc.Clip'], 'oc.Clip']) : Function that manipulates the output solution.
        max_tries (int) : The maximum amount of tries to find a `Clip` solution.
        no_repeats (bool): Doesn't let repetitions of past outputted solutions.
        freeze_at (int): Keeps a given solution at `i` as the only outputted solution.
    """
    def __init__(self, parameter: Any = ou.Degree(),
                 tamer: ot.Tamer | None = None,
                 no_repeats: bool = False,
                 pre_filter: Optional[Callable[['oc.Clip', 'oc.Clip'], bool]] = None,
                 post_process: Optional[Callable[['oc.Clip'], 'oc.Clip']] = None,
                 max_tries: int = 100, freeze_at: int = -1):
        super().__init__(tamer, no_repeats, pre_filter, post_process, max_tries, freeze_at)
        if tamer is None:
            self.tamer = ot.Modulo(7, ch.SinX(340))**ot.Increase(1)
        self.parameter: Any = parameter


    def _single_transform(self, clip: 'oc.Clip') -> Union['oc.Clip', 'ol.Null']:
        unmasked_elements: list[oe.Element] = clip.elements_unmasked()
        unmasked_len: int = len(unmasked_elements)
        parameters: list[Any] = [
            element % self.parameter for element in unmasked_elements
        ]
        parameter_picks: list[Any] = []
        for total_indexes in range(unmasked_len, 0, -1):
            index: int = self.tamer % int() % total_indexes
            parameter_picks.append(parameters.pop(index))
        for element, parameter in zip(unmasked_elements, parameter_picks):
            element << parameter
        return clip._sort_items()   # The Clip is already decoupled



class ISetParameter(IVariate):
    """`Transformation -> IteratedTransformation -> ITame -> IVariate -> ISetParameter`

    Applies to each element the *chaotized* parameter or to all elements at once if `global_setting` is `True`.

    Args:
        parameter (Any) : The given parameter to shuffle around.
        global_setting (bool) : If True applies the single parameter to all at once.
        tamer (Tamer) : The chaotic operand that will be the source if information for each iteration,
            its default value is `ot.Modulo(7, ch.SinX(340))**ot.Increase(1)`
        pre_filter (Callable[['oc.Clip', 'oc.Clip'], bool]) : Function that selects the input clips.
        post_process (Callable[['oc.Clip'], 'oc.Clip']) : Function that manipulates the output solution.
        max_tries (int) : The maximum amount of tries to find a `Clip` solution.
        no_repeats (bool): Doesn't let repetitions of past outputted solutions.
        freeze_at (int): Keeps a given solution at `i` as the only outputted solution.
    """
    def __init__(self, parameter: o.Operand = ou.Degree(),
                 global_setting: bool = False,
                 tamer: ot.Tamer | None = None,
                 no_repeats: bool = False,
                 pre_filter: Optional[Callable[['oc.Clip', 'oc.Clip'], bool]] = None,
                 post_process: Optional[Callable[['oc.Clip'], 'oc.Clip']] = None,
                 max_tries: int = 100, freeze_at: int = -1):
        super().__init__(tamer, no_repeats, pre_filter, post_process, max_tries, freeze_at)
        if tamer is None:
            self.tamer = ot.Modulo(7, ch.SinX(340))**ot.Increase(1)
        self.parameter: o.Operand = parameter
        self.global_setting: bool = global_setting


    def _single_transform(self, clip: 'oc.Clip') -> Union['oc.Clip', 'ol.Null']:
        if self.global_setting:
            global_parameter = self.tamer._chaos.chaoticize()
            operand = self.parameter.copy(global_parameter)  # copy guarantees operand decoupling
            clip << operand
        else:
            for element in clip.elements_unmasked():
                parameter = self.tamer._chaos.chaoticize()
                operand = self.parameter.copy(parameter)     # copy guarantees operand decoupling
                element << operand
        return clip._sort_items()   # The Clip is already decoupled



class IChooseParameter(IVariate):
    """`Transformation -> IteratedTransformation -> ITame -> IVariate -> IChooseParameter`

    Choses a parameter from parameters for each `Clip` element.

    Args:
        parameter (Any) : The given parameter to shuffle around.
        global_setting (bool) : If True applies the single parameter to all at once.
        tamer (Tamer) : The chaotic operand that will be the source if information for each iteration,
            its default value is `ot.Untamed(ra.Seed(340))`
        pre_filter (Callable[['oc.Clip', 'oc.Clip'], bool]) : Function that selects the input clips.
        post_process (Callable[['oc.Clip'], 'oc.Clip']) : Function that manipulates the output solution.
        max_tries (int) : The maximum amount of tries to find a `Clip` solution.
        no_repeats (bool): Doesn't let repetitions of past outputted solutions.
        freeze_at (int): Keeps a given solution at `i` as the only outputted solution.
    """
    def __init__(self, parameters: list[Any] = o.list_wrap(["1", "3", "5", "6"], ou.Degree()),
                 tamer: ot.Tamer | None = None,
                 no_repeats: bool = False,
                 pre_filter: Optional[Callable[['oc.Clip', 'oc.Clip'], bool]] = None,
                 post_process: Optional[Callable[['oc.Clip'], 'oc.Clip']] = None,
                 max_tries: int = 100, freeze_at: int = -1):
        super().__init__(tamer, no_repeats, pre_filter, post_process, max_tries, freeze_at)
        self.parameters: list[Any] = parameters


    def _single_transform(self, clip: 'oc.Clip') -> Union['oc.Clip', 'ol.Null']:
        if self.parameters:
            total_parameters: int = len(self.parameters)
            for element in clip.elements_unmasked():
                index_choice: int = self.tamer % int() % total_parameters
                chosen_parameter = self.parameters[index_choice]
                element << o.deep_copy(chosen_parameter)    # copy guarantees parameter decoupling
        return clip._sort_items()   # The Clip is already decoupled



class IMutate(ITame):
    """`Transformation -> IteratedTransformation -> ITame -> IMutate`

    This transformation changes the topology. The note count and relationships are changed;
    Type of Element, Note, Rest or ControlChange are possibly changed, and the number of elements too.

    Args:
        tamer (Tamer) : The chaotic operand that will be the source if information for each iteration,
            its default value is `ot.Untamed(ra.Seed(340))`
        pre_filter (Callable[['oc.Clip', 'oc.Clip'], bool]) : Function that selects the input clips.
        post_process (Callable[['oc.Clip'], 'oc.Clip']) : Function that manipulates the output solution.
        max_tries (int) : The maximum amount of tries to find a `Clip` solution.
        no_repeats (bool): Doesn't let repetitions of past outputted solutions.
        freeze_at (int): Keeps a given solution at `i` as the only outputted solution.
    """
    pass



class IYield(ITame):
    """`Transformation -> IteratedTransformation -> ITame -> IYield`

    This transformation overrides the topology with a new one. All the `Clip` content is replaced
    by a self generated, iterated, new one.

    Args:
        tamer (Tamer) : The chaotic operand that will be the source if information for each iteration,
            its default value is `ot.Untamed(ra.Seed(340))`
        pre_filter (Callable[['oc.Clip', 'oc.Clip'], bool]) : Function that selects the input clips.
        post_process (Callable[['oc.Clip'], 'oc.Clip']) : Function that manipulates the output solution.
        max_tries (int) : The maximum amount of tries to find a `Clip` solution.
        no_repeats (bool): Doesn't let repetitions of past outputted solutions.
        freeze_at (int): Keeps a given solution at `i` as the only outputted solution.
    """
    pass



