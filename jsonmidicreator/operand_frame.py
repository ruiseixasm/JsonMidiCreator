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
import enum
# Json Midi Creator Libraries
from . import creator as c
from . import operand as o

from . import operand_label as ol
from . import operand_data as od
from . import operand_unit as ou
from . import operand_rational as ra
from . import operand_generic as og
from . import operand_element as oe
from . import operand_tamer as ot


if TYPE_CHECKING:
    from operand_container import Clip



# Works as a traditional C list (chained)
class Frame(o.Operand):
    """`Frame`

    A `Frame` is exclusive to the `Clip` class in order to apply framed parameters.
    Frames can be chained with other Frames with the `**` operator. A `Frame` is a read-only class!

    Parameters
    ----------
    None : Frame doesn't have any self parameters.
    """
    def __init__(self, *parameters):
        super().__init__()
        # These parameters replace the homologous Operand's ones
        self._chained_operand: any      = ol.Full()
        self._parameters: tuple         = parameters
        self._named_parameters: dict    = {}
        self._unmasked_elements: list[oe.Element] = []
        self._filtered_elements: list[oe.Element] = []
        self._root_frame: bool = True


    # It has to include self, contrary to the Operand __next__ that excludes the self!!
    def __iter__(self):
        self._current_node: any = self    # Reset to the start node on new iteration
        return self


    # It has to skip NON Frame Operand, contrary to the Operand __next__ that includes all operands!!
    def __next__(self):
        if self._current_node is None: raise StopIteration
        previous_node = self._current_node
        match self._current_node:
            case Frame():   self._current_node = self._current_node._chained_operand
            case _:         self._current_node = None
        return previous_node


    def copy(self, *parameters) -> Self:
        # Frame class IS a Read-only class
        return self


    def reset(self, *parameters) -> Self:
        super().reset()
        o.deep_reset(self._named_parameters)
        return self << parameters

    
    def restart(self, *parameters) -> Self:
        super().restart()
        o.deep_restart(self._named_parameters)
        return self << parameters

    
    def clear(self, *parameters) -> Self:
        # Frame class IS a Read-only class
        return self


    def _set_inside_clip(self, clip: 'Clip') -> Self:
        from . import operand_container as oc
        clip._set = False   # In order to contained elements know it was set by them
        unmasked_elements: list[oe.Element] = []
        if isinstance(clip, oc.Clip):
            unmasked_elements = clip.elements_unmasked()
        self._update_unmasked_elements( unmasked_elements )
        self._update_filtered_elements( unmasked_elements )
        # Finally, does all remaining restart for each operand
        return self.restart()


    def _set_inside_elements(self, elements: list['oe.Element']) -> Self:
        self._update_unmasked_elements( elements )
        self._update_filtered_elements( elements )
        # Finally, does all remaining restart for each operand
        return self.restart()


    def _update_unmasked_elements(self, unmasked_elements: list['oe.Element']) -> Self:
        self._unmasked_elements = unmasked_elements
        if isinstance(self._chained_operand, Frame):    # Recursive call
            self._chained_operand._update_unmasked_elements(unmasked_elements)
        return self


    def _update_filtered_elements(self, filtered_elements: list['oe.Element']) -> Self:
        self._filtered_elements = filtered_elements
        if isinstance(self._chained_operand, Frame):    # Recursive call
            self._chained_operand._update_filtered_elements(filtered_elements)
        return self


    def _get_filtered_elements(self) -> list['oe.Element']:
        if isinstance(self._chained_operand, Frame):    # Recursive call
            return self._chained_operand._get_filtered_elements()
        return self._filtered_elements


    def set_non_frame(self, operand: Any) -> Self:
        if isinstance(self._chained_operand, Frame):
            self._chained_operand.set_non_frame(operand)
        else:
            self._chained_operand = operand
        return self


    def get_non_frame(self) -> Any:
        if isinstance(self._chained_operand, Frame):
            return self._chained_operand.get_non_frame()
        return self._chained_operand


    def get_non_input_filter(self) -> Any:
        if not isinstance(self, InputFilter):
            return self
        if not isinstance(self._chained_operand, InputFilter):
            return self._chained_operand
        return self._chained_operand.get_non_input_filter()


    def __pow__(self, operand: any) -> 'Frame':
        if isinstance(operand, o.Operand):
            operand._set = False
            if isinstance(operand, Frame):
                operand._root_frame = False
        self._chained_operand = operand
        return self


    def __mod__(self, operand: o.T) -> o.T:
        """
        The % symbol is used to extract a Parameter, in the case of a Frame,
        those Parameters are the ones present in the Frame tail of operands,
        namely a Frame or an Operand at the end of the tail made of Operand nodes.

        Examples
        --------
        >>> frame = Wrap(Position())**Increment(2)**Step()
        >>> frame % Step() >> Print(0)
        {'class': 'Step', 'parameters': {'value': 0.0}}
        >>> Null() + frame + frame
        >>> frame % Step() >> Print(0)
        {'class': 'Step', 'parameters': {'value': 4.0}}
        """
        match operand:
            case Frame():
                return operand.copy(self)
            case _:
                for single_operand in self:
                    match single_operand:
                        case Frame():           continue
                        case o.Operand():       return single_operand.copy()
                        case _:                 return single_operand
        return super().__mod__(operand)


    def __eq__(self, other: 'Frame') -> bool:
        if type(self) == type(other):
            return self._parameters == other._parameters and self._named_parameters == other._named_parameters
        if isinstance(other, od.Conditional):
            return other == self
        return other == self.frame(other)


    def getSerialization(self) -> dict:
        # serialization = {'class': "some", "parameters": {}}
        serialization = super().getSerialization()
        serialization["parameters"]["multi_data"] = o.serialize(self._named_parameters)
        return serialization

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict):
        if isinstance(serialization, dict) and ("class" in serialization and serialization["class"] == self.__class__.__name__ and "parameters" in serialization and
            "multi_data" in serialization["parameters"]):

            super().loadSerialization(serialization)
            self._named_parameters = o.deserialize(serialization["parameters"]["multi_data"])
        return self


    def __lshift__(self, operand: any) -> Self:
        # << applies to the first non Frame operand in the tail
        self_operand: any = self.get_non_frame()
        if operand is not self_operand and isinstance(self_operand, o.Operand) and not isinstance(operand, Frame):
            self_operand << operand
        return self


    def frame(self, input: Any) -> Any:
        return self._chained_operand
    

    def pop(self, frame: 'Frame') -> 'Frame':
        previous_frame: 'Frame' = self
        for single_frame in self:
            if isinstance(single_frame, Frame) and type(single_frame) == type(frame):
                if single_frame is self:
                    next_frame = single_frame._chained_operand
                    if isinstance(next_frame, Frame):
                        next_frame._root_frame = True
                    return next_frame
                else:
                    previous_frame._chained_operand = single_frame._chained_operand
                    break
            previous_frame = single_frame
        return self


    def replace(self, frame: 'Frame') -> 'Frame':
        previous_frame: 'Frame' = self
        for single_frame in self:
            if isinstance(single_frame, Frame) and type(single_frame) == type(frame):
                if single_frame is self:
                    frame._chained_operand = self._chained_operand
                    frame._root_frame = True
                    return frame
                else:
                    frame._chained_operand = previous_frame._chained_operand
                    previous_frame._chained_operand = frame
                    frame._root_frame = False
                    break
            previous_frame = single_frame
        return self



class LeftToRight(Frame):  # LEFT TO RIGHT
    """`Frame -> LeftToRight`

    The `LeftToRight` frames are processed from left to right in the framing chain made with the `**` operator.

    Parameters
    ----------
    Any(None) : Data used in the framing process.
    """
    def frame(self, input: any) -> any:
        
        if isinstance(input, ol.Null):
            return input

        self_operand = self._chained_operand
        if isinstance(self_operand, Frame):
            self_operand = self_operand.frame(input)
        if isinstance(self_operand, tuple):
            self_operand_tuple: tuple = ()
            for single_operand in self_operand:
                if isinstance(single_operand, ol.Full):
                    single_operand = input
                    if isinstance(single_operand, o.Operand):
                        single_operand._set = True
                elif isinstance(single_operand, o.Operand) and not single_operand._set:
                    self_operand_tuple += (single_operand << input,)
                    single_operand._set = True
                else:
                    self_operand_tuple += (input,)
                    if isinstance(input, o.Operand):
                        input._set = True
            self_operand = self_operand_tuple
        elif isinstance(self_operand, ol.Full):
            self_operand = input
            if isinstance(self_operand, o.Operand): # Strict operand, the default (validated as true)
                self_operand._set = True
        elif isinstance(self_operand, o.Operand) and not self_operand._set:
            if isinstance(input, oe.Element):   # Elements shouldn't set operands but just trigger them
                self_operand = self_operand.copy()
            else:
                self_operand = self_operand.copy(input) # Has to use a copy of the frame operand
            self_operand._set = True
        elif isinstance(self_operand, (int, float, Fraction, str)):
            if not isinstance(input, oe.Element):   # Elements shouldn't set operands but just trigger them
                self_operand = type(self_operand)(input)    # Has to use a copy of the frame operand
        
        return self_operand



