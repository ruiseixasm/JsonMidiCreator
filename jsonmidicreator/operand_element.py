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
import time
import math
import re
# Json Midi Creator Libraries
from . import creator as c
from . import operand as o
from . import operand_label as ol
from . import operand_data as od
from . import operand_unit as ou
from . import operand_rational as ra
from . import operand_generic as og
from . import operand_chaos as ch

# Define ANSI escape codes for colors
RED = "\033[91m"
RESET = "\033[0m"

try:
    # pip install keyboard
    import keyboard as kb
except ImportError:
    print(f"{RED}Error: The 'keyboard' library is not installed.{RESET}")
    print("Please install it by running 'pip install keyboard'.")

TypeElement = TypeVar('TypeElement', bound='Element')  # TypeElement represents any subclass of Operand


def str_to_tuple(parameters: str) -> tuple | None:
    if parameters.find("_") != -1:
        parameters = parameters.strip().lower().replace(" ", "")
        parameters_list: list[str] = parameters.split("_")
        text = "hello_world"
        count = text.count("_")
        print(count)  # Output: 1
    return None

def pitch_channel_0(pitch: int, channel_0: int) -> int:
    return pitch << 4 | channel_0


if TYPE_CHECKING:
    from operand_container import Composition, Clip, Section, Part

def clamp_value_128(value: int) -> int:
    return max(0, min(127, value))