class Input(LeftToRight):
    """`Frame -> LeftToRight -> Input`

    By default a `Frame` uses the data being passed trough it as input, \
        with this `Frame` it's possible to inject a different `Operand` as input.

    Parameters
    ----------
    Any(None) : The `Operand` to be used as input.
    """
    def __init__(self, input: any = None):
        super().__init__()
        self._named_parameters['input'] = input


    def frame(self, input: o.T) -> o.T:
        from . import operand_container as oc
        from . import operand_chaos as ch
        self._index += 1
        if isinstance(self._named_parameters['input'], oc.Container):
            if self._named_parameters['input'].len() > 0:
                item = self._named_parameters['input'][self._index % self._named_parameters['input'].len()] # INDEX -1 IN USAGE
                return super().frame(item)
            return super().frame(ol.Null())
        if isinstance(self._named_parameters['input'], ch.Chaos):
            actual_chaos: ch.Chaos = self._named_parameters['input'] * 0    # Makes a copy without iterating
            self._named_parameters['input'] *= 1    # In order to not result in a copy of Chaos
            return super().frame(actual_chaos)
        return super().frame(self._named_parameters['input'])



class Previous(LeftToRight):
    """`Frame -> LeftToRight -> Previous`

    Represents the previous processed `Element` given parameter, passes `Null()` for the first one if `first_null=True`.

    Parameters
    ----------
    Any(None) : Any type of data to be extracted from the previous `Element`. \
        If none is given, then is the element itself that is passed or `Null()` if the first one.
    first_null(bool) : Sets if the first input is `Null` (True) or the `Element` imputed (False). The default is `True`.
    """
    def __init__(self, *parameters, first_null: bool = True):
        super().__init__()
        self._named_parameters['parameter'] = parameters
        self._named_parameters['previous'] = first_null

    def frame(self, input: o.T) -> o.T:
        if self._index == -1:   # INDEX -1 IN USAGE
            if self._named_parameters['previous']:
                self._named_parameters['previous'] = ol.Null()
            else:
                self._named_parameters['previous'] = input
        previous_input: Any = self._named_parameters['previous']
        for parameter in self._named_parameters['parameter']:
            previous_input %= parameter
        parameter: Any = super().frame(previous_input)
        self._named_parameters['previous'] = input
        self._index += 1
        return parameter



class PassThrough(LeftToRight):
    """`Frame -> LeftToRight -> PassThrough`

    Allows to pass the input trough an `Operand` with `>>` before sending it to the next `Frame`.

    Parameters
    ----------
    Operand(None) : The `Operand` to be used as pass through.
    """
    def __init__(self, operand: o.Operand = ol.Null()):
        super().__init__()
        self._named_parameters['operand'] = operand

    def frame(self, input: o.T) -> o.T:
        if isinstance(self._named_parameters['operand'], o.Operand):
            return super().frame(input >> self._named_parameters['operand'])
        return super().frame(input)



class SendTo(LeftToRight):
    """`Frame -> LeftToRight -> SendTo`

    Allows to send the input to an `Operand` with `>>` before sending it to the next `Frame`.
    The difference with `PassThrough` is that the original input is still the one sent to the next `Frame`.

    Parameters
    ----------
    Operand(None) : The `Operand` to send to, like a `Print` for instance.
    """
    def __init__(self, operand: o.Operand = ol.Null()):
        super().__init__()
        self._named_parameters['operand'] = operand

    def frame(self, input: o.T) -> o.T:
        if isinstance(self._named_parameters['operand'], o.Operand):
            input >> self._named_parameters['operand']
        return super().frame(input)



class Choice(LeftToRight):
    """`Frame -> LeftToRight -> Choice`

    A `Choice` is a group of elements that can be chosen from based on the **input** as the chooser.

    Parameters
    ----------
    Any(None) : Multiple elements to be chosen.
    """
    def frame(self, input: o.T) -> o.T:
        if len(self._parameters) > 0:
            choice: int = 0
            match input:
                case int() | float() | Fraction():
                    choice = int(input)
                case o.Operand():
                    choice_candidate = input % int()
                    if isinstance(choice_candidate, int):
                        choice = choice_candidate
            choice %= len(self._parameters)
            return super().frame(self._parameters[choice])
        return super().frame(ol.Null())



class Pick(LeftToRight):
    """`Frame -> LeftToRight -> Pick`

    A `Pick` is a group of elements that can be picketed from based on the **input** as the picker.
    The difference with `Choice` is that each picked item becomes unavailable until all elements are picked.

    Parameters
    ----------
    Any(None) : Multiple elements to be picketed.
    """
    def __init__(self, *parameters):
        super().__init__(*parameters)
        # Has to be a list instead a tuple to be able to remove from
        self._named_parameters['pick'] = list(self._parameters)


    def frame(self, input: o.T) -> o.T:
        if len(self._parameters) > 0:
            if len(self._named_parameters['pick']) == 0:
                self._named_parameters['pick'] = list(self._parameters)
            choice: int = 0
            match input:
                case int() | float() | Fraction():
                    choice = int(input)
                case o.Operand():
                    choice_candidate = input % int()
                    if isinstance(choice_candidate, int):
                        choice = choice_candidate
            choice %= len(self._named_parameters['pick'])
            return super().frame(self._named_parameters['pick'].pop(choice))
        return super().frame(ol.Null())



class CountDown(LeftToRight):
    """`Frame -> LeftToRight -> CountDown`

    A `CountDown` is a group of count down numbers that work as selectors when they reach 0.
    In `CountDown(5, 1, 5)**Choice(Octave(3), Octave(4), Octave(5))` the value `O4` will be chosen in the next call.

    Parameters
    ----------
    int(None) : Integers to be used as starting count downs.
    """
    def __init__(self, *parameters):
        super().__init__(*parameters)
        self._count_down: list = []
        for single_parameter in self._parameters:
            if not isinstance(single_parameter, int):
                single_parameter = -1
            self._count_down.append(single_parameter)
        self._named_parameters['count_down'] = tuple(self._count_down)  # tuple will be used as data reset


    def frame(self, input: o.T) -> o.T:
        pick_choices: any = ol.Null()
        if len(self._named_parameters['count_down']) > 0:
            picker: int = 0
            match input:
                case int() | float() | Fraction():
                    picker = int(input)
                case o.Operand():
                    picker_candidate = input % int()
                    if isinstance(picker_candidate, int):
                        picker = picker_candidate
            picker %= len(self._named_parameters['count_down'])
            if self._count_down[picker] > 0:
                self._count_down[picker] -= 1
            closest_picker: int = picker
            closest_place: int  = self._count_down[picker]
            for index, value in enumerate(self._named_parameters['count_down']):
                if self._count_down[index] < closest_place and value >= 0:
                    closest_picker = index
                    closest_place = self._count_down[index]
            pick_choices = closest_picker
            self._count_down[pick_choices] += self._named_parameters['count_down'][pick_choices] # adds position debt
            # Trim base, move closer (avoids astronomical distances)
            for index, _ in enumerate(self._named_parameters['count_down']):
                self._count_down[index] -= max(0, closest_place - 1)
        return super().frame(pick_choices)



class Frequency(CountDown):
    """`Frame -> LeftToRight -> CountDown -> Frequency`

    A `Frequency` sets a count down based on the intended frequency for each placed item.
    In `Frequency(1, 4, 2, 1)**Choice(eight, quarter, dotted_eight, dotted_quarter)` the `quarter` notes will be chosen \
        four times as much as `eight` ones.

    Parameters
    ----------
    int(None) : Integers to be used as choosing frequency.
    """
    def __init__(self, *parameters):
        frequency_list: list = []
        common_pi: int = 1
        common_sigma: int = 0
        top_frequency: int = 1
        for single_frequency in parameters:
            if isinstance(single_frequency, int) and single_frequency > 0:
                frequency_list.append(single_frequency)
                common_pi *= single_frequency
                common_sigma += single_frequency
                top_frequency = max(top_frequency, single_frequency)
            else:
                frequency_list.append(0)
        common_denominator: int = round(common_pi * common_sigma / top_frequency)

        until_list: list = []
        for single_frequency in frequency_list:
            if single_frequency > 0:
                until_list.append(
                    round(common_denominator / single_frequency)
                )
            else:
                until_list.append(-1)
        super().__init__(*until_list)   # Saves a CountDown as self._multi_data['operand']



class Formula(LeftToRight):
    """`Frame -> LeftToRight -> Formula`

    A `Formula` processes the input data with the given function and passes its result to the next `Frame`.

    Parameters
    ----------
    Callable(None) : A function to be used to process the input like `Formula(lambda n: (n * 5 + 4) % 3)`.
    """
    def __init__(self, operation: Callable[[Tuple[Any, ...]], Any] = None):
        super().__init__()
        self._named_parameters['operand'] = operation

    def frame(self, input: o.T) -> o.T:
        return super().frame(self._named_parameters['operand'](input))



class Iterate(LeftToRight):
    """`Frame -> LeftToRight -> Iterate`

    An `Iterate` returns a series of values much alike the Python `range` method, where this
    input defines the type of values too. Intended to be used with Clips.

    Args:
        start (int): Starting iteration value.
        step (int): Increment amount for each iteration.
    
    Examples
    --------
    Gets the Staff Steps per Measure:
    >>> notes = Note() * 4
    >>> notes << Iterate(2)**Degree()
    >>> notes[0] % Pitch() % int() >> Print()
    2
    >>> notes[3] % Pitch() % int() >> Print()
    5
    """
    def __init__(self, start: int = 0, step: int = 1):
        super().__init__()
        iterator: dict = {
            "start":    start,
            "current":  start,
            "step":     step
        }
        if iterator['step'] is None:
            iterator['step'] = 1
        if iterator['current'] is None:
            iterator['current'] = iterator['step'] * 0
        elif type(iterator['current']) is not type(iterator['step']) \
            and isinstance(iterator['step'], o.Operand):
                iterator['current'] = iterator['step'].copy() << iterator['current']
        self._named_parameters['iterator'] = iterator


    def frame(self, input: o.T) -> o.T:
        from . import operand_chaos as ch
        self._index += 1
        self_operand = super().frame(
            o.deep_copy(self._named_parameters['iterator']['current'])
        )
        # iterates whenever called
        self._named_parameters['iterator']['current'] += self._named_parameters['iterator']['step']
        return self_operand



class Generate(LeftToRight):
    """`Frame -> LeftToRight -> Generate`

    `Generate` uses a `Tamer` to return a result as a `Fraction` in a chaotic manner.

    Args:
        tamer (Tamer): The tamed generator of fractions.
    """
    def __init__(self, tamer: ot.Tamer = ot.Modulo()):
        super().__init__()
        self._named_parameters['tamer'] = tamer


    def frame(self, input: o.T) -> o.T:
        # `input` is irrelevant, this is a generator
        return super().frame( self._named_parameters['tamer'] % Fraction() )



class Drag(LeftToRight):
    """`Frame -> LeftToRight -> Drag`

    A `Drag` works similarly the a drag in Excel\xa9, where the first inputted `Operand`'s extracted item is the one bring dragged.
    In `Nth(6, 7, 8)**Drag(Degree())` the `Degree()` of the first `Operand` is propagated to the next ones.

    Parameters
    ----------
    Any(None) : The item to be get and to drag along.
    """
    def __init__(self, *parameters):
        super().__init__(*parameters)
        self._first_parameter = None


    def frame(self, input: o.T) -> o.T:
        if isinstance(input, o.Operand):
            if self._first_parameter is None:
                self._first_parameter = input
                for single_parameter in self._parameters:
                    self._first_parameter %= single_parameter
            return super().frame(self._first_parameter)
        return super().frame(input)



class Mux(LeftToRight):
    """`Frame -> LeftToRight -> Mux`

    A `Mux` does a multiplexing of multiple elements into single ones, allowing this way a more versatile way of flow.

    Parameters
    ----------
    Any(None) : A set of integers or any other type by which the elements will be multiplexed by.
    """
    def __init__(self, *parameters):
        self._last_parameter: Any = None
        validated_parameters: list[int] = []
        for single_parameter in parameters:
            match single_parameter:
                case int():
                    if single_parameter > 0:
                        validated_parameters.append(single_parameter)
                case _:
                    self._parameters = [single_parameter]
                    self._last_time = None
                    self._full_range: int = 0
                    return
        self._full_range: int = sum(validated_parameters)
        super().__init__(*validated_parameters)


    def frame(self, input: o.T) -> o.T:
        self._index += 1    # INDEX -1 IN USAGE
        if self._parameters:
            if self._full_range > 0:
                final_remainder: int = 0
                tamed_index: int = self._index % self._full_range
                for multiplex in self._parameters:
                    if tamed_index // multiplex == 0:
                        final_remainder = tamed_index % multiplex
                        break
                    tamed_index -= multiplex
                if final_remainder == 0:    # Works as a filter to update the last parameter
                    self._last_parameter = super().frame(input)
            else:
                actual_time: ra.TimeUnit = input % self._parameters[0]
                if self._last_time is None or self._last_time != actual_time:
                    self._last_time = actual_time
                    self._last_parameter = super().frame(input)
        return self._last_parameter



class Foreach(LeftToRight):
    """`Frame -> LeftToRight -> Foreach`

    A `Foreach` cycles through a set of elements and returns to the first one whenever reaches the end of it.

    Args:
        parameters (list): A list with the parameters to be looped.
        cycle (bool): Sets if the list will be cycled in another foreach or not.

    Examples
    --------
    >>> chord_progression = Chord("7th") * 4 << Foreach([1, 3, 1, 6])**Degree()
    >>> chord_progression >> Plot(title="Some degrees")
    """
    def __init__(self, parameters: list[Any] = [], cycle: bool = True):
        super().__init__()
        self._named_parameters['parameters'] = parameters
        self._named_parameters['cycle'] = cycle


    def frame(self, input: o.T) -> o.T:
        self._index += 1
        parameters_len: int = len(self._named_parameters['parameters'])
        if parameters_len > 0 and (self._named_parameters['cycle'] or self._index < parameters_len):
            input = self._named_parameters['parameters'][self._index % parameters_len] # INDEX -1 IN USAGE
            return super().frame(input)
        return ol.Null()



class InputFilter(LeftToRight):
    """`Frame -> LeftToRight -> InputFilter`

    An `InputFilter` only passes the input to the next `Frame` if its criteria is met.

    Parameters
    ----------
    None : `InputFilter` doesn't have parameters to be set.
    """
    pass



class All(InputFilter):
    """`Frame -> LeftToRight -> InputFilter -> All`

    An `All` lets any, or all, input to pass to the next `Frame`.

    Parameters
    ----------
    None : `All` doesn't have parameters to be set.
    """
    pass



class ClipFilter(InputFilter):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter`

    A `ClipFilter` takes into consideration the input data in order to pass it to the next `Frame`.

    Parameters
    ----------
    None : `ClipFilter` doesn't have parameters to be set.
    """
    def frame(self, input: o.T) -> o.T:
        if any(input is single_item for single_item in self._filtered_elements):
            if isinstance(self._chained_operand, Frame):
                return self._chained_operand.frame(input)
            return self._chained_operand
        return ol.Null()



class Excluding(ClipFilter):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Excluding`

    `Excluding` excludes the given filtered elements and keeps the complementary unmasked ones.

    Parameters
    ----------
    type(None) : A single or multiple types can be set as accepted ones.
    """
    def _update_filtered_elements(self, filtered_elements: list['oe.Element']) -> Self:
        remaining_elements: list[oe.Element] = [
            single_unmasked for single_unmasked in self._unmasked_elements
            if not any(single_unmasked is single_filtered for single_filtered in filtered_elements)
        ]
        return super()._update_filtered_elements(remaining_elements)



class ElementType(ClipFilter):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> ElementType`

    An `ElementType` only lets specified types of inputs to be passed to the next `Frame`.

    Parameters
    ----------
    type(None) : A single or multiple types can be set as accepted ones.
    """
    def _update_filtered_elements(self, filtered_elements: list['oe.Element']) -> Self:
        type_elements: list[oe.Element] = []
        for single_element in filtered_elements:
            for operand_class in self._parameters:
                if isinstance(single_element, operand_class):
                    type_elements.append(single_element)
                    break
        return super()._update_filtered_elements(type_elements)