class Element(o.Operand):
    """`Element`

    Element represents a type of midi message, like, `Note` and `ControlChange`.

    Parameters
    ----------
    Position(0), TimeValue, TimeUnit, int : The position on the staff in `Measures`.
    Duration(Beats(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def __init__(self, *parameters):
        from . import operand_container as oc
        super().__init__()
        self._enabled: bool                 = True
        self._masked: bool                  = False
        self._position_beats: Fraction      = Fraction(0)   # in Beats
        self._duration_beats: Fraction      = Fraction(1)
        self._time_signature: og.TimeSignature  = og.settings._time_signature.copy()

        self._owner_clip: oc.Clip | None    = None
        for single_parameter in parameters: # Faster than passing a tuple
            self << single_parameter


    def __hash__(self):
        return hash(self.id)
    

    _operand_type: dict[str, type] = {
        'p':        ra.Position,
        'd':        ra.Duration,
        'l':        ra.Length,
        'gt':       ra.Gate,
        'ch':       ou.Channel,
        'pi':       og.Pitch,
        'dg':       ou.Degree,
        'k':        ou.Key,
        'ks':       ou.KeySignature,
        'md':       ou.Mode,
        'o':        ou.Octave,
        'v':        ou.Velocity,
        'i':        ou.Inversion,
        'sz':       ou.Size,
        'ct':       ou.Count,
        'sw':       ra.Swing,
        'n':        ou.Number,
        'vl':       ou.Value,
        'b':        ou.Bend,
        'pg':       ou.Program,
        'pr':       ou.Pressure
    }


    def _get_operand_from_field(self, field: str) -> o.Operand:
        operand: o.Operand = ol.Null()
        field = od.DSL.normalize(field)
        if field != "":
            operand_class: type = ra.Position
            # Get Parameter
            operand_parameters: list[str] = []
            if field[0] == "_": # Default parameter is Position
                field = "p" + field
            # Process each field parameters
            operand_parameters = field.split("_")
            for index, string_parameter in enumerate(operand_parameters):
                if index == 0:
                    if operand_parameters[0] in Element._operand_type:
                        operand_class = Element._operand_type[ operand_parameters[0] ]  # instantiates the Element class
                    operand = operand_class()  # instantiates the Element class
                    if isinstance(operand, ra.Convertible):
                        operand << self
                else:
                    operand << string_parameter # Set as string
        return operand


    def _get_operands_tuple_from_field(self, field: str) -> tuple[o.Operand, ...]:
        return tuple(
            self._get_operand_from_field(single_field)
            for single_field in field.split(",")
        )


    def _set_owner_clip(self, owner_clip: 'Clip') -> Self:
        from . import operand_container as oc
        if isinstance(owner_clip, oc.Clip):
            self._owner_clip = owner_clip
        return self


    def is_owned(self) -> bool:
        return self._owner_clip is not None
    

    def element_clip(self) -> Union[None, 'Clip']:
        return self._owner_clip


    def _get_time_signature(self) -> 'og.TimeSignature':
        if self._owner_clip is None:
            return og.settings._time_signature
        return self._owner_clip._time_signature


    def checksum(self) -> int:
        """16-bit checksum for an `Element`."""
        master: int = 0
        master ^= (self._position_beats.numerator << 8) | self._position_beats.denominator
        master ^= (self._duration_beats.numerator << 8) | self._duration_beats.denominator
        master ^= int(self._enabled)
        return master & 0xFFFF  # 16-bit


    def is_clipped(self) -> bool:   # Safe code
        return self._duration_beats <= 0

    def position(self, position_measures: float = None) -> Self:
        self._position_beats = ra.Measures(self, position_measures) % ra.Position() % Fraction()
        return self

    def duration(self, note_value: float = None) -> Self:
        self._duration_beats = ra.Duration(self, note_value)._rational
        return self

    def last_measure(self) -> ra.Measure:
        # Starts by checking if it's a starting measure Element
        start_measure: int = self.start() % ra.Measure() % int()
        finish_measure: int = self.finish() % ra.Measure() % int()
        if finish_measure > start_measure + 1:
            return ra.Measure(finish_measure - 1)
        return ra.Measure(start_measure)

    def playable_length(self) -> 'ra.Length':
        return ra.Length(self.finish())


    def get_elementary_components(self) -> list['Elementary']:
        """Returns the elements directly, NO decoupling guaranteed (no copy)"""
        return [ self ]


    def _set_element_from_token(self, token: str, previous_element: Union['Element', None] = None) -> bool:
        if isinstance(previous_element, Element):   # Same as `previous_element.finish()`
            self._position_beats = previous_element._position_beats + previous_element._duration_beats
        token = od.DSL.normalize(token)
        token_operand = od.Token(token)
        field_1: str = token_operand.get_field(1)
        if field_1 is not None and field_1 != "":
            if '<' in field_1:
                self._position_beats = Fraction(0)
            elif '$' in field_1:    # Quantized to Steps
                measure_beats = self % ra.Position() % ra.Measure() % ra.Beats() % Fraction()
                step_beats = self % ra.Position() % ra.Step() % ra.Beats() % Fraction()
                self._position_beats = measure_beats + step_beats
            elif '|' in field_1 and isinstance(previous_element, Element):    # Stemmed Element
                self._position_beats = previous_element._position_beats
            locus_parameters: list[str] = field_1.split("_")
            for nth, parameter in enumerate(locus_parameters):
                parameter_number = o.string_to_number(parameter)
                if parameter_number is not None:
                    duration: ra.Duration = self % ra.Duration()
                    position: ra.Position = self % ra.Position()

                    if 'm' in parameter:
                        measures = ra.Measures(parameter_number)
                        duration << measures
                        position << measures
                    elif 'M' in parameter:
                        measure = ra.Measure(parameter_number)
                        duration << measure
                        position << measure
                    elif 'b' in parameter:
                        beats = ra.Beats(parameter_number)
                        duration << beats
                        position << beats
                    elif 'B' in parameter:
                        beat = ra.Beat(parameter_number)
                        duration << beat
                        position << beat
                    elif 's' in parameter:
                        steps = ra.Steps(parameter_number)
                        duration << steps
                        position << steps
                    elif 'S' in parameter:
                        step = ra.Step(parameter_number)
                        duration << step
                        position << step
                    else:
                        # For BOTH, Position and Duration where Position and Duration have different time units!
                        duration << (position << parameter_number)
                    if 'd' in parameter:
                        duration._rational = duration._rational * 3 / 2

                    match nth:
                        case 0: # Sets the Duration
                            self << duration
                        case _: # Sets the Position
                            self << position
            # Tied element
            if 't' in field_1:
                if isinstance(previous_element, Element):
                    previous_element._duration_beats += self._duration_beats
                    return False    # Don't add this element
        return True


    def start(self) -> ra.Position:
        return ra.Position(self, self._position_beats)

    def finish(self) -> ra.Position:
        return ra.Position(self, self._position_beats + self._duration_beats)


    def crosses(self, position: 'ra.Position') -> bool:
        return position._rational > self._position_beats \
            and position._rational < self._position_beats + self._duration_beats

    
    def overlaps(self, other: Union['Element', 'og.Locus']) -> bool:
        return other._position_beats + other._duration_beats > self._position_beats \
            and other._position_beats < self._position_beats + self._duration_beats


    def trim(self, other: Union['Element', 'og.Locus']) -> Self:
        if self.start() < other.start():
            self._position_beats = other._position_beats
        if self.finish() > other.finish():
            self._duration_beats -= self.finish() % Fraction() - other.finish() % Fraction()
        return self


    def __eq__(self, other: Any) -> bool:
        from . import operand_frame as of
        match other:
            case Element() | og.Locus():
                return self._position_beats == other._position_beats \
                    and self._duration_beats == other._duration_beats \
                    and self._enabled == other._enabled
            case od.Conditional():
                return other == self
            case of.Frame():
                return other == self
            case str():
                return self == od.Field(other)
            case od.Field():
                return self == self._get_operands_tuple_from_field(other._data)
            case od.InElement():
                return self.__eq__(other._data)
            case _:
                return super().__eq__(other)


    def __lt__(self, other: Any) -> bool:
        match other:
            case Element():
                if self._position_beats == other._position_beats:
                    return self._duration_beats > other._duration_beats # Longer duration comes first
                return self._position_beats < other._position_beats
            case str():
                return self < od.Field(other)
            case od.Field():
                return self < self._get_operands_tuple_from_field(other._data)
            case od.InElement():
                return self.__lt__(other._data)
            case _:
                return super().__lt__(other)


    def __gt__(self, other: Any) -> bool:
        match other:
            case Element():
                if self._position_beats == other._position_beats:
                    return self._duration_beats < other._duration_beats # Longer duration comes first
                return self._position_beats > other._position_beats
            case str():
                return self > od.Field(other)
            case od.Field():
                return self > self._get_operands_tuple_from_field(other._data)
            case od.InElement():
                return self.__gt__(other._data)
            case _:
                return super().__gt__(other)


    def __mod__(self, operand: o.T) -> o.T:
        """
        The % symbol is used to extract a Parameter, in the case of an Element,
        those Parameters can be Position, Duration, midi Channel and midi Device

        Examples
        --------
        >>> element = Element()
        >>> element % Devices() % list() >> Print()
        ['loopMIDI', 'Microsoft']
        """
        from . import operand_container as oc
        from . import operand_metrics as om
        match operand:
            case od.Pipe():
                match operand._data:
                    case ra.Duration():
                        return operand._data << ra.Duration(self, self._duration_beats)
                    case ra.Position():
                        return operand._data << ra.Position(self, self._position_beats)
                    case ra.Length():
                        return operand._data << ra.Length(self, self._duration_beats)
                    case Fraction():        return self._duration_beats
                    case _:                 return super().__mod__(operand)
            case og.Locus():
                locus_copy: og.Locus = operand.copy(self)
                locus_copy._position_beats = self._position_beats
                locus_copy._duration_beats = self._duration_beats
                return locus_copy
            case list():
                return self % og.Locus() % list()
            case ra.Finish():
                return operand.copy(self, self._position_beats + self._duration_beats)
            case ra.Position():
                return operand.copy(self, self._position_beats)
            case ra.TimeUnit():
                # For TimeUnit only the `% operand` does the measure_module of it
                return ra.Position(self, self._position_beats) % operand
            case ra.Duration() | ra.Length():
                return operand.copy(self, self._duration_beats)
            case ra.TimeValue():
                return operand.copy(ra.Beats(self, self._duration_beats))
            case od.CompositionConvertible():
                convertible: ra.Convertible = operand._data
                return self % convertible
            case int():             return self % ra.Measure() % int()
            case float():           return self % ra.NoteValue() % float()
            case Fraction():        return self._duration_beats
            case ou.Enabled():      return ou.Enabled(self._enabled)
            case ou.Disabled():     return ou.Disabled(not self._enabled)
            case ou.Masked():       return ou.Masked(self._masked)
            case oc.Clip():         return oc.Clip().__iadd__(self)
            case Element():         return operand.copy(self)
            case om.Vector():       return om.Vector(self.getVectordict())
            case ou.Checksum():
                checksum: int = self.checksum()
                return ou.Checksum(checksum)
            case od.InElement():
                return self.__mod__(operand._data)
            case _:                 return super().__mod__(operand)


    def getVectordict(self) -> dict[str, int]:
        return {
            "position": self % ra.Step() % int(),
            "duration": self % ra.Steps() % int()
        }


    def getPlotlist(self, position_beats: Fraction | None = None) -> list[dict]:
        return []


    def getPlaylist(self, position_beats: Fraction | None = None, devices_header = True) -> list[dict]:
        return []


    def getMidilist(self, position_beats: Fraction | None = None) -> list:
        return []


    def getSerialization(self) -> dict:
        serialization = super().getSerialization()
        if not self._enabled:   # Cleans up the saved json from non musical tags
            serialization["parameters"]["enabled"]          = o.serialize(self._enabled)
        if self._masked:    # Cleans up the saved json from non musical tags
            serialization["parameters"]["masked"]           = o.serialize(self._masked)
        serialization["parameters"]["position_beats"]   = o.serialize(self._position_beats)
        serialization["parameters"]["duration_beats"]   = o.serialize(self._duration_beats)
        return serialization

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict) -> 'Element':
        if isinstance(serialization, dict) and ("class" in serialization and serialization["class"] == self.__class__.__name__ and "parameters" in serialization and
            "position_beats" in serialization["parameters"] and "duration_beats" in serialization["parameters"]):

            super().loadSerialization(serialization)
            if "enabled" in serialization["parameters"]:
                self._enabled           = o.deserialize(serialization["parameters"]["enabled"])
            else:
                self._enabled = True
            if "masked" in serialization["parameters"]:
                self._masked            = o.deserialize(serialization["parameters"]["masked"])
            else:
                self._masked = False
            self._position_beats    = o.deserialize(serialization["parameters"]["position_beats"])
            self._duration_beats    = o.deserialize(serialization["parameters"]["duration_beats"])
        return self


    def __lshift__(self, operand: any) -> Self:
        from . import operand_frame as of
        from . import operand_container as oc
        from . import operand_action as oa
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case Element():
                super().__lshift__(operand)
                self._enabled               = operand._enabled
                self._masked                = operand._masked
                # No conversion is done, beat and note_value values are directly copied (Same for Block)
                self._position_beats        = operand._position_beats
                self._duration_beats        = operand._duration_beats
                # Because an Element is also defined by the Owner Clip, this also needs to be copied!
                if self._owner_clip is None:    # << and copy operation doesn't override ownership
                    self._owner_clip        = operand._owner_clip

            case od.Pipe():
                match operand._data:
                    case ra.Position():     self._position_beats = operand._data._rational
                    case ra.Duration() | ra.Length():
                                            self._duration_beats = operand._data._rational
                    case Fraction():        self._duration_beats = operand._data
                    case _:
                        super().__lshift__(operand)

            case od.Serialization():
                self.loadSerialization( operand.getSerialization() )
            case og.Locus():
                self._position_beats = operand._position_beats
                self._duration_beats = operand._duration_beats
            case list():    # As coordinates
                self << og.Locus(self, operand)

            case ra.LinkedDuration() | ra.LinkedLength():
                if self._owner_clip is not None:
                    self_duration: ra.Duration = self % ra.Duration()
                    if operand >= Fraction(0) and self_duration != operand: # NOT already set
                        self_start: ra.Position = self.start()
                        self_finish: ra.Position = self.finish()
                        at_finish_clip: oc.Clip = self._owner_clip.shallow_copy()
                        at_finish_clip &= of.Equal(self_finish)
                        # Has to have at least one linked element
                        if at_finish_clip.len() > 0:
                            same_locus_clip: oc.Clip = self._owner_clip.shallow_copy()
                            same_locus_clip &= of.Equal(self_start)**of.Equal(self_duration)
                            extra_duration: ra.Duration | ra.Length = operand - self_duration
                            if extra_duration > Fraction(0):
                                for linked_element in at_finish_clip._items:
                                    if linked_element._duration_beats < extra_duration._rational:
                                        return self # No available space for all linked elements
                            for linked_element in at_finish_clip._items:
                                linked_element._position_beats += extra_duration._rational
                                linked_element._duration_beats -= extra_duration._rational
                            for same_locus_element in same_locus_clip._items:
                                same_locus_element._duration_beats += extra_duration._rational

            case ra.LeftLinkedDuration() | ra.LeftLinkedLength():
                if self._owner_clip is not None:
                    self_duration: ra.Duration = self % ra.Duration()
                    if operand >= Fraction(0) and self_duration != operand: # NOT already set
                        self_start: ra.Position = self.start()
                        with_finish_at_start_clip: oc.Clip = self._owner_clip.shallow_copy()
                        with_finish_at_start_clip &= of.Equal(ra.Finish(self_start))
                        # Has to have at least one linked element
                        if with_finish_at_start_clip.len() > 0:
                            same_locus_clip: oc.Clip = self._owner_clip.shallow_copy()
                            same_locus_clip &= of.Equal(self_start)**of.Equal(self_duration)
                            extra_duration: ra.Duration | ra.Length = operand - self_duration
                            if extra_duration > Fraction(0):
                                for linked_element in with_finish_at_start_clip._items:
                                    if linked_element._duration_beats < extra_duration._rational:
                                        return self # No available space for all linked elements
                            for linked_element in with_finish_at_start_clip._items:
                                linked_element._duration_beats -= extra_duration._rational
                            for same_locus_element in same_locus_clip._items:
                                linked_element._position_beats -= extra_duration._rational
                                same_locus_element._duration_beats += extra_duration._rational

            case ra.Duration() | ra.Length():
                if operand > Fraction(0):   # Allows innocuous non positive setting (neutral)
                    if isinstance(operand, (ra.LeftLength, ra.LeftDuration)):
                        self._position_beats -= operand._rational - self._duration_beats
                    self._duration_beats = operand._rational
            case ra.TimeValue():
                self << ra.Duration(self, operand)
            case ra.Finish():
                finish: Fraction = operand._rational
                if finish > self._position_beats:
                    self._duration_beats = finish - self._position_beats
            case ra.Position():
                self._position_beats        = operand._rational
            case ra.TimeUnit():
                # The setting of the TimeUnit depends on the Element position
                self._position_beats        = ra.Position(self, self._position_beats, operand) % Fraction()
            case int():
                self._position_beats        = ra.Measure(self, operand) % ra.Beats() % Fraction()
            case str():
                # In Element strings are never lines
                if od.Token.is_a_token(operand):  # ":" is what defines a Token
                    self << od.Token(operand)
                elif od.Field.is_a_field(operand):  # "_" is what defines a Field
                    self << od.Field(operand)
                else:
                    super().__lshift__(operand)
            case od.Token():
                self._set_element_from_token(operand._data)
            case od.Field():
                self << self._get_operands_tuple_from_field(operand._data)

            case float():
                self << ra.NoteValue(self, operand)
            case Fraction():
                if operand > Fraction(0):   # Allows innocuous non positive setting (neutral)
                    self._duration_beats    = ra.Beats(operand)._rational
            case oc.Clip():
                # Replace this element by the Clip elements
                if self._owner_clip is not None:
                    if operand.len() > 0:
                        self_position: ra.Position = self.start()
                        replacing_elements_list: list[Element] = [
                            # Implicit copy
                            (clip_element + self_position)._set_owner_clip(self._owner_clip)
                            for clip_element in operand._items
                        ]
                        self._owner_clip.extend(replacing_elements_list)
                    self._owner_clip.delete_item(self, True)._sort_items()  # Ultimately, replaces it with nothing
            case ou.Enabled():
                self._enabled               = operand._unit != 0
            case ou.Disabled():
                self._enabled               = operand._unit == 0
            case ol.Enable():               self._enabled = True
            case ol.Disable():              self._enabled = False
            case ou.Masked():
                self._masked                = operand._unit != 0
            case od.Mask():                 self._masked = True
            case od.Unmask():               self._masked = False
            
            case oa.Action():
                # `act` always returns self
                return operand.act(self)        # Sorting already included

            case od.InElement():
                self.__lshift__(operand._data)
            case tuple():
                for single_operand in operand:
                    self << single_operand
            case _:
                super().__lshift__(operand)
        return self


    def __add__(self, operand: any) -> Union[TypeElement, 'Clip']:
        return self.copy().__iadd__(operand)
    
    def __sub__(self, operand: any) -> Union[TypeElement, 'Clip']:
        return self.copy().__isub__(operand)
    
    def __mul__(self, operand: any) -> Union[TypeElement, 'Clip']:
        return self.copy().__imul__(operand)
    
    def __truediv__(self, operand: any) -> Union[TypeElement, 'Clip']:
        return self.copy().__itruediv__(operand)
    
    def __floordiv__(self, operand: any) -> Union[TypeElement, 'Clip']:
        return self.copy().__ifloordiv__(operand)
    

    def __radd__(self, operand: any) -> Union[TypeElement, 'Clip']:
        return self.__add__(operand)

    def __rsub__(self, operand: any) -> Union[TypeElement, 'Clip']:
        return self.__mul__(-1).__add__(operand)

    def __rmul__(self, operand: any) -> Union[TypeElement, 'Clip']:
        return self.__mul__(operand)

    def __rtruediv__(self, operand: any) -> Union[TypeElement, 'Clip']:
        return self.__truediv__(operand)

    def __rfloordiv__(self, operand: any) -> Union[TypeElement, 'Clip']:
        return self.__floordiv__(operand)


    def __iadd__(self, operand: any) -> Union[TypeElement, 'Clip']:
        from . import operand_container as oc
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case Element():
                new_clip = oc.Clip(self._get_time_signature())
                new_clip += self
                new_clip += operand
                return new_clip
            case oc.Clip():
                return operand.empty_copy().__iadd__(self).__iadd__(operand)   # Keeps the Clip TimeSignature and integrates self
            case str():
                self += od.Field(operand)
            case od.Field():
                self += self._get_operands_tuple_from_field(operand._data)
            case od.InElement():
                return self.__iadd__(operand._data)
            case tuple():
                return super().__iadd__(operand)
            case _:
                self_operand: any = self % operand
                self_operand += operand
                self << self_operand
        return self


    def __isub__(self, operand: any) -> Union[TypeElement, 'Clip']:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case tuple():
                return super().__isub__(operand)
            case str():
                self -= od.Field(operand)
            case od.Field():
                self -= self._get_operands_tuple_from_field(operand._data)
            case od.InElement():
                return self.__isub__(operand._data)
            case _:
                self_operand: any = self % operand
                self_operand -= operand
                self << self_operand
        return self


    def __imul__(self, operand: any) -> Union[TypeElement, 'Clip']:
        from . import operand_container as oc
        from . import operand_yielder as oy
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:  # Allows Frame skipping to be applied to the elements' parameters!
            case Element():
                if self._owner_clip is not None:    # Owner clip is always the base container
                    self._owner_clip += operand.copy(self.finish())
                    return self._owner_clip
                else:
                    right_element_copy = operand.copy()
                    right_element_copy << self.finish() # Places the right element at the right
                    return oc.Clip(self._get_time_signature(), od.Pipe([self.copy(), right_element_copy]))
            case oc.Clip():
                finish_position = self.finish()
                new_clip = operand + finish_position
                if self._owner_clip is not None:
                    return self._owner_clip.extend(new_clip._items)._set_owner_clip()._sort_items()
                new_clip += self
                return new_clip
            
            case int():
                if operand >= 0:
                    self_elements: list = [
                        self + self % ra.Length() * i % ra.Position() for i in range(operand)
                    ]
                    if self._owner_clip is not None:    # Owner clip is always the base container
                        self._owner_clip.delete_item(self, True) # Starts by removing the actual element
                        self._owner_clip += self_elements
                        return self._owner_clip
                    else:
                        return oc.Clip(self._get_time_signature(), self_elements)
                
            case str():
                # ":" is what defines a Token or "_" is what defines a Field
                if od.Field.is_a_field(operand):
                    self *= od.Field(operand)
                else:
                    elements_place: list[int] = o.string_to_list(operand)
                    place_measure: ra.Measure = self % ra.Measure()
                    new_elements: list[Element] = []
                    for placed in elements_place:
                        if placed:
                            next_element: Element = self.copy(place_measure)
                            new_elements.append(next_element)
                        place_measure += 1  # Moves one measure each time
                    if self._owner_clip is not None:    # Owner clip is always the base container
                        return self._owner_clip.extend(new_elements)._sort_items()
                    else:
                        new_clip: oc.Clip = oc.Clip()
                        return new_clip.extend(new_elements)._set_owner_clip()
            case od.Field():
                self *= self._get_operands_tuple_from_field(operand._data)

            case ra.Stretch():
                if operand._rational > 0:
                    self._position_beats *= operand._rational
                    self._duration_beats *= operand._rational
            case ra.TimeValue() | ra.TimeUnit():
                if self._owner_clip is not None:    # Owner clip is always the base container
                    new_elements: list[Element] = []
                    operand_value: Fraction = operand % Fraction()
                    self_repeating = int( operand_value / ra.Measures(self._owner_clip, 1) )
                    if self_repeating > 1:
                        for next_element_i in range(1, self_repeating):
                            next_element: Element = self.copy()
                            new_elements.append(next_element)
                            next_element._position_beats += ra.Beats(ra.Measures(self._owner_clip, 1) * next_element_i)._rational
                    return self._owner_clip.extend(new_elements)   # Allows the chaining of Clip operations
                else:
                    return oc.Clip().__iadd__(self).__imul__(operand)
                
            case oy.Sequencer():
                return operand * self
            case od.InElement():
                return self.__imul__(operand._data)
            case tuple():
                return super().__imul__(operand)
            case _:
                self_operand: any = self % operand
                self_operand *= operand # Generic `self_operand`
                self << self_operand
        return self


    def __itruediv__(self, operand: any) -> Union[TypeElement, 'Clip']:
        from . import operand_container as oc
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:  # Allows Frame skipping to be applied to the elements' parameters!
            case Element() | int(): # Equivalent to `*`
                return self.__imul__(operand)
            case oc.Clip():
                clip_copy: oc.Clip = operand.copy()
                start_position: ra.Position = clip_copy.net_start()
                if start_position is not None:
                    finish_position: ra.Position = self.finish()
                    offset_position: ra.Position = finish_position - start_position
                    clip_copy += offset_position
                return clip_copy.__iadd__(self)
            
            case str():
                # ":" is what defines a Token or "_" is what defines a Field
                if od.Field.is_a_field(operand):
                    self /= od.Field(operand)
                else:
                    elements_place: list[int] = o.string_to_list(operand)
                    place_position_beats: Fraction = self._position_beats
                    new_elements: list[Element] = []
                    for placed in elements_place:
                        if placed:
                            next_position: Element = self.copy()
                            new_elements.append(next_position)
                            next_position._position_beats = place_position_beats
                        place_position_beats += self._duration_beats
                    if self._owner_clip is not None:    # Owner clip is always the base container
                        return self._owner_clip.extend(new_elements)._sort_items()
                    else:
                        new_clip: oc.Clip = oc.Clip()
                        return new_clip.extend(new_elements)._set_owner_clip()
            case od.Field():
                self /= self._get_operands_tuple_from_field(operand._data)

            case ra.Stretch():
                if operand._rational > 0:
                    self._position_beats /= operand._rational
                    self._duration_beats /= operand._rational
            case ra.TimeUnit():
                if self._owner_clip is not None:    # Owner clip is always the base container
                    new_elements: list[Element] = []
                    self_duration: Fraction = self._duration_beats
                    if self_duration > 0:
                        operand_duration_value: Fraction = operand % ra.Beats() % Fraction()
                        self_repeating = int( operand_duration_value / self_duration )
                        if self_repeating > 1:
                            for next_element_i in range(1, self_repeating):
                                next_position: Element = self.copy()
                                new_elements.append(next_position)
                                next_position._position_beats += self._duration_beats * next_element_i
                    return self._owner_clip.extend(new_elements)   # Allows the chaining of Clip operations
                else:
                    return oc.Clip().__iadd__(self)._set_owner_clip().__itruediv__(operand)
                
            case od.InElement():
                return self.__itruediv__(operand._data)
            case tuple():
                return super().__itruediv__(operand)
            case _:
                if operand != Fraction(0):
                    self_operand: any = self % operand
                    self_operand /= operand # Generic `self_operand`
                    self << self_operand
        return self


    def __ifloordiv__(self, operand: any) -> Union[TypeElement, 'Clip']:
        from . import operand_container as oc
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:  # Allows Frame skipping to be applied to the elements' parameters!
            # Syntactic distinction without a Semantic distinction
            # c1 + c2 * c3 vs c1 // c2 * c3
            case oc.Clip() | Element():    # High precedence alias to +
                return self.__iadd__(operand)

            case int(): # Amounts of equal splits
                if self._owner_clip is not None:    # Owner clip is always the base container
                    if operand > 1:
                        note_beats: Fraction = self._duration_beats / operand
                        self //= note_beats
                    return self._owner_clip
                else:
                    if operand > 0:
                        note_beats: Fraction = self._duration_beats / operand
                        return self // note_beats
                    return oc.Clip(self._get_time_signature())
                
            case str():
                # ":" is what defines a Token or "_" is what defines a Field
                if od.Field.is_a_field(operand):
                    self //= od.Field(operand)
                else:
                    elements_place: list[int] = o.string_to_list(operand)
                    place_position_beats: Fraction = self._position_beats
                    new_elements: list[Element] = []
                    for placed in elements_place:
                        if placed:
                            next_element: Element = self.copy()
                        else:
                            next_element: Element = Rest(self)
                        new_elements.append(next_element)
                        next_element._position_beats = place_position_beats
                        place_position_beats += self._duration_beats
                    if self._owner_clip is not None:    # Owner clip is always the base container
                        return self._owner_clip.extend(new_elements)._sort_items()
                    else:
                        new_clip: oc.Clip = oc.Clip()
                        return new_clip.extend(new_elements)._set_owner_clip()
            case od.Field():
                self //= self._get_operands_tuple_from_field(operand._data)

            # Divides the `Duration` by sections with the given `Duration` (note value)
            case ra.Duration() | ra.NoteValue() | ra.TimeValue() | Fraction() | float():
                if self._owner_clip is not None:    # Owner clip is always the base container
                    new_elements: list[Element] = []
                    group_length: Fraction = self._duration_beats
                    segment_duration_beats: Fraction = ra.Duration(self, operand)._rational
                    if segment_duration_beats < group_length:
                        group_position: Fraction = self._position_beats
                        group_finish: Fraction = group_position + self._duration_beats
                        next_split: Fraction = group_position + segment_duration_beats
                        self._duration_beats = segment_duration_beats
                        # Duration only splits once
                        if isinstance(operand, ra.Duration):
                            next_element: Element = self.copy()
                            new_elements.append(next_element)
                            next_element._position_beats = next_split  # Just positions the `Element`
                            next_element._duration_beats = group_length - segment_duration_beats
                        else:
                            while group_finish > next_split:
                                next_element: Element = self.copy()
                                new_elements.append(next_element)
                                next_element._position_beats = next_split  # Just positions the `Element`
                                next_split += segment_duration_beats
                    return self._owner_clip.extend(new_elements)._sort_items()   # Allows the chaining of Clip operations
                else:
                    return oc.Clip().__iadd__(self).__ifloordiv__(operand)
                
            # Divides the Clip `Duration` by the given `Length` amount as denominator
            case ra.Length():
                if self._owner_clip is not None:    # Owner clip is always the base container
                    new_elements: list[Element] = []
                    total_segments: int = operand % int()   # Extracts the original imputed integer
                    if total_segments > 1:
                        self._duration_beats /= total_segments
                        for next_element_i in range(1, total_segments):
                            next_element: Element = self.copy()
                            new_elements.append(next_element)
                            next_element._position_beats += self._duration_beats * next_element_i
                    return self._owner_clip.extend(new_elements)._sort_items()   # Allows the chaining of Clip operations
                else:
                    return oc.Clip().__iadd__(self).__ifloordiv__(operand)
                
            case ra.Position() | ra.TimeUnit():
                if self._owner_clip is not None:    # Owner clip is always the base container
                    new_elements: list[Element] = []
                    left_start: Fraction = self._position_beats
                    split_position: Fraction = ra.Position(self, left_start, operand)._rational
                    if split_position > left_start:
                        right_finish: Fraction = left_start + self._duration_beats
                        if split_position < right_finish:
                            left_duration: Fraction = split_position - left_start
                            right_duration: Fraction = right_finish - split_position
                            self._duration_beats = left_duration
                            right_element: Element = self.copy()
                            new_elements.append(right_element)
                            right_element._position_beats = split_position
                            right_element._duration_beats = right_duration
                    return self._owner_clip.extend(new_elements)._sort_items()   # Allows the chaining of Clip operations
                else:
                    return oc.Clip().__iadd__(self).__ifloordiv__(operand)

            case list():
                loci: list[og.Locus] = o.list_wrap(operand, og.Locus(self._get_time_signature()))
                new_elements: list[Element] = []
                for single_locus in loci:
                    new_elements.append(self.copy(single_locus))
                if self._owner_clip is not None:    # Owner clip is always the base container
                    return self._owner_clip.delete(self, True).extend(new_elements)._sort_items()
                else:
                    return oc.Clip().extend(new_elements)._sort_items()
            case od.InElement():
                return self.__ifloordiv__(operand._data)
            case tuple():
                return super().__ifloordiv__(operand)
            case _:
                if operand != Fraction(0):
                    self_operand: any = self % operand
                    self_operand //= operand # Generic `self_operand`
                    return self << self_operand
        return self


    def read(self) -> 'Clip':
        from . import operand_container as oc
        new_clip: oc.Clip = oc.Clip(self._get_time_signature())
        shift_key_down: bool = kb.is_pressed('shift')
        enter_key_down: bool = kb.is_pressed('enter')
        timings_ms: list[int] = []
        print("Press and release SHIFT for each Element. Press ENTER to stop.")
        # Block these keys system-wide
        kb.block_key('enter')
        kb.block_key('shift')
        while True:
            if kb.is_pressed('shift') and not shift_key_down:
                shift_key_down = True
                timings_ms.append(int(time.time() * 1000))
            elif not kb.is_pressed('shift') and shift_key_down:
                shift_key_down = False
                timings_ms.append(int(time.time() * 1000))

            elif kb.is_pressed('enter') and not enter_key_down:
                # If odd number of entries → last one must be a press without release
                if len(timings_ms) % 2 != 0:
                    timings_ms.append(int(time.time() * 1000))
                break
            elif not kb.is_pressed('enter') and enter_key_down:
                enter_key_down = False

        if timings_ms:

            timings_beats: list[Fraction] = [
                og.settings.minutes_to_beats(o.time_ms_to_minutes(time_ms - timings_ms[0]))
                for time_ms in timings_ms
            ]
            
            new_elements: list[Element] = []
            for index, beats in enumerate(timings_beats):
                if index % 2 == 1:
                    new_elements[-1]._duration_beats = beats - new_elements[-1]._position_beats
                else:
                    new_elements.append(self.copy( ra.Position(beats) ))

            new_clip.extend(new_elements)._sort_items()
            
        # Release these keys system-wide
        kb.unblock_key('enter')
        kb.unblock_key('shift')

        return new_clip



class Elementary(Element):
    """`Element -> Elementary`

    `Elementary` elements are the basic unit of elements, meaning, they can't be decomposed into smaller ones.

    Parameters
    ----------
    Position(0), TimeValue, TimeUnit, int : The position on the staff in `Measures`.
    Duration(Beats(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    """
    pass



class Rest(Elementary):
    """`Element -> Elementary -> Rest`

    A `Rest` element is essentially used to occupy space on a `TimeSignature` for a process of `Clip` stacking or linking.

    The applicable fields(:) for each token(,) in a `Line`, like in `"c_8:3b:F, r:3b"`:

        +-------+-----------+-----------------------------------------------------------------------------------+
        | Field | Parameter | Parameter Values                                                                  |
        +-------+-----------+-----------------------------------------------------------------------------------+
        | 0     | 0         | Tag: "r"                                                                          |
        | 1     | 0         | Duration: int(Beats), float(NoteValue), "d" - dotted, "m" - Measures, "b" - Beats |
        |       | n         | Position: int(Beats), float(NoteValue), "m" - Measures, "b" - Beats               |
        +-------+-----------+-----------------------------------------------------------------------------------+

    Parameters
    ----------
    Position(0), TimeValue, TimeUnit, int : The position on the staff in `Measures`.
    Duration(Beats(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    """

    def __eq__(self, other: Any) -> bool:
        match other:
            case self.__class__():
                return super().__eq__(other)
            case Element():
                # Nothing else can be considered a Rest
                return False
            case _:
                return super().__eq__(other)
    

    def getPlotlist(self, position_beats: Fraction | None = None) -> list[dict]:
        
        if self._duration_beats == 0:
            return []

        position_on: Fraction = Fraction(0)
        if position_beats is not None:
            position_on = position_beats + self._position_beats

        position_off: Fraction = position_on + self._duration_beats

        self_plotlist: list[dict] = []
    
        self_plotlist.append(
            {
                "rest": {
                    "position_on": position_on,
                    "position_off": position_off,
                    "enabled": self._enabled,
                    "masked": self._masked,
                    "self": self
                }
            }
        )

        return self_plotlist



class Talkie(Elementary):
    """`Element -> Elementary -> Talkie`

    `Talkie` class generates messages for `JsonTalkie` protocol for micro devices like Arduino ones.
        For more info, visit https://github.com/ruiseixasm/JsonTalkie.

    Parameters
    ----------
    Position(0), TimeValue, TimeUnit, int : The position on the staff in `Measures`.
    Duration(Beats(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    Port(5005) : The port to be used in UDP protocol.
    To("Device") : The name of the target device.
    Channel(-1) : The broadcast channel to be used instead of the direct name if 0 or greater.
    """
    def __init__(self, *parameters):
        self._port: int             = 5005  # The default port of the protocol
        self._to: str               = "Device"
        self._channel_0: int        = -1    # Sender not a Receiver
        super().__init__(*parameters)


    def __mod__(self, operand: o.T) -> o.T:
        match operand:
            case od.Pipe():
                match operand._data:
                    case ou.Port():         return ou.Port(self._port)
                    case ou.Channel():      return ou.Channel(self._channel_0)
                    case od.To():           return od.To(self._to)
                    case _:                 return super().__mod__(operand)
            case ou.Port():         return ou.Port(self._port)
            case ou.Channel():      return ou.Channel(self._channel_0)
            case od.To():           return od.To(self._to)
            case _:                 return super().__mod__(operand)


    def getPlaylist(self, position_beats: Fraction | None = None, devices_header = True) -> list[dict]:
        if not self._enabled: return []
        
        absolute_position_beats: Fraction = Fraction(0)
        if position_beats is not None:
            absolute_position_beats = position_beats + self._position_beats

        if self._duration_beats <= 0:
            return []

        # Keys:
        #     b: byte
        #     c: checksum
        #     d: description
        #     e: error code
        #     f: from
        #     g: echo roger code
        #     i: id
        #     m: message
        #     n: name
        #     r: reply
        #     t: to
        #     v: value
        #     w: what

        # Messages/Whats:
        #     0 talk
        #     1 list
        #     2 run
        #     3 set
        #     4 get
        #     5 sys
        #     6 echo
        #     7 error

        self_playlist: list[dict] = [
            {
                "position_beats": [absolute_position_beats.numerator, absolute_position_beats.denominator],
                "port": self._port,
                "message": {
                    "m": 0, # talk
                    "f": "JsonMidiCreator",
                    "t": self._to if self._channel_0 < 0 else self._channel_0
                }
            }
        ]
    
        return self_playlist


    def getSerialization(self) -> dict:
        serialization = super().getSerialization()
        serialization["parameters"]["port"]         = o.serialize(self._port)
        serialization["parameters"]["to"]           = o.serialize(self._to)
        serialization["parameters"]["channel"]      = o.serialize(self._channel_0)
        return serialization

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict) -> 'Element':
        if isinstance(serialization, dict) and ("class" in serialization and serialization["class"] == self.__class__.__name__ and "parameters" in serialization and
            "port" in serialization["parameters"] and "to" in serialization["parameters"] and "channel" in serialization["parameters"]):

            super().loadSerialization(serialization)
            self._port      = o.deserialize(serialization["parameters"]["port"])
            self._to        = o.deserialize(serialization["parameters"]["to"])
            self._channel_0 = o.deserialize(serialization["parameters"]["channel"])
        return self

    def __lshift__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case Talkie():
                super().__lshift__(operand)
                self._port          = operand._port
                self._to            = operand._to
                self._channel_0     = operand._channel_0
            case od.Pipe():
                match operand._data:
                    case ou.Port():
                        self._port                  = operand._data._unit
                    case ou.Channel():
                        self._channel_0             = operand._data._unit
                    case od.To():
                        self._to                  = operand._data._data
                    case _:
                        super().__lshift__(operand)
            case ou.Port():
                self._port                  = operand._unit
            case ou.Channel():
                self._channel_0             = operand._unit
            case od.To():
                self._to                    = operand._data
            case _:
                super().__lshift__(operand)
        return self



class TalkieRun(Elementary):
    """`Element -> Elementary -> Talkie -> TalkieRun`

    `TalkieRun` class generates messages for `JsonTalkie` protocol to be run in micro devices like Arduino ones.
        For more info, visit https://github.com/ruiseixasm/JsonTalkie.

    Parameters
    ----------
    str("buzz") : The name of the target method.
    Position(0), TimeValue, TimeUnit, int : The position on the staff in `Measures`.
    Duration(Beats(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    Port(5005) : The port to be used in UDP protocol.
    To("Device") : The name of the target device.
    Channel(-1) : The broadcast channel to be used instead of the direct name if 0 or greater.
    """
    def __init__(self, *parameters):
        self._name: str             = "buzz"
        super().__init__(*parameters)


    def __mod__(self, operand: o.T) -> o.T:
        match operand:
            case od.Pipe():
                match operand._data:
                    case str():             return str(self._name)
                    case _:                 return super().__mod__(operand)
            case str():             return str(self._name)
            case _:                 return super().__mod__(operand)


    def getPlaylist(self, position_beats: Fraction | None = None, devices_header = True) -> list[dict]:
        if not self._enabled: return []
        
        if not isinstance(position_beats, Fraction):
            position_beats = Fraction(0)
        self_playlist: list[dict] = super().getPlaylist(position_beats, devices_header)
    
        if self_playlist:
            self_playlist[0]["message"]["m"] = 2    # run
            self_playlist[0]["message"]["n"] = self._name

        return self_playlist


    def getSerialization(self) -> dict:
        serialization = super().getSerialization()
        serialization["parameters"]["name"]           = o.serialize(self._name)
        return serialization

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict) -> 'Element':
        if isinstance(serialization, dict) and ("class" in serialization and serialization["class"] == self.__class__.__name__ and "parameters" in serialization and
            "name" in serialization["parameters"]):

            super().loadSerialization(serialization)
            self._name        = o.deserialize(serialization["parameters"]["name"])
        return self


    def __lshift__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case TalkieRun():
                super().__lshift__(operand)
                self._name            = operand._name
            case od.Pipe():
                match operand._data:
                    case str():
                        if od.Token.is_a_token(operand) or od.Field.is_a_field(operand):
                            super().__lshift__(operand)
                        else:
                            self._name                  = operand._data
                    case _:
                        super().__lshift__(operand)
            case str():
                # ":" is what defines a Token or "_" is what defines a Field
                if od.Token.is_a_token(operand) or od.Field.is_a_field(operand):
                    super().__lshift__(operand)
                else:
                    self._name                    = operand
            case _:
                super().__lshift__(operand)
        return self



class TalkieGet(TalkieRun):
    """`Element -> Elementary -> Talkie -> TalkieRun -> TalkieGet`

    `TalkieGet` class generates messages for `JsonTalkie` protocol that gets values from micro devices like Arduino ones.
        For more info, visit https://github.com/ruiseixasm/JsonTalkie.

    Parameters
    ----------
    str("duration") : The name of the target method.
    Position(0), TimeValue, TimeUnit, int : The position on the staff in `Measures`.
    Duration(Beats(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    Port(5005) : The port to be used in UDP protocol.
    To("Device") : The name of the target device.
    Channel(-1) : The broadcast channel to be used instead of the direct name if 0 or greater.
    """
    def __init__(self, *parameters):
        super().__init__("duration", *parameters)

    def getPlaylist(self, position_beats: Fraction | None = None, devices_header = True) -> list[dict]:
        if not self._enabled: return []
        
        if not isinstance(position_beats, Fraction):
            position_beats = Fraction(0)
        self_playlist: list[dict] = super().getPlaylist(position_beats, devices_header)
    
        if self_playlist:
            self_playlist[0]["message"]["m"] = 4    # get

        return self_playlist



class TalkieSet(TalkieGet):
    """`Element -> Elementary -> Talkie -> TalkieRun -> TalkieGet -> TalkieSet`

    `TalkieSet` class generates messages for `JsonTalkie` protocol that sets values in micro devices like Arduino ones.
        For more info, visit https://github.com/ruiseixasm/JsonTalkie.

    Parameters
    ----------
    Value(0) : The value to be set on the target device.
    str("buzz") : The name of the target method.
    Position(0), TimeValue, TimeUnit, int : The position on the staff in `Measures`.
    Duration(Beats(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    Port(5005) : The port to be used in UDP protocol.
    To("Device") : The name of the target device.
    Channel(-1) : The broadcast channel to be used instead of the direct name if 0 or greater.
    """
    def __init__(self, *parameters):
        self._value: int            = 1
        super().__init__(*parameters)


    def __mod__(self, operand: o.T) -> o.T:
        match operand:
            case od.Pipe():
                match operand._data:
                    case ou.Value():        return ou.Value(self._value)
                    case _:                 return super().__mod__(operand)
            case ou.Value():        return ou.Value(self._value)
            case _:                 return super().__mod__(operand)

    def getPlaylist(self, position_beats: Fraction | None = None, devices_header = True) -> list[dict]:
        if not self._enabled: return []
        
        if not isinstance(position_beats, Fraction):
            position_beats = Fraction(0)
        self_playlist: list[dict] = super().getPlaylist(position_beats, devices_header)
    
        if self_playlist:
            self_playlist[0]["message"]["m"] = 3    # set
            self_playlist[0]["message"]["v"] = self._value

        return self_playlist

    def getSerialization(self) -> dict:
        serialization = super().getSerialization()
        serialization["parameters"]["value"]            = o.serialize(self._value)
        return serialization

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict) -> 'Element':
        if isinstance(serialization, dict) and ("class" in serialization and serialization["class"] == self.__class__.__name__ and "parameters" in serialization and
            "value" in serialization["parameters"]):

            super().loadSerialization(serialization)
            self._value         = o.deserialize(serialization["parameters"]["value"])
        return self


    def __lshift__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case TalkieSet():
                super().__lshift__(operand)
                self._value            = operand._value
            case od.Pipe():
                match operand._data:
                    case ou.Value():
                        self._value                  = operand._data._unit
                    case _:
                        super().__lshift__(operand)
            case ou.Value():
                self._value                    = operand._unit
            case _:
                super().__lshift__(operand)
        return self



class DeviceElement(Elementary):
    """`Element -> Elementary -> DeviceElement`

    `DeviceElement` represent any `Element` that results in a Midi message.

    Parameters
    ----------
    Position(0), TimeValue, TimeUnit, int : The position on the staff in `Measures`.
    Duration(Beats(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def getMidilist(self, position_beats: Fraction | None = None) -> list:
        if not self._enabled: return []

        if not isinstance(position_beats, Fraction):
            position_beats = Fraction(0)

        self_position_beats: Fraction = position_beats + self._position_beats
        self_time: float = float(position_beats + self._position_beats)
        self_duration: float = float(self._duration_beats)

        track_number: int = 1
        track_name: str = "Track 1"
        if self._owner_clip is not None:
            track_number = self._owner_clip._track_number
            track_name = self._owner_clip._name

        # Validation is done by midiutil Midi Range Validation
        return [
                {
                    "event":        "Element",
                    "track":        track_number,   # out of range shouldn't be exported as a midi track
                    "track_name":   track_name,
                    "tick":         c.getTicksFromPosition(self_position_beats),
                    "time":         self_time,          # beats
                    "duration":     self_duration       # beats
                }
            ]



class ChannelElement(DeviceElement):
    """`Element -> Elementary -> DeviceElement -> ChannelElement`

    Element represents a type of midi message associated to a `Channel`, like, `Note` and `ControlChange`.

    Parameters
    ----------
    Position(0), TimeValue, TimeUnit, int : The position on the staff in `Measures`.
    Duration(Beats(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def __init__(self, *parameters):
        super().__init__()
        self._channel_0: int = 0 # Default is channel 1 base 1 same as 0 base 0
        for single_parameter in parameters: # Faster than passing a tuple
            self << single_parameter


    def checksum(self) -> int:
        """16-bit checksum for a `ChannelElement`."""
        master: int = super().checksum()
        master ^= self._channel_0 << 8
        return master & 0xFFFF  # 16-bit


    def is_clipped(self) -> bool:
        return super().is_clipped() or \
            self._channel_0 < 0 or self._channel_0 > 16


    def channel(self, channel: int = None) -> Self:
        self._channel_0 = channel
        return self


    def _set_element_from_token(self, token: str, previous_element: Union['Element', None] = None) -> bool:
        if not super()._set_element_from_token(token, previous_element):
            return False
        token = od.DSL.normalize(token)
        token_operand = od.Token(token)
        field_0: str = token_operand.get_field(0)
        if field_0 is not None and field_0 != "":
            field_parameters: list[str] = field_0.split("_")
            if len(field_parameters) > 1:
                parameter = field_parameters[1]
                channel = o.string_to_number(parameter)
                if isinstance(channel, int):
                    self << ou.Channel(channel)
        return True

    
    def __eq__(self, other: Any) -> bool:
        match other:
            case ChannelElement():
                return super().__eq__(other) \
                    and self._channel_0 == other._channel_0
            case Element():
                # Makes a playlist comparison
                return self.getPlaylist(devices_header=False) == other.getPlaylist(devices_header=False)
            case _:
                return super().__eq__(other)


    def __lt__(self, other: Any) -> bool:
        match other:
            case ChannelElement():
                if self._position_beats == other._position_beats:
                    if self._duration_beats == other._duration_beats:
                        return self._channel_0 < other._channel_0
                    return self._duration_beats > other._duration_beats # Longer duration comes first
                return self._position_beats < other._position_beats
            case _:
                return super().__lt__(other)

    
    def __gt__(self, other: Any) -> bool:
        match other:
            case ChannelElement():
                if self._position_beats == other._position_beats:
                    if self._duration_beats == other._duration_beats:
                        return self._channel_0 > other._channel_0
                    return self._duration_beats < other._duration_beats # Longer duration comes first
                return self._position_beats > other._position_beats
            case _:
                return super().__gt__(other)
    

    def __mod__(self, operand: o.T) -> o.T:
        """
        The % symbol is used to extract a Parameter, in the case of an Element,
        those Parameters can be Position, Duration, midi Channel and midi Device

        Examples
        --------
        >>> element = Element()
        >>> element % Devices() % list() >> Print()
        ['loopMIDI', 'Microsoft']
        """
        from . import operand_container as oc
        match operand:
            case od.Pipe():
                match operand._data:
                    case ou.Channel():      return ou.Channel() << od.Pipe( self._channel_0 )
                    case _:                 return super().__mod__(operand)
            case ou.Channel():      return ou.Channel() << od.Pipe( self._channel_0 + 1 )
            case _:                 return super().__mod__(operand)


    def getVectordict(self) -> dict[str, int]:
        vectordict: dict[str, int] = super().getVectordict()
        vectordict["channel"] = self._channel_0
        return vectordict


    def getMidilist(self, position_beats: Fraction | None = None) -> list[dict]:
        if not self._enabled: return []

        if not isinstance(position_beats, Fraction):
            position_beats = Fraction(0)
        self_midilist: list = super().getMidilist(position_beats)
        # Validation is done by midiutil Midi Range Validation
        self_midilist[0]["channel"] = self._channel_0
        return self_midilist


    def getSerialization(self) -> dict:
        serialization = super().getSerialization()
        serialization["parameters"]["channel_0"]    = o.serialize(self._channel_0)
        return serialization

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict) -> 'Element':
        if isinstance(serialization, dict) and ("class" in serialization and serialization["class"] == self.__class__.__name__ and "parameters" in serialization and
            "channel_0" in serialization["parameters"]):

            super().loadSerialization(serialization)
            self._channel_0 = o.deserialize(serialization["parameters"]["channel_0"])
        return self


    def __lshift__(self, operand: any) -> Self:
        from . import operand_container as oc
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case ChannelElement():
                super().__lshift__(operand)
                self._channel_0             = operand._channel_0
            case od.Pipe():
                match operand._data:
                    case ou.Channel():      self._channel_0 = 0x0F & operand._data._unit
                    case _:
                        super().__lshift__(operand)
            case ou.Channel():
                self._channel_0             = 0x0F & operand._unit - 1
            case _:
                super().__lshift__(operand)
        return self



class PairedMessage(ChannelElement):
    """`Element -> Elementary -> DeviceElement -> ChannelElement -> PairedMessage`

    A `PairedMessage` element is the most important `Element` and basically represents paired Midi note messages including Note On and Note Off.

    The applicable fields(:) for each token(,) in a `Line`, like in `":1/8:C5#, n_9:1/8::75"`:

        +-------+-----------+----------------------------------------------------------------------------------+
        | Field | Parameter | Parameter Values                                                                 |
        +-------+-----------+----------------------------------------------------------------------------------+
        | 0     | 0         | Tag: "n" (optional)                                                              |
        |       | 1         | Channel: int(channel)                                                            |
        | 1     | 0         | Duration: int(steps), float(note_value), "d" Dotted, "m" Measures, "b" Beats     |
        |       | n         | Position: int(step), float(measures), "M" Measure, "B" Beat                      |
        | 3     | 0         | Velocity: int(velocity)                                                          |
        +-------+-----------+----------------------------------------------------------------------------------+

    Parameters
    ----------
    Velocity(100), int : Sets the velocity of the note being pressed.
    Gate(1.0) : Sets the `Gate` as a ratio of Duration as the respective midi message from Note On to Note Off lag.
    Tied(False) : Sets a `Note` as tied if set as `True`.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Beats(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def __init__(self, *parameters):
        self._velocity: int         = 100
        self._gate: Fraction        = Fraction(1)
        super().__init__(*parameters)


    def velocity(self, velocity: int = 100) -> Self:
        self._velocity = velocity
        return self


    def gate(self, gate: float = None) -> Self:
        self._gate = ra.Gate(gate)._rational
        return self


    def checksum(self) -> int:
        """16-bit checksum for a `Note`."""
        master: int = super().checksum()
        master ^= self._velocity << 7 + 4
        master ^= int(self._gate * 100)
        return master & 0xFFFF  # 16-bit


    def is_clipped(self) -> bool:
        return super().is_clipped() \
            or self._velocity < 0 or self._velocity > 128
    
    
    def _set_element_from_token(self, token: str, previous_element: Union['Element', None] = None) -> bool:
        if not super()._set_element_from_token(token, previous_element):
            return False
        token = od.DSL.normalize(token)
        token_operand = od.Token(token)
        # Set tied or untied
        field_1: str = token_operand.get_field(1)
        # Set Velocity
        field_3: str = token_operand.get_field(3)
        if field_3 is not None:
            number = o.string_to_number(field_3)
            if isinstance(number, int):
                self << ou.Velocity(number)
        return True
    

    def __eq__(self, other: Any) -> bool:
        match other:
            case PairedMessage():
                if not isinstance(self, other.__class__):   # Note subclasses need to be exhaustively compared to mismatch classes
                    return self.getPlaylist(devices_header=False) == other.getPlaylist(devices_header=False)
                return super().__eq__(other) \
                    and self._velocity  == other._velocity \
                    and self._gate      == other._gate
            case Element():
                # Makes a playlist comparison
                return self.getPlaylist(devices_header=False) == other.getPlaylist(devices_header=False)
            case _:
                return super().__eq__(other)

    
    def __mod__(self, operand: o.T) -> o.T:
        match operand:
            case od.Pipe():
                match operand._data:
                    case ou.Velocity():     return ou.Velocity() << od.Pipe(self._velocity)
                    case ra.Gate():         return ra.Gate() << od.Pipe(self._gate)
                    case _:                 return super().__mod__(operand)
            case ou.Velocity():     return ou.Velocity() << od.Pipe(self._velocity)
            case ra.Gate():         return ra.Gate() << od.Pipe(self._gate)
            case _:                 return super().__mod__(operand)


    def getVectordict(self) -> dict[str, int]:
        vectordict: dict[str, int] = super().getVectordict()
        vectordict["velocity"] = self._velocity
        return vectordict


    def getSerialization(self) -> dict:
        serialization = super().getSerialization()
        serialization["parameters"]["velocity"] = o.serialize( self._velocity )
        serialization["parameters"]["gate"]     = o.serialize( self._gate )
        return serialization

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict) -> 'Note':
        if isinstance(serialization, dict) and ("class" in serialization and serialization["class"] == self.__class__.__name__ and "parameters" in serialization and
            "velocity" in serialization["parameters"] and "gate" in serialization["parameters"]):

            super().loadSerialization(serialization)
            self._velocity  = o.deserialize( serialization["parameters"]["velocity"] )
            self._gate      = o.deserialize( serialization["parameters"]["gate"] )
        return self


    def __lshift__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case PairedMessage():
                super().__lshift__(operand)
                self._velocity      = operand._velocity
                self._gate          = operand._gate
            case od.Pipe():
                match operand._data:
                    case ou.Velocity():     self._velocity  = operand._data._unit
                    case ra.Gate():         self._gate      = operand._data._rational
                    case _:                 super().__lshift__(operand)
            case ou.Velocity():     self._velocity = operand._unit
            case ra.Gate():         self._gate = operand._rational
            case _:
                super().__lshift__(operand)
        return self



class Trigger(PairedMessage):
    """`Element -> Elementary -> DeviceElement -> ChannelElement -> PairedMessage -> Trigger`

    A `Trigger` element is to be used in conjugation with a `DrumKit` resulting in a Midi note message on the given pitch.

    The applicable fields(:) for each token(,) in a `Line`, like in `"t:1/8:Kick, _9:1/8::75"`:

        +-------+-----------+----------------------------------------------------------------------------------+
        | Field | Parameter | Parameter Values                                                                 |
        +-------+-----------+----------------------------------------------------------------------------------+
        | 0     | 0         | Tag: "t"                                                              |
        |       | 1         | Channel: int(channel)                                                            |
        | 1     | 0         | Duration: int(steps), float(note_value), "d" Dotted, "m" Measures, "b" Beats     |
        |       | n         | Position: int(step), float(measures), "M" Measure, "B" Beat                      |
        | 2     | n         | Sample: str(sample), int(nth sample)                                             |
        | 3     | 0         | Velocity: int(velocity)                                                          |
        +-------+-----------+----------------------------------------------------------------------------------+

    Parameters
    ----------
    Velocity(100), int : Sets the velocity of the note being pressed.
    Gate(1.0) : Sets the `Gate` as a ratio of Duration as the respective midi message from Note On to Note Off lag.
    Tied(False) : Sets a `Note` as tied if set as `True`.
    Sample(1), str, int : In case it is a `DrumKit` sample to be played, set the name of that sample via `Trigger`.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Steps(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def __init__(self, *parameters):
        self._sample: str | int = 1 # By default is the first sample
        super().__init__()
        # Equivalent to one Step
        self._duration_beats = og.settings._quantization    # Quantization is a Beats value already
        for single_parameter in parameters: # Faster than passing a tuple
            self << single_parameter


    def _set_element_from_token(self, token: str, previous_element: Union['Element', None] = None) -> bool:
        if not super()._set_element_from_token(token, previous_element):
            return False
        token = od.DSL.normalize(token)
        token_operand = od.Token(token)
        # Set Pitch
        field_2: str = token_operand.get_field(2)
        if field_2 is not None:
            field_2 = field_2.strip()
            sample_nth: int = o.string_to_number(field_2, as_is=True)
            if isinstance(sample_nth, int):
                self << sample_nth
            elif field_2 != "":
                self << field_2
        return True
    

    def pitch_centroid(self) -> int:
        return self.get_absolute_pitch()


    def increase_pitch_centroid(self) -> Self:
        return self


    def decrease_pitch_centroid(self) -> Self:
        return self


    def get_absolute_pitch(self) -> int:
        drum_kit = og.DrumKit()
        if self._owner_clip is not None:
            drum_kit << self._owner_clip._drum_kit
        pitch = drum_kit.get_pitch(self._sample)
        if isinstance(pitch, int):
            return pitch
        return og.Pitch(pitch).get_absolute_pitch()

    
    def get_sample_name(self) -> str:
        match self._sample:
            case int():
                if self._owner_clip is not None:
                    drum_kit = og.DrumKit(self._owner_clip._drum_kit)
                    return drum_kit.get_name_by_id(self._sample)
                drum_kit = og.DrumKit()
                return drum_kit.get_name_by_id(self._sample)
            case str():
                return self._sample
        return "Rest"   # Rest by default

    
    def get_sample_id(self) -> int:
        match self._sample:
            case int():
                if self._sample > 0:
                    return self._sample
            case str():
                if self._owner_clip is not None:
                    lc_sample: str = self._sample.strip().lower()
                    if lc_sample != "":
                        for index, sample_name in enumerate(self._owner_clip._drum_kit.keys()):
                            if sample_name.lower().find(lc_sample) != -1:
                                return index + 1
        return 0    # Considers a Rest

    
    def set_sample_id(self, sample_id: int) -> Self:
        if self._owner_clip is not None:
            for index, sample in enumerate(self._owner_clip._drum_kit.keys()):
                if index + 1 == sample_id:
                    self._sample = sample
                    break
        return self

    
    def get_pitch_by_sample_id(self, sample_id: int) -> int:
        if self._owner_clip is not None:
            for index, sample_name in enumerate(self._owner_clip._drum_kit.keys()):
                if index + 1 == sample_id:
                    return self._owner_clip._drum_kit[sample_name]
        return 0    # Considers a Rest
        

    def checksum(self) -> int:
        """16-bit checksum for a `Note`."""
        master: int = super().checksum()
        master ^= self.get_absolute_pitch() << 4
        master ^= self.get_sample_id() << 4
        return master & 0xFFFF  # 16-bit


    def is_clipped(self, pitch: int) -> bool:
        return super().is_clipped() \
            or pitch < 0 or pitch > 128


    def pitch_centroid(self) -> int:
        return self.get_absolute_pitch()


    def __eq__(self, other: Any) -> bool:
        match other:
            case Trigger():
                if not isinstance(self, other.__class__):   # Note subclasses need to be exhaustively compared to mismatch classes
                    return self.getPlaylist(devices_header=False) == other.getPlaylist(devices_header=False)
                return super().__eq__(other) and self._sample == other._sample
            case str():
                # ":" is what defines a Token or "_" is what defines a Field
                if od.Field.is_a_field(other):
                    return super().__eq__(od.Field(other))
                else:
                    return self.get_sample_name().lower() == other.lower()
            case _:
                return super().__eq__(other)


    def __lt__(self, other: Any) -> bool:
        match other:
            case Trigger():
                # Adds predictability in sorting and consistency in clipping
                if self._position_beats == other._position_beats:
                    self_sample_id: int = self.get_sample_id()
                    other_sample_id: int = other.get_sample_id()
                    if self_sample_id == other_sample_id:
                        return super().__lt__(other)
                    return self_sample_id < other_sample_id
                return super().__lt__(other)
            case _:
                return super().__lt__(other)

    
    def __gt__(self, other: Any) -> bool:
        match other:
            case Trigger():
                # Adds predictability in sorting and consistency in clipping
                if self._position_beats == other._position_beats:
                    self_sample_id: int = self.get_sample_id()
                    other_sample_id: int = other.get_sample_id()
                    if self_sample_id == other_sample_id:
                        return super().__gt__(other)
                    return self_sample_id > other_sample_id
                return super().__gt__(other)
            case _:
                return super().__gt__(other)
    

    def __mod__(self, operand: o.T) -> o.T:
        """
        The % symbol is used to extract a Parameter, in the case of a Note,
        those Parameters are the ones of the Element, like Position and Duration,
        plus the Rest's Duration and Pitch, Velocity and Gate, the last one
        with a value of 0.90 by default.

        Examples
        --------
        >>> note = Note("F")
        >>> note % Key() % str() >> Print()
        F
        """
        match operand:
            case od.Pipe():
                match operand._data:
                    case od.Sample():       return operand._data << self._sample
                    case str():             return self._sample
                    case _:                 return super().__mod__(operand)
            case od.Sample():       return operand.copy() << self._sample
            case str():             return self.get_sample_name()
            case int():             return self.get_sample_id()
            case ou.PitchCentroid():
                return ou.PitchCentroid(self.pitch_centroid())
            case _:                 return super().__mod__(operand)


    def getVectordict(self) -> dict[str, int]:
        vectordict: dict[str, int] = super().getVectordict()
        vectordict["pitch"] = self.pitch_centroid()
        return vectordict


    # CREATION VS REPRESENTATION
    def getPlotlist(self, position_beats: Fraction | None = None) -> list[dict]:
        
        self_plotlist: list[dict] = []

        if self._duration_beats == 0:
            return []

        position_on: Fraction = Fraction(0)
        if position_beats is not None:
            position_on = position_beats + self._position_beats
        position_off: Fraction = position_on + self._duration_beats
        sample_id: int = self.get_sample_id()

        self_plotlist.append(
            {
                "trigger": {
                    "position_on": position_on,
                    "position_off": position_off,
                    "sample_id": sample_id,
                    "velocity": self._velocity,
                    "channel": self._channel_0,
                    "enabled": self._enabled,
                    "masked": self._masked,
                    "self": self,
                    "owner_clip": self._owner_clip
                }
            }
        )

        return self_plotlist


    def getPlaylist(self, position_beats: Fraction | None = None, devices_header = True) -> list[dict]:
        if not self._enabled: return []

        self_playlist: list[dict] = []

        absolute_position_beats: Fraction = Fraction(0)
        if position_beats is not None:
            absolute_position_beats = position_beats + self._position_beats

        if self._duration_beats <= 0:
            return []

        pitch_int: int = self.get_absolute_pitch()
        if self.is_clipped(pitch_int):
            return []

        if devices_header:
            devices: list[str] = og.settings._devices
            if self._owner_clip is not None:
                devices = self._owner_clip._devices
            self_playlist.append(
                {"devices": devices}
            )

        # Midi validation is done in the JsonMidiPlayer program
        self_playlist.append(
            {
                "position_beats": [absolute_position_beats.numerator, absolute_position_beats.denominator],
                "midi_message": {
                    "status_byte": 0x90 | self._channel_0,
                    "data_byte_1": pitch_int,
                    "data_byte_2": self._velocity
                }
            }
        )
        finish_position_beats: Fraction = absolute_position_beats + self._duration_beats * self._gate
        self_playlist.append(
            {
                "position_beats": [finish_position_beats.numerator, finish_position_beats.denominator],
                "midi_message": {
                    "status_byte": 0x80 | self._channel_0,
                    "data_byte_1": pitch_int,
                    "data_byte_2": 0
                }
            }
        )

        return self_playlist


    def getMidilist(self, position_beats: Fraction | None = None) -> list[dict]:
        if not self._enabled: return []
        
        self_midilist: list[dict] = []

        self_duration_beats: Fraction = self._duration_beats * self._gate
        self_duration: float = float(self_duration_beats)
        if self_duration == 0:
            return []    # Next note

        pitch_int: int = self.get_absolute_pitch()
        if self.is_clipped(pitch_int):
            return []    # Next note

        # Validation is done by midiutil Midi Range Validation
        note_dict: dict = super().getMidilist(position_beats)[0]
        note_dict["event"]          = "Note"
        note_dict["duration"]       = self_duration
        note_dict["velocity"]       = self._velocity
        note_dict["pitch"]          = pitch_int
        note_dict["priority"]       = 0x60

        self_midilist.append(note_dict)

        return self_midilist


    def getSerialization(self) -> dict:
        serialization = super().getSerialization()
        serialization["parameters"]["sample"]   = o.serialize( self._sample )
        return serialization

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict) -> 'Note':
        if isinstance(serialization, dict) and ("class" in serialization and serialization["class"] == self.__class__.__name__ and "parameters" in serialization and
            "sample" in serialization["parameters"]):

            super().loadSerialization(serialization)
            self._sample    = o.deserialize( serialization["parameters"]["sample"] )
        return self


    def __lshift__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case Trigger():
                super().__lshift__(operand)
                self._sample        = operand._sample
            case od.Pipe():
                match operand._data:
                    case od.Sample():       self._sample == operand._data._data
                    case str():             self._sample == operand._data
                    case _:                 super().__lshift__(operand)
            case od.Sample():
                self._sample == operand._data
            case str():
                # ":" is what defines a Token or "_" is what defines a Field
                if od.Token.is_a_token(operand) or od.Field.is_a_field(operand):
                    super().__lshift__(operand)
                elif operand.strip().lower() == "Rest":
                    self._sample = 0
                else:
                    self._sample = operand
            case int():
                self._sample = operand
            case _:
                super().__lshift__(operand)
        return self


    def __iadd__(self, operand: any) -> Union[TypeElement, 'Clip']:
        from . import operand_container as oc
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case int():
                sample_id: int = self.get_sample_id()
                sample_id += operand
                return self.set_sample_id(sample_id)
            case ou.Semitone():
                self += operand._unit
            case ou.Degree():
                if self._owner_clip is not None:
                    degrees: int = operand._unit
                    sample_id: int = self.get_sample_id()
                    while degrees > 0 and sample_id < 129:
                        sample_id += 1
                        existing_samples: int = (self._owner_clip & sample_id).len()
                        if existing_samples: degrees -= 1
                    while degrees < 0 and sample_id > 0:
                        sample_id -= 1
                        existing_samples: int = (self._owner_clip & sample_id).len()
                        if existing_samples: degrees += 1
                    if 0 <= sample_id < 128:
                        self.set_sample_id(sample_id)
                return self
        return super().__iadd__(operand)


    def __isub__(self, operand: any) -> Union[TypeElement, 'Clip']:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case int():
                sample_id: int = self.get_sample_id()
                sample_id -= operand
                return self.set_sample_id(sample_id)
            case ou.Semitone():
                self -= operand._unit
            case ou.Degree():
                negative_degree = operand * -1
                self += negative_degree
                return self
        return super().__isub__(operand)



class TalkieTrigger(Trigger):
    """`Element -> Elementary -> DeviceElement -> ChannelElement -> PairedMessage -> Trigger -> TalkieTrigger`

    A `TalkieTrigger` element is to be used for to send a Talkie toggle message on the given number (sample_id).

    The applicable fields(:) for each token(,) in a `Line`, like in `"to:1/8:move, _9:1/8::75"`:

        +-------+-----------+----------------------------------------------------------------------------------+
        | Field | Parameter | Parameter Values                                                                 |
        +-------+-----------+----------------------------------------------------------------------------------+
        | 0     | 0         | Tag: "to"                                                                        |
        |       | 1         | Channel: int(channel)                                                            |
        | 1     | 0         | Duration: int(steps), float(note_value), "d" Dotted, "m" Measures, "b" Beats     |
        |       | n         | Position: int(step), float(measures), "M" Measure, "B" Beat                      |
        | 2     | n         | Sample: str(program name), int(program number)                                   |
        | 3     | 0         | Velocity: int(value)                                                                |
        +-------+-----------+----------------------------------------------------------------------------------+

    Parameters
    ----------
    Velocity(100), int : Sets the velocity of the note being pressed.
    Gate(1.0) : Sets the `Gate` as a ratio of Duration as the respective midi message from Note On to Note Off lag.
    Tied(False) : Sets a `Note` as tied if set as `True`.
    Sample(1), str, int : In case it is a `DrumKit` sample to be played, set the name of that sample via `Trigger`.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Steps(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    
    # CREATION VS REPRESENTATION
    def getPlotlist(self, position_beats: Fraction | None = None) -> list[dict]:
        
        self_plotlist: list[dict] = []

        if self._duration_beats == 0:
            return []

        position_on: Fraction = Fraction(0)
        if position_beats is not None:
            position_on = position_beats + self._position_beats
        position_off: Fraction = position_on + self._duration_beats
        sample_id: int = self._sample
        if not isinstance(sample_id, int):
            sample_id = self.get_sample_id()

        self_plotlist.append(
            {
                "trigger": {
                    "position_on": position_on,
                    "position_off": position_off,
                    "sample_id": sample_id,
                    "velocity": self._velocity,
                    "channel": self._channel_0,
                    "enabled": self._enabled,
                    "masked": self._masked,
                    "self": self,
                    "owner_clip": self._owner_clip
                }
            }
        )

        return self_plotlist


    def getPlaylist(self, position_beats: Fraction | None = None, devices_header = True) -> list[dict]:
        if not self._enabled: return []

        self_playlist: list[dict] = []

        absolute_position_beats: Fraction = Fraction(0)
        if position_beats is not None:
            absolute_position_beats = position_beats + self._position_beats

        if self._duration_beats <= 0:
            return []

        if devices_header:
            devices: list[str] = og.settings._devices
            if self._owner_clip is not None:
                devices = self._owner_clip._devices
            self_playlist.append(
                {"devices": devices}
            )

        # Midi validation is done in the JsonMidiPlayer program
        self_playlist.append(
            {
                "position_beats": [absolute_position_beats.numerator, absolute_position_beats.denominator],
                "talkie_message": {
                    "message": "on",
                    "channel_0": self._channel_0,
                    "action": self._sample,
                    "value": self._velocity
                }
            }
        )
        finish_position_beats: Fraction = absolute_position_beats + self._duration_beats * self._gate
        self_playlist.append(
            {
                "position_beats": [finish_position_beats.numerator, finish_position_beats.denominator],
                "talkie_message": {
                    "message": "off"    # Paired with the one above
                }
            }
        )

        return self_playlist

    

class Note(PairedMessage):
    """`Element -> Elementary -> DeviceElement -> ChannelElement -> PairedMessage -> Note`

    A `Note` element is the most important `Element` and basically represents a Midi note message including Note On and Note Off.

    The applicable fields(:) for each token(,) in a `Line`, like in `":1/8:C5#, n_9:1/8::75"`:

        +-------+-----------+----------------------------------------------------------------------------------+
        | Field | Parameter | Parameter Values                                                                 |
        +-------+-----------+----------------------------------------------------------------------------------+
        | 0     | 0         | Tag: "n" (optional)                                                              |
        |       | 1         | Channel: int(channel)                                                            |
        | 1     | 0         | Duration: int(steps), float(note_value), "d" Dotted, "m" Measures, "b" Beats     |
        |       | n         | Position: int(step), float(measures), "M" Measure, "B" Beat                      |
        | 2     | 0         | Pitch: int(octave), float(degree), "A"-"G" Key, "#" Sharp, "b" Flat, "n" Natural |
        | 3     | 0         | Velocity: int(velocity)                                                          |
        +-------+-----------+----------------------------------------------------------------------------------+

    Parameters
    ----------
    Velocity(100), int : Sets the velocity of the note being pressed.
    Gate(1.0) : Sets the `Gate` as a ratio of Duration as the respective midi message from Note On to Note Off lag.
    Tied(False) : Sets a `Note` as tied if set as `True`.
    Pitch(settings) : As the name implies, sets the absolute Pitch of the `Note`, the `Pitch` operand itself add many functionalities, like, \
        `Scale`, `Degree` and `KeySignature`.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Beats(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def __init__(self, *parameters):
        self._pitch: og.Pitch = og.Pitch()
        super().__init__(*parameters)


    def pitch(self, key: Optional[int] = 0, octave: Optional[int] = 4) -> Self:
        self._pitch << ou.Key(key) << ou.Octave(octave)
        return self


    def checksum(self) -> int:
        """16-bit checksum for a `Note`."""
        master: int = super().checksum()
        master ^= self.get_absolute_pitch() << 4
        return master & 0xFFFF  # 16-bit


    def is_clipped(self, pitch: int) -> bool:
        return super().is_clipped() \
            or pitch < 0 or pitch > 128


    def pitch_centroid(self) -> int:
        return self.get_absolute_pitch()


    def increase_pitch_centroid(self) -> Self:
        self._pitch += ou.Octave(1)
        return self


    def decrease_pitch_centroid(self) -> Self:
        self._pitch -= ou.Octave(1)
        return self


    def get_absolute_pitch(self) -> int:
        return self._pitch.get_absolute_pitch()
    
    
    def _set_element_from_token(self, token: str, previous_element: Union['Element', None] = None) -> bool:
        if not super()._set_element_from_token(token, previous_element):
            return False
        token = od.DSL.normalize(token)
        token_operand = od.Token(token)
        # Set Pitch
        field_2: str = token_operand.get_field(2)
        if field_2 is not None:
            # Extract Major and minor
            major = 'M' if 'M' in field_2 else ''
            minor = 'm' if 'm' in field_2 else ''
            # Get the remaining string without letter and accidental
            field_2 = field_2.replace(major, '')
            field_2 = field_2.replace(minor, '')
            if major:
                self._pitch << ou.Major()
            elif minor:
                self._pitch << ou.Minor()
            self._pitch << field_2
        return True
    

    def __eq__(self, other: Any) -> bool:
        match other:
            case Note():
                if not isinstance(self, other.__class__):   # Note subclasses need to be exhaustively compared to mismatch classes
                    return self.getPlaylist(devices_header=False) == other.getPlaylist(devices_header=False)
                return super().__eq__(other) \
                    and self._pitch     == other._pitch
            case str():
                # ":" is what defines a Token or "_" is what defines a Field
                if od.Field.is_a_field(other):
                    return super().__eq__(od.Field(other))
                else:
                    return self._pitch == other
            case _:
                return super().__eq__(other)


    def __lt__(self, other: Any) -> bool:
        match other:
            case Note():
                # Adds predictability in sorting and consistency in clipping
                if self._position_beats == other._position_beats:
                    self_pitch: int = self.get_absolute_pitch()
                    other_pitch: int = other.get_absolute_pitch()
                    if self_pitch == other_pitch:
                        return super().__lt__(other)
                    return self_pitch < other_pitch
                return super().__lt__(other)
            case _:
                return super().__lt__(other)

    
    def __gt__(self, other: Any) -> bool:
        match other:
            case Note():
                # Adds predictability in sorting and consistency in clipping
                if self._position_beats == other._position_beats:
                    self_pitch: int = self.get_absolute_pitch()
                    other_pitch: int = other.get_absolute_pitch()
                    if self_pitch == other_pitch:
                        return super().__gt__(other)
                    return self_pitch > other_pitch
                return super().__gt__(other)
            case _:
                return super().__gt__(other)
    

    def __mod__(self, operand: o.T) -> o.T:
        """
        The % symbol is used to extract a Parameter, in the case of a Note,
        those Parameters are the ones of the Element, like Position and Duration,
        plus the Rest's Duration and Pitch, Velocity and Gate, the last one
        with a value of 0.90 by default.

        Examples
        --------
        >>> note = Note("F")
        >>> note % Key() % str() >> Print()
        F
        """
        match operand:
            case od.Pipe():
                match operand._data:
                    case og.Pitch():        return self._pitch
                    case ou.PitchParameter() | ou.Natural() | ou.Quality() | str() | og.Scale():
                                            return self._pitch % operand
                    case _:                 return super().__mod__(operand)
            case og.Pitch():        return self._pitch.copy()
            case ou.PitchParameter() | ou.Natural() | ou.Quality() | str() | og.Scale() | ou.Mode():
                                    return self._pitch % operand
            case ou.PitchCentroid():
                return ou.PitchCentroid(self.pitch_centroid())
            case _:                 return super().__mod__(operand)


    def getVectordict(self) -> dict[str, int]:
        vectordict: dict[str, int] = super().getVectordict()
        vectordict["pitch"] = self.pitch_centroid()
        return vectordict


    # CREATION VS REPRESENTATION
    def getPlotlist(self, position_beats: Fraction | None = None) -> list[dict]:
        
        self_plotlist: list[dict] = []
        
        if self._duration_beats == 0:
            return []

        pitch_int: int = self._pitch.get_absolute_pitch()
        if self.is_clipped(pitch_int):
            return []

        position_on: Fraction = Fraction(0)
        if position_beats is not None:
            position_on = position_beats + self._position_beats

        position_off: Fraction = position_on + self._duration_beats

        self_plotlist.append(
            {
                "note": {
                    "position_on": position_on,
                    "position_off": position_off,
                    "pitch": pitch_int,
                    "tonic_key": self._pitch._tonic_key % 12,
                    "sharps": self._pitch.get_sharps(),
                    "mode": self._pitch._diatonic_mode_0,
                    "key_tonic": self._pitch._tonic_key,
                    "accidentals": self._pitch % ou.Accidental() % int(),
                    "velocity": self._velocity,
                    "channel": self._channel_0,
                    "enabled": self._enabled,
                    "masked": self._masked,
                    "self": self
                }
            }
        )

        return self_plotlist


    def getPlaylist(self, position_beats: Fraction | None = None, devices_header = True) -> list[dict]:
        if not self._enabled: return []

        self_playlist: list[dict] = []

        absolute_position_beats: Fraction = Fraction(0)
        if position_beats is not None:
            absolute_position_beats = position_beats + self._position_beats

        if self._duration_beats <= 0:
            return []

        pitch_int: int = self._pitch.get_absolute_pitch()
        if self.is_clipped(pitch_int):
            return []

        if devices_header:
            devices: list[str] = og.settings._devices
            if self._owner_clip is not None:
                devices = self._owner_clip._devices
            self_playlist.append(
                {"devices": devices}
            )

        # Midi validation is done in the JsonMidiPlayer program
        self_playlist.append(
            {
                "position_beats": [absolute_position_beats.numerator, absolute_position_beats.denominator],
                "midi_message": {
                    "status_byte": 0x90 | self._channel_0,
                    "data_byte_1": pitch_int,
                    "data_byte_2": self._velocity
                }
            }
        )
        finish_position_beats: Fraction = absolute_position_beats + self._duration_beats * self._gate
        self_playlist.append(
            {
                "position_beats": [finish_position_beats.numerator, finish_position_beats.denominator],
                "midi_message": {
                    "status_byte": 0x80 | self._channel_0,
                    "data_byte_1": pitch_int,
                    "data_byte_2": 0
                }
            }
        )

        return self_playlist


    def getMidilist(self, position_beats: Fraction | None = None) -> list[dict]:
        if not self._enabled: return []
        
        self_midilist: list[dict] = []

        self_duration_beats: Fraction = self._duration_beats * self._gate
        self_duration: float = float(self_duration_beats)
        if self_duration == 0:
            return []

        pitch_int: int = self._pitch.get_absolute_pitch()
        if self.is_clipped(pitch_int):
            return []

        # Validation is done by midiutil Midi Range Validation
        note_dict: dict             = super().getMidilist(position_beats)[0]
        note_dict["event"]          = "Note"
        note_dict["duration"]       = self_duration
        note_dict["velocity"]       = self._velocity
        note_dict["pitch"]          = pitch_int
        note_dict["priority"]       = 0x60

        self_midilist.append(note_dict)

        return self_midilist


    def getSerialization(self) -> dict:
        serialization = super().getSerialization()
        serialization["parameters"]["pitch"]    = o.serialize( self._pitch )
        return serialization

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict) -> 'Note':
        if isinstance(serialization, dict) and ("class" in serialization and serialization["class"] == self.__class__.__name__ and "parameters" in serialization and
            "pitch" in serialization["parameters"]):

            super().loadSerialization(serialization)
            self._pitch     = o.deserialize( serialization["parameters"]["pitch"] )
        return self


    def __lshift__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case Note():
                super().__lshift__(operand)
                self._pitch         << operand._pitch
            case od.Pipe():
                match operand._data:
                    case og.Pitch():        self._pitch     = operand._data
                    case ou.PitchParameter() | ou.Natural() | ou.Quality() | str() | og.Scale():
                                            self._pitch << operand
                    case _:                 super().__lshift__(operand)
            case str():
                # ":" is what defines a Token or "_" is what defines a Field
                if od.Token.is_a_token(operand) or od.Field.is_a_field(operand):
                    super().__lshift__(operand)
                else:
                    self._pitch << operand
            case og.Pitch() | ou.PitchParameter() | ou.Natural() | ou.Quality() | None | og.Scale() | ou.Mode():
                self._pitch << operand
            case _:
                super().__lshift__(operand)
        return self


    def __iadd__(self, operand: any) -> 'Note':
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case og.Pitch() | ou.PitchParameter() | int():
                self._pitch += operand  # Specific and compounded parameter
                return self
            case _:
                return super().__iadd__(operand)


    def __isub__(self, operand: any) -> 'Note':
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case og.Pitch() | ou.PitchParameter() | int():
                self._pitch -= operand  # Specific and compounded parameter
                return self
            case _:
                return super().__isub__(operand)



class Composed(Element):
    """`Element -> Composed`

    An `Composed` element represents multiple elements in a single.

    Parameters
    ----------
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Measures(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    # CREATION VS REPRESENTATION
    def getPlotlist(self, position_beats: Fraction | None = None, mask_self = True) -> list[dict]:
        
        self_plotlist: list[dict] = []
        component_elements: list[Element] = self.get_elementary_components()

        composed_position_beats = Fraction(0)
        if position_beats is not None:
            composed_position_beats += position_beats + self._position_beats

        for single_element in component_elements:

            element_plotlist: list[dict] = single_element.getPlotlist(composed_position_beats)
            if mask_self:
                for single_dict in element_plotlist:
                    for value in single_dict.values():
                        value["self"] = self
            self_plotlist.extend(element_plotlist)

        return self_plotlist


    def getPlaylist(self, position_beats: Fraction | None = None, devices_header = True) -> list[dict]:
        if not self._enabled: return []

        self_playlist: list[dict] = []
        component_elements: list[Element] = self.get_elementary_components()

        composed_position_beats = Fraction(0)
        if position_beats is not None:
            composed_position_beats += position_beats + self._position_beats

        for single_element in component_elements:

            self_playlist.extend(
                single_element.getPlaylist(composed_position_beats)
            )

        return self_playlist


    def getMidilist(self, position_beats: Fraction | None = None) -> list[dict]:
        if not self._enabled: return []
        
        self_midilist: list[dict] = []
        component_elements: list[Element] = self.get_elementary_components()

        composed_position_beats = Fraction(0)
        if position_beats is not None:
            composed_position_beats += position_beats + self._position_beats

        for single_element in component_elements:

            self_midilist.extend(
                single_element.getMidilist(composed_position_beats)
            )

        return self_midilist



class Subclip(Composed):
    """`Element -> Composed -> Subclip`

    `Subclip` Allows a `Clip` to be treated like an Element making it grouped together.
    All settings not concerning Convertibles like Position or Duration, are passed to the Subclip.

    Contrary to the `Unison`, the net length of the of the `Clip` is always made to match the one of the `Subclip`.

    Use the operand `InSubclip` to set the sub Clip directly.

    Parameters
    ----------
    Clip([Note("C"), Note("p_1/8b, pi_E"), Note("p_1/4b, pi_G")]), list : The `Clip` to be used as Subclip inside \
        an `Element`, use `InElement` operand in order to be able to pass them through a Clip.
    Position(0), TimeValue, TimeUnit, int : The position on the staff in `Measures`.
    Duration(Beats(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def __init__(self, *parameters):
        from . import operand_container as oc
        self._clip: oc.Clip = oc.Clip( od.Pipe([Note("C"), Note("p_1/8b, pi_E"), Note("p_1/4b, pi_G")]) )
        super().__init__(*parameters)


    def _set_owner_clip(self, owner_clip: 'Clip') -> Self:
        from . import operand_container as oc
        if isinstance(owner_clip, oc.Clip):
            self._owner_clip = owner_clip
            self._clip._set_owner_clip(owner_clip)
        else:
            self._clip._set_owner_clip(self._owner_clip)
        return self


    def _set_element_from_token(self, token: str, previous_element: Union['Element', None] = None) -> bool:
        if not super()._set_element_from_token(token, previous_element):
            return False
        token_operand = od.Token(token)
        token_operand.remove_field(1).remove_field(0)
        token_fields = token_operand.get_fields()
        self._clip._items.clear()   # Start with a clean state
        for field in token_fields:
            self._clip += od.Line(field)
        return True


    def get_elementary_components(self) -> list['Elementary']:
        """Returns the elements directly, NO decoupling guaranteed (no copy)"""
        return self._clip.get_elementary_components()


    def __eq__(self, other: Any) -> bool:
        from . import operand_container as oc
        match other:
            case Subclip():
                return super().__eq__(other) and self._clip == other._clip
            case od.InSubclip():
                return self._clip.__eq__(other._data)
            case Element():
                # Makes a playlist comparison
                return self.getPlaylist(devices_header=False) == other.getPlaylist(devices_header=False)
            case _:
                return super().__eq__(other)


    def __mod__(self, operand: o.T) -> o.T:
        from . import operand_container as oc
        match operand:
            case od.Pipe():
                match operand._data:
                    case oc.Clip():
                        return self._clip
                    case _:
                        return super().__mod__(operand)
            case od.InSubclip():
                return self._clip.__mod__(operand._data)
            case oc.Clip():
                return self._clip.copy()
            case list():
                return self._clip % operand
            case _:
                return super().__mod__(operand)

    
    def getSerialization(self) -> dict:
        serialization = super().getSerialization()
        serialization["parameters"]["clip"] = o.serialize( self._clip )
        return serialization

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict) -> Self:
        if isinstance(serialization, dict) and ("class" in serialization and serialization["class"] == self.__class__.__name__ and "parameters" in serialization and
            "clip" in serialization["parameters"]):

            super().loadSerialization(serialization)
            self._clip = o.deserialize( serialization["parameters"]["clip"] )
        return self


    def _update_clip_duration(self) -> Self:
        clip_duration_beats: Fraction = self._clip.duration() % Fraction()
        if clip_duration_beats != self._duration_beats and clip_duration_beats > 0:
            ratio: Fraction = self._duration_beats / clip_duration_beats
            for single_element in self._clip._items:
                single_element._position_beats *= ratio
                single_element._duration_beats *= ratio
        return self


    def __lshift__(self, operand: any) -> Self:
        from . import operand_container as oc
        from . import operand_frame as of
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case Subclip():
                super().__lshift__(operand)
                self._clip = operand._clip.copy()
            case od.Pipe():
                match operand._data:
                    case oc.Clip():
                        self._clip = operand._data
                        self._set_owner_clip()
                    case _:
                        super().__lshift__(operand)
            case oc.Clip():
                self._clip = operand.copy()
            case od.InSubclip():
                self._clip.__lshift__(operand._data)

            # Allows the setting of the Clip via Line
            case od.Line(): # Place to set Line processing            
                self._clip << operand
            case str():
                if od.Line.is_a_line(operand):
                    self._clip.__lshift__(operand)
                else:
                    super().__lshift__(operand)

            case ou.Enabled() | ou.Disabled() | ol.Enable() | ol.Disable() | Element() | ra.Convertible() | tuple() | float() | Fraction():
                super().__lshift__(operand)

            case od.Serialization() | ou.Boolean() | od.Reset() | od.Clear() | None | tuple() \
                | Element() | og.Locus() | ra.Convertible() | int() | float() | Fraction() \
                | od.DSL() | od.Masking():

                super().__lshift__(operand)
            case _:
                self._clip << operand
        return self._update_clip_duration()


    def __iadd__(self, operand: any) -> Union[TypeElement, 'Clip']:
        match operand:
            case od.InSubclip():
                self._clip.__iadd__(operand._data)
                return self
            case _:
                result = super().__iadd__(operand)
                self._update_clip_duration()
                return result


    def __isub__(self, operand: any) -> Union[TypeElement, 'Clip']:
        match operand:
            case od.InSubclip():
                self._clip.__isub__(operand._data)
                return self
            case _:
                result = super().__isub__(operand)
                self._update_clip_duration()
                return result
    

    def __imul__(self, operand: any) -> Union[TypeElement, 'Clip']:
        match operand:
            case od.InSubclip():
                self._clip.__imul__(operand._data)
                return self
            case _:
                result = super().__imul__(operand)
                self._update_clip_duration()
                return result


    def __itruediv__(self, operand: any) -> Union[TypeElement, 'Clip']:
        match operand:
            case od.InSubclip():
                self._clip.__itruediv__(operand._data)
                return self
            case _:
                result = super().__itruediv__(operand)
                self._update_clip_duration()
                return result


    def __ifloordiv__(self, operand: any) -> Union[TypeElement, 'Clip']:
        match operand:
            case od.InSubclip():
                self._clip.__ifloordiv__(operand._data)
                return self
            case _:
                result = super().__ifloordiv__(operand)
                self._update_clip_duration()
                return result



class Unison(Subclip):
    """`Element -> Composed -> Subclip -> Unison`

    A `Unison` element aggregates any other type of `Element` of any amount. Its main purpose it's \
        to be used with percussion orchestration where multiple instruments are "shot" at the same time.

    The elements length and the self duration are completely unrelated, that is what makes it different from a `Subclip`, \
        where the length are guaranteed to be matched automatically.

    Use the operand `InSubclip` to set the sub Clip directly.

    Parameters
    ----------
    Clip([Note("C"), Note("p_1/8b, pi_E"), Note("p_1/4b, pi_G")]), list : The `Clip` to be used as Subclip inside \
        an `Element`, use `InElement` operand in order to be able to pass them through a Clip.
    Position(0), TimeValue, TimeUnit, int : The position on the staff in `Measures`.
    Duration(Beats(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    """

    # CHAINABLE OPERATIONS

    def _update_clip_duration(self) -> Self:
        # In the case of a Unison there is none matching durations
        return self



class Rhythm(Composed):
    """`Element -> Composed -> Rhythm`

    A `Rhythm` can represent a Note or a Trigger in forms like a triplet, a shuffle or a galop.

    Parameters
    ----------
    Velocity(100), int : Sets the velocity of the note being pressed.
    Gate(1.0) : Sets the `Gate` as a ratio of Duration as the respective midi message from Note On to Note Off lag.
    Tied(False) : Sets a `Note` as tied if set as `True`.
    Pitch(settings) : As the name implies, sets the absolute Pitch of the `Note`, the `Pitch` operand itself add many functionalities, like, \
        `Scale`, `Degree` and `KeySignature`.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Measures(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def __init__(self, *parameters):
        self._paired_message: PairedMessage = Note()
        super().__init__(*parameters)


    def _set_owner_clip(self, owner_clip: 'Clip') -> Self:
        from . import operand_container as oc
        if isinstance(owner_clip, oc.Clip):
            self._owner_clip = owner_clip
            self._paired_message._owner_clip = owner_clip
        return self


    def pitch_centroid(self) -> int:
        return self._paired_message.pitch_centroid()


    def increase_pitch_centroid(self) -> Self:
        self._pitch += ou.Octave(1)
        return self


    def decrease_pitch_centroid(self) -> Self:
        self._pitch -= ou.Octave(1)
        return self
    
    
    def _set_element_from_token(self, token: str, previous_element: Union['Element', None] = None) -> bool:
        if not super()._set_element_from_token(token, previous_element):
            return False
        token = od.DSL.normalize(token)
        token_fields: list[str] = token.split(":")
        # Remove the positional and duration field from the token
        if len(token_fields) > 2:
            token_fields[1] = ""
        # Process token to become a paired_message token
        if token_fields[0] != "":
            field_parameters: list[str] = token_fields[0].split("_")
            field_parameters.pop(0) # Pop the Rhythm tag
            if field_parameters and field_parameters[0] in _element_type:
                new_paired_message = _element_type[field_parameters[0]]()
                if isinstance(new_paired_message, PairedMessage):
                    self._paired_message = new_paired_message << self._paired_message
                    token_fields[0] = "_".join(field_parameters)
                    paired_message_token: str = ":".join(token_fields)
                    self._paired_message._set_element_from_token(paired_message_token)
            if len(field_parameters) > 1:
                channel: str = field_parameters[1]
                self._paired_message << ou.Channel(channel)
        return True


    def get_elementary_components(self) -> list['Elementary']:
        """Returns the elements directly, NO decoupling guaranteed (no copy)"""
        return [ self._paired_message ]


    def __eq__(self, other: Any) -> bool:
        match other:
            case Rhythm():
                return super().__eq__(other) and self._paired_message == other._paired_message
            case str():
                # ":" is what defines a Token or "_" is what defines a Field
                if od.Field.is_a_field(other) and ("p" in other or "d" in other or "l" in other):
                    return super().__eq__(other)
                else:
                    return self._paired_message == other
            case _:
                return super().__eq__(other)


    def __lt__(self, other: Any) -> bool:
        match other:
            case Rhythm():
                # Adds predictability in sorting and consistency in clipping
                if self._position_beats == other._position_beats:
                    self_paired_message: int = self._paired_message
                    other_paired_message: int = other._paired_message
                    if self_paired_message == other_paired_message:
                        return super().__lt__(other)
                    return self_paired_message < other_paired_message
                return super().__lt__(other)
            case _:
                return super().__lt__(other)

    
    def __gt__(self, other: Any) -> bool:
        match other:
            case Rhythm():
                # Adds predictability in sorting and consistency in clipping
                if self._position_beats == other._position_beats:
                    self_paired_message: int = self._paired_message
                    other_paired_message: int = other._paired_message
                    if self_paired_message == other_paired_message:
                        return super().__gt__(other)
                    return self_paired_message < other_paired_message
                return super().__gt__(other)
            case _:
                return super().__gt__(other)
    

    def __mod__(self, operand: o.T) -> o.T:
        """
        The % symbol is used to extract a Parameter, in the case of a Note,
        those Parameters are the ones of the Element, like Position and Duration,
        plus the Rest's Duration and Pitch, Velocity and Gate, the last one
        with a value of 0.90 by default.

        Examples
        --------
        >>> note = Note("F")
        >>> note % Key() % str() >> Print()
        F
        """
        match operand:
            case od.Pipe():
                match operand._data:
                    case PairedMessage():   return self._paired_message
                    case _:                 return super().__mod__(operand)
            case int() | str() | ou.Channel() | ou.Velocity() | ra.Gate() | \
                 og.Pitch() | ou.PitchParameter() | ou.Natural() | ou.Quality() | og.Scale() | ou.Mode() | \
                 od.Sample() | ou.PitchCentroid():
                                    return self._paired_message % operand
            case _:                 return super().__mod__(operand)


    def getVectordict(self) -> dict[str, int]:
        vectordict: dict[str, int] = super().getVectordict()
        vectordict["pitch"] = self.pitch_centroid()
        return vectordict


    def getSerialization(self) -> dict:
        serialization = super().getSerialization()
        serialization["parameters"]["paired_message"] = o.serialize( self._paired_message )
        return serialization

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict) -> Self:
        if isinstance(serialization, dict) and ("class" in serialization and serialization["class"] == self.__class__.__name__ and "parameters" in serialization and
            "paired_message" in serialization["parameters"]):

            super().loadSerialization(serialization)
            self._paired_message = o.deserialize( serialization["parameters"]["paired_message"] )
        return self


    def __lshift__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case Rhythm():
                super().__lshift__(operand)
                self._paired_message << operand._paired_message
            case od.Pipe():
                match operand._data:
                    case PairedMessage():   self._paired_message = operand._data
                    case int() | None | ou.Channel() | ou.Velocity() | ra.Gate() | \
                        og.Pitch() | ou.PitchParameter() | ou.Natural() | ou.Quality() | og.Scale() | ou.Mode() | \
                        od.Sample() | ou.PitchCentroid():
                        self._paired_message << operand
                    case _:                 super().__lshift__(operand)
            case PairedMessage():
                self._paired_message = operand.copy()
            case str():
                # ":" is what defines a Token or "_" is what defines a Field
                if od.Token.is_a_token(operand) or od.Field.is_a_field(operand):
                    super().__lshift__(operand)
                else:
                    self._paired_message << operand
            case int() | None | ou.Channel() | ou.Velocity() | ra.Gate() | \
                 og.Pitch() | ou.PitchParameter() | ou.Natural() | ou.Quality() | og.Scale() | ou.Mode() | \
                 od.Sample() | ou.PitchCentroid():
                self._paired_message << operand
            case _:
                super().__lshift__(operand)
        return self


    def __iadd__(self, operand: any) -> 'Note':
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case og.Pitch() | ou.PitchParameter() | int():
                self._paired_message += operand
                return self
            case _:
                return super().__iadd__(operand)


    def __isub__(self, operand: any) -> 'Note':
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case og.Pitch() | ou.PitchParameter() | int():
                self._paired_message -= operand
                return self
            case _:
                return super().__isub__(operand)



class Tuplet(Rhythm):
    """`Element -> Composed -> Rhythm -> Tuplet`

    A `Tuplet` element allows the repeated triggering of a `Note` accordingly to the given Count.

    Parameters
    ----------
    Count(8) : The number above the notation beam with 3 as being a triplet.
    Swing(0.5) : The ratio of time the `Note` is pressed.
    Velocity(100), int : Sets the velocity of the note being pressed.
    Gate(1.0) : Sets the `Gate` as a ratio of Duration as the respective midi message from Note On to Note Off lag.
    Tied(False) : Sets a `Note` as tied if set as `True`.
    Pitch(settings) : As the name implies, sets the absolute Pitch of the `Note`, the `Pitch` operand itself add many functionalities, like, \
        `Scale`, `Degree` and `KeySignature`.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Beats(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def __init__(self, *parameters):
        self._count: int        = 8
        self._swing: Fraction   = Fraction(1, 2)
        super().__init__()
        for single_parameter in parameters: # Faster than passing a tuple
            self << single_parameter


    def checksum(self) -> int:
        """16-bit checksum for a `Tuplet`."""
        master: int = 0 # It's just a wrapper
        for single_element in self.get_elementary_components():
            master += single_element.checksum()
        return master & 0xFFFF  # 16-bit


    def count(self, count: int = 8) -> Self:
        self._count = count
        return self

    def swing(self, swing: float = 0.5) -> Self:
        self._swing = Fraction(swing)
        return self


    def _set_element_from_token(self, token: str, previous_element: Union['Element', None] = None) -> bool:
        if not super()._set_element_from_token(token, previous_element):
            return False
        token = od.DSL.normalize(token)
        token_operand = od.Token(token)
        field_0: str = token_operand.get_field(0)
        if field_0 is not None and field_0 != "":
            field_parameters: list[str] = field_0.split("_")
            if len(field_parameters) > 2:
                parameter = field_parameters[2]
                count = o.string_to_number(parameter)
                if isinstance(count, int):
                    self << ou.Count(count)
        return True
    

    def __mod__(self, operand: o.T) -> o.T:
        """
        The % symbol is used to extract a Parameter, in the case of a Retrigger,
        those Parameters are the ones of the Element, like Position and Duration,
        plus the ones of a Note and the Count as 16 by default.

        Examples
        --------
        >>> retrigger = Retrigger("G") << Count(32)
        >>> retrigger % Count() % int() >> Print()
        32
        """
        match operand:
            case od.Pipe():
                match operand._data:
                    case ou.Count():        return operand._data << od.Pipe(self._count)
                    case ra.Swing():        return operand._data << od.Pipe(self._swing)
                    case _:                 return super().__mod__(operand)
            case ou.Count():        return ou.Count() << od.Pipe(self._count)
            case int():             return self._count
            case ra.Swing():        return ra.Swing() << od.Pipe(self._swing)
            case _:                 return super().__mod__(operand)


    def get_elementary_components(self) -> list['Elementary']:
        """Returns the elements directly, NO decoupling guaranteed (no copy)"""
        single_duration_beats: Fraction = self._duration_beats / self._count
        single_durations: list[Fraction] = []
        for index in range(self._count):
            swing_ratio: Fraction = self._swing
            if index % 2:
                swing_ratio = 1 - swing_ratio
            element_duration_beats: Fraction = single_duration_beats * Fraction(2) * swing_ratio
            single_durations.append(element_duration_beats)
        self._paired_message._position_beats = Fraction(0)
        rhythm_elements = [
            self._paired_message.copy(ra.Duration(single_durations[index])) for index in range(len(single_durations))
        ]
        for index in range(1, len(single_durations)):
            rhythm_elements[index]._position_beats = rhythm_elements[index - 1]._position_beats + rhythm_elements[index - 1]._duration_beats
        return rhythm_elements

    
    def getSerialization(self) -> dict:
        serialization = super().getSerialization()
        serialization["parameters"]["count"]    = o.serialize( self._count )
        serialization["parameters"]["swing"]    = o.serialize( self._swing )
        return serialization

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict) -> Self:
        if isinstance(serialization, dict) and ("class" in serialization and serialization["class"] == self.__class__.__name__ and "parameters" in serialization and
            "count" in serialization["parameters"] and "swing" in serialization["parameters"]):

            super().loadSerialization(serialization)
            self._count     = o.deserialize( serialization["parameters"]["count"] )
            self._swing     = o.deserialize( serialization["parameters"]["swing"] )
        return self


    def __lshift__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case Tuplet():
                super().__lshift__(operand)
                self._count  = operand._count
                self._swing  = operand._swing
            case od.Pipe():
                match operand._data:
                    case ou.Count():                self._count = operand._data.__mod__(od.Pipe( int() ))
                    case ra.Swing():                self._swing = operand._data._rational
                    case _:                         super().__lshift__(operand)
            case ou.Count():
                if operand > 0:
                    self._count = operand.__mod__(od.Pipe( int() ))
            case int():
                self._count = operand
            case ra.Swing():
                if operand < 0:
                    self._swing = Fraction(0)
                elif operand > 1:
                    self._swing = Fraction(1)
                else:
                    self._swing = operand._rational
            case _:
                super().__lshift__(operand)
        return self



class Duple(Rhythm):
    """`Element -> Composed -> Rhythm -> Duple`

    A `Duple` is a note played twice in its entire durations.

    Parameters
    ----------
    Velocity(100), int : Sets the velocity of the note being pressed.
    Gate(1.0) : Sets the `Gate` as a ratio of Duration as the respective midi message from Note On to Note Off lag.
    Tied(False) : Sets a `Note` as tied if set as `True`.
    Pitch(settings) : As the name implies, sets the absolute Pitch of the `Note`, the `Pitch` operand itself add many functionalities, like, \
        `Scale`, `Degree` and `KeySignature`.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Measures(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def get_elementary_components(self) -> list['Elementary']:
        """Returns the elements directly, NO decoupling guaranteed (no copy)"""
        single_duration_beats: Fraction = self._duration_beats / 2
        self._paired_message._position_beats = Fraction(0)
        self._paired_message._duration_beats = single_duration_beats
        first_paired_message = self._paired_message
        second_paired_message = first_paired_message.copy()
        second_paired_message._position_beats += first_paired_message._duration_beats
        return [first_paired_message, second_paired_message]



class Triplet(Rhythm):
    """`Element -> Composed -> Rhythm -> Triplet`

    A `Triplet` is the given Note split three times resulting in each single note with a 1/3 of the original duration.

    Parameters
    ----------
    Velocity(100), int : Sets the velocity of the note being pressed.
    Gate(1.0) : Sets the `Gate` as a ratio of Duration as the respective midi message from Note On to Note Off lag.
    Tied(False) : Sets a `Note` as tied if set as `True`.
    Pitch(settings) : As the name implies, sets the absolute Pitch of the `Note`, the `Pitch` operand itself add many functionalities, like, \
        `Scale`, `Degree` and `KeySignature`.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Beats(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def get_elementary_components(self) -> list['Elementary']:
        """Returns the elements directly, NO decoupling guaranteed (no copy)"""
        single_duration_beats: Fraction = self._duration_beats / 3
        self._paired_message._position_beats = Fraction(0)
        self._paired_message._duration_beats = single_duration_beats
        first_paired_message = self._paired_message
        second_paired_message = first_paired_message.copy()
        second_paired_message._position_beats += single_duration_beats
        third_paired_message = second_paired_message.copy()
        third_paired_message._position_beats += single_duration_beats
        return [first_paired_message, second_paired_message, third_paired_message]



class Broken(Triplet):
    """`Element -> Composed -> Rhythm -> Triplet -> Broken`

    With a `Broken` triplet, it won't play the second note (plays only the first and third notes) of the triplet.

    Parameters
    ----------
    Velocity(100), int : Sets the velocity of the note being pressed.
    Gate(1.0) : Sets the `Gate` as a ratio of Duration as the respective midi message from Note On to Note Off lag.
    Tied(False) : Sets a `Note` as tied if set as `True`.
    Pitch(settings) : As the name implies, sets the absolute Pitch of the `Note`, the `Pitch` operand itself add many functionalities, like, \
        `Scale`, `Degree` and `KeySignature`.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Beats(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def get_elementary_components(self) -> list['Elementary']:
        """Returns the elements directly, NO decoupling guaranteed (no copy)"""
        broken_triplet: list[Element] = super().get_elementary_components()
        broken_triplet[1] = Rest(broken_triplet[1])
        return broken_triplet



class Quadruplet(Rhythm):
    """`Element -> Composed -> Rhythm -> Quadruplet`

    A `Quadruplet` is the given Note split four times resulting in each single resulting note with a 1/4 of the original duration.

    Parameters
    ----------
    Velocity(100), int : Sets the velocity of the note being pressed.
    Gate(1.0) : Sets the `Gate` as a ratio of Duration as the respective midi message from Note On to Note Off lag.
    Tied(False) : Sets a `Note` as tied if set as `True`.
    Pitch(settings) : As the name implies, sets the absolute Pitch of the `Note`, the `Pitch` operand itself add many functionalities, like, \
        `Scale`, `Degree` and `KeySignature`.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Beats(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def get_elementary_components(self) -> list['Elementary']:
        """Returns the elements directly, NO decoupling guaranteed (no copy)"""
        single_duration_beats: Fraction = self._duration_beats / 4
        self._paired_message._duration_beats = single_duration_beats
        return [
            self._paired_message.copy(ra.Position(single_duration_beats * index)) for index in range(4)
        ]



class Galop(Rhythm):
    """`Element -> Composed -> Rhythm -> Galop`

    A `Galop` is the results in the typical sequence when a single 1/4 note is split to a 1/8 note followed by two 1/16 notes.

    Parameters
    ----------
    Velocity(100), int : Sets the velocity of the note being pressed.
    Gate(1.0) : Sets the `Gate` as a ratio of Duration as the respective midi message from Note On to Note Off lag.
    Tied(False) : Sets a `Note` as tied if set as `True`.
    Pitch(settings) : As the name implies, sets the absolute Pitch of the `Note`, the `Pitch` operand itself add many functionalities, like, \
        `Scale`, `Degree` and `KeySignature`.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Beats(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def get_elementary_components(self) -> list['Elementary']:
        """Returns the elements directly, NO decoupling guaranteed (no copy)"""
        single_durations: list[Fraction] = [
            self._duration_beats / 2,
            self._duration_beats / 4,
            self._duration_beats / 4,
        ]
        self._paired_message._position_beats = Fraction(0)
        rhythm_elements = [
            self._paired_message.copy(ra.Duration(single_durations[index])) for index in range(3)
        ]
        for index in range(1, 3):
            rhythm_elements[index]._position_beats = rhythm_elements[index - 1]._position_beats + rhythm_elements[index - 1]._duration_beats
        return rhythm_elements



class ReversedGalop(Galop):
    """`Element -> Composed -> Rhythm -> Galop -> ReversedGalop`

    A `ReversedGalop` is the results in the typical sequence when a single 1/4 note is expanded to two 1/16 notes followed by a 1/8 note.

    Parameters
    ----------
    Velocity(100), int : Sets the velocity of the note being pressed.
    Gate(1.0) : Sets the `Gate` as a ratio of Duration as the respective midi message from Note On to Note Off lag.
    Tied(False) : Sets a `Note` as tied if set as `True`.
    Pitch(settings) : As the name implies, sets the absolute Pitch of the `Note`, the `Pitch` operand itself add many functionalities, like, \
        `Scale`, `Degree` and `KeySignature`.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Beats(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def get_elementary_components(self) -> list['Elementary']:
        return reversed(super().get_elementary_components())



class Shuffle(Rhythm):
    """`Element -> Composed -> Rhythm -> Shuffle`

    A `Shuffle` is the results in the typical sequence when a single 1/4 note is split to a 1/8 dotted note followed by one 1/16 note.

    Parameters
    ----------
    Velocity(100), int : Sets the velocity of the note being pressed.
    Gate(1.0) : Sets the `Gate` as a ratio of Duration as the respective midi message from Note On to Note Off lag.
    Tied(False) : Sets a `Note` as tied if set as `True`.
    Pitch(settings) : As the name implies, sets the absolute Pitch of the `Note`, the `Pitch` operand itself add many functionalities, like, \
        `Scale`, `Degree` and `KeySignature`.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Beats(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def get_elementary_components(self) -> list['Elementary']:
        """Returns the elements directly, NO decoupling guaranteed (no copy)"""
        single_durations: list[Fraction] = [
            self._duration_beats * 3 / 4,
            self._duration_beats * 1 / 4,
        ]
        self._paired_message._position_beats = Fraction(0)
        rhythm_elements = [
            self._paired_message.copy(ra.Duration(single_durations[index])) for index in range(len(single_durations))
        ]
        for index in range(1, len(single_durations)):
            rhythm_elements[index]._position_beats = rhythm_elements[index - 1]._position_beats + rhythm_elements[index - 1]._duration_beats
        return rhythm_elements



class ReversedShuffle(Shuffle):
    """`Element -> Composed -> Rhythm -> Shuffle -> ReversedShuffle`

    A `ReversedShuffle` is the results in the typical sequence when a single 1/4 note is expanded to a 1/16 note followed by one 1/8 dotted note.

    Parameters
    ----------
    Velocity(100), int : Sets the velocity of the note being pressed.
    Gate(1.0) : Sets the `Gate` as a ratio of Duration as the respective midi message from Note On to Note Off lag.
    Tied(False) : Sets a `Note` as tied if set as `True`.
    Pitch(settings) : As the name implies, sets the absolute Pitch of the `Note`, the `Pitch` operand itself add many functionalities, like, \
        `Scale`, `Degree` and `KeySignature`.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Beats(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def get_elementary_components(self) -> list['Elementary']:
        return reversed(super().get_elementary_components())



class Syncopate(Rhythm):
    """`Element -> Composed -> Rhythm -> Syncopate`

    A `Syncopate` is the results in the typical sequence when a single 1/4 note is split to a 1/16 note followed by a 1/8 note
    and ends with a 1/16 note.

    Parameters
    ----------
    Velocity(100), int : Sets the velocity of the note being pressed.
    Gate(1.0) : Sets the `Gate` as a ratio of Duration as the respective midi message from Note On to Note Off lag.
    Tied(False) : Sets a `Note` as tied if set as `True`.
    Pitch(settings) : As the name implies, sets the absolute Pitch of the `Note`, the `Pitch` operand itself add many functionalities, like, \
        `Scale`, `Degree` and `KeySignature`.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Beats(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def get_elementary_components(self) -> list['Elementary']:
        """Returns the elements directly, NO decoupling guaranteed (no copy)"""
        single_durations: list[Fraction] = [
            self._duration_beats * 1 / 4,
            self._duration_beats * 1 / 2,
            self._duration_beats * 1 / 4,
        ]
        self._paired_message._position_beats = Fraction(0)
        rhythm_elements = [
            self._paired_message.copy(ra.Duration(single_durations[index])) for index in range(len(single_durations))
        ]
        for index in range(1, len(single_durations)):
            rhythm_elements[index]._position_beats = rhythm_elements[index - 1]._position_beats + rhythm_elements[index - 1]._duration_beats
        return rhythm_elements



class Offset(Rhythm):
    """`Element -> Composed -> Rhythm -> Offset`

    A `Offset` is the results in the typical sequence when a single 1/4 note is split to a 1/8 rest ending with a 1/8 note.

    Parameters
    ----------
    Velocity(100), int : Sets the velocity of the note being pressed.
    Gate(1.0) : Sets the `Gate` as a ratio of Duration as the respective midi message from Note On to Note Off lag.
    Tied(False) : Sets a `Note` as tied if set as `True`.
    Pitch(settings) : As the name implies, sets the absolute Pitch of the `Note`, the `Pitch` operand itself add many functionalities, like, \
        `Scale`, `Degree` and `KeySignature`.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Beats(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def get_elementary_components(self) -> list['Elementary']:
        """Returns the elements directly, NO decoupling guaranteed (no copy)"""
        self._paired_message._position_beats = Fraction(0)
        self._paired_message._duration_beats = self._duration_beats / 2
        left_rest = Rest(self._paired_message)
        right_note = self._paired_message
        right_note._position_beats += self._paired_message._duration_beats
        return [left_rest, right_note]



class ReversedOffset(Rhythm):
    """`Element -> Composed -> Rhythm -> ReversedOffset`

    A `ReversedOffset` is the results in the typical sequence when a single 1/4 note is split to a 1/8 note ending with a 1/8 rest.

    Parameters
    ----------
    Velocity(100), int : Sets the velocity of the note being pressed.
    Gate(1.0) : Sets the `Gate` as a ratio of Duration as the respective midi message from Note On to Note Off lag.
    Tied(False) : Sets a `Note` as tied if set as `True`.
    Pitch(settings) : As the name implies, sets the absolute Pitch of the `Note`, the `Pitch` operand itself add many functionalities, like, \
        `Scale`, `Degree` and `KeySignature`.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Beats(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def get_elementary_components(self) -> list['Elementary']:
        return reversed(super().get_elementary_components())



class Polyphony(Composed):
    """`Element -> Composed -> Polyphony`

    A `Polyphony` represent multiple notes played at once, like chords and clusters, thus the polyphony.

    Parameters
    ----------
    Velocity(100), int : Sets the velocity of the note being pressed.
    Gate(1.0) : Sets the `Gate` as a ratio of Duration as the respective midi message from Note On to Note Off lag.
    Pitch(settings) : As the name implies, sets the absolute Pitch of the `Note`, the `Pitch` operand itself add many functionalities, like, \
        `Scale`, `Degree` and `KeySignature`.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Beats(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def __init__(self, *parameters):
        self._root_note = Note()
        super().__init__( *parameters )

    
    def _set_owner_clip(self, owner_clip: 'Clip') -> Self:
        from . import operand_container as oc
        if isinstance(owner_clip, oc.Clip):
            self._owner_clip = owner_clip
            self._root_note._owner_clip = owner_clip
        return self


    def _set_element_from_token(self, token: str, previous_element: Union['Element', None] = None) -> bool:
        if not super()._set_element_from_token(token, previous_element):
            return False
        if not self._root_note._set_element_from_token(token):
            return False
        self._root_note << self
        self._root_note._position_beats = Fraction(0)
        return True
    

    def get_absolute_pitch(self) -> int:
        return self._root_note.get_absolute_pitch()


    def pitch_centroid(self) -> int:
        return self._paired_message.pitch_centroid()


    def increase_pitch_centroid(self) -> Self:
        return self


    def decrease_pitch_centroid(self) -> Self:
        return self
    

    def get_elementary_components(self) -> list['Elementary']:
        """Returns the elements directly, NO decoupling guaranteed (no copy)"""
        return [ self._root_note ]


    def getVectordict(self) -> dict[str, int]:
        vectordict: dict[str, int] = super().getVectordict()
        vectordict["pitch"] = self.pitch_centroid()
        return vectordict


    def __eq__(self, other: Any) -> bool:
        match other:
            case Polyphony():
                return super().__eq__(other) and self._root_note == other._root_note
            case str():
                # ":" is what defines a Token or "_" is what defines a Field
                if od.Field.is_a_field(other) and ("p" in other or "d" in other or "l" in other):
                    return super().__eq__(other)
                else:
                    return self._root_note == other
            case Element():
                # Makes a playlist comparison
                return self.getPlaylist(devices_header=False) == other.getPlaylist(devices_header=False)
            case _:
                return super().__eq__(other)
    

    def __mod__(self, operand: o.T) -> o.T:
        match operand:
            case od.Pipe():
                match operand._data:
                    case Note():            return self._root_note
                    case _:                 return super().__mod__(operand)
            case Note():            return self._root_note.copy()
            case int() | ou.Channel() | ou.Velocity() | ra.Gate() | og.Pitch() | ou.PitchParameter() | ou.Natural() | ou.Quality() | None | og.Scale() | ou.Mode():
                                    return self._root_note % operand
            case ou.PitchCentroid():
                return ou.PitchCentroid(self.pitch_centroid())
            case _:                 return super().__mod__(operand)


    def getSerialization(self) -> dict:
        serialization = super().getSerialization()
        serialization["parameters"]["root_note"]    = o.serialize( self._root_note )
        return serialization

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict) -> Self:
        if isinstance(serialization, dict) and ("class" in serialization and serialization["class"] == self.__class__.__name__ and "parameters" in serialization and
            "root_note" in serialization["parameters"]):

            super().loadSerialization(serialization)
            self._root_note     = o.deserialize( serialization["parameters"]["root_note"] )
        return self


    def __lshift__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case Polyphony():
                super().__lshift__(operand)
                self._root_note << operand._root_note
            case od.Pipe():
                match operand._data:
                    case Note():
                        self._root_note = operand._data
                    case Note() | int() | ou.Channel() | ou.Velocity() | ra.Gate() | og.Pitch() | ou.PitchParameter() \
                        | ou.Natural() | ou.Quality() | None | og.Scale() | ou.Mode():
                        self._root_note << operand
                    case _:
                        super().__lshift__(operand)
            case str():
                # ":" is what defines a Token or "_" is what defines a Field
                if od.Token.is_a_token(operand) or od.Field.is_a_field(operand):
                    super().__lshift__(operand)
                else:
                    self._root_note << operand
            case Note() | int() | ou.Channel() | ou.Velocity() | ra.Gate() | og.Pitch() | ou.PitchParameter() \
                | ou.Natural() | ou.Quality() | None | og.Scale() | ou.Mode():
                self._root_note << operand
            case _:
                super().__lshift__(operand)
        return self


    def __iadd__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case og.Pitch() | ou.PitchParameter() | int():
                self._root_note += operand
                return self
            case _:
                return super().__iadd__(operand)


    def __isub__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case og.Pitch() | ou.PitchParameter() | int():
                self._root_note -= operand
                return self
            case _:
                return super().__isub__(operand)



class Cluster(Polyphony):
    """`Element -> Composed -> Polyphony -> Cluster`

    A `Cluster` element allows the triggering of notes concerning specific pitch parameter (Ex. `Degree`) of a given `Scale`.
    Being a `Chord`, it's also able to have its own `Scale` to work on, besides being able to do inversions.

    The applicable fields(:) for each token(,) in a `Line`, like in `"cl:3b:E_-_G_A, c:3b"`:

        +-------+-----------+-----------------------------------------------------------------------------------+
        | Field | Parameter | Parameter Values                                                                  |
        +-------+-----------+-----------------------------------------------------------------------------------+
        | 0     | 0         | Tag: "cl"                                                                         |
        |       | 1         | Channel: int(Channel)                                                             |
        |       | 2         | Inversion: int(Inversion)                                                         |
        | 1     | 0         | Duration: int(Beats), float(NoteValue), "d" - Dotted, "m" - Measures, "b" - Beats |
        |       | n         | Position: int(Beat), float(Position), "m" - Measure, "b" - Beat                   |
        | 2     | n         | Pitch: int(Octave), float(Degree), "A" to "G" - Key, "#" - Sharp, "b" - Flat      |
        | 3     | 0         | Velocity: int(Velocity)                                                           |
        | n     | n         | Pitch: Each pitch for each n Note based on the base Note set in Field 2           |
        +-------+-----------+-----------------------------------------------------------------------------------+

    Parameters
    ----------
    list(['1n', '3n', '5n']) : Sets the specific pitch parameters (list) to result as `Note` for each single pitch parameter.
    Inversion(0) : The number of inversion of the `Chord`.
    Scale([]), KeySignature, str, None : Sets the `Scale` to be used, `None` uses the `defaults` scale.
    Arpeggio("None") : Sets the `Arpeggio` intended to do with the simultaneously pressed notes.
    Velocity(100), int : Sets the velocity of the note being pressed.
    Gate(1.0) : Sets the `Gate` as a ratio of Duration as the respective midi message from Note On to Note Off lag.
    Tied(False) : Sets a `Note` as tied if set as `True`.
    Pitch(settings) : As the name implies, sets the absolute Pitch of the `Note`, the `Pitch` operand itself add many functionalities, like, \
        `Scale`, `Degree` and `KeySignature`.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Beats(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def __init__(self, *parameters):
        self._pitches: list[og.Pitch] = [
            og.Pitch("1n"),
            og.Pitch("3n"),
            og.Pitch("5n")
        ]
        super().__init__( *parameters )


    def _set_element_from_token(self, token: str, previous_element: Union['Element', None] = None) -> bool:
        if not super()._set_element_from_token(token, previous_element):
            return False
        token = od.DSL.normalize(token)
        token_operand = od.Token(token)
        # Set Pitches
        field_2: str = token_operand.get_field(2)
        if field_2 is not None:
            self._pitches = []
            field = od.Field(field_2)
            field_parameters = field.get_parameters()
            for parameter in field_parameters:
                if parameter is not None:
                    new_pitch = og.Pitch()
                    # Extract Major and minor
                    major = 'M' if 'M' in parameter else ''
                    minor = 'm' if 'm' in parameter else ''
                    # Get the remaining string without letter and accidental
                    parameter = parameter.replace(major, '')
                    parameter = parameter.replace(minor, '')
                    if major:
                        new_pitch << ou.Major()
                    elif minor:
                        new_pitch << ou.Minor()
                    new_pitch << parameter
                    self._pitches.append(new_pitch)
            if self._pitches:
                self._root_note << self._pitches[0] # Sets root note pitch
        return True


    def get_elementary_components(self) -> list['Elementary']:
        """Returns the elements directly, NO decoupling guaranteed (no copy)"""
        cluster_elements: list[Element] = []
        for pitch_parameter in self._pitches:
            single_note: Note = Note(self._root_note, self, pitch_parameter)  # Owned by same clip
            cluster_elements.append( single_note )
        return cluster_elements


    def checksum(self) -> int:
        """16-bit checksum for a `Chord`."""
        master: int = 0
        for single_element in self.get_elementary_components():
            master += single_element.checksum()
        return master & 0xFFFF  # 16-bit

    
    def pitch_centroid(self) -> int:
        if self._pitches:
            total = sum(self._pitches)
            count = len(self._pitches)
            return math.floor(total / count)
        return -1   # Out of scope pitch


    def _updated_pitches(self) -> Self:
        if self._pitches:
            root_absolute_pitch: int = self._pitches[0].get_absolute_pitch()
            for single_pitch in self._pitches:
                semitone_offset: int = single_pitch.get_absolute_pitch() - root_absolute_pitch
                single_pitch << self._root_note._pitch
                single_pitch += ou.Semitone(semitone_offset)
        return self


    def __eq__(self, other: Any) -> bool:
        match other:
            case Cluster():
                return super().__eq__(other) and self._pitches == other._pitches
            case Element():
                # Makes a playlist comparison
                return self.getPlaylist(devices_header=False) == other.getPlaylist(devices_header=False)
            case _:
                return super().__eq__(other)
    

    def __mod__(self, operand: o.T) -> o.T:
        match operand:
            case od.Pipe():
                match operand._data:
                    case list():            return self._pitches
                    case od.Pitches():      return od.Pitches(self._pitches)
                    case _:                 return super().__mod__(operand)
            case ou.PitchCentroid():
                return ou.PitchCentroid(self.pitch_centroid())
            case list():            return o.deep_copy(self._pitches)
            case od.Pitches():      return od.Pitches(o.deep_copy(self._pitches))
            case _:                 return super().__mod__(operand)


    def getSerialization(self) -> dict:
        serialization = super().getSerialization()
        serialization["parameters"]["pitches"]      = o.serialize( self._pitches )
        return serialization

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict) -> Self:
        if isinstance(serialization, dict) and ("class" in serialization and serialization["class"] == self.__class__.__name__ and "parameters" in serialization and
            "pitches" in serialization["parameters"]):

            super().loadSerialization(serialization)
            self._pitches       = o.deserialize( serialization["parameters"]["pitches"] )
        return self


    def __lshift__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case Cluster():
                super().__lshift__(operand)
                self._pitches = o.deep_copy( operand._pitches )
            case od.Pipe():
                match operand._data:
                    case list():
                        if all(isinstance(item, og.Pitch) for item in operand._data):
                            self._pitches = operand._data
                        if self._pitches:
                            self._root_note << self._pitches[0]
                        else:
                            super().__lshift__(operand)
                    case od.Pitches():
                        self << od.Pipe(operand._data)
                    case _:
                        super().__lshift__(operand)
            case list():
                if all(isinstance(item, Element) for item in operand):
                    super().__lshift__(operand)
                else:
                    self._pitches = []
                    for pitch_parameter in operand:
                        new_pitch = self._root_note.copy(pitch_parameter)
                        self._pitches.append(new_pitch)
                    if self._pitches:
                        self._root_note << self._pitches[0]
            case od.Pitches():
                self << operand._data
            case _:
                super().__lshift__(operand)
        return self._updated_pitches()


    def __iadd__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case og.Pitch() | ou.PitchParameter() | int():
                for single_pitch in self._pitches:
                    single_pitch += operand
                self._root_note += operand
                return self
            case _:
                return super().__iadd__(operand)


    def __isub__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case og.Pitch() | ou.PitchParameter() | int():
                for single_pitch in self._pitches:
                    single_pitch -= operand
                self._root_note -= operand
                return self
            case _:
                return super().__isub__(operand)



class KeyScale(Polyphony):
    """`Element -> Composed -> Polyphony -> KeyScale`

    A `KeyScale` element allows the triggering of all notes concerning a specific `Scale`.

    Parameters
    ----------
    Arpeggio("None") : Sets the `Arpeggio` intended to do with the simultaneously pressed notes.
    Velocity(100), int : Sets the velocity of the note being pressed.
    Gate(1.0) : Sets the `Gate` as a ratio of Duration as the respective midi message from Note On to Note Off lag.
    Tied(False) : Sets a `Note` as tied if set as `True`.
    Pitch(settings) : As the name implies, sets the absolute Pitch of the `Note`, the `Pitch` operand itself add many functionalities, like, \
        `Scale`, `Degree` and `KeySignature`.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Measures(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def __init__(self, *parameters):
        super().__init__(ra.Measures(1))    # By default a Scale and a Chord has 1 Measure duration
        self._inversion: int = 0
        for single_parameter in parameters: # Faster than passing a tuple
            self << single_parameter


    def inversion(self, inversion: int = 1) -> Self:
        self._inversion = inversion
        return self


    def pitch_centroid(self) -> int:
        pitches: list[int] = [
            single_note._pitch.get_absolute_pitch() for single_note in self.get_elementary_components()
        ]
        if pitches:
            total = sum(pitches)
            count = len(pitches)
            return math.floor(total / count)
        return -1   # Out of scope pitch


    def increase_pitch_centroid(self) -> Self:
        self += ou.Inversion(1)
        return self


    def decrease_pitch_centroid(self) -> Self:
        self -= ou.Inversion(1)
        return self


    def __mod__(self, operand: o.T) -> o.T:
        match operand:
            case od.Pipe():
                match operand._data:
                    case ou.Inversion():    return ou.Inversion() << od.Pipe(self._inversion)
                    case _:                 return super().__mod__(operand)
            case ou.Inversion():    return ou.Inversion() << od.Pipe(self._inversion)
            case _:                 return super().__mod__(operand)


    def __eq__(self, other: Any) -> bool:
        match other:
            case self.__class__():
                return super().__eq__(other) \
                    and self._inversion     == other._inversion
            case Element():
                # Makes a playlist comparison
                return self.getPlaylist(devices_header=False) == other.getPlaylist(devices_header=False)
            case _:
                return super().__eq__(other)


    def _apply_inversion(self, notes: list[Note]) -> list[Note]:
        # Where the inversions are done
        inversion: int = self._inversion % len(notes)
        if inversion > 0:
            first_note = notes[inversion]
            not_first_note = True
            while not_first_note:   # Try to implement while inversion > 0 here
                not_first_note = False
                for single_note in notes:
                    if single_note._pitch < first_note._pitch:   # Critical operation
                        single_note << single_note % ou.Octave() + 1
                        if single_note % od.Pipe( int() ) < 128:
                            not_first_note = True # to result in another while loop
        # Final Octave adjustment
        octave_offset: ou.Octave = ou.Octave( self._inversion // len(notes) )
        if octave_offset != 0:
            for single_note in notes:
                single_note += octave_offset
        return notes


    def get_elementary_components(self) -> list['Elementary']:
        """Returns the elements directly, NO decoupling guaranteed (no copy)"""
        scale_notes: list[Note] = []
        active_scale: list[int] = self._root_note._pitch._scale
        if not active_scale:
            active_scale = self._get_time_signature() % list()
        total_keys: int = sum(1 for key in active_scale if key != 0)
        for shifting in range(total_keys):
            new_note: Note = Note(self._root_note, self)
            scale_notes.append( new_note )
            new_note._pitch._transposition += shifting
        scale_notes = self._apply_inversion(scale_notes)
        return scale_notes
    

    def getPlotlist(self, position_beats: Fraction | None = None) -> list[dict]:
        self_plotlist: list[dict] = super().getPlotlist(position_beats)
        # Makes sure the self middle pitch os passed once and only once to the last dict to be added on top of it
        if self_plotlist:
            self_plotlist[-1]["note"]["middle_pitch"] = self.get_absolute_pitch()
        return self_plotlist


    def getSerialization(self) -> dict:
        serialization = super().getSerialization()
        serialization["parameters"]["inversion"]    = o.serialize( self._inversion )
        return serialization

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict) -> 'KeyScale':
        if isinstance(serialization, dict) and ("class" in serialization and serialization["class"] == self.__class__.__name__ and "parameters" in serialization and
            "inversion" in serialization["parameters"]):
            
            super().loadSerialization(serialization)
            self._inversion = o.deserialize( serialization["parameters"]["inversion"] )
        return self


    def __lshift__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case KeyScale():
                super().__lshift__(operand)
                self._inversion = operand._inversion
            case od.Pipe():
                match operand._data:
                    case ou.Inversion():    self._inversion = operand._data._unit
                    case _:                 super().__lshift__(operand)
            case ou.Inversion():
                self._inversion = operand._unit
            case _:
                super().__lshift__(operand)
        return self



class Chord(KeyScale):
    """`Element -> Composed -> Polyphony -> KeyScale -> Chord`

    A `Chord` element allows the triggering of notes belonging to a specific `Scale`.

    The applicable fields(:) for each token(,) in a `Line`, like in `"c:3b:F, c_-_4_1:3b"`:

        +-------+-----------+-----------------------------------------------------------------------------------+
        | Field | Parameter | Parameter Values                                                                  |
        +-------+-----------+-----------------------------------------------------------------------------------+
        | 0     | 0         | Tag: "c"                                                                          |
        |       | 1         | Channel: int(Channel)                                                             |
        |       | 2         | Size: int(Size)                                                                   |
        |       | 3         | Inversion: int(Inversion)                                                         |
        | 1     | 0         | Duration: int(Beats), float(NoteValue), "d" - Dotted, "m" - Measures, "b" - Beats |
        |       | n         | Position: int(Beat), float(Position), "m" - Measure, "b" - Beat                   |
        | 2     | 0         | Pitch: int(Octave), float(Degree), "A" to "G" - Key, "#" - Sharp, "b" - Flat      |
        | 3     | 0         | Velocity: int(Velocity)                                                           |
        +-------+-----------+-----------------------------------------------------------------------------------+

    Parameters
    ----------
    Size(3) : Sets the amount of nots being pressed, the default is a triad.
    Inversion(0) : The number of inversion of the `Chord`.
    Dominant(False) : Defines the chord as `Dominant`.
    Diminished(False) : Defines the chord as `Diminished`.
    Augmented(False) : Defines the chord as `Augmented`.
    Sus2(False) : Defines the chord with a 2nd Suspended.
    Sus4(False) : Defines the chord with a 4th Suspended.
    Scale([]), KeySignature, list, str, None : Sets the `Scale` to be used, `None` or `[]` uses the `defaults` scale.
    Arpeggio("None") : Sets the `Arpeggio` intended to do with the simultaneously pressed notes.
    Velocity(100), int : Sets the velocity of the note being pressed.
    Gate(1.0) : Sets the `Gate` as a ratio of Duration as the respective midi message from Note On to Note Off lag.
    Tied(False) : Sets a `Note` as tied if set as `True`.
    Pitch(settings) : As the name implies, sets the absolute Pitch of the `Note`, the `Pitch` operand itself add many functionalities, like, \
        `Scale`, `Degree` and `KeySignature`.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Beats(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def __init__(self, *parameters):
        self._size: int             = 3
        self._dominant: bool        = False
        self._diminished: bool      = False
        self._augmented: bool       = False
        self._sus2: bool            = False
        self._sus4: bool            = False
        super().__init__(*parameters)


    def checksum(self) -> int:
        """16-bit checksum for a `Chord`."""
        master: int = 0
        for single_element in self.get_elementary_components():
            master += single_element.checksum()
        return master & 0xFFFF  # 16-bit


    def size(self, size: int = 3) -> Self:
        self._size = size
        return self

    def dominant(self, dominant: bool = True) -> Self:
        self._dominant = dominant
        return self

    def diminished(self, diminished: bool = True) -> Self:
        self._diminished = diminished
        return self

    def augmented(self, augmented: bool = True) -> Self:
        self._augmented = augmented
        return self

    def sus2(self, sus2: bool = True) -> Self:
        self._sus2 = sus2
        return self

    def sus4(self, sus4: bool = True) -> Self:
        self._sus4 = sus4
        return self


    def _set_element_from_token(self, token: str, previous_element: Union['Element', None] = None) -> bool:
        if not super()._set_element_from_token(token, previous_element):
            return False
        token = od.DSL.normalize(token)
        token_operand = od.Token(token)
        field_0: str = token_operand.get_field(0)
        if field_0 is not None and field_0 != "":
            field_parameters: list[str] = field_0.split("_")
            if len(field_parameters) > 2:
                size = field_parameters[2]
                size = o.string_to_number(size)
                if isinstance(size, int):
                    self << ou.Size(size)
            else:
                return True
            if len(field_parameters) > 3:
                inversion = field_parameters[3]
                size = o.string_to_number(inversion)
                if isinstance(size, int):
                    self << ou.Inversion(inversion)
        return True


    def __eq__(self, other: Any) -> bool:
        match other:
            case self.__class__():
                return super().__eq__(other) \
                    and self._size          == other._size \
                    and self._dominant      == other._dominant \
                    and self._diminished    == other._diminished \
                    and self._augmented     == other._augmented \
                    and self._sus2          == other._sus2 \
                    and self._sus4          == other._sus4
            case Element():
                # Makes a playlist comparison
                return self.getPlaylist(devices_header=False) == other.getPlaylist(devices_header=False)
            case _:
                return super().__eq__(other)
    

    def __mod__(self, operand: o.T) -> o.T:
        """
        The % symbol is used to extract a Parameter, in the case of a Chord,
        those Parameters are the ones of the Element, like Position and Duration,
        plus the ones of a Note, and the Scale, Degree, Inversion and others.

        Examples
        --------
        >>> chord = Chord("A") << Scale("minor") << Size("7th") << NoteValue(1/2)
        >>> chord % Degree() % str() >> Print()
        I
        """
        match operand:
            case od.Pipe():
                match operand._data:
                    case ou.Size():         return ou.Size() << od.Pipe(self._size)
                    case ou.Dominant():     return ou.Dominant() << od.Pipe(self._dominant)
                    case ou.Diminished():   return ou.Diminished() << od.Pipe(self._diminished)
                    case ou.Augmented():    return ou.Augmented() << od.Pipe(self._augmented)
                    case ou.Sus2():         return ou.Sus2() << od.Pipe(self._sus2)
                    case ou.Sus4():         return ou.Sus4() << od.Pipe(self._sus4)
                    case _:                 return super().__mod__(operand)
            case ou.Size():         return ou.Size() << od.Pipe(self._size)
            case ou.Dominant():     return ou.Dominant() << od.Pipe(self._dominant)
            case ou.Diminished():   return ou.Diminished() << od.Pipe(self._diminished)
            case ou.Augmented():    return ou.Augmented() << od.Pipe(self._augmented)
            case ou.Sus2():         return ou.Sus2() << od.Pipe(self._sus2)
            case ou.Sus4():         return ou.Sus4() << od.Pipe(self._sus4)
            case _:                 return super().__mod__(operand)


    def get_elementary_components(self) -> list['Elementary']:
        """Returns the elements directly, NO decoupling guaranteed (no copy)"""
        chord_notes: list[Note] = []
        for key_i in range(self._size):        # 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, ...
            single_note: Note = self._root_note.copy(self)  # Owned by same clip
            chord_notes.append( single_note )
            key_degree: int = key_i * 2 + 1    # all odd numbers, 1, 3, 5, ...
            if key_degree == 3:   # Third
                if self._sus2:
                    key_degree -= 1
                if self._sus4:
                    key_degree += 1   # cancels out if both sus2 and sus4 are set to true
            single_note._pitch._transposition += key_degree - 1  # Sets the note Shifting by degrees (scale tones) (int is a degree)
            # Chromatic offsets by Semitones
            if key_degree == 7:         # flattens the Seventh
                if self._dominant:
                    single_note._pitch -= ou.Semitone(1)
            if key_degree == 3 or key_degree == 5:  # flattens the Third and Fifth
                if self._diminished:
                    single_note._pitch -= ou.Semitone(1)
        chord_notes = self._apply_inversion(chord_notes)
        return chord_notes
    

    def getSerialization(self) -> dict:
        serialization = super().getSerialization()
        serialization["parameters"]["size"]         = o.serialize( self._size )
        serialization["parameters"]["dominant"]     = o.serialize( self._dominant )
        serialization["parameters"]["diminished"]   = o.serialize( self._diminished )
        serialization["parameters"]["augmented"]    = o.serialize( self._augmented )
        serialization["parameters"]["sus2"]         = o.serialize( self._sus2 )
        serialization["parameters"]["sus4"]         = o.serialize( self._sus4 )
        return serialization

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict):
        if isinstance(serialization, dict) and ("class" in serialization and serialization["class"] == self.__class__.__name__ and "parameters" in serialization and
            "size" in serialization["parameters"] and "dominant" in serialization["parameters"] and "diminished" in serialization["parameters"] and 
            "augmented" in serialization["parameters"] and "sus2" in serialization["parameters"] and "sus4" in serialization["parameters"]):

            super().loadSerialization(serialization)
            self._size          = o.deserialize( serialization["parameters"]["size"] )
            self._dominant      = o.deserialize( serialization["parameters"]["dominant"] )
            self._diminished    = o.deserialize( serialization["parameters"]["diminished"] )
            self._augmented     = o.deserialize( serialization["parameters"]["augmented"] )
            self._sus2          = o.deserialize( serialization["parameters"]["sus2"] )
            self._sus4          = o.deserialize( serialization["parameters"]["sus4"] )
        return self
      
    def __lshift__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case Chord():
                super().__lshift__(operand)
                self._size          = operand._size
                self._dominant      = operand._dominant
                self._diminished    = operand._diminished
                self._augmented     = operand._augmented
                self._sus2          = operand._sus2
                self._sus4          = operand._sus4
            case od.Pipe():
                match operand._data:
                    case ou.Size():                 self._size = operand._data._unit
                    case ou.Dominant():             self._dominant = operand._data.__mod__(od.Pipe( bool() ))
                    case ou.Diminished():           self._diminished = operand._data.__mod__(od.Pipe( bool() ))
                    case ou.Augmented():            self._augmented = operand._data.__mod__(od.Pipe( bool() ))
                    case ou.Sus2():                 self._sus2 = operand._data.__mod__(od.Pipe( bool() ))
                    case ou.Sus4():                 self._sus4 = operand._data.__mod__(od.Pipe( bool() ))
                    case _:                         super().__lshift__(operand)
            case ou.Size():                 self._size = operand._unit
            case str():
                # ":" is what defines a Token or "_" is what defines a Field
                if od.Token.is_a_token(operand) or od.Field.is_a_field(operand):
                    super().__lshift__(operand)
                else:
                    operand = operand.strip()
                    # Set Pitch parameters with the string
                    self._root_note._pitch << operand
                    # Set Chord size
                    self._size = ou.Size(od.Pipe( self._size ), operand)._unit
            case ou.Dominant():
                if operand:
                    self.set_all()
                self._dominant = operand.__mod__(od.Pipe( bool() ))
            case ou.Diminished():
                if operand:
                    self.set_all()
                self._diminished = operand.__mod__(od.Pipe( bool() ))
            case ou.Augmented():
                if operand:
                    self.set_all()
                self._augmented = operand.__mod__(od.Pipe( bool() ))
            case ou.Sus2():
                if operand:
                    self.set_all()
                self._sus2 = operand.__mod__(od.Pipe( bool() ))
            case ou.Sus4():
                if operand:
                    self.set_all()
                self._sus4 = operand.__mod__(od.Pipe( bool() ))
            case _: super().__lshift__(operand)
        return self


    def set_all(self, data: any = False):    # mutual exclusive
        self._dominant      = ou.Dominant(od.Pipe( self._dominant ), data).__mod__(od.Pipe( bool() ))
        self._diminished    = ou.Diminished(od.Pipe( self._diminished ), data).__mod__(od.Pipe( bool() ))
        self._augmented     = ou.Augmented(od.Pipe( self._augmented ), data).__mod__(od.Pipe( bool() ))
        self._sus2          = ou.Sus2(od.Pipe( self._sus2 ), data).__mod__(od.Pipe( bool() ))
        self._sus4          = ou.Sus4(od.Pipe( self._sus4 ), data).__mod__(od.Pipe( bool() ))



class SingleMessage(ChannelElement):
    """`Element -> Elementary -> DeviceElement -> ChannelElement -> SingleMessage`

    A `SingleMessage` is an element is made of a single midi message, meaning it as no length concerning plotting, playing and rendering.

    Parameters
    ----------
    Position(0), TimeValue, TimeUnit, int : The position on the staff in `Measures`.
    Duration(Quantization(settings)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(settings) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def playable_length(self) -> 'ra.Length':
        return ra.Length(self.start())



def clamp_value_128(value: int) -> int:
    return max(0, min(127, value))



class Automatable(SingleMessage):
    """`Element -> Elementary -> DeviceElement -> ChannelElement -> SingleMessage -> Automatable`

    An `Automatable` is an element that can be controllable by an `Automation` as a parameter,
    like `ControlChange`, `Aftertouch` or `PitchBend`.

    Parameters
    ----------
    Position(0), TimeValue, TimeUnit, int : The position on the staff in `Measures`.
    Duration(Quantization(settings)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(settings) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def set_from_value(self, value: int | float | Fraction) -> Self:
        return self

    def get_value(self) -> Fraction:
        return Fraction()



class ControlChange(Automatable):
    """`Element -> Elementary -> DeviceElement -> ChannelElement -> SingleMessage -> Automatable -> ControlChange`

    A `ControlChange` is an element that represents the CC midi messages of a Device.

    The applicable fields(:) for each token(,) in a `Line`, like in `"c:3b:F, c_-_4_1:3b"`:

        +-------+-----------+-----------------------------------------------------------------------------------+
        | Field | Parameter | Parameter Values                                                                  |
        +-------+-----------+-----------------------------------------------------------------------------------+
        | 0     | 0         | Tag: "cc"                                                                         |
        |       | 1         | Channel: int(Channel)                                                             |
        | 1     | 0         | Duration: int(Beats), float(NoteValue), "d" - Dotted, "m" - Measures, "b" - Beats |
        |       | n         | Position: int(Beat), float(Position), "m" - Measure, "b" - Beat                   |
        | 2     | 0         | Number: int(number), str(name), 1 - "Modulation"                                  |
        | 3     | 0         | Value: int(value)                                                                 |
        +-------+-----------+-----------------------------------------------------------------------------------+

    Parameters
    ----------
    Number(1) : The `Number` is 1 for Modulation.
    Value(0), int : The CC value to be set on the Device controller.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Steps(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def __init__(self, *parameters):
        self._number: int   = 1
        self._value: int    = 0
        super().__init__()
        # Equivalent to one Step
        self._duration_beats = og.settings._quantization    # Quantization is a Beats value already
        for single_parameter in parameters: # Faster than passing a tuple
            self << single_parameter


    def set_from_value(self, value: int | float | Fraction) -> Self:
        if isinstance(value, (int, float, Fraction)):
            self._value = round(value)
        return self


    def get_value(self) -> Fraction:
        return Fraction(self._value)


    def checksum(self) -> int:
        """16-bit checksum for a `ControlChange`."""
        master: int = super().checksum()
        master ^= (self._value << 8) | self._value
        master ^= (self._number << 8) | self._number
        return master & 0xFFFF  # 16-bit


    def is_clipped(self) -> bool:
        return super().is_clipped() \
            or self._number < 0 or self._number > 128


    def _set_element_from_token(self, token: str, previous_element: Union['Element', None] = None) -> bool:
        if not super()._set_element_from_token(token, previous_element):
            return False
        token_operand = od.Token(token)
        token_operand.remove_field(1).remove_field(0)
        token_fields = token_operand.get_fields()
        if token_fields:
            if token_fields[0] != "":
                self << ou.Number(token_fields[0])
            if len(token_fields) > 1 and token_fields[1] != "":
                self << ou.Value(token_fields[1])
            else:
                controller_number = self._number
                default_value = ou.Number._controllers[controller_number]["default_value"]
                self._value = default_value
        return True


    def __eq__(self, other: Any) -> bool:
        match other:
            case self.__class__():
                return super().__eq__(other) \
                    and self._number == other._number \
                    and self._value == other._value
            case Element():
                # Makes a playlist comparison
                return self.getPlaylist(devices_header=False) == other.getPlaylist(devices_header=False)
            case _:
                return super().__eq__(other)


    def __lt__(self, other: Any) -> bool:
        match other:
            case ControlChange():
                # Adds predictability in sorting and consistency in clipping
                if self._position_beats == other._position_beats:
                    if self._value == other._value:
                        return self._channel_0 < other._channel_0
                    return self._value < other._value
                return self._position_beats < other._position_beats
            case Element():
                return super().__lt__(other)
            case _:
                return self % other < other

    
    def __gt__(self, other: Any) -> bool:
        match other:
            case ControlChange():
                # Adds predictability in sorting and consistency in clipping
                if self._position_beats == other._position_beats:
                    if self._value == other._value:
                        return self._channel_0 > other._channel_0
                    return self._value > other._value
                return self._position_beats > other._position_beats
            case Element():
                return super().__gt__(other)
            case _:
                return self % other > other
    

    def __mod__(self, operand: o.T) -> o.T:
        """
        The % symbol is used to extract a Parameter, in the case of a ControlChange,
        those Parameters are the ones of the Element, like Position and Duration,
        and the Controller Number and Value as Number and Value.

        Examples
        --------
        >>> controller = Controller("Modulation")
        >>> controller % Number() % int() >> Print()
        1
        """
        match operand:
            case od.Pipe():
                match operand._data:
                    case ou.Number():           return operand._data << self._number
                    case ou.Value():            return operand._data << self._value
                    case _:                     return super().__mod__(operand)
            case int():                 return self._value
            case ou.Number():           return operand.copy() << self._number
            case ou.Value():            return operand.copy() << self._value
            case ou.Value14bit():
                return operand.copy(o.convert_7_to_14_bits(self._value, 0))
            case _:                     return super().__mod__(operand)


    def getVectordict(self) -> dict[str, int]:
        vectordict: dict[str, int] = super().getVectordict()
        vectordict["value"] = self._value
        return vectordict


    def getPlotlist(self, position_beats: Fraction | None = None) -> list[dict]:
        
        if self.is_clipped():
            return []
        
        self_plotlist: list[dict] = []
        
        position_on: Fraction = Fraction(0)
        if position_beats is not None:
            position_on = position_beats + self._position_beats

        # Midi validation is done in the JsonMidiPlayer program
        self_plotlist.append(
            {
                "automation": {
                    "group_id": self._number,
                    "position": position_on,
                    "value": clamp_value_128(self._value),
                    "channel": self._channel_0,
                    "enabled": self._enabled,
                    "masked": self._masked,
                    "self": self
                }
            }
        )

        return self_plotlist


    def getPlaylist(self, position_beats: Fraction | None = None, devices_header = True) -> list[dict]:
        if not self._enabled: return []

        if self.is_clipped():
            return []

        absolute_position_beats: Fraction = Fraction(0)
        if position_beats is not None:
            absolute_position_beats = position_beats + self._position_beats

        # Midi validation is done in the JsonMidiPlayer program
        self_playlist: list[dict] = []
            
        if devices_header:
            devices: list[str] = og.settings._devices
            if self._owner_clip is not None:
                devices = self._owner_clip._devices
            self_playlist.append(
                {"devices": devices}
            )

        self_playlist.append(
            {
                "position_beats": [absolute_position_beats.numerator, absolute_position_beats.denominator],
                "midi_message": {
                    "status_byte": 0xB0 | self._channel_0,
                    "data_byte_1": self._number,
                    "data_byte_2": clamp_value_128(self._value)
                }
            }
        )
        return self_playlist


    def getMidilist(self, position_beats: Fraction | None = None) -> list[dict]:
        if not self._enabled: return []

        if self.is_clipped():
            return []
        if not isinstance(position_beats, Fraction):
            position_beats = Fraction(0)
        self_midilist: list[dict]       = super().getMidilist(position_beats)
        self_midilist[0]["event"]       = "ControllerEvent"

        match(self._number):
            case 0 | 32:    self_midilist[0]["priority"] = 0x11
            case 123:       self_midilist[0]["priority"] = 0x90
            case _:         self_midilist[0]["priority"] = 0x50

        # Validation is done by midiutil Midi Range Validation
        self_midilist[0]["number"]      = self._number
        self_midilist[0]["value"]       = clamp_value_128(self._value)
        return self_midilist


    def getSerialization(self) -> dict:
        serialization = super().getSerialization()
        serialization["parameters"]["number"]   = o.serialize( self._number )
        serialization["parameters"]["value"]    = o.serialize( self._value )
        return serialization

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict):
        if isinstance(serialization, dict) and ("class" in serialization and serialization["class"] == self.__class__.__name__ and "parameters" in serialization and
            "value" in serialization["parameters"] and "number" in serialization["parameters"]):

            super().loadSerialization(serialization)
            self._value     = o.deserialize( serialization["parameters"]["value"] )
            self._number    = o.deserialize( serialization["parameters"]["number"] )
        return self


    def __lshift__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case ControlChange():
                super().__lshift__(operand)
                self._number    = operand._number
                self._value     = operand._value
            case od.Pipe():
                match operand._data:
                    case ou.Number():           self._number = operand._data._unit
                    case ou.Value():            self._value = operand._data._unit
                    case _:                     super().__lshift__(operand)
            case int():
                self._value = operand
            case ou.Number():
                self._number = operand._unit
            case str():
                # ":" is what defines a Token or "_" is what defines a Field
                if od.Token.is_a_token(operand) or od.Field.is_a_field(operand):
                    super().__lshift__(operand)
                else:
                    self._number = ou.Number(operand)._unit
            case ou.Value():
                self._value = operand._unit
            case ou.Value14bit():
                self._value = o.convert_14_to_7_bits(operand._unit)[0]
            case _: super().__lshift__(operand)
        return self


    def __iadd__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case int():
                self._value += operand  # Specific and compounded parameter
            case ou.Value():
                self._value += operand._unit  # Specific and compounded parameter
            case _:
                super().__iadd__(operand)
        return self


    def __isub__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case int():
                self._value -= operand  # Specific and compounded parameter
            case ou.Value():
                self._value -= operand._unit  # Specific and compounded parameter
            case _:
                super().__isub__(operand)
        return self


    # For the `Number` class
    _controller_number: dict[str, int] = {
        'bank':                 0,
        'modulation':           1,
        'breath':               2,
        'pedal':                3,
        'portamento.time':      4,
        'value.msb':            5,
        'volume':               6,
        'balance':              7,
        'pan':                  8,
        'expression':           9,
        'effect.1':             10,
        'control.1':            10,
        'effect.2':             11,
        'control.2':            11,
        'value.lsb':            12,
        'sustain':              13,
        'portamento':           14,
        'sostenuto':            15,
        'soft.pedal':           16,
        'legato':               17,
        'hold':                 18,
        'variation':            19,
        'resonance':            20,
        'release':              21,
        'attack':               22,
        'cutoff':               23,
        'portamento.control':   24,
        'reverb':               25,
        'tremolo':              26,
        'chorus':               27,
        'detune':               28,
        'phaser':               29,
        'data.increment':       30,
        'data.decrement':       31,
        'lsb':                  32,
        'msb':                  33,
        'sounds.off':           34,
        'reset':                35,
        'local':                36,
        'notes.off':            37,
        'omni.off':             38,
        'omni.on':              39,
        'mono.on':              40,
        'poly.on':              41
    }



# Channel mode messages determine how an instrument will process MIDI voice messages.

# 1st Data Byte      Description                Meaning of 2nd Data Byte
# -------------   ----------------------        ------------------------
#     79        Reset all  controllers            None; set to 0
#     7A        Local control                     0 = off; 127  = on
#     7B        All notes off                     None; set to 0
#     7C        Omni mode off                     None; set to 0
#     7D        Omni mode on                      None; set to 0
#     7E        Mono mode on (Poly mode off)      **
#     7F        Poly mode on (Mono mode off)      None; set to 0

# ** if value = 0 then the number of channels used is determined by the receiver;
#   all other values set a specific number of channels, beginning with the current basic channel.



class TalkieSet(ControlChange):
    """`Element -> Elementary -> DeviceElement -> ChannelElement -> SingleMessage -> Automatable -> ControlChange -> TalkieSet`

    A `TalkieSet` is an element that sends to a Talkie device a given setting.

    The applicable fields(:) for each token(,) in a `Line`, like in `"c:3b:F, c_-_4_1:3b"`:

        +-------+-----------+-----------------------------------------------------------------------------------+
        | Field | Parameter | Parameter Values                                                                  |
        +-------+-----------+-----------------------------------------------------------------------------------+
        | 0     | 0         | Tag: "set"                                                                         |
        |       | 1         | Channel: int(Channel)                                                             |
        | 1     | 0         | Duration: int(Beats), float(NoteValue), "d" - Dotted, "m" - Measures, "b" - Beats |
        |       | n         | Position: int(Beat), float(Position), "m" - Measure, "b" - Beat                   |
        | 2     | 0         | Number: int(number), str(name), 1 - "Modulation"                                  |
        | 3     | 0         | Value: int(value)                                                                 |
        +-------+-----------+-----------------------------------------------------------------------------------+

    Parameters
    ----------
    Number(1) : The `Number` is 1 for Modulation.
    Value(0), int : The CC value to be set on the Device controller.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Steps(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def getPlaylist(self, position_beats: Fraction | None = None, devices_header = True) -> list[dict]:
        if not self._enabled: return []

        if self.is_clipped():
            return []

        absolute_position_beats: Fraction = Fraction(0)
        if position_beats is not None:
            absolute_position_beats = position_beats + self._position_beats

        # Midi validation is done in the JsonMidiPlayer program
        self_playlist: list[dict] = []
            
        if devices_header:
            devices: list[str] = og.settings._devices
            if self._owner_clip is not None:
                devices = self._owner_clip._devices
            self_playlist.append(
                {"devices": devices}
            )

        self_playlist.append(
            {
                "position_beats": [absolute_position_beats.numerator, absolute_position_beats.denominator],
                "talkie_message": {
                    "message": "set",
                    "channel_0": self._channel_0,
                    "action": self._number,
                    "value": self._value
                }
            }
        )
        return self_playlist


class ControlChangePair(ControlChange):
    """`Element -> Elementary -> DeviceElement -> ChannelElement -> SingleMessage -> Automatable -> ControlChange -> ControlChangePair`

    A `ControlChangePair` represents a high resolution value split in MSB and LSB from 0 to 16,383.

    Parameters
    ----------
    MSB(0), Number : Selects the Most Significant Byte.
    LSB(0) : Selects the Least Significant Byte.
    Value(0), int : Sets the 14 bits value, high resolution, from 0 to 16,383.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Steps(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def __init__(self, *parameters):
        self._number_lsb: int   = 0
        self._value_lsb: int    = 0
        super().__init__(*parameters)

    def is_clipped(self) -> bool:
        return super().is_clipped() \
            or self._number_lsb < 0 or self._number_lsb > 128


    def checksum(self) -> int:
        """16-bit checksum for a `ControlChangePair`."""
        master: int = super().checksum()
        # In order to be neutral if `_value_lsb == 0`
        master += (self._number_lsb * self._value_lsb) << 8 | self._value_lsb
        return master & 0xFFFF  # 16-bit


    def __eq__(self, other: Any) -> bool:
        match other:
            case self.__class__():
                return super().__eq__(other) \
                    and self._number_lsb == other._number_lsb \
                    and self._value_lsb == other._value_lsb
            case Element():
                # Makes a playlist comparison
                return self.getPlaylist(devices_header=False) == other.getPlaylist(devices_header=False)
            case _:
                return super().__eq__(other)


    def __lt__(self, other: Any) -> bool:
        match other:
            case self.__class__():
                # Adds predictability in sorting and consistency in clipping
                if self._position_beats == other._position_beats:
                    if self % int() == other % int():
                        return self._channel_0 < other._channel_0
                    return self % int() < other % int()
                return self._position_beats < other._position_beats
            case Element():
                return super().__lt__(other)
            case _:
                return self % other < other

    
    def __gt__(self, other: Any) -> bool:
        match other:
            case self.__class__():
                # Adds predictability in sorting and consistency in clipping
                if self._position_beats == other._position_beats:
                    if self % int() == other % int():
                        return self._channel_0 > other._channel_0
                    return self % int() > other % int()
                return self._position_beats > other._position_beats
            case Element():
                return super().__gt__(other)
            case _:
                return self % other > other

    
    def __mod__(self, operand: o.T) -> o.T:
        """
        The % symbol is used to extract a Parameter, in the case of a ControlChange,
        those Parameters are the ones of the Element, like Position and Duration,
        and the Controller Number and Value as Number and Value.

        Examples
        --------
        >>> controller = Controller("Modulation")
        >>> controller % Number() % int() >> Print()
        1
        """
        match operand:
            case od.Pipe():
                match operand._data:
                    case ou.LSB():              return operand._data << self._number_lsb
                    case ou.ValueLSB():         return operand._data << self._value_lsb
                    case _:                     return super().__mod__(operand)
            case ou.LSB():
                return operand.copy() << self._number_lsb
            case ou.ValueLSB():
                return operand.copy() << self._value_lsb
            case ou.Value14bit():
                return operand.copy(o.convert_7_to_14_bits(self._value, self._value_lsb))
            case _:
                return super().__mod__(operand)


    def getPlaylist(self, position_beats: Fraction | None = None, devices_header = True) -> list[dict]:
        if not self._enabled: return []
        
        self_playlist: list[dict] = super().getPlaylist(position_beats)
        if self_playlist:   # The second list to set it as LSB
            self_playlist_lsb: list[dict] = o.deep_copy(self_playlist)
            self_playlist_lsb[0]["midi_message"]["data_byte_1"] = self._number_lsb
            self_playlist_lsb[0]["midi_message"]["data_byte_2"] = clamp_value_128(self._value_lsb)
            self_playlist.extend(self_playlist_lsb)

        return self_playlist


    def getMidilist(self, position_beats: Fraction | None = None) -> list[dict]:
        if not self._enabled: return []
        
        self_midilist: list[dict]       = super().getMidilist(position_beats)
        if self_midilist:   # The second list to set it as LSB
            self_midilist_lsb: list[dict]   = o.deep_copy(self_midilist)
            self_midilist_lsb[0]["number"]  = self._number_lsb
            self_midilist_lsb[0]["value"]   = clamp_value_128(self._value_lsb)
            
            match(self._number_lsb):
                case 0 | 32:    self_midilist_lsb[0]["priority"] = 0x11
                case 123:       self_midilist_lsb[0]["priority"] = 0x90
                case _:         self_midilist_lsb[0]["priority"] = 0x50

            self_midilist.extend(self_midilist_lsb)

        return self_midilist

    
    def getSerialization(self) -> dict:
        serialization = super().getSerialization()
        serialization["parameters"]["number_lsb"]   = o.serialize( self._number_lsb )
        serialization["parameters"]["value_lsb"]    = o.serialize( self._value_lsb )
        return serialization

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict) -> Self:
        if isinstance(serialization, dict) and ("class" in serialization and serialization["class"] == self.__class__.__name__ and "parameters" in serialization and
            "number_lsb" in serialization["parameters"] and "value_lsb" in serialization["parameters"]):

            super().loadSerialization(serialization)
            self._number_lsb    = o.deserialize( serialization["parameters"]["number_lsb"] )
            self._value_lsb     = o.deserialize( serialization["parameters"]["value_lsb"] )
        return self


    def __lshift__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case self.__class__():
                super().__lshift__(operand)
                self._number_lsb    = operand._number_lsb
                self._value_lsb     = operand._value_lsb
            case od.Pipe():
                match operand._data:
                    case ou.LSB():              self._number_lsb = operand._data._unit
                    case _:                     super().__lshift__(operand)
            case ou.LSB():
                self._number_lsb = operand._unit
            case ou.Value14bit():
                self._value, self._value_lsb = o.convert_14_to_7_bits(operand._unit)
            case _:
                super().__lshift__(operand)
        return self


    def __iadd__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case ou.Value14bit():
                self << self % ou.Value14bit() + operand
            case _:
                super().__iadd__(operand)
        return self


    def __isub__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case ou.Value14bit():
                self << self % ou.Value14bit() - operand
            case _:
                super().__iadd__(operand)
        return self



class BankSelectMSB(ControlChange):
    """`Element -> Elementary -> DeviceElement -> ChannelElement -> SingleMessage -> Automatable -> ControlChange -> BankSelectMSB`

    A `BankSelectMSB` is a specific CC message that is used to select a Bank of presents.

    Parameters
    ----------
    Value(0), int : Selects the presets Bank in the Device.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Steps(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def __mod__(self, operand: o.T) -> o.T:
        match operand:
            case od.Pipe():
                match operand._data:
                    case ou.Number():           return operand._data << 0
                    case _:                     return super().__mod__(operand)
            case ou.Number():           return operand.copy() << 0
            case _:                     return super().__mod__(operand)


    def getPlaylist(self, position_beats: Fraction | None = None, devices_header = True) -> list[dict]:
        if not self._enabled: return []

        if self.is_clipped():
            return []

        absolute_position_beats: Fraction = Fraction(0)
        if position_beats is not None:
            absolute_position_beats = position_beats + self._position_beats

        # Midi validation is done in the JsonMidiPlayer program
        self_playlist: list[dict] = []
        
        if devices_header:
            devices: list[str] = og.settings._devices
            if self._owner_clip is not None:
                devices = self._owner_clip._devices
            self_playlist.append(
                {"devices": devices}
            )

        self_playlist.append(
            {
                "position_beats": [absolute_position_beats.numerator, absolute_position_beats.denominator],
                "midi_message": {
                    "status_byte": 0xB0 | self._channel_0,
                    "data_byte_1": 0,   # Bank Select MSB (CC 0)
                    "data_byte_2": clamp_value_128(self._value)
                }
            }
        )
        return self_playlist


    def getMidilist(self, position_beats: Fraction | None = None) -> list[dict]:
        if not self._enabled: return []

        if self.is_clipped():
            return []
        if not isinstance(position_beats, Fraction):
            position_beats = Fraction(0)
        self_midilist: list[dict]       = super().getMidilist(position_beats)
        self_midilist[0]["event"]       = "ControllerEvent"
        self_midilist[0]["priority"]    = 0x10
        # Validation is done by midiutil Midi Range Validation
        self_midilist[0]["number"]      = 0,    # Bank Select MSB (CC 0)
        self_midilist[0]["value"]       = clamp_value_128(self._value)
        return self_midilist



class BankSelectLSB(ControlChange):
    """`Element -> Elementary -> DeviceElement -> ChannelElement -> SingleMessage -> Automatable -> ControlChange -> BankSelectLSB`

    A `BankSelectLSB` is a specific CC message that is used to select a Bank of presents.

    Parameters
    ----------
    Value(0), int : Selects the presets Bank in the Device.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Steps(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """

    def __mod__(self, operand: o.T) -> o.T:
        match operand:
            case od.Pipe():
                match operand._data:
                    case ou.Number():           return operand._data << 32
                    case _:                     return super().__mod__(operand)
            case ou.Number():           return operand.copy() << 32
            case _:                     return super().__mod__(operand)


    def getPlaylist(self, position_beats: Fraction | None = None, devices_header = True) -> list[dict]:
        if not self._enabled: return []

        if self.is_clipped():
            return []

        absolute_position_beats: Fraction = Fraction(0)
        if position_beats is not None:
            absolute_position_beats = position_beats + self._position_beats

        # Midi validation is done in the JsonMidiPlayer program
        self_playlist: list[dict] = []
        
        if devices_header:
            devices: list[str] = og.settings._devices
            if self._owner_clip is not None:
                devices = self._owner_clip._devices
            self_playlist.append(
                {"devices": devices}
            )

        self_playlist.append(
            {
                "position_beats": [absolute_position_beats.numerator, absolute_position_beats.denominator],
                "midi_message": {
                    "status_byte": 0xB0 | self._channel_0,
                    "data_byte_1": 32,   # Bank Select LSB (CC 32)
                    "data_byte_2": clamp_value_128(self._value)
                }
            }
        )
        return self_playlist


    def getMidilist(self, position_beats: Fraction | None = None) -> list[dict]:
        if not self._enabled: return []

        if self.is_clipped():
            return []
        if not isinstance(position_beats, Fraction):
            position_beats = Fraction(0)
        self_midilist: list[dict]       = super().getMidilist(position_beats)
        self_midilist[0]["event"]       = "ControllerEvent"
        self_midilist[0]["priority"]    = 0x10
        # Validation is done by midiutil Midi Range Validation
        self_midilist[0]["number"]      = 32,    # Bank Select LSB (CC 32)
        self_midilist[0]["value"]       = clamp_value_128(self._value)
        return self_midilist



class ValueZero(ControlChange):
    """`Element -> Elementary -> DeviceElement -> ChannelElement -> SingleMessage -> Automatable -> ControlChange -> ValueZero`

    A `ValueZero` is a specific CC message that has a `Value` of 0.

    Parameters
    ----------
    Controller(settings) : An `Operand` that represents parameters like the `Number` of the controller being changed.
    Value(0) : The default `Value` of 0 is immutable.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Steps(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def __init__(self, *parameters):
        super().__init__()
        self._value = 0                     # None
        for single_parameter in parameters: # Faster than passing a tuple
            self << single_parameter

    # CHAINABLE OPERATIONS

    def __lshift__(self, operand: any) -> Self:
        # No need to processes the tailed self operands or the Frame operand given the total delegation in super()
        super().__lshift__(operand)
        self._value = 0                     # None
        return self


    def __iadd__(self, operand: any) -> Self:
        return self


    def __isub__(self, operand: any) -> Self:
        return self



class ResetAllControllers(ValueZero):
    """`Element -> Elementary -> DeviceElement -> ChannelElement -> SingleMessage -> Automatable -> ControlChange -> ValueZero -> ResetAllControllers`

    A `ResetAllControllers` is a specific CC message that results in a Device resting all its controller to their defaults.

    Parameters
    ----------
    Controller(ou.Number(121)) : The default and immutable `Controller` parameters that triggers a controllers reset.
    Value(0) : The default `Value` of 0 is immutable.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Steps(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def __init__(self, *parameters):
        super().__init__()
        self._number << ou.Number(121)  # 0x79
        for single_parameter in parameters: # Faster than passing a tuple
            self << single_parameter

    # CHAINABLE OPERATIONS

    def __lshift__(self, operand: any) -> Self:
        # No need to processes the tailed self operands or the Frame operand given the total delegation in super()
        super().__lshift__(operand)
        self._number << ou.Number(121)  # 0x79
        return self



class LocalControl(ControlChange):
    """`Element -> Elementary -> DeviceElement -> ChannelElement -> SingleMessage -> Automatable -> ControlChange -> LocalControl`

    A `LocalControl` is a specific CC message that sets the Device Local control On or Off with 1 or 0 respectively.

    Parameters
    ----------
    Controller(ou.Number(122)) : The default and immutable `Controller` associated with the Device Local control.
    Value(0) : By default the value is 0, Local control Off.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Steps(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def __init__(self, *parameters):
        super().__init__()
        self._number << ou.Number(122)  # 0x7A
        for single_parameter in parameters: # Faster than passing a tuple
            self << single_parameter

    # CHAINABLE OPERATIONS

    def __lshift__(self, operand: any) -> Self:
        # No need to processes the tailed self operands or the Frame operand given the total delegation in super()
        super().__lshift__(operand)
        self._number << ou.Number(122)  # 0x7A
        return self



class AllNotesOff(ValueZero):
    """`Element -> Elementary -> DeviceElement -> ChannelElement -> SingleMessage -> Automatable -> ControlChange -> ValueZero -> AllNotesOff`

    A `AllNotesOff` is a specific CC message that results in all notes being turned Off in the Device.

    Parameters
    ----------
    Controller(ou.Number(123)) : The default and immutable `Controller` parameters that turns notes Off.
    Value(0) : The default `Value` of 0 is immutable.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Steps(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def __init__(self, *parameters):
        super().__init__()
        self._number << ou.Number(123)  # Control Change Number (CC): 123   (Data Byte 1)
        for single_parameter in parameters: # Faster than passing a tuple
            self << single_parameter

    # CHAINABLE OPERATIONS

    def __lshift__(self, operand: any) -> Self:
        # No need to processes the tailed self operands or the Frame operand given the total delegation in super()
        super().__lshift__(operand)
        self._number << ou.Number(123)
        return self



class OmniModeOff(ValueZero):
    """`Element -> Elementary -> DeviceElement -> ChannelElement -> SingleMessage -> Automatable -> ControlChange -> ValueZero -> OmniModeOff`

    A `OmniModeOff` is a specific CC message that results in turning Off the Device Omni Mode.

    Parameters
    ----------
    Controller(ou.Number(124)) : The default and immutable `Controller` parameters that turns Omni Mode Off.
    Value(0) : The default `Value` of 0 is immutable.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Steps(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def __init__(self, *parameters):
        super().__init__()
        self._number << ou.Number(124)  # 0x7C
        for single_parameter in parameters: # Faster than passing a tuple
            self << single_parameter

    # CHAINABLE OPERATIONS

    def __lshift__(self, operand: any) -> Self:
        # No need to processes the tailed self operands or the Frame operand given the total delegation in super()
        super().__lshift__(operand)
        self._number << ou.Number(124)  # 0x7C
        return self



class OmniModeOn(ValueZero):
    """`Element -> Elementary -> DeviceElement -> ChannelElement -> SingleMessage -> Automatable -> ControlChange -> ValueZero -> OmniModeOn`

    A `OmniModeOn` is a specific CC message that results in turning On the Device Omni Mode.

    Parameters
    ----------
    Controller(ou.Number(125)) : The default and immutable `Controller` parameters that turns Omni Mode On.
    Value(0) : The default `Value` of 0 is immutable.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Steps(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def __init__(self, *parameters):
        super().__init__()
        self._number << ou.Number(125)  # 0x7D
        for single_parameter in parameters: # Faster than passing a tuple
            self << single_parameter

    # CHAINABLE OPERATIONS

    def __lshift__(self, operand: any) -> Self:
        # No need to processes the tailed self operands or the Frame operand given the total delegation in super()
        super().__lshift__(operand)
        self._number << ou.Number(125)  # 0x7D
        return self



class MonoMode(ControlChange):
    """`Element -> Elementary -> DeviceElement -> ChannelElement -> SingleMessage -> Automatable -> ControlChange -> MonoMode`

    A `MonoMode` is a specific CC message that results in setting the Device Mono Mode.

    Parameters
    ----------
    Controller(ou.Number(126)) : The default and immutable `Controller` parameters that set the Mono Mode.
    Value(0) : By default the value is 0 , in which case the number of channels used is determined by the receiver; \
        all other values set a specific number of channels, beginning with the current basic channel.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Steps(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def __init__(self, *parameters):
        super().__init__()
        self._number << ou.Number(126)  # 0x7E
        for single_parameter in parameters: # Faster than passing a tuple
            self << single_parameter

    # CHAINABLE OPERATIONS

    def __lshift__(self, operand: any) -> Self:
        # No need to processes the tailed self operands or the Frame operand given the total delegation in super()
        super().__lshift__(operand)
        self._number << ou.Number(126)  # 0x7E
        return self



class PolyModeOn(ValueZero):
    """`Element -> Elementary -> DeviceElement -> ChannelElement -> SingleMessage -> Automatable -> ControlChange -> ValueZero -> PolyModeOn`

    A `PolyModeOn` is a specific CC message that results in turning On the Device Poly Mode.

    Parameters
    ----------
    Controller(ou.Number(127)) : The default and immutable `Controller` parameters that turns Poly Mode On.
    Value(0) : The default `Value` of 0 is immutable.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Steps(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def __init__(self, *parameters):
        super().__init__()
        self._number << ou.Number(127)  # 0x7F
        for single_parameter in parameters: # Faster than passing a tuple
            self << single_parameter

    # CHAINABLE OPERATIONS

    def __lshift__(self, operand: any) -> Self:
        # No need to processes the tailed self operands or the Frame operand given the total delegation in super()
        super().__lshift__(operand)
        self._number << ou.Number(127)  # 0x7F
        return self



class Aftertouch(Automatable):
    """`Element -> Elementary -> DeviceElement -> ChannelElement -> SingleMessage -> Automatable -> Aftertouch`

    An `Aftertouch` is an element that controls the pressure on all keys being played.

    Parameters
    ----------
    Pressure(0), int: Value that ranges from 0 to 127, or, from (0) to (128 - 1).
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Steps(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def __init__(self, *parameters):
        self._pressure: int = 0
        super().__init__()
        # Equivalent to one Step
        self._duration_beats = og.settings._quantization    # Quantization is a Beats value already
        for single_parameter in parameters: # Faster than passing a tuple
            self << single_parameter


    def pressure(self, pressure: int = 0) -> Self:
        self._pressure = pressure
        return self


    def set_from_value(self, value: int | float | Fraction) -> Self:
        if isinstance(value, (int, float, Fraction)):
            self._pressure = round(value)
        return self


    def get_value(self) -> Fraction:
        return Fraction(self._pressure)


    def checksum(self) -> int:
        """16-bit checksum for an `Aftertouch`."""
        master: int = super().checksum()
        master ^= (self._pressure << 8) | self._pressure
        return master & 0xFFFF  # 16-bit


    def _set_element_from_token(self, token: str, previous_element: Union['Element', None] = None) -> bool:
        if not super()._set_element_from_token(token, previous_element):
            return False
        token = od.DSL.normalize(token)
        token_operand = od.Token(token)
        # Set Pressure
        field_2: str = token_operand.get_field(2)
        if field_2 is not None:
            number = o.string_to_number(field_2)
            if isinstance(number, (int, float, Fraction)):
                self.set_from_value(number)
        return True


    def __eq__(self, other: Any) -> bool:
        match other:
            case self.__class__():
                return super().__eq__(other) and self._pressure == other._pressure
            case Element():
                # Makes a playlist comparison
                return self.getPlaylist(devices_header=False) == other.getPlaylist(devices_header=False)
            case _:
                return super().__eq__(other)
    
    
    def __mod__(self, operand: o.T) -> o.T:
        """
        The % symbol is used to extract a Parameter, in the case of a Aftertouch,
        those Parameters are the ones of the Element, like Position and Duration,
        and the Aftertouch pressure with 0 as default.

        Examples
        --------
        >>> aftertouch = Aftertouch(2) << Pressure(128 / 2)
        >>> aftertouch % Pressure() % int() >> Print()
        64
        """
        match operand:
            case od.Pipe():
                match operand._data:
                    case ou.Pressure():     return ou.Pressure() << od.Pipe(self._pressure)
                    case _:                 return super().__mod__(operand)
            case int():             return self._pressure
            case ou.Pressure():     return ou.Pressure() << od.Pipe(self._pressure)
            case _:                 return super().__mod__(operand)


    def getPlotlist(self, position_beats: Fraction | None = None) -> list[dict]:
        
        if self.is_clipped():
            return []

        self_plotlist: list[dict] = []
        
        position_on: Fraction = Fraction(0)
        if position_beats is not None:
            position_on = position_beats + self._position_beats

        # Midi validation is done in the JsonMidiPlayer program
        self_plotlist.append(
            {
                "automation": {
                    "group_id": 128,    # Above 127 of the Control Change number
                    "position": position_on,
                    "value": clamp_value_128(self._pressure),
                    "channel": self._channel_0,
                    "enabled": self._enabled,
                    "masked": self._masked,
                    "self": self
                }
            }
        )
        return self_plotlist


    def getPlaylist(self, position_beats: Fraction | None = None, devices_header = True) -> list:
        if not self._enabled: return []

        if self.is_clipped():
            return []
        
        absolute_position_beats: Fraction = Fraction(0)
        if position_beats is not None:
            absolute_position_beats = position_beats + self._position_beats

        # Midi validation is done in the JsonMidiPlayer program
        self_playlist: list[dict] = []
        
        if devices_header:
            devices: list[str] = og.settings._devices
            if self._owner_clip is not None:
                devices = self._owner_clip._devices
            self_playlist.append(
                {"devices": devices}
            )

        # Midi validation is done in the JsonMidiPlayer program
        self_playlist.append(
            {
                "position_beats": [absolute_position_beats.numerator, absolute_position_beats.denominator],
                "midi_message": {
                    "status_byte": 0xD0 | self._channel_0,
                    "data_byte": clamp_value_128(self._pressure)
                }
            }
        )
        return self_playlist
    

    def getMidilist(self, position_beats: Fraction | None = None) -> list:
        if not self._enabled: return []

        if self.is_clipped():
            return []
        if not isinstance(position_beats, Fraction):
            position_beats = Fraction(0)
        self_midilist: list             = super().getMidilist(position_beats)
        # Validation is done by midiutil Midi Range Validation
        self_midilist[0]["event"]       = "ChannelPressure"
        self_midilist[0]["priority"]    = 0x80
        self_midilist[0]["pressure"]    = clamp_value_128(self._pressure)
        return self_midilist


    def getSerialization(self) -> dict:
        serialization = super().getSerialization()
        serialization["parameters"]["pressure"] = o.serialize( self._pressure )
        return serialization

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict):
        if isinstance(serialization, dict) and ("class" in serialization and serialization["class"] == self.__class__.__name__ and "parameters" in serialization and
            "pressure" in serialization["parameters"]):

            super().loadSerialization(serialization)
            self._pressure = o.deserialize( serialization["parameters"]["pressure"] )
        return self
      

    def __lshift__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case Aftertouch():
                super().__lshift__(operand)
                self._pressure = operand._pressure
            case od.Pipe():
                match operand._data:
                    case ou.Pressure():         self._pressure = operand._data.__mod__(od.Pipe( int() ))
                    case _:                     super().__lshift__(operand)
            case int():
                self._pressure = operand
            case ou.Pressure():
                self._pressure = operand.__mod__(od.Pipe( int() ))
            case _:
                super().__lshift__(operand)
        return self


    def __iadd__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case int():
                self._pressure += operand  # Specific and compounded parameter
            case ou.Pressure():
                self._pressure += operand._unit  # Specific and compounded parameter
            case _:
                super().__iadd__(operand)
        return self


    def __isub__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case int():
                self._pressure -= operand  # Specific and compounded parameter
            case ou.Pressure():
                self._pressure -= operand._unit  # Specific and compounded parameter
            case _:
                super().__isub__(operand)
        return self



class PolyAftertouch(Aftertouch):
    """`Element -> Elementary -> DeviceElement -> ChannelElement -> SingleMessage -> Automatable -> Aftertouch -> PolyAftertouch`

    A `PolyAftertouch` is an element that controls the pressure on a particular key `Pitch` being played.

    Parameters
    ----------
    Pitch(settings) : As the name implies, sets the absolute Pitch of the `Note`, the `Pitch` operand itself add many functionalities, like, \
        `Scale`, `Degree` and `KeySignature`.
    Pressure(0), int: Value that ranges from 0 to 127, or, from (0) to (128 - 1).
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Steps(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def __init__(self, *parameters):
        self._pitch: og.Pitch  = og.Pitch()
        super().__init__(*parameters)


    def pitch(self, key: Optional[int] = 0, octave: Optional[int] = 4) -> Self:
        self._pitch << ou.Key(key) << ou.Octave(octave)
        return self


    def get_absolute_pitch(self) -> int:
        return self._pitch.get_absolute_pitch()
    

    def __mod__(self, operand: o.T) -> o.T:
        """
        The % symbol is used to extract a Parameter, in the case of a PolyAftertouch,
        those Parameters are the ones of the Element, like Position and Duration,
        and the Key together with the PolyAftertouch pressure with value 0 as default.

        Examples
        --------
        >>> poly_aftertouch = PolyAftertouch("E") << Pressure(128 / 2)
        >>> poly_aftertouch % Channel() >> Print(0)
        {'class': 'Channel', 'parameters': {'unit': 0}}
        """
        match operand:
            case od.Pipe():
                match operand._data:
                    case og.Pitch():    return self._pitch
                    case ou.PitchParameter() | ou.Natural() | ou.Quality() | str() | og.Scale():
                                        return self._pitch % operand
                    case _:             return super().__mod__(operand)
            case og.Pitch():
                return self._pitch.copy()
            case ou.PitchParameter() | ou.Natural() | ou.Quality() | str() | og.Scale():
                return self._pitch % operand
            case ou.Octave():
                return self._pitch % ou.Octave()
            case _:
                return super().__mod__(operand)


    def __eq__(self, other: Any) -> bool:
        match other:
            case self.__class__():
                return super().__eq__(other) \
                    and self._pitch == other._pitch
            case Element():
                # Makes a playlist comparison
                return self.getPlaylist(devices_header=False) == other.getPlaylist(devices_header=False)
            case _:
                return super().__eq__(other)
    

    def getPlaylist(self, position_beats: Fraction | None = None, devices_header = True) -> list[dict]:
        if not self._enabled: return []

        absolute_position_beats: Fraction = Fraction(0)
        if position_beats is not None:
            absolute_position_beats = position_beats + self._position_beats

        pitch_int: int = self.get_absolute_pitch()

        # Midi validation is done in the JsonMidiPlayer program
        self_playlist: list[dict] = []
        
        if devices_header:
            devices: list[str] = og.settings._devices
            if self._owner_clip is not None:
                devices = self._owner_clip._devices
            self_playlist.append(
                {"devices": devices}
            )

        # Midi validation is done in the JsonMidiPlayer program
        self_playlist.append(
            {
                "position_beats": [absolute_position_beats.numerator, absolute_position_beats.denominator],
                "midi_message": {
                    "status_byte": 0xA0 | self._channel_0,
                    "data_byte_1": pitch_int,
                    "data_byte_2": self._pressure
                }
            }
        )
        return self_playlist


    def getSerialization(self) -> dict:
        serialization = super().getSerialization()
        serialization["parameters"]["pitch"] = o.serialize( self._pitch )
        return serialization

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict):
        if isinstance(serialization, dict) and ("class" in serialization and serialization["class"] == self.__class__.__name__ and "parameters" in serialization and
            "pitch" in serialization["parameters"]):

            super().loadSerialization(serialization)
            self._pitch = o.deserialize( serialization["parameters"]["pitch"] )
        return self


    def __lshift__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case PolyAftertouch():
                super().__lshift__(operand)
                self._pitch << operand._pitch
            case od.Pipe():
                match operand._data:
                    case og.Pitch():            self._pitch = operand._data
                    case ou.PitchParameter() | ou.Natural() | ou.Quality() | str() | og.Scale():
                                                self._pitch << operand
                    case _:                     super().__lshift__(operand)
            case str():
                # ":" is what defines a Token or "_" is what defines a Field
                if od.Token.is_a_token(operand) or od.Field.is_a_field(operand):
                    super().__lshift__(operand)
                else:
                    self._pitch << operand
            case og.Pitch() | ou.PitchParameter() | ou.Natural() | ou.Quality() | None | og.Scale():
                                self._pitch << operand
            case _:             super().__lshift__(operand)
        return self



class PitchBend(Automatable):
    """`Element -> Elementary -> DeviceElement -> ChannelElement -> SingleMessage -> Automatable -> PitchBend`

    A `PitchBend` is an element that controls the Device Pitch Bend wheel.

    Parameters
    ----------
    Bend(0), int: Value that ranges from -8192 to 8191, or, from -(64*128) to (64*128 - 1).
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Steps(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def __init__(self, *parameters):
        self._msb: int  = 64    # Equivalent to Value from 0 to 128
        self._lsb: int  = 0
        super().__init__()
        # Equivalent to one Step
        self._duration_beats = og.settings._quantization    # Quantization is a Beats value already
        for single_parameter in parameters: # Faster than passing a tuple
            self << single_parameter


    def bend(self, bend: int = 0) -> Self:
        self._msb, self._lsb = self._get_msb_lsb( bend )
        return self


    def set_from_value(self, value: int | float | Fraction) -> Self:
        if isinstance(value, (int, float, Fraction)):
            # Both cases have to be floored because they can't overflow, msb would result in negative and lsb in a mod
            self._msb = math.floor(value)   # The precision is in the lsb where is rounded
            self._lsb = math.floor((value - self._msb) * 128) # Coverts to 128 cycle
        return self


    def get_value(self) -> Fraction:
        msb_value: Fraction = self._msb + Fraction(self._lsb, 128)  # int + Fraction = Fraction
        return Fraction(msb_value)


    def checksum(self) -> int:
        """16-bit checksum for a `PitchBend`."""
        master: int = super().checksum()
        master ^= (self._msb << 8) | self._msb
        master ^= (self._lsb << 8) | self._lsb
        return master & 0xFFFF  # 16-bit


    def is_clipped(self) -> bool:
        return super().is_clipped() or \
            self._lsb < 0 or self._lsb > 128


    def __eq__(self, other: Any) -> bool:
        match other:
            case self.__class__():
                return super().__eq__(other) \
                    and self._msb == other._msb \
                    and self._lsb == other._lsb
            case Element():
                # Makes a playlist comparison
                return self.getPlaylist(devices_header=False) == other.getPlaylist(devices_header=False)
            case _:
                return super().__eq__(other)


    def _set_element_from_token(self, token: str, previous_element: Union['Element', None] = None) -> bool:
        if not super()._set_element_from_token(token, previous_element):
            return False
        token = od.DSL.normalize(token)
        token_operand = od.Token(token)
        # Set Pressure
        field_2: str = token_operand.get_field(2)
        if field_2 is not None:
            number = o.string_to_number(field_2)
            if isinstance(number, (int, float, Fraction)):
                self.set_from_value(number)
        return True


    def __mod__(self, operand: o.T) -> o.T:
        """
        The % symbol is used to extract a Parameter, in the case of a PitchBend,
        those Parameters are the ones of the Element, like Position and Duration,
        and the PitchBend bend with 0 as default.

        Examples
        --------
        >>> pitch_bend = PitchBend(8190 / 2 + 1)
        >>> pitch_bend % int() >> Print()
        4096
        """
        match operand:
            case od.Pipe():
                match operand._data:
                    case ou.Bend():
                        return ou.Bend() << od.Pipe(self._get_bend(self._msb, self._lsb))
                    case ou.LSB():
                        return ou.LSB() << od.Pipe(self._lsb)
                    case _:
                        return super().__mod__(operand)
            case int():
                return round(self.get_value())
            case ou.Bend():
                return ou.Bend() << self._get_bend(self._msb, self._lsb)
            case ou.LSB():
                return ou.LSB() << od.Pipe(self._lsb)
            case _:
                return super().__mod__(operand)


    def getVectordict(self) -> dict[str, int]:
        vectordict: dict[str, int] = super().getVectordict()
        vectordict["value"] = self._msb
        return vectordict


    def getPlotlist(self, position_beats: Fraction | None = None) -> list[dict]:
        
        if self.is_clipped():
            return []

        self_plotlist: list[dict] = []
        
        position_on: Fraction = Fraction(0)
        if position_beats is not None:
            position_on = position_beats + self._position_beats

        # Midi validation is done in the JsonMidiPlayer program
        self_plotlist.append(
            {
                "automation": {
                    "group_id": 129,    # Above 127 of the Control Change number
                    "position": position_on,
                    "value": clamp_value_128(round(self.get_value())),
                    "channel": self._channel_0,
                    "enabled": self._enabled,
                    "masked": self._masked,
                    "self": self
                }
            }
        )
        return self_plotlist


    def getPlaylist(self, position_beats: Fraction | None = None, devices_header = True) -> list[dict]:
        if not self._enabled: return []

        if self.is_clipped():
            return []
        
        absolute_position_beats: Fraction = Fraction(0)
        if position_beats is not None:
            absolute_position_beats = position_beats + self._position_beats

        # Midi validation is done in the JsonMidiPlayer program
        self_playlist: list[dict] = []
        
        if devices_header:
            devices: list[str] = og.settings._devices
            if self._owner_clip is not None:
                devices = self._owner_clip._devices
            self_playlist.append(
                {"devices": devices}
            )

        # Midi validation is done in the JsonMidiPlayer program
        self_playlist.append(
            {
                "position_beats": [absolute_position_beats.numerator, absolute_position_beats.denominator],
                "midi_message": {
                    "status_byte": 0xE0 | self._channel_0,
                    "data_byte_1": clamp_value_128(self._lsb),
                    "data_byte_2": clamp_value_128(self._msb)
                }
            }
        )
        return self_playlist


    def getMidilist(self, position_beats: Fraction | None = None) -> list:
        if not self._enabled: return []

        if self.is_clipped():
            return []
        if not isinstance(position_beats, Fraction):
            position_beats = Fraction(0)
        self_midilist: list             = super().getMidilist(position_beats)
        # Validation is done by midiutil Midi Range Validation
        self_midilist[0]["event"]       = "PitchWheelEvent"
        self_midilist[0]["priority"]    = 0x50
        self_midilist[0]["value"]       = self._get_bend(clamp_value_128(self._msb), clamp_value_128(self._lsb))
        return self_midilist


    def getSerialization(self) -> dict:
        serialization = super().getSerialization()
        serialization["parameters"]["msb"] = o.serialize(self._msb)
        serialization["parameters"]["lsb"] = o.serialize(self._lsb)
        return serialization

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict):
        if isinstance(serialization, dict) and ("class" in serialization and serialization["class"] == self.__class__.__name__ and "parameters" in serialization and
            "msb" in serialization["parameters"] and "lsb" in serialization["parameters"]):

            super().loadSerialization(serialization)
            self._msb = o.deserialize( serialization["parameters"]["msb"] )
            self._lsb = o.deserialize( serialization["parameters"]["lsb"] )
        return self


    def __lshift__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case PitchBend():
                super().__lshift__(operand)
                self._msb   = operand._msb
                self._lsb   = operand._lsb
            case od.Pipe():
                match operand._data:
                    case int():
                        self._msb = operand._data._int
                    case ou.Bend():
                        self._msb, self._lsb = self._get_msb_lsb( operand._data._unit )
                    case ou.MSB():
                        self._msb = operand._data._unit
                    case ou.LSB():
                        self._lsb = operand._data._unit
                    case _:
                        super().__lshift__(operand)
            case int():
                self.set_from_value(operand)
            case ou.Bend():
                self._msb, self._lsb = self._get_msb_lsb( operand._unit )
            case ou.MSB():
                self._msb = operand._unit
            case ou.LSB():
                self._lsb = operand._unit
            case _:
                super().__lshift__(operand)
        return self


    def __iadd__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case int():
                self._msb += operand
            case ou.Bend():
                bend: int = self._get_bend(self._msb, self._lsb)
                bend += operand._unit
                self._msb, self._lsb = self._get_msb_lsb( bend )
            case _:
                super().__iadd__(operand)
        return self


    def __isub__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case int():
                self._msb -= operand
            case ou.Bend():
                bend: int = self._get_bend(self._msb, self._lsb)
                bend -= operand._unit
                self._msb, self._lsb = self._get_msb_lsb( bend )
            case _:
                super().__isub__(operand)
        return self


    @staticmethod
    def _get_msb_lsb(bend: int) -> tuple[int]:
        # from -8192 to 8191
        amount = 8192 + bend        # 2^14 = 16384, 16384 / 2 = 8192
        amount = max(min(amount, 16383), 0) # midi safe
        msb: int = amount >> 7      # MSB - total of 14 bits, 7 for each side, 2^7 = 128
        lsb: int = amount & 0x7F    # LSB - 0x7F = 127, 7 bits with 1s, 2^7 - 1
        return msb, lsb


    @staticmethod
    def _get_bend(msb: int, lsb: int) -> int:
        amount: int = msb << 7 | lsb & 0x7F
        amount = max(min(amount, 16383), 0) # midi safe
        # from -8192 to 8191
        bend: int = amount - 8192
        return bend



class Automation(Composed):
    """`Element -> Composed -> Automation`

    An `Automation` is an element that controls the values as parameters like `ControlChange`, `Aftertouch` or `PitchBend`
    elements.

    Parameters
    ----------
    Parameter(ControlChange()) : The Parameter to be automated.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Steps(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def __init__(self, *parameters):
        self._parameter: Automatable = ControlChange()
        self._dots: list[og.Dot] = []
        self._linear: bool = False
        super().__init__()
        # Equivalent to one Step
        self._duration_beats = og.settings._quantization    # Quantization is a Beats value already
        for single_parameter in parameters: # Faster than passing a tuple
            self << single_parameter


    def checksum(self) -> int:
        """16-bit checksum for an `Automation`."""
        master: int = 0 # It's just a wrapper
        for single_element in self.get_elementary_components():
            master += single_element.checksum()
        return master & 0xFFFF  # 16-bit


    _automatable_types: set[str] = {'cc', 'at', 'pb'}

    def _set_element_from_token(self, token: str, previous_element: Union['Element', None] = None) -> bool:
        # !!! REVERSED   # Sets the Duration and Position ONLY (not stackable)
        if not super()._set_element_from_token(token, previous_element):
            return False
        token = od.DSL.normalize(token)
        token_operand = od.Token(token)
        # Sets the parameter element
        field_0: str = token_operand.get_field(0)
        if field_0 is not None and field_0 != "":
            field_parameters: list[str] = field_0.split("_")
            if len(field_parameters) > 1:
                field_parameters.pop(0)
                parameter_field_0 = "_".join(field_parameters)
                parameter_field_2 = token_operand.get_field(2)
                parameter_token: str = parameter_field_0 + "::" + parameter_field_2
                if field_parameters[0] in Automation._automatable_types:
                    element_from_token = _get_element_from_token(parameter_token)
                    if isinstance(element_from_token, Element):
                        self._parameter = element_from_token
                else:
                    self._parameter << od.Token(parameter_token)
        # Set Interpolation type and Dots
        dots: list[og.Dot] = []
        # Used for conversion only, keeps self Time Signature and the last position setting
        position: ra.Position = self % ra.Position()
        value: int = 0
        for i, field_i in enumerate(token_operand.get_fields()):
            if i > 3 and field_i is not None and field_i != "":
                if i > 4:
                    if field_i[0] == "_":
                        field_i = "0" + field_i # Durations of zero aren't set (safe)
                    dot_parameters: list[str] = field_i.split("_")
                    for nth, parameter in enumerate(dot_parameters):
                        match nth:
                            case 0: # Sets the Value
                                number = o.string_to_number(parameter)
                                if isinstance(number, int):
                                    value = number
                            case _: # Sets the Position
                                measure = True if 'm' in parameter or 'M' in parameter else False
                                beat = True if 'b' in parameter or 'B' in parameter else False
                                step = True if 's' in parameter or 'S' in parameter else False
                                # Cleans up
                                parameter = parameter.replace('m', '').replace('M', '')
                                parameter = parameter.replace('b', '').replace('B', '')
                                parameter = parameter.replace('s', '').replace('S', '')
                                number = o.string_to_number(parameter)
                                if measure:
                                    position << ra.Measure(number)
                                elif beat:
                                    position << ra.Beat(number)
                                elif step:
                                    self << ra.Step(position)
                                else:
                                    match number:
                                        case int():
                                            position << ra.Step(number)
                                        case float():
                                            position << ra.Position(number)
                    dot = og.Dot()
                    dot._position_beats = position._rational # Faster this way, direct access
                    dot._value = value
                    dots.append(dot)
                else: # Linear gets 1
                    number = o.string_to_number(field_i)
                    if isinstance(number, int):
                        self << ou.Linear(number)
        # Only resets dots if new dots are set (No point of an automation without dots)
        if dots:
            self._dots = dots
        return True


    def len(self) -> int:
        component_elements: list[ChannelElement] = self.get_elementary_components()
        return len(component_elements)


    @staticmethod
    def smoothstep_fraction(t: Fraction) -> Fraction:
        """
        t: Fraction in [0, 1]
        Returns smoothstep value as Fraction
        """
        # t²(3-2t) as fractions
        t2: Fraction = t * t
        return t2 * (Fraction(3) - Fraction(2) * t)


    def get_elementary_components(self) -> list['Elementary']:
        """Returns the elements directly, NO decoupling guaranteed (no copy)"""
        component_elements: list[Automatable] = []
        if isinstance(self._parameter, Automatable):
            beats_per_point: Fraction = self._duration_beats
            self._parameter._position_beats = Fraction(0)
            self._parameter._duration_beats = beats_per_point
            component_elements.append(self._parameter)
            if self._dots:
                if beats_per_point > 0:
                    for dot in sorted(self._dots):  # Makes sure the dots are sorted
                        right_dot_element = self._parameter.copy()
                        right_dot_element._position_beats += dot._position_beats # Dots are relative positions
                        right_dot_element.set_from_value(dot._value)    # Value placed at the dot position
                        # Interpolation
                        left_dot_element = component_elements[-1]
                        right_dot_delta_beats: Fraction = right_dot_element._position_beats - left_dot_element._position_beats
                        if right_dot_delta_beats > 0:   # Not on spot, needs interpolation
                            left_dot_points: Fraction = left_dot_element._position_beats / beats_per_point
                            left_dot_value: Fraction = left_dot_element.get_value()
                            right_dot_points: Fraction = right_dot_element._position_beats / beats_per_point
                            right_dot_delta_points: Fraction = right_dot_delta_beats / beats_per_point
                            right_dot_delta_value: Fraction = right_dot_element.get_value() - left_dot_element.get_value()
                            interpolation_points: int = math.floor(left_dot_points) + 1   # Next point (+1)
                            while interpolation_points < math.ceil(right_dot_points):
                                interpolation_element = self._parameter.copy()
                                interpolation_element._position_beats = interpolation_points * beats_per_point
                                interpolation_delta_points: Fraction = Fraction(interpolation_points) - left_dot_points
                                # Calculate t (progress from left_dot to right_dot) as Fraction
                                t_ratio: Fraction = interpolation_delta_points / right_dot_delta_points    # proportional ratio (t) (linear)
                                if not self._linear: # Apply smoothstep function
                                    t_ratio = self.smoothstep_fraction(t_ratio)
                                # Calculate interpolated value
                                interpolation_delta_value: Fraction = right_dot_delta_value * t_ratio
                                interpolation_element.set_from_value(left_dot_value + interpolation_delta_value)
                                component_elements.append(interpolation_element)
                                interpolation_points += 1    # Next point
                            component_elements.append(right_dot_element)
                        else:   # Sets the value directly, on spot, no interpolation needed
                            left_dot_element.set_from_value(dot._value)
        return component_elements
    

    def __mod__(self, operand: o.T) -> o.T:
        match operand:
            case od.Pipe():
                match operand._data:
                    case od.Parameter():    return od.Parameter() << od.Pipe(self._parameter)
                    case ou.Linear():       return operand._data << self._linear
                    case list():            return self._dots
                    case og.Dots():         return og.Dots(self._dots)
                    case bool():            return self._linear
                    case _:                 return super().__mod__(operand)
            case int():             return self._parameter
            case od.Parameter():    return od.Parameter(self._parameter)
            case list():            return o.deep_copy(self._dots)
            case og.Dots():         return og.Dots(o.deep_copy(self._dots))
            case og.Dot():
                dots = og.Dots(self._dots)
                return dots.__mod__(operand)
            case ou.Linear():       return ou.Linear(self._linear)
            case bool():            return self._linear
            case _:                 return super().__mod__(operand)


    def __eq__(self, other: Any) -> bool:
        match other:
            case self.__class__():
                return super().__eq__(other) \
                    and self._parameter == other._parameter \
                    and og.Dots(self._dots) == og.Dots(other._dots) \
                    and self._linear == other._linear
            case Element():
                # Makes a playlist comparison
                return self.getPlaylist(devices_header=False) == other.getPlaylist(devices_header=False)
            case _:
                return super().__eq__(other)
    
    
    def getPlotlist(self, position_beats: Fraction | None = None) -> list[dict]:
        return super().getPlotlist(position_beats, mask_self=False)


    def getSerialization(self) -> dict:
        serialization = super().getSerialization()
        serialization["parameters"]["parameter"]    = o.serialize( self._parameter )
        serialization["parameters"]["dots"]         = o.serialize( self._dots )
        serialization["parameters"]["linear"]       = o.serialize( self._linear )
        return serialization

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict):
        if isinstance(serialization, dict) and ("class" in serialization and serialization["class"] == self.__class__.__name__ and "parameters" in serialization and
            "parameter" in serialization["parameters"] and "dots" in serialization["parameters"] and "linear" in serialization["parameters"]):

            super().loadSerialization(serialization)
            self._parameter = o.deserialize( serialization["parameters"]["parameter"] )
            self._dots      = o.deserialize( serialization["parameters"]["dots"] )
            self._linear    = o.deserialize( serialization["parameters"]["linear"] )
        return self
      

    def __lshift__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case Automation():
                super().__lshift__(operand)
                self._parameter = operand._parameter.copy()
                self._dots = o.deep_copy(operand._dots)
                self._linear = operand._linear
            case od.Pipe():
                match operand._data:
                    case od.Parameter():
                        if isinstance(operand._data._data, Automatable):
                            self._parameter = operand._data._data.copy()
                    case list():
                        if all(isinstance(d, og.Dot) for d in operand._data):
                            self._dots = operand._data
                    case og.Dots():
                        self._dots = operand._data._dots
                    case ou.Linear():
                        self._linear = operand._data % bool()
                    case bool():
                        self._linear = operand._data
                    case _:                     super().__lshift__(operand)
            case od.Parameter():
                if isinstance(operand._data, Automatable):
                    self._parameter = operand._data.copy()
            case list():
                if all(isinstance(d, og.Dot) for d in operand):
                    self._dots = o.deep_copy(operand)
            case og.Dots():
                self._dots = operand.copy()._dots
            case og.Dot():
                dots = og.Dots()
                dots._dots = self._dots
                dots.__lshift__(operand)
                self._dots = dots._dots
            case ou.Linear():
                self._linear = operand % bool()
            case bool():
                self._linear = operand
            case _:
                super().__lshift__(operand)
        return self


    def __iadd__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case og.Dot():
                dots = og.Dots()
                dots._dots = self._dots
                dots += operand
                self._dots = dots._dots
                if operand._position_beats <= 0:
                    self._parameter += operand._value
            case _:
                super().__iadd__(operand)
        return self


    def __isub__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case og.Dot():
                dots = og.Dots()
                dots._dots = self._dots
                dots -= operand
                self._dots = dots._dots
                if operand._position_beats <= 0:
                    self._parameter -= operand._value
            case _:
                super().__isub__(operand)
        return self



class ProgramChange(SingleMessage):
    """`Element -> Elementary -> DeviceElement -> ChannelElement -> SingleMessage -> ProgramChange`

    A `ProgramChange` is an element that selects the Device program or preset.

    Parameters
    ----------
    Program(1), int: Program number from 1 to 128.
    Position(0), TimeValue, TimeUnit : The position on the staff in `Measures`.
    Duration(Steps(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Channel(1) : The Midi channel where the midi message will be sent to.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def __init__(self, *parameters):
        self._program_0: int    = 0 # Based 0 value, midi friendly
        super().__init__(*parameters)

    def program(self, program: int | str = "Piano") -> Self:
        self._program_0 = ou.Program(program)
        return self


    def _set_element_from_token(self, token: str, previous_element: Union['Element', None] = None) -> bool:
        if not super()._set_element_from_token(token, previous_element):
            return False
        token = od.DSL.normalize(token)
        token_operand = od.Token(token)
        # Set Program number (nth based (1))
        field_2: str = token_operand.get_field(2)
        if field_2 is not None:
            field_2 = field_2.strip()
            program_nth: int = o.string_to_number(field_2, as_is=True)
            if isinstance(program_nth, int):
                self << ou.Program(program_nth)
            elif field_2 != "":
                self << field_2
        return True


    def __eq__(self, other: Any) -> bool:
        match other:
            case self.__class__():
                return super().__eq__(other) and self._program_0 == other._program_0
            case Element():
                # Makes a playlist comparison
                return self.getPlaylist(devices_header=False) == other.getPlaylist(devices_header=False)
            case _:
                return super().__eq__(other)
    

    def __mod__(self, operand: o.T) -> o.T:
        """
        The % symbol is used to extract a Parameter, in the case of a ProgramChange,
        those Parameters are the ones of the Element, like Position and Duration,
        and the ProgramChange number with a value of 0 as default.

        Examples
        --------
        >>> program_change = ProgramChange(12)
        >>> program_change % Program() >> Print(0)
        {'class': 'Program', 'parameters': {'unit': 12}}
        """
        match operand:
            case od.Pipe():
                match operand._data:
                    case ou.Program():          return operand._data << self._program_0 + 1
                    case _:                 return super().__mod__(operand)
            case int():                 return self._program_0 + 1
            case ou.Program():          return ou.Program(self._program_0 + 1)
            case _:                     return super().__mod__(operand)


    def getPlaylist(self, position_beats: Fraction | None = None, devices_header = True) -> list[dict]:
        if not self._enabled: return []
        
        absolute_position_beats: Fraction = Fraction(0)
        if position_beats is not None:
            absolute_position_beats = position_beats + self._position_beats

        # Midi validation is done in the JsonMidiPlayer program
        self_playlist: list[dict] = []
        
        if devices_header:
            devices: list[str] = og.settings._devices
            if self._owner_clip is not None:
                devices = self._owner_clip._devices
            self_playlist.append(
                {"devices": devices}
            )

        # Midi validation is done in the JsonMidiPlayer program
        self_playlist.append(
            {
                "position_beats": [absolute_position_beats.numerator, absolute_position_beats.denominator],
                "midi_message": {
                    "status_byte": 0xC0 | self._channel_0,
                    "data_byte": self._program_0
                }
            }
        )
        return self_playlist


    def getMidilist(self, position_beats: Fraction | None = None) -> list:
        if not self._enabled: return []

        if not isinstance(position_beats, Fraction):
            position_beats = Fraction(0)
        self_midilist: list             = super().getMidilist(position_beats)
        # Validation is done by midiutil Midi Range Validation
        self_midilist[0]["event"]       = "ProgramChange"
        self_midilist[0]["priority"]    = 0x11
        self_midilist[0]["program"]     = self._program_0
        return self_midilist


    def getSerialization(self) -> dict:
        serialization = super().getSerialization()
        serialization["parameters"]["program_0"]    = o.serialize( self._program_0 )
        return serialization

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict):
        if isinstance(serialization, dict) and ("class" in serialization and serialization["class"] == self.__class__.__name__ and "parameters" in serialization and
            "program_0" in serialization["parameters"]):

            super().loadSerialization(serialization)
            self._program_0 = o.deserialize( serialization["parameters"]["program_0"] )
        return self

    
    def __lshift__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case ProgramChange():
                super().__lshift__(operand)
                self._program_0 = operand._program_0
            case od.Pipe():
                match operand._data:
                    case ou.Program():          self._program_0 = operand._data._unit - 1
                    case _:                     super().__lshift__(operand)
            case str():
                # ":" is what defines a Token or "_" is what defines a Field
                if od.Token.is_a_token(operand) or od.Field.is_a_field(operand):
                    super().__lshift__(operand)
                else:
                    self._program_0 = ou.Program(operand)._unit - 1
            case ou.Program() | int():
                self._program_0 = ou.Program(operand)._unit - 1
            case _:
                super().__lshift__(operand)
        return self


    def __iadd__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case int():
                self._program_0 += operand  # Specific and compounded parameter
            case ou.Program():
                self += operand._unit
            case _:
                return super().__iadd__(operand)
        return self


    def __isub__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case int():
                self._program_0 -= operand  # Specific and compounded parameter
            case ou.Program():
                self -= operand._unit
            case _:
                return super().__isub__(operand)
        return self



class Panic(DeviceElement):
    """`Element -> Elementary -> DeviceElement -> Panic`

    A `Panic` is an element used to do a full state reset on the midi Device on all channels.

    Parameters
    ----------
    Position(0), TimeValue, TimeUnit, int : The position on the staff in `Measures`.
    Duration(Steps(1)), float, Fraction : The `Duration` is expressed as a Note Value, like, 1/4 or 1/16.
    Enable(True) : Sets if the Element is enabled or not, resulting in messages or not.
    """
    def getPlaylist(self, position_beats: Fraction | None = None, devices_header = True) -> list[dict]:

        if not isinstance(position_beats, Fraction):
            position_beats = Fraction(0)
        
        # Midi validation is done in the JsonMidiPlayer program
        self_playlist: list[dict] = []
        
        if devices_header:
            devices: list[str] = og.settings._devices
            if self._owner_clip is not None:
                devices = self._owner_clip._devices
            self_playlist.append(
                {"devices": devices}
            )

        # Cycles all channels, from 1 to 16
        for channel in range(1, 17):

            # self needs to be given to each of these elements in order to preserve self parameters like position

            self_playlist.extend(AllNotesOff(self, ou.Channel(channel))
                .getPlaylist(position_beats, False))
            self_playlist.extend(PitchBend(self, ou.Channel(channel), 0)
                .getPlaylist(position_beats, False))

            self_playlist.extend(ControlChange(self, ou.Channel(channel), ou.Number(10), ou.Value(64))
                .getPlaylist(position_beats, False))   # 10 - Pan
            self_playlist.extend(ControlChange(self, ou.Channel(channel), ou.Number(64), ou.Value(0))
                .getPlaylist(position_beats, False))   # 64 - Pedal (sustain)
            self_playlist.extend(ControlChange(self, ou.Channel(channel), ou.Number(1), ou.Value(0))
                .getPlaylist(position_beats, False))   # 1 - Modulation
            self_playlist.extend(ControlChange(self, ou.Channel(channel), ou.Number(7), ou.Value(100))
                .getPlaylist(position_beats, False))   # 7 - Volume
            self_playlist.extend(ControlChange(self, ou.Channel(channel), ou.Number(11), ou.Value(127))
                .getPlaylist(position_beats, False))   # 11 - Expression

            self_playlist.extend(ResetAllControllers(self, ou.Channel(channel))
                .getPlaylist(position_beats, False))

            # Starts by turning off All keys for all pitches, from 0 to 127
            for pitch in range(128):
                self_playlist.extend(
                    Note(self, ou.Channel(channel), og.Pitch(float(pitch), ra.NoteValue(1/16)), ou.Velocity(0))
                        .getPlaylist(position_beats, False)
                )

        return self_playlist



_element_type: dict[str, type] = {
    'r':        Rest,
    't':        Trigger,
    'tt':       TalkieTrigger,
    'n':        Note,
    'sc':       Subclip,
    'c':        Chord,
    'cl':       Cluster,
    'tu':       Tuplet,
    'tr':       Triplet,
    'br':       Broken,
    'sh':       Shuffle,
    'rs':       ReversedShuffle,
    'ga':       Galop,
    'rg':       ReversedGalop,
    'of':       Offset,
    'ro':       ReversedOffset,
    'cc':       ControlChange,
    'ts':       TalkieSet,
    'at':       Aftertouch,
    'pb':       PitchBend,
    'a':        Automation,
    'pc':       ProgramChange,
    'msb':      BankSelectMSB,
    'lsb':      BankSelectLSB
}


def _get_element_from_token(token: str, previous_element: Union['Element', None] = None, owner_clip: 'Clip' = None) -> Element | ol.Null:
    from . import operand_container as oc
    element: Element | ol.Null = ol.Null()
    token = od.DSL.normalize(token)
    if token != "":
        element_class: type = Note
        if isinstance(previous_element, Element):
            element_class = type(previous_element)
        token_operand = od.Token(token)
        # Get Element
        field_0: str = token_operand.get_field(0).lower()
        element_parameters: list[str] = []
        if field_0:
            if field_0[0] == "_":
                field_0 = "n" + field_0
            # Process each field parameters
            element_parameters = field_0.split("_")
            if element_parameters[0] in _element_type:
                element_class = _element_type[ element_parameters[0] ]  # instantiates the Element class
        element: Element = element_class()  # instantiates the Element class
        # Sets the previous element parameters as the default for the present element
        if isinstance(previous_element, Element):
            element << previous_element
        elif isinstance(owner_clip, oc.Clip):
            element._set_owner_clip(owner_clip)
        if not element._set_element_from_token(token, previous_element):
            return ol.Null()    # Not to be added, bad setting or simple tied
    return element


def get_elements_from_line(line: od.Line, owner_clip: 'Clip' = None) -> list[Element]:
    line_elements: list[Element] = []
    line_tokens: list[str] = line.get_tokens()
    previous_element: Element | None = None
    for token in line_tokens:
        element = _get_element_from_token(token, previous_element, owner_clip)
        if isinstance(element, Element):
            previous_element = element
            line_elements.append(element)
    return line_elements




# inline uint32_t getTicksFromBeats(uint32_t num, uint32_t den) {
# 	// Equivalent to Beat((uint32_t)(beats * TICKS_PER_BEAT + 0.5));
# 	if (den > 0) {
# 		return (num * TICKS_PER_BEAT + den / 2) / den;
# 	}
# 	return 0;
# }



# inline unsigned char messagePriority(unsigned char message_action, unsigned char data_byte_1 = 0) {

# 	// Where the Priority is set
# 	switch (message_action) {
# 		case action_note_off: 			return 0x40;     	// High priority 4 for Off
# 		case action_note_on: 			return 0x60;       	// Low priority 6 for On
# 		case action_control_change:
# 			switch (data_byte_1) {
# 				case 0:	// 0 -  Bank Select (MSB) / 32 - Bank Select (LSB)
# 				case 32:				return 0x10;		// Very high priority 1.0 (Equivalent to Program Change)
# 				case 123:				return 0x90;		// Low priority 9 (123 - All notes off (0x7B))
# 				default:				return 0x50;		// Average priority 5 (common CC messages) (between note on and off)
# 			}
# 		case action_pitch_bend: 		return 0x50;        // Average priority 5
# 		case action_key_pressure: 		return 0x80;        // Low priority 8 (After Key Pressing, Note On)
# 		case action_channel_pressure:	return 0x80;       	// Low priority 8
# 		case action_program_change: 	return 0x11;        // Very high priority 1.1

# 		case system_clock_start:		return 0x32;		// Start clock message with High Priority 3.2
# 		case system_timing_clock:		return 0x33;		// Clock message with High Priority 3.3
# 		case system_clock_stop:			return 0xB2;		// Stop clock message with Lowest priority 11.2
# 		case system_song_pointer:		return 0xB3;		// Song position message with Lowest priority 11.3

# 		// Any other message action, lowest priority given
# 		default: 						return 0xFF;
# 	}
# }



# Voice Message           Status Byte      Data Byte1          Data Byte2
# -------------           -----------   -----------------   -----------------
# Note off                      8x      Key number          Note Off velocity
# Note on                       9x      Key number          Note on velocity
# Polyphonic Key Pressure       Ax      Key number          Amount of pressure
# Control Change                Bx      Controller number   Controller value
# Program Change                Cx      Program number      None
# Channel Pressure              Dx      Pressure value      None            
# Pitch Bend                    Ex      MSB                 LSB
# Reset Position                F2      0                   0

# System Real-Time Message         Status Byte 
# ------------------------         -----------
# Timing Clock                         F8
# Start Sequence                       FA
# Continue Sequence                    FB
# Stop Sequence                        FC
# Active Sensing                       FE
# System Reset                         FF