class Nth(ClipFilter):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Nth`

    A `Nth` only lets the nth inputs to be passed to the next `Frame`.
    In `Nth(1, 6)**Duration(1/1)` sets the 1st and 6th `Clip` elements to 1 as note value.

    Parameters
    ----------
    int(None) : The set of nths to pass to the next `Frame`.
    """
    def __init__(self, *parameters):
        super().__init__()
        self._named_parameters['parameters'] = parameters


    def _update_filtered_elements(self, filtered_elements: list['oe.Element']) -> Self:
        nth_elements: list[oe.Element] = []
        for index, single_item in enumerate(filtered_elements):
            if index + 1 in self._named_parameters['parameters']:
                nth_elements.append(single_item)
        return super()._update_filtered_elements(nth_elements)



class At(ClipFilter):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> At`

    A `At` only lets the indexed inputs to be passed to the next `Frame`.
    In `At(1, 6)**Duration(1/1)` sets the 2nd and 7th `Clip` elements to 1 as note value.

    Parameters
    ----------
    int(None) : The set of indexes to pass to the next `Frame`.
    """
    def __init__(self, *parameters):
        super().__init__()
        self._named_parameters['parameters'] = parameters


    def _update_filtered_elements(self, filtered_elements: list['oe.Element']) -> Self:
        at_elements: list[oe.Element] = []
        for index, single_item in enumerate(filtered_elements):
            if index in self._named_parameters['parameters']:
                at_elements.append(single_item)
        return super()._update_filtered_elements(at_elements)


class Parameterizable(ClipFilter):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Parameterizable`

    These represents ClipFilter that can take a parameter instead of the `Element` itself.

    Args:
        parameter (Any): Allows the use of an element parameter instead of its nth (index).

    Examples
    --------
    Sets all Elements with Even Measures:
    >>> clip << Even(Measure())**Velocity(65)
    """
    def __init__(self, parameter: Any = None):
        super().__init__()
        self._named_parameters['parameter'] = parameter



class Odd(Parameterizable):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Parameterizable -> Odd`

    An `Odd` only lets odd **nth** inputs to be passed to the next `Frame`.

    Args:
        parameter (Any): Allows the use of an element parameter instead of its nth (index).

    Examples
    --------
    Sets all Elements with Odd Measures:
    >>> clip << Odd(Measure())**Velocity(65)
    """
    def _update_filtered_elements(self, filtered_elements: list['oe.Element']) -> Self:
        if self._named_parameters['parameter'] is None:
            odd_elements: list[oe.Element] = [
                single_item for index, single_item in enumerate(filtered_elements)
                if index % 2 == 0   # Odd is nth based
            ]
        else:
            odd_elements: list[oe.Element] = [
                single_item for index, single_item in enumerate(filtered_elements)
                if single_item % self._named_parameters['parameter'] % int() % 2 == 0   # Odd is nth based
            ]
        return super()._update_filtered_elements(odd_elements)



class Even(Parameterizable):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Parameterizable -> Even`

    An `Even` only lets even **nth** inputs to be passed to the next `Frame`.

    Args:
        parameter (Any): Allows the use of an element parameter instead of its nth (index).

    Examples
    --------
    Sets all Elements with Even Measures:
    >>> clip << Even(Measure())**Velocity(65)
    """
    def _update_filtered_elements(self, filtered_elements: list['oe.Element']) -> Self:
        if self._named_parameters['parameter'] is None:
            even_elements: list[oe.Element] = [
                single_item for index, single_item in enumerate(filtered_elements)
                if index % 2 == 1   # Odd is nth based
            ]
        else:
            even_elements: list[oe.Element] = [
                single_item for index, single_item in enumerate(filtered_elements)
                if single_item % self._named_parameters['parameter'] % int() % 2 == 1   # Odd is nth based
            ]
        return super()._update_filtered_elements(even_elements)



class First(Parameterizable):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Parameterizable -> First`

    A `First` only lets the first `amount` of elements in a `Clip` to pass to the next `Frame`.

    Args:
        amount (int): The number of elements at the beginning. The default is 1.
    """
    def __init__(self, amount: int = 1, parameter: Any = None):
        super().__init__(parameter)
        self._named_parameters['amount'] = 1
        if isinstance(amount, int):
            self._named_parameters['amount'] = abs(amount)
        else:
            self._named_parameters['parameter'] = amount


    def _update_filtered_elements(self, filtered_elements: list['oe.Element']) -> Self:
        amount: int = self._named_parameters['amount']
        first_elements: list[oe.Element] = []
        if self._named_parameters['parameter'] is None:
            first_elements = filtered_elements
            if len(filtered_elements) > amount:
                first_elements = first_elements[:amount]
        elif filtered_elements:
            parameters: list[Any] = []
            for single_element in filtered_elements:
                single_parameter = single_element % self._named_parameters['parameter']
                if single_parameter not in parameters:
                    parameters.append(single_parameter)
            parameters.sort()
            if len(parameters) > amount:
                parameters = parameters[:amount]
            for single_element in filtered_elements:
                single_parameter = single_element % self._named_parameters['parameter']
                if single_parameter in parameters:
                    first_elements.append(single_element)
        return super()._update_filtered_elements(first_elements)



class Last(Parameterizable):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Parameterizable -> Last`

    A `Last` only lets the last `amount` of elements in a `Clip` to pass to the next `Frame`.

    Args:
        amount (int): The number of elements at the end. The default is 1.
    """
    def __init__(self, amount: int = 1, parameter: Any = None):
        super().__init__(parameter)
        self._named_parameters['amount'] = 1
        if isinstance(amount, int):
            self._named_parameters['amount'] = abs(amount)
        else:
            self._named_parameters['parameter'] = amount


    def _update_filtered_elements(self, filtered_elements: list['oe.Element']) -> Self:
        amount: int = self._named_parameters['amount']
        last_elements: list[oe.Element] = []
        if self._named_parameters['parameter'] is None:
            last_elements = filtered_elements
            if len(filtered_elements) > amount:
                last_elements = last_elements[-amount:]
        elif filtered_elements:
            parameters: list[Any] = []
            for single_element in filtered_elements:
                single_parameter = single_element % self._named_parameters['parameter']
                if single_parameter not in parameters:
                    parameters.append(single_parameter)
            parameters.sort()
            if len(parameters) > amount:
                parameters = parameters[-amount:]
            for single_element in filtered_elements:
                single_parameter = single_element % self._named_parameters['parameter']
                if single_parameter in parameters:
                    last_elements.append(single_element)
        return super()._update_filtered_elements(last_elements)



class Every(ClipFilter):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Every`

    An `Every` only lets every nth inputs to be passed to the next `Frame`
    for each given `Measure`.

    Args:
        nth (int): The nth input, as in every 4th in each `Measure`.
    """
    def __init__(self, *nths):
        super().__init__()
        self._named_parameters['nths'] = nths

    def _update_filtered_elements(self, filtered_elements: list['oe.Element']) -> Self:
        nth_elements: list[oe.Element] = []
        nth: int = 0
        previous_measure: int | None = None
        for single_element in filtered_elements:
            present_measure: int = single_element % ra.Measure() % int()
            if previous_measure is None or previous_measure < present_measure:
                nth = 0   # Resets the nth counter
            nth += 1
            if nth in self._named_parameters['nths']:
                nth_elements.append(single_element)
            previous_measure = present_measure
        return super()._update_filtered_elements(nth_elements)
    


class Each(Every):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Every -> Each`

    An `Each` only lets every index value inputs to be passed to the next `Frame`
    for each given `Measure`. This is 0-based while `Every` is 1-based.

    Args:
        index (int): The index input, as in each 3 index in each `Measure`.
    """
    def __init__(self, *indexes):
        super().__init__(*indexes)
        self._named_parameters['nths'] = tuple([
            index + 1 for index in self._named_parameters['nths']
        ])



class AtPosition(ClipFilter):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> AtPosition`

    Filters the elements which position is at the given times.

    Parameters
    ----------
    int : One or more time to be matched.
    """
    def _update_filtered_elements(self, filtered_elements: list['oe.Element']) -> Self:
        at_position_elements: list[oe.Element] = []
        for single_element in filtered_elements:
            for condition in self._parameters:
                if single_element % ra.Position() == condition:
                    at_position_elements.append(single_element)
                    break   # Adds element ONLY once
        return super()._update_filtered_elements(at_position_elements)



class Either(ClipFilter):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Either`

    An `Either` only requires one verified condition to pass to the next `Frame`.

    Parameters
    ----------
    Any(None) : One or more conditions where **at-least one** needs to be met.
    """
    def _update_filtered_elements(self, filtered_elements: list['oe.Element']) -> Self:
        either_elements: list[oe.Element] = []
        for single_element in filtered_elements:
            for condition in self._parameters:
                if single_element == condition:
                    either_elements.append(single_element)
                    break   # Adds element ONLY once
        return super()._update_filtered_elements(either_elements)



class AtMeasure(Either):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Either -> AtMeasure`

    Filters the elements which position is at the given `Measure` as measures.

    Parameters
    ----------
    int : One or more measures to be matched.
    """
    def __init__(self, *measures):
        parameters: tuple[ra.Measure, ...] = tuple(
            ra.Measure(measure_int) for measure_int in measures
        )
        super().__init__(*parameters)



class AtBeat(Either):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Either -> AtBeat`

    Filters the elements which position is at the given `Beat` as beats.

    Parameters
    ----------
    int : One or more beats to be matched.
    """
    def __init__(self, *beats):
        parameters: tuple[ra.Beat, ...] = tuple(
            ra.Beat(beat_int) for beat_int in beats
        )
        super().__init__(*parameters)



class AtStep(Either):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Either -> AtStep`

    Filters the elements which position is at the given `Step` as steps.

    Parameters
    ----------
    int : One or more steps to be matched.
    """
    def __init__(self, *steps):
        parameters: tuple[ra.Step, ...] = tuple(
            ra.Step(step_int) for step_int in steps
        )
        super().__init__(*parameters)



class WithMeasures(Either):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Either -> WithMeasures`

    Filters the elements which duration is with the given `Measures` as measures.

    Parameters
    ----------
    int, float, Fraction : One or more measures to be matched.
    """
    def __init__(self, *measures):
        parameters: tuple[ra.Measures, ...] = tuple(
            ra.Measures(measures_value) for measures_value in measures
        )
        super().__init__(*parameters)



class WithBeats(Either):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Either -> WithBeats`

    Filters the elements which duration is with the given `Beats` as beats.

    Parameters
    ----------
    int, float, Fraction : One or more beats to be matched.
    """
    def __init__(self, *beats):
        parameters: tuple[ra.Beats, ...] = tuple(
            ra.Beats(beats_value) for beats_value in beats
        )
        super().__init__(*parameters)



class WithSteps(Either):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Either -> WithSteps`

    Filters the elements which duration is with the given `Steps` as steps.

    Parameters
    ----------
    int, float, Fraction : One or more steps to be matched.
    """
    def __init__(self, *steps):
        parameters: tuple[ra.Steps, ...] = tuple(
            ra.Steps(steps_value) for steps_value in steps
        )
        super().__init__(*parameters)



class OnDegree(Either):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Either -> OnDegree`

    Filters the elements which pitch is on the given `Degree` as degrees.

    Parameters
    ----------
    int : One or more degrees to be matched.
    """
    def __init__(self, *degrees):
        parameters: tuple[ou.Degree, ...] = tuple(
            ou.Degree(degree_int) for degree_int in degrees
        )
        super().__init__(*parameters)



class OnKey(Either):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Either -> OnKey`

    Filters the elements which pitch is on the given `Key` as keys.

    Parameters
    ----------
    str : One or more keys to be matched.
    """
    def __init__(self, *keys):
        parameters: tuple[ou.Key, ...] = tuple(
            ou.Key(key_str) for key_str in keys
        )
        super().__init__(*parameters)



class Neither(ClipFilter):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Neither`

    A `Neither` requires that no given condition is verified to pass to the next `Frame`.

    Parameters
    ----------
    Any(None) : One or more conditions where **none** can be met.
    """
    def _update_filtered_elements(self, filtered_elements: list['oe.Element']) -> Self:
        either_elements: list[oe.Element] = []
        for single_element in filtered_elements:
            for condition in self._parameters:
                if single_element == condition:
                    either_elements.append(single_element)
                    break
        neither_elements: list[oe.Element] = [
            single_element for single_element in filtered_elements
            if not any(single_element is item for item in either_elements)
        ]
        return super()._update_filtered_elements(neither_elements)



class NAtMeasure(Neither):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Neither -> NAtMeasure`

    Filters the elements which position is NOT at the given `Measure` as measures.

    Parameters
    ----------
    int : One or more measures NOT to be matched.
    """
    def __init__(self, *measures):
        parameters: tuple[ra.Measure, ...] = tuple(
            ra.Measure(measure_int) for measure_int in measures
        )
        super().__init__(*parameters)



class NAtBeat(Neither):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Neither -> NAtBeat`

    Filters the elements which position is NOT at the given `Beat` as beats.

    Parameters
    ----------
    int : One or more beats NOT to be matched.
    """
    def __init__(self, *beats):
        parameters: tuple[ra.Beat, ...] = tuple(
            ra.Beat(beat_int) for beat_int in beats
        )
        super().__init__(*parameters)



class NAtStep(Neither):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Neither -> NAtStep`

    Filters the elements which position is NOT at the given `Step` as steps.

    Parameters
    ----------
    int : One or more steps NOT to be matched.
    """
    def __init__(self, *steps):
        parameters: tuple[ra.Step, ...] = tuple(
            ra.Step(step_int) for step_int in steps
        )
        super().__init__(*parameters)



class NWithMeasures(Neither):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Neither -> NWithMeasures`

    Filters the elements which duration is NOT with the given `Measures` as measures.

    Parameters
    ----------
    int, float, Fraction : One or more measures to NOT be matched.
    """
    def __init__(self, *measures):
        parameters: tuple[ra.Measures, ...] = tuple(
            ra.Measures(measures_value) for measures_value in measures
        )
        super().__init__(*parameters)



class NWithBeats(Neither):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Neither -> NWithBeats`

    Filters the elements which duration is NOT with the given `Beats` as beats.

    Parameters
    ----------
    int, float, Fraction : One or more beats to NOT be matched.
    """
    def __init__(self, *beats):
        parameters: tuple[ra.Beats, ...] = tuple(
            ra.Beats(beats_value) for beats_value in beats
        )
        super().__init__(*parameters)



class NWithSteps(Neither):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Neither -> NWithSteps`

    Filters the elements which duration is NOT with the given `Steps` as steps.

    Parameters
    ----------
    int, float, Fraction : One or more steps to NOT be matched.
    """
    def __init__(self, *steps):
        parameters: tuple[ra.Steps, ...] = tuple(
            ra.Steps(steps_value) for steps_value in steps
        )
        super().__init__(*parameters)



class NOnDegree(Neither):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Neither -> NOnDegree`

    Filters the elements which pitch is NOT on the given `Degree` as degrees.

    Parameters
    ----------
    int : One or more degrees NOT to be matched.
    """
    def __init__(self, *degrees):
        parameters: tuple[ou.Degree, ...] = tuple(
            ou.Degree(degree_int) for degree_int in degrees
        )
        super().__init__(*parameters)



class NOnKey(Neither):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Neither -> NOnKey`

    Filters the elements which pitch is NOT on the given `Key` as keys.

    Parameters
    ----------
    str : One or more keys NOT to be matched.
    """
    def __init__(self, *keys):
        parameters: tuple[ou.Key, ...] = tuple(
            ou.Key(key_str) for key_str in keys
        )
        super().__init__(*parameters)



class Chance(ClipFilter):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Chance`

    `Chance` uses a `Binary` tamer based on which Elements are kept.

    Parameters
    ----------
    Fraction(1/10), int, float : Sets the probability of 1 as output, with the default probability of one `1` in 10.
    Chaos(SinX()) : The Chaos being used by the `Binary` tamer.
    """
    def __init__(self, *parameters):
        super().__init__()
        self._named_parameters['binary'] = ot.Binary(*parameters)
    

    def _update_filtered_elements(self, filtered_elements: list['oe.Element']) -> Self:
        kept_elements: list[oe.Element] = [
            single_filtered for single_filtered in filtered_elements
            if self._named_parameters['binary'] % int()
        ]
        return super()._update_filtered_elements(kept_elements)


    def __imul__(self, value: Any) -> Self:
        match value:
            case int():
                self._named_parameters['binary'].__imul__(value)
            case _:
                super().__imul__(value)
        return self



class Selecting(ClipFilter):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Selecting`

    `Selecting` uses a `Chaos` to select an amount of Elements.

    Parameters
    ----------
    int(1) : The amount of elements to be selected.
    Chaos(SinX()) : The Chaos being used to select.
    """
    def __init__(self, *parameters):
        super().__init__()
        self._named_parameters['amount'] = 1
        self._named_parameters['tamer'] = ot.Untamed()
        for single_parameter in parameters:
            match(single_parameter):
                case int():
                    self._named_parameters['amount'] = single_parameter
                case _:
                    self._named_parameters['tamer'] << single_parameter
    

    def _update_filtered_elements(self, filtered_elements: list['oe.Element']) -> Self:
        selected_elements: list[oe.Element] = []
        for _ in range(self._named_parameters['amount']):
            filtered_elements_len : int = len(filtered_elements)
            if filtered_elements_len > 0:
                filtered_elements_index: int = self._named_parameters['tamer'] % int() % filtered_elements_len
                selected_elements.append(
                    filtered_elements.pop(filtered_elements_index)
                )
            else:
                break
        return super()._update_filtered_elements(selected_elements)


    def __imul__(self, value: Any) -> Self:
        match value:
            case int():
                self._named_parameters['tamer'].__imul__(value)
            case _:
                super().__imul__(value)
        return self



class BasicComparison(ClipFilter):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> BasicComparison`

    A `BasicComparison` checks if the input verifies the comparison with each `other` before being passed to the next `Frame`.

    Parameters
    ----------
    Any(None) : The `other` operand the input item will be compared with where all must be validated as true.
    """
    def _set_inside_clip(self, clip: 'Clip') -> Self:
        for other in self._parameters:
            if isinstance(other, Frame):    # ALSO sets the clip in the Frame as other
                other._set_inside_clip(clip)
        return super()._set_inside_clip(clip)


    def _update_filtered_elements(self, filtered_elements: list['oe.Element']) -> Self:
        match_elements: list[oe.Element] = []
        for single_item in filtered_elements:
            matches: bool = True
            for other in self._parameters:
                if not self._compare(single_item, other): # Where the comparison is made
                    matches = False
                    break
            if matches:
                match_elements.append(single_item)
        return super()._update_filtered_elements(match_elements)
    

    @staticmethod
    def _compare(input: Any, other: Any) -> bool:
        return True



class Equal(BasicComparison):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> BasicComparison -> Equal`

    An `Equal` checks if the input is equal to **all** the `other` before being passed to the next `Frame`.

    Parameters
    ----------
    Any(None) : One or more `other` elements where **all** need to be met as equal (`==`).
    """
    @staticmethod
    def _compare(input: Any, other: Any) -> bool:
        return input == other



class NotEqual(BasicComparison):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> BasicComparison -> NotEqual`

    A `NotEqual` checks if the input is NOT equal to **all** the `other` before being passed to the next `Frame`.

    Parameters
    ----------
    Any(None) : One or more `other` elements where **all** need to be met as NOT equal (`not ==`).
    """
    @staticmethod
    def _compare(input: Any, other: Any) -> bool:
        return not input == other



class Above(BasicComparison):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> BasicComparison -> Above`

    The `Above` checks if the input is greater to **all** the `other` before being passed to the next `Frame`.

    Parameters
    ----------
    Any(None) : One or more `other` elements where **all** need to be met as greater (`>`).
    """
    @staticmethod
    def _compare(input: Any, other: Any) -> bool:
        return input > other



class Bellow(BasicComparison):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> BasicComparison -> Bellow`

    A `Bellow` checks if the input is less to **all** the `other` before being passed to the next `Frame`.

    Parameters
    ----------
    Any(None) : One or more `other` elements where **all** need to be met as less (`<`).
    """
    @staticmethod
    def _compare(input: Any, other: Any) -> bool:
        return input < other



class AboveOrEqual(BasicComparison):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> BasicComparison -> AboveOrEqual`

    An `AboveOrEqual` checks if the input is greater or equal to **all** the `other` before being passed to the next `Frame`.

    Parameters
    ----------
    Any(None) : One or more `other` elements where **all** need to be met as greater or equal (`>=`).
    """
    @staticmethod
    def _compare(input: Any, other: Any) -> bool:
        return input >= other



class BellowOrEqual(BasicComparison):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> BasicComparison -> BellowOrEqual`

    A `BellowOrEqual` checks if the input is less or equal to **all** the `other` before being passed to the next `Frame`.

    Parameters
    ----------
    Any(None) : One or more `other` elements where **all** need to be met as less or equal (`<=`).
    """
    @staticmethod
    def _compare(input: Any, other: Any) -> bool:
        return input <= other



class OnBeat(ClipFilter):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> OnBeat`

    An `OnBeat` selects only elements with their `Position` on the `Beat`.

    In *1 & 2 & 3 & 4* are the *1*, *2*, *3* and *4* beats.

    Parameters
    ----------
    None : `OnBeat` doesn't have parameters to be set.
    """
    def _update_filtered_elements(self, filtered_elements: list['oe.Element']) -> Self:
        on_beat_elements: list[oe.Element] = []

        # Steps per beat derived from TimeSignature beat unit and quantization resolution
        steps_per_beat: int = int(1 / og.settings._quantization)
        
        if steps_per_beat > 0:
            for single_element in filtered_elements:
                position_step: int = single_element % ra.Step() % int()
                if position_step % steps_per_beat == 0:
                    on_beat_elements.append(single_element)

        return super()._update_filtered_elements(on_beat_elements)



class DownBeat(OnBeat):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> OnBeat -> DownBeat`

    An `DownBeat` selects only elements with their `Position` on the `Step` 0.

    In *1 & 2 & 3 & 4* is the *1* beat.

    Parameters
    ----------
    None : `DownBeat` doesn't have parameters to be set.
    """
    def _update_filtered_elements(self, filtered_elements: list['oe.Element']) -> Self:
        down_beat_elements: list[oe.Element] = []
        
        for single_element in filtered_elements:
            position_beat: int = single_element % ra.Beat() % int()
            if position_beat == 0:  # On the first Beat
                down_beat_elements.append(single_element)

        return super()._update_filtered_elements(down_beat_elements)



class UpBeat(OnBeat):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> OnBeat -> UpBeat`

    An `UpBeat` selects only elements with their `Position` at the last beat of the measure `Step`.

    In *1 & 2 & 3 & 4* is the *4* beat.

    Parameters
    ----------
    None : `UpBeat` doesn't have parameters to be set.
    """
    def _update_filtered_elements(self, filtered_elements: list['oe.Element']) -> Self:
        up_beat_elements: list[oe.Element] = []

        if filtered_elements:
            # Elements have a common Time Signature
            ts = filtered_elements[0]._get_time_signature()
            last_beat: int = ts._top - 1    # 0 based positions

            for single_element in filtered_elements:
                position_beat: int = single_element % ra.Beat() % int()
                if position_beat == last_beat:  # On the last Beat
                    up_beat_elements.append(single_element)

        return super()._update_filtered_elements(up_beat_elements)



class StrongBeat(OnBeat):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> OnBeat -> StrongBeat`

    A `StrongBeat` selects only elements with their `Position` on the odd `Beat`.

    In *1 & 2 & 3 & 4* are the *1* and *3* beats.

    Parameters
    ----------
    None : `OnBeat` doesn't have parameters to be set.
    """
    def _update_filtered_elements(self, filtered_elements: list['oe.Element']) -> Self:
        strong_beat_elements: list[oe.Element] = []
        
        for single_element in filtered_elements:
            position_beat: int = single_element % ra.Beat() % int()
            if position_beat % 2 == 0:
                strong_beat_elements.append(single_element)

        return super()._update_filtered_elements(strong_beat_elements)



class WeakBeat(OnBeat):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> OnBeat -> WeakBeat`

    A `WeakBeat` selects only elements with their `Position` on the even `Beat`.

    In *1 & 2 & 3 & 4* are the *2* and *4* beats.

    Parameters
    ----------
    None : `OnBeat` doesn't have parameters to be set.
    """
    def _update_filtered_elements(self, filtered_elements: list['oe.Element']) -> Self:
        strong_beat_elements: list[oe.Element] = []
        
        for single_element in filtered_elements:
            position_beat: int = single_element % ra.Beat() % int()
            if position_beat % 2 == 1:
                strong_beat_elements.append(single_element)

        return super()._update_filtered_elements(strong_beat_elements)



class OffBeat(ClipFilter):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> OffBeat`

    An `OffBeat` selects only elements with their `Position` off the `Beat`.

    In *1 & 2 & 3 & 4* are the *&* beats.

    Parameters
    ----------
    None : `OffBeat` doesn't have parameters to be set.
    """
    def _update_filtered_elements(self, filtered_elements: list['oe.Element']) -> Self:
        off_beat_elements: list[oe.Element] = []
        
        # Steps per beat derived from TimeSignature beat unit and quantization resolution
        steps_per_beat: int = int(1 / og.settings._quantization)
        
        if steps_per_beat > 0:
            for single_element in filtered_elements:
                position_step: int = single_element % ra.Step() % int()
                if position_step % steps_per_beat == int(steps_per_beat / 2):
                    off_beat_elements.append(single_element)
                        
        return super()._update_filtered_elements(off_beat_elements)



class OddStep(ClipFilter):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> OddStep`

    An `OddStep` selects only elements with their `Position` on the Odd `Step` in a nth numbering.

    Parameters
    ----------
    None : `OddStep` doesn't have parameters to be set.
    """
    def _update_filtered_elements(self, filtered_elements: list['oe.Element']) -> Self:
        odd_step_elements: list[oe.Element] = []
        for single_item in filtered_elements:
            if isinstance(single_item, oe.Element):
                position_step: int = single_item % ra.Step() % int()
                if position_step % 2 == 0:
                    odd_step_elements.append(single_item)
        return super()._update_filtered_elements(odd_step_elements)



class EvenStep(ClipFilter):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> EvenStep`

    An `EvenStep` selects only elements with their `Position` on the Even `Step` in a nth numbering.

    This Filter is ideal to apply a position offset to emulate a pattern swing.

    Parameters
    ----------
    None : `EvenStep` doesn't have parameters to be set.
    """
    def _update_filtered_elements(self, filtered_elements: list['oe.Element']) -> Self:
        even_step_elements: list[oe.Element] = []
        for single_item in filtered_elements:
            if isinstance(single_item, oe.Element):
                position_step: int = single_item % ra.Step() % int()
                if position_step % 2 == 1:
                    even_step_elements.append(single_item)
        return super()._update_filtered_elements(even_step_elements)



class PreviousComparison(ClipFilter):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> PreviousComparison`

    A `PreviousComparison` checks if the input meets a basic comparison condition with the previous Item.

    Parameters
    ----------
    Any(None) : One or more conditions where **all** need to be met.
    """
    def _update_filtered_elements(self, filtered_elements: list['oe.Element']) -> Self:
        passed_elements: list[oe.Element] = []
        previous_parameter: Any = None
        for single_item in filtered_elements:
            matches: bool = True
            if previous_parameter is not None:
                parameter: Any = previous_parameter
                for condition in self._parameters:
                    if isinstance(parameter, o.Operand):
                        parameter = parameter % condition
                if not self._compare(single_item, parameter): # Where the comparison is made
                    matches = False
            if matches:
                passed_elements.append(single_item)
            previous_parameter = single_item
        return super()._update_filtered_elements(passed_elements)
    

    @staticmethod
    def _compare(input: Any, parameter: Any) -> bool:
        return True



class AllMatch(PreviousComparison):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> PreviousComparison -> AllMatch`

    An `AllMatch` checks if the successive elements share a matching parameter.

    Parameters
    ----------
    Any(None) : One or more parameter where **all** need to be met as equal (`==`).
    """
    @staticmethod
    def _compare(input: Any, parameter: Any) -> bool:
        return input == parameter



class AllIncreasing(PreviousComparison):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> PreviousComparison -> AllIncreasing`

    An `AllIncreasing` checks if the successive elements have an increasing parameter.

    Parameters
    ----------
    Any(None) : One or more parameter where **all** need to be met as greater (`>`).
    """
    @staticmethod
    def _compare(input: Any, parameter: Any) -> bool:
        return input > parameter



class AllDecreasing(PreviousComparison):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> PreviousComparison -> AllDecreasing`

    An `AllDecreasing` checks if the successive elements have a decreasing parameter.

    Parameters
    ----------
    Any(None) : One or more parameter where **all** need to be met as less (`<`).
    """
    @staticmethod
    def _compare(input: Any, parameter: Any) -> bool:
        return input < parameter



class AllNotIncreasing(PreviousComparison):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> PreviousComparison -> AllNotIncreasing`

    An `AllNotIncreasing` checks if the successive elements have NOT an increasing parameter.

    Parameters
    ----------
    Any(None) : One or more parameter where **all** need to be met as less or equal (`<=`).
    """
    @staticmethod
    def _compare(input: Any, parameter: Any) -> bool:
        return input <= parameter



class AllNotDecreasing(PreviousComparison):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> PreviousComparison -> AllNotDecreasing`

    An `AllNotDecreasing` checks if the successive elements have NOT a decreasing parameter.

    Parameters
    ----------
    Any(None) : One or more parameter where **all** need to be met as greater or equal (`>=`).
    """
    @staticmethod
    def _compare(input: Any, parameter: Any) -> bool:
        return input >= parameter



class Cross(ClipFilter):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Cross`

    A `Cross` selects all elements that passthrough a given `Position`.

    Parameters
    ----------
    Position() : `Cross` has a default position of 0.
    """
    def __init__(self, position: 'ra.Convertible' = None):
        super().__init__()
        self._named_parameters['position'] = ra.Position(position)


    def _update_filtered_elements(self, filtered_elements: list['oe.Element']) -> Self:
        crossing_elements: list[oe.Element] = []
        for single_item in filtered_elements:
            if isinstance(single_item, oe.Element):
                if isinstance(single_item, oe.Element) and single_item.crosses(self._named_parameters['position']):
                    crossing_elements.append(single_item)
        return super()._update_filtered_elements(crossing_elements)



class Overlap(ClipFilter):
    """`Frame -> LeftToRight -> InputFilter -> ClipFilter -> Overlap`

    A `Overlap` selects all elements that overlap a given `Locus`.

    Parameters
    ----------
    Locus() : `Overlap` has a default position of 0 and length of 1 beat.
    """
    def __init__(self, locus: 'og.Locus' = None):
        super().__init__()
        self._named_parameters['locus'] = og.Locus(locus)


    def _update_filtered_elements(self, filtered_elements: list['oe.Element']) -> Self:
        overlapping_elements: list[oe.Element] = []
        for single_item in filtered_elements:
            if isinstance(single_item, oe.Element):
                if isinstance(single_item, oe.Element) and single_item.overlaps(self._named_parameters['locus']):
                    overlapping_elements.append(single_item)
        return super()._update_filtered_elements(overlapping_elements)



class Get(LeftToRight):
    """`Frame -> LeftToRight -> Get`

    A `Get` does an `input % item` and passes it to the next `Frame`.

    Parameters
    ----------
    Any(None) : An item to get from the input.
    """
    def frame(self, input: o.T) -> o.T:
        if isinstance(input, o.Operand):
            parameter = input
            for single_parameter in self._parameters:
                parameter %= single_parameter
            return super().frame(parameter)
        return super().frame(input)



class DeepCopy(LeftToRight):
    """`Frame -> LeftToRight -> DeepCopy`

    A `DeepCopy` makes a deep copy of the input and passes it to the next `Frame`.

    Parameters
    ----------
    None : This `Frame` has no parameters.
    """
    def frame(self, input: o.T) -> o.T:
        input_duplication = o.deep_copy(input)
        return super().frame(input_duplication)



class Inject(LeftToRight):
    """`Frame -> LeftToRight -> Inject`

    An `Inject` sets the input with extra parameters before passing it to the next `Frame`.

    Parameters
    ----------
    None : This `Frame` has no parameters.
    """
    pass



class Set(Inject):
    """`Frame -> LeftToRight -> Inject -> Set`

    A `Set` does a `<<` on the input before passing it to the next `Frame`.

    Parameters
    ----------
    Any(None) : A series of parameters to be injected into the input.
    """
    def frame(self, input: o.T) -> o.T:
        if isinstance(input, o.Operand):
            for single_parameter in self._parameters:
                input << single_parameter
        return super().frame(input)



class Push(Inject):
    """`Frame -> LeftToRight -> Inject -> Push`

    A `Push` does a `>>` on the input before passing it to the next `Frame`.

    Parameters
    ----------
    Any(None) : A series of parameters to be push into the input.
    """
    def frame(self, input: o.T) -> o.T:
        if isinstance(input, o.Operand):
            for single_parameter in self._parameters:
                single_parameter >> input
        return super().frame(input)



class BasicOperation(LeftToRight):
    """`Frame -> LeftToRight -> BasicOperation`

    A `BasicOperation` does a basic operation like `+` or `/` on the input before passing it to the next `Frame`.

    Parameters
    ----------
    None : This `Frame` has no parameters.
    """
    def __init__(self, *parameters):
        super().__init__()
        self._named_parameters['parameter'] = parameters

    def _next_parameter(self) -> Any:
        if isinstance(self._named_parameters['parameter'], tuple):
            if self._named_parameters['parameter']:
                self._index += 1    # INDEX -1 IN USAGE
                total_parameters: int = len(self._named_parameters['parameter'])
                next_parameter = self._named_parameters['parameter'][self._index % total_parameters]
                return next_parameter
            else:
                return 1    # By default processes 1
        return self._named_parameters['parameter']



class Add(BasicOperation):
    """`Frame -> LeftToRight -> BasicOperation -> Add`

    An `Add` does a basic `+` on the input before passing it to the next `Frame`.

    Parameters
    ----------
    Any : A parameters to do an `+` on input.
    """
    def frame(self, input: o.T) -> o.T:
        return super().frame(input + self._next_parameter())



class Subtract(BasicOperation):
    """`Frame -> LeftToRight -> BasicOperation -> Subtract`

    A `Subtract` does a basic `-` on the input before passing it to the next `Frame`.

    Parameters
    ----------
    Any : A parameters to do an `-` on input.
    """
    def frame(self, input: o.T) -> o.T:
        return super().frame(input - self._next_parameter())



class Multiply(BasicOperation):
    """`Frame -> LeftToRight -> BasicOperation -> Multiply`

    A `Multiply` does a basic `*` on the input before passing it to the next `Frame`.

    Parameters
    ----------
    Any : A parameters to do an `*` on input.
    """
    def frame(self, input: o.T) -> o.T:
        return super().frame(input * self._next_parameter())



class Divide(BasicOperation):
    """`Frame -> LeftToRight -> BasicOperation -> Divide`

    A `Divide` does a basic `/` on the input before passing it to the next `Frame`.

    Parameters
    ----------
    Any : A parameters to do an `/` on input.
    """
    def frame(self, input: o.T) -> o.T:
        return super().frame(input / self._next_parameter())



class RightToLeft(Frame):  # RIGHT TO LEFT
    """`Frame -> RightToLeft`

    The `RightToLeft` frames are processed from right to left in the framing chain made with the `**` operator.

    Parameters
    ----------
    Any(None) : Data used in the framing process.
    """
    def frame(self, input: o.T) -> o.T:
        right_input = self._chained_operand
        if isinstance(right_input, Frame):
            # ByPasses a Right frame
            right_input = right_input.frame(input)
        if isinstance(right_input, o.Operand) and not right_input._set:
            right_input = right_input.copy(input) # Has to use a copy of the frame operand
            right_input._set = True
        return right_input

class IsNull(RightToLeft):
    """`Frame -> Right -> IsNull`

    An `IsNull` converts a `Null` return into a `Full` one and any other to `Null`.

    Parameters
    ----------
    None : `IsNull` doesn't have parameters to be set.
    """
    def frame(self, input: o.T) -> o.T:
        right_input = super().frame(input)
        if isinstance(right_input, ol.Null):
            return ol.Full()
        return ol.Null()

class WrapR(RightToLeft):
    """`Frame -> Right -> WrapR`

    A `WrapR` wraps the right side input with an `Operand` set as parameter before returning it.

    Parameters
    ----------
    Operand(None) : `Operand` to wrap the right side input.
    """
    def frame(self, input: o.T) -> o.T:
        wrapped_right_input = super().frame(input)
        for single_wrapper in self._parameters:
            if isinstance(single_wrapper, o.Operand):
                wrapped_right_input = single_wrapper.copy(wrapped_right_input)
                wrapped_right_input._set = True
        return wrapped_right_input

class GetR(RightToLeft):
    """`Frame -> Right -> GetR`

    A `GetR` extracts the right side input parameter with `%` before returning it.

    Parameters
    ----------
    Any(None) : Item to extract from the right side input.
    """
    def frame(self, input: o.T) -> o.T:
        extracted_data = super().frame(input)
        for single_parameter in self._parameters:
            if isinstance(extracted_data, o.Operand):
                extracted_data %= single_parameter
        if isinstance(extracted_data, o.Operand):
            extracted_data._set = extracted_data._set # Set status has to be kept
        return extracted_data

class BasicOperationR(RightToLeft):
    """`Frame -> Right -> BasicOperationR`

    A `BasicOperationR` does a basic operation like `+` or `/` on the input before passing it to the next `Frame`.

    Parameters
    ----------
    None : This `Frame` has no parameters.
    """
    def __init__(self, parameter: any = 1):
        super().__init__()
        self._named_parameters['parameter'] = parameter

class AddR(BasicOperationR):
    """`Frame -> Right -> BasicOperationR -> AddR`

    An `AddR` does a basic `+` on the input before passing it to the next `Frame`.

    Parameters
    ----------
    int(1) : A parameter to do an `+` on input.
    """
    def frame(self, input: o.T) -> o.T:
        extracted_data = super().frame(input)
        if isinstance(extracted_data, list):
            for index, _ in enumerate(extracted_data):
                extracted_data[index] += self._named_parameters['parameter']
        else:
            extracted_data += self._named_parameters['parameter']
        if isinstance(extracted_data, o.Operand):
            extracted_data._set = extracted_data._set # Set status has to be kept
        return extracted_data

class SubtractR(BasicOperationR):
    """`Frame -> Right -> BasicOperationR -> SubtractR`

    A `SubtractR` does a basic `-` on the input before passing it to the next `Frame`.

    Parameters
    ----------
    int(1) : A parameter to do an `-` on input.
    """
    def frame(self, input: o.T) -> o.T:
        extracted_data = super().frame(input)
        if isinstance(extracted_data, list):
            for index, _ in enumerate(extracted_data):
                extracted_data[index] -= self._named_parameters['parameter']
        else:
            extracted_data -= self._named_parameters['parameter']
        if isinstance(extracted_data, o.Operand):
            extracted_data._set = extracted_data._set # Set status has to be kept
        return extracted_data

class MultiplyR(BasicOperationR):
    """`Frame -> Right -> BasicOperationR -> MultiplyR`

    A `MultiplyR` does a basic `*` on the input before passing it to the next `Frame`.

    Parameters
    ----------
    int(1) : A parameter to do an `*` on input.
    """
    def frame(self, input: o.T) -> o.T:
        extracted_data = super().frame(input)
        if isinstance(extracted_data, list):
            for index, _ in enumerate(extracted_data):
                extracted_data[index] *= self._named_parameters['parameter']
        else:
            extracted_data *= self._named_parameters['parameter']
        if isinstance(extracted_data, o.Operand):
            extracted_data._set = extracted_data._set # Set status has to be kept
        return extracted_data

class DivideR(BasicOperationR):
    """`Frame -> Right -> BasicOperationR -> DivideR`

    A `DivideR` does a basic `/` on the input before passing it to the next `Frame`.

    Parameters
    ----------
    int(1) : A parameter to do an `/` on input.
    """
    def frame(self, input: o.T) -> o.T:
        extracted_data = super().frame(input)
        if isinstance(extracted_data, list):
            for index, _ in enumerate(extracted_data):
                extracted_data[index] /= self._named_parameters['parameter']
        else:
            extracted_data /= self._named_parameters['parameter']
        if isinstance(extracted_data, o.Operand):
            extracted_data._set = extracted_data._set # Set status has to be kept
        return extracted_data

