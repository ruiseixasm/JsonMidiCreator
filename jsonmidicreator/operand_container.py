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
from typing import Self, cast

from fractions import Fraction
import json
import enum
import math
import operator
import re
# Json Midi Creator Libraries
from . import creator as c
from . import operand as o

from . import operand_label as ol
from . import operand_data as od
from . import operand_unit as ou
from . import operand_rational as ra
from . import operand_generic as og
from . import operand_element as oe
from . import operand_frame as of
from . import operand_chaos as ch
from . import operand_tamer as ot


TypeContainer = TypeVar('TypeContainer', bound='Container')  # TypeContainer represents any subclass of Operand


class Container(o.Operand):
    """`Container`

    Container represents an `Operand` that contains multiple items, the typical case
    is the `Clip` with multiple `Element` items in it.

    Parameters
    ----------
    list([]) : Any type of parameter can be used to be added as item.
    int : Returns the len of the list.
    """
    def __init__(self, *operands):
        super().__init__()
        self._items: list = []
        for single_operand in operands:
            self << single_operand


    def items_unmasked(self) -> list[Any]:
        if isinstance(self, Clip):
            return self.elements_unmasked()
        return self._items


    def __getitem__(self, index: Any) -> any:
        items_unmasked = self.items_unmasked()
        match index:
            case ot.Tamer():
                for single_item in items_unmasked:
                    chaos_result = index.chaoticize()
                    if single_item == chaos_result:
                        return single_item  # The first occurrence
            case od.Pipe():
                match index._data:
                    case ot.Tamer():
                        pipped_chaos = index._data
                        for single_item in items_unmasked:
                            chaos_result = pipped_chaos.chaoticize()
                            if single_item == od.Pipe(chaos_result):
                                return single_item
            case int():
                if index < len(items_unmasked):
                    return items_unmasked[index]
                else:
                    print(f"Warning: Index too high!")
            case str():
                index = o.tag_to_int(index)
                if index != -1:
                    return self[index]
        for single_item in items_unmasked:
            if single_item == index:
                return single_item
        return ol.Null()
    

    def __setitem__(self, index: Any, value) -> Self:
        if isinstance(index, int):
            self._items[index] = value
            return self._sort_items()   # Changing a given item should trigger the sorting of the Container
        for i, item in enumerate(self._items):
            if item == index:
                self._items[i] = value
                return self._sort_items()   # Changing a given item should trigger the sorting of the Container
        if isinstance(index, str):
            converted_index = o.tag_to_int(index)
            if converted_index != -1:
                self._items[converted_index] = value
        return self._sort_items()   # Changing a given item should trigger the sorting of the Container
    

    def __iter__(self) -> Self:
        return self
    
    # To be used directly in for loops
    def __next__(self) -> any:
        # Self iteration always ignore any mask
        self._index += 1    # Starts at -1
        if self._index < len(self._items):
            item = self._items[self._index]
            return item  # It's the data that should be returned
        else:
            self._index = -1   # Reset to -1 when limit is reached
            raise StopIteration


    def _element_index(self, item: Any) -> int | None:
        """
        Returns the index of a given item by its id or `None` if nonexistent in the unmasked list.
        """
        for index, single_item in enumerate(self._items):
            if item is single_item:
                return index
        return None

    def _previous_item(self, item: Any) -> Any:
        item_index: int = None
        for index, single_item in enumerate(self._items):
            if single_item is item:
                item_index = index
                break
        if item_index is not None and item_index > 0:
            return self._items[item_index - 1]
        return None

    def _next_item(self, item: Any) -> Any:
        item_index: int = None
        for index, single_item in enumerate(self._items):
            if single_item is item:
                item_index = index
                break
        if item_index is not None and item_index < len(self._items) - 1:
            return self._items[item_index + 1]
        return None


    def extend(self, items: list) -> Self:
        new_items: list = [
            new_item for new_item in items
            if not any(new_item is single_item for single_item in self._items)
        ]
        self._items.extend(new_items)
        return self

    def insert(self, item: any) -> Self:
        """Avoids redundant items/objects"""
        if not any(item is single_item for single_item in self._items):
            self._items.insert(0, item)
        return self

    def append(self, item: any) -> Self:
        """Avoids redundant items/objects"""
        if not any(item is single_item for single_item in self._items):
            self._items.append(item)
        return self


    def delete_item(self, item, by_id: bool = True) -> Self:
        return self.delete([ item ], by_id)
    
    def delete(self, items: list = None, by_id: bool = False) -> Self:
        if items is None:
            self._items.clear()
        else:
            if by_id:
                # removes by id instead
                self._items = [
                    single_item for single_item in self._items
                    if not any(single_item is item for item in items)
                ]
            else:
                # Uses "==" instead of id
                self._items = [
                    single_item for single_item in self._items
                    if single_item not in items
                ]
        return self

    
    def _delete_by_ids(self, item_ids: set | None = None):
        if isinstance(item_ids, set):
            if item_ids:
                self._items = [
                    base_item for base_item in self._items
                    if id(base_item) not in item_ids
                ]
        else:
            self._items.clear()
        return self


    def _replace(self, old_item: Any = None, new_item: Any = None) -> Self:
        for index, item in enumerate(self._items):
            if old_item is item:
                self._items[index] = new_item
                break   # There is no repeated items
        return self


    def _swap(self, left_item: Any = None, right_item: Any = None) -> Self:
        first_index: int = None
        for index, item in enumerate(self._items):
            if item is left_item or item is right_item:
                if first_index is None:
                    first_index = index
                else:
                    temp_item: Any = self._items[first_index]
                    self._items[first_index] = self._items[index]
                    self._items[index] = temp_item
                    break
        return self


    def _sort_items(self) -> Self:
        # This works with a list method sort (Operands implement __lt__ and __gt__)
        self._items.sort()
        return self

    def _is_sorted(self) -> bool:
        items_copy_sorted = self._items.copy()
        if self._items != sorted(items_copy_sorted):
            return False
        return True


    def len(self) -> int:
        """
        Returns the total number of editable items

        Args:
            None

        Returns:
            int: Returns the equivalent to the len(self._unmasked_items()).
        """
        return len(self._items)

    def first(self) -> Any:
        """
        Gets the first Item accordingly to it's Position on the TimeSignature.

        Args:
            None

        Returns:
            Item: The first Item of all Items.
        """
        if self._items:
            return self._items[0]
        return None

    def last(self) -> Any:
        """
        Gets the last Item accordingly to it's Position on the TimeSignature.

        Returns:
            Item: The last Item of all Items.
        """
        if self._items:
            return self._items[-1]
        return None


    def __eq__(self, other: any) -> bool:
        match other:
            case Container():
                return self._items == other._items  # Already optimized
            case list():
                return self._items == other
            case od.Conditional():
                return other == self
            case ot.Tamer():
                for single_item in self.items_unmasked():
                    other_chaoticize = other.chaoticize()
                    if not single_item == other_chaoticize:
                        return False
                return True
            case _:
                return super().__eq__(other)


    def __lt__(self, other: any) -> bool:
        match other:
            case ot.Tamer():
                for single_item in self._items:
                    other_item = other.chaoticize()
                    if not single_item < other_item:
                        return False
                return True
            case _:
                return super().__lt__(other)


    def __gt__(self, other: any) -> bool:
        match other:
            case ot.Tamer():
                for single_item in self._items:
                    other_item = other.chaoticize()
                    if not single_item > other_item:
                        return False
                return True
            case _:
                return super().__gt__(other)


    def __mod__(self, operand: o.T) -> o.T:
        """
        The % symbol is used to extract a Parameter, because a Container has
        only one type of Parameters it should be used in conjugation with list()
        to extract the Parameter list.

        Examples
        --------
        >>> clip = Track(Note("A"), Note("B"))
        >>> clip % list() >> Print()
        [<operand_element.Note object at 0x0000017B5F3FF6D0>, <operand_element.Note object at 0x0000017B5D3B36D0>]
        """
        match operand:
            case od.Pipe():
                match operand._data:
                    case list():
                        return self._items
                    case _:
                        return super().__mod__(operand)
            case list():
                return o.deep_copy(self._items)
            case int():
                return self.len()
            case bool():
                return self._is_masked()
            case _:
                return super().__mod__(operand)


    def getSerialization(self) -> dict:
        """
        Returns the serialization in a form of a dictionary of `Container` parameters.

        Args:
            None

        Returns:
            dict: A dictionary with multiple the `Container` configuration.
        """
        serialization = super().getSerialization()

        serialization["parameters"]["items"] = o.serialize(self._items)
        return serialization

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict):
        """
        Sets all `Container` parameters based on a dictionary input previously generated by `getSerialization`.

        Args:
            serialization: A dictionary with all the `Container` parameters.

        Returns:
            Container: The self Container object with the respective set parameters.
        """
        if isinstance(serialization, dict) and ("class" in serialization and serialization["class"] == self.__class__.__name__ and "parameters" in serialization and
            "items" in serialization["parameters"]):

            super().loadSerialization(serialization)
            self._items = o.deserialize(serialization["parameters"]["items"])
        return self

    def __lshift__(self, operand: any) -> Self:
        match operand:
            case Container():
                if operand is not self: # Optimization
                    super().__lshift__(operand)
                    self._items = o.deep_copy(operand._items)

            case od.Pipe():
                match operand._data:
                    case list():
                        self._items = operand._data
                    case ot.Tamer():
                        for single_item in self.items_unmasked():
                            if isinstance(single_item, o.Operand):
                                single_parameter = operand._data.chaoticize()
                                single_item << od.Pipe( single_parameter )

                    case _: # operand is a Pipe
                        for single_item in self.items_unmasked():
                            if isinstance (single_item, o.Operand):
                                if isinstance(operand, o.Operand):
                                    single_item << operand.copy()   # Avoids the share of a single parameter
                                else:
                                    single_item << operand

            case od.Serialization():
                self.loadSerialization( operand.getSerialization() )
            case list():
                # Remove previous Elements from the Container stack
                self.delete() # deletes all
                # Finally adds the decomposed elements to the Container stack
                self.extend( o.deep_copy(operand) )
            case dict():
                for index, item in operand.items():
                    if isinstance(index, int) and index >= 0 and index < len(self.items_unmasked()):
                        self.items_unmasked()[index] = o.deep_copy(item)
            case ot.Tamer():
                for single_item in self.items_unmasked():
                    if isinstance (single_item, o.Operand):
                        single_parameter = operand.chaoticize()
                        single_item << single_parameter
            case tuple():
                for single_operand in operand:
                    self << single_operand
            case _:
                for single_item in self.items_unmasked():
                    if isinstance(single_item, o.Operand):
                        single_item << operand
        return self


    def __iand__(self, operand: Any) -> Self:
        unmasked_items: list[Any] = self.items_unmasked()
        match operand:
            case Container():
                equal_items: list[Any] = [
                    self_unmasked for self_unmasked in unmasked_items
                    if any(self_unmasked == other_unmasked for other_unmasked in operand.items_unmasked())
                ]
                self.delete(unmasked_items).extend(equal_items)
            case ot.Tamer():
                chosen_items: list[Any] = []
                for single_item in unmasked_items:
                    if single_item == operand.chaoticize():
                        chosen_items.append(single_item)
                self.delete(unmasked_items).extend(chosen_items)
            case tuple():
                for single_item in operand:
                    self &= single_item
            case _:
                equal_items: list[Any] = []
                for single_item in unmasked_items:
                    if single_item == operand:
                        equal_items.append(single_item)
                self.delete(unmasked_items).extend(equal_items)
        return self


    def __ior__(self, operand: Any) -> Self:
        unmasked_items: list[Any] = self.items_unmasked()
        match operand:
            case Container():
                self.extend(o.deep_copy(operand.items_unmasked()))
            case ot.Tamer():
                chosen_items: list[Any] = []
                for single_item in unmasked_items:
                    if single_item == operand.chaoticize():
                        chosen_items.append(single_item)
                self.extend(o.deep_copy(chosen_items))
            case tuple():
                for single_item in operand:
                    self |= single_item
            case _:
                equal_items: list[Any] = []
                for single_item in unmasked_items:
                    if single_item == operand:
                        equal_items.append(single_item)
                self.extend(o.deep_copy(equal_items))
        return self


    def __ixor__(self, operand: Any) -> Self:
        unmasked_items: list[Any] = self.items_unmasked()
        match operand:
            case Container():
                unequal_items: list[Any] = [
                    self_unmasked for self_unmasked in unmasked_items
                    if not any(self_unmasked == other_unmasked for other_unmasked in operand.items_unmasked())
                ]
                unmasked_items.extend([
                    o.deep_copy(other_unmasked) for other_unmasked in operand.items_unmasked()
                    if not any(other_unmasked == self_unmasked for self_unmasked in unmasked_items)
                ])
                self.delete(unmasked_items).extend(unequal_items)
            case ot.Tamer():
                unchosen_items: list[Any] = []
                for single_item in unmasked_items:
                    if single_item != operand.chaoticize():
                        unchosen_items.append(single_item)
                self.delete(unmasked_items).extend(unchosen_items)
            case tuple():
                for single_item in operand:
                    self ^= single_item
            case _:
                unequal_items: list[Any] = []
                for single_item in unmasked_items:
                    if single_item != operand:
                        unequal_items.append(single_item)
                self.delete(unmasked_items).extend(unequal_items)
        return self


    # Pass trough operation as last resort
    def __rrshift__(self, operand: o.T) -> o.T:
        self << operand # Left shifts remaining parameter (Pass Through)
        return operand

    # Avoids the costly copy of Container self doing +=
    def __iadd__(self, operand: any) -> Self:
        match operand:
            case Container():
                return self.extend( o.deep_copy(operand._items) )
            case list():
                return self.extend( o.deep_copy(operand) )
            
            case tuple():
                for single_operand in operand:
                    self += single_operand
            case ot.Tamer():
                for single_item in self.items_unmasked():
                    single_parameter = operand.chaoticize()
                    single_item += single_parameter
            case _:
                for single_item in self.items_unmasked():
                    single_item += operand
        return self

    def __radd__(self, operand: any) -> Self:
        self_copy: Container = self.copy()
        self_copy.insert(o.deep_copy( operand ))
        return self_copy

    def __isub__(self, operand: any) -> Self:
        match operand:
            case Container():
                return self.delete(operand._items)
            case list():
                return self.delete(operand)
            
            case tuple():
                for single_operand in operand:
                    self -= single_operand
            case ot.Tamer():
                for single_item in self.items_unmasked():
                    single_parameter = operand.chaoticize()
                    if single_parameter == ol.Full():
                        self.delete_item(single_item)
                    else:
                        single_item -= single_parameter
            case _:
                for single_item in self.items_unmasked():
                    single_item -= operand
        return self

    # multiply with a scalar
    def __imul__(self, operand: any) -> Self:
        match operand:
            case Container():
                pass
            case int(): # repeat n times the self content if any
                if operand > 1:
                    items_copy: list = [
                        o.deep_copy( data ) for data in self._items
                    ]
                    while operand > 2:
                        new_items: list = [
                            o.deep_copy( data ) for data in items_copy
                        ]
                        self.extend(new_items)  # Propagates upwards in the stack
                        operand -= 1
                    self.extend(items_copy)  # Propagates upwards in the stack
                elif operand == 0:
                    self.delete()
            case ot.Tamer():
                for single_item in self.items_unmasked():
                    single_parameter = operand.chaoticize()
                    single_item *= single_parameter

            case tuple():
                for single_operand in operand:
                    self.__imul__(single_operand)
            case _:
                for single_item in self.items_unmasked():
                    single_item.__imul__(operand)
        return self
    
    def __itruediv__(self, operand: any) -> Self:
        match operand:
            case Container():
                pass
            case ot.Tamer():
                for single_item in self.items_unmasked():
                    single_parameter = operand.chaoticize()
                    single_item /= single_parameter
            case tuple():
                for single_operand in operand:
                    self.__itruediv__(single_operand)
            case _:
                for single_item in self.items_unmasked():
                    single_item.__itruediv__(operand)
        return self

    def __ifloordiv__(self, operand: any) -> Self:
        match operand:
            case Container():
                pass
            case ot.Tamer():
                for single_item in self.items_unmasked():
                    single_parameter = operand.chaoticize()
                    single_item //= single_parameter
            case tuple():
                for single_operand in operand:
                    self.__ifloordiv__(single_operand)
            case _:
                for single_item in self.items_unmasked():
                    single_item.__ifloordiv__(operand)
        return self


    def empty_copy(self, *parameters) -> Self:
        """
        Returns a Container with all the same parameters but the list that is empty.

        Args:
            *parameters: Any given parameter will be operated with `<<` in the sequence given.

        Returns:
            Container: Returns the copy of self but with an empty list of items.
        """
        new_container: Container = self.__class__()
        new_container._initiated = self._initiated
        new_container._index = self._index
        new_container._set = False   # by default a new copy of data unsets the Operand
        # COPY THE SELF OPERANDS RECURSIVELY
        new_container._chained_operand = o.deep_copy(self._chained_operand)
        return new_container << parameters


    # A shallow copy isn't the same as a mask!
    def shallow_copy(self, *parameters) -> Self:
        """
        Returns a Container with all the same parameters copied, but the list that
        is just a reference of the same list of the original container.

        Args:
            *parameters: Any given parameter will be operated with `<<` in the sequence given.

        Returns:
            Container: Returns the copy of self but with a list of the same items of the original one.
        """
        shallow_copy: Container = self.empty_copy(*parameters)
        shallow_copy._items = self._items.copy()
        return shallow_copy
    

    def proxy(self) -> Self:
        """
        Creates and returns a shallow copy of the left side `>>` Container.

        Parameters
        ----------
        Any(None) : The Parameters to be set on the shallow copied `Container`.

        Returns:
            Container: Returns a shallow copy of the left side `>>` operand.
        """
        return self.shallow_copy()


    def process(self, input: any = None) -> Self:
        return self >> input

    def clear(self, *parameters) -> Self:
        """
        Clears all the given items in the present container and propagates the deletion
        of the same items for the containers above.

        Args:
            *parameters: After deletion, any given parameter will be operated with `<<` in the sequence given.

        Returns:
            Container: Returns an empty self but with all the rest parameters untouched except the ones
            changed by the imputed Args.
        """
        self.delete(self._items, True)
        return super().clear(parameters)
    

    def is_empty(self) -> bool:
        return len(self._items) == 0

    
    def filter(self, *conditions) -> Self:
        """
        A `Filter` works exactly like a `Mask` with the difference of keeping just \
            the matching items and deleting everything else.

        Conditions
        ----------
        Any : Conditions that need to be matched in an `And` alike fashion.

        Returns:
            Container: The same self object with the items processed.
        """
        excluded_item_ids: set = set()
        if conditions:
            # And type of conditions, not meeting any means excluded
            for single_condition in conditions:
                match single_condition:
                    case Container():
                        excluded_item_ids.update(
                            id(single_item) for single_item in self._items
                            if not any(single_item == cond_item for cond_item in single_condition)
                        )
                    case ot.Tamer():
                        for single_item in self._items:
                            chaotic_result = single_condition.chaoticize()
                            if not single_item == chaotic_result:
                                excluded_item_ids.add(id(single_item))
                    case _:
                        excluded_item_ids.update(
                            id(single_item) for single_item in self._items
                            if not single_item == single_condition
                        )
        return self._delete_by_ids(excluded_item_ids)



class Devices(Container):
    """`Container -> Devices`

    Represents a list of Devices to be passed to the clip track, these devices
    aren't supposed to be all connected but just the first one in the list able
    to be so end up being connected.

    Parameters
    ----------
    list([]) : A list of Devices names, str, are intended to be considered Items.
    str : A device name to be added to the beginning of the Devices list.
    int : Returns the len of the list.
    """
    def __lshift__(self, operand: any) -> Self:
        match operand:
            case Devices():
                super().__lshift__(operand)
            case str():
                super().__lshift__([operand])
            case tuple() | list():
                self._items.clear()
                for single_device in operand:
                    self += single_device
            case _:
                pass    # Can only add Device or str
        return self


    def __iadd__(self, operand: any) -> Self:
        match operand:
            case od.Device():
                if isinstance(operand._data, str):
                    self.insert(operand._data) # Places at the beginning
                return self
            case str():
                self.insert(operand) # Places at the beginning
            case tuple() | list():
                for single_device in operand:
                    self += single_device
        return self # Can only add Device or str


    def __isub__(self, operand: any) -> Self:
        match operand:
            case od.Device():
                return self.delete([ operand._data ])
            case str():
                return self.delete([ operand ])
            case tuple() | list():
                for single_device in operand:
                    self -= single_device
        return self # Can only subtract Device or str



class ClockedDevices(Devices):
    """`Container -> Devices -> ClockedDevices`

    Represents a list of Devices passed to the clip `Track`, all these devices are intended
    to be connected as destiny of the generated Clock messages by the JsonMidiPlayer.

    Parameters
    ----------
    list([]) : A list of Devices names, str, are intended to be considered Items.
    str : A device name to be added to the beginning of the Devices list.
    int : Returns the len of the list.
    """
    pass


class TransportDevices(Devices):
    """`Container -> Devices -> TransportDevices`

    These devices will have Transport commands, like `play` and `stop`, sent via CC commands.

    These are the used CC messages per transport action on Channel 1:

        +----+--------------+
        | CC | Action       |
        +-----+-------------+
        | 54 | Play         |
        | 51 | Stop         |
        | 50 | Record       |
        | 52 | Rewind       |
        | 53 | Fast Forward |
        +------+------------+

    Note: In the folder `/support` you can find the Waveform Surface Controller configuration file.

    Parameters
    ----------
    list([]) : A list of Devices names, str, are intended to be considered Items.
    str : A device name to be added to the beginning of the Devices list.
    int : Returns the len of the list.
    """
    pass



class MMCDevices(Devices):
    """`Container -> Devices -> MMCDevices`

    Represents a list of Devices passed to the clip `Track`, all these devices are intended
    to be connected as transport control like play, stop and rewind.

    Parameters
    ----------
    list([]) : A list of Devices names, str, are intended to be considered Items.
    str : A device name to be added to the beginning of the Devices list.
    int : Returns the len of the list.
    """
    pass


class MTCDevices(Devices):
    """`Container -> Devices -> MTCDevices`

    Represents a list of Devices passed to the clip `Track`, all these devices are intended
    to be connected as destiny of the generated MTC (MIDI time code) messages by the JsonMidiPlayer.

    Parameters
    ----------
    list([]) : A list of Devices names, str, are intended to be considered Items.
    str : A device name to be added to the beginning of the Devices list.
    int : Returns the len of the list.
    """
    pass


class Tempos(Container):
    """`Container -> Tempos`

    Represents a list of `Tempo` in order to be automated and not a constant one.

    Parameters
    ----------
    list([Tempo()]) : A list of a single tempo is the default.
    """
    def __init__(self, *parameters):
        super().__init__([ou.Tempo()], *parameters)


#####################################################################################################
###########################################  COMPOSITION  ###########################################
#####################################################################################################



class Composition(Container):
    """`Container -> Composition`

    A Composition is no more than the immediate super class of `Clip`, `Section` and `Part`.

    Parameters
    ----------
    list([]) : A list of Items accordingly to the accepted type by the sub class.
    int : Returns the len of the list.
    """
    def __init__(self, *operands):
        self._name: str = "Unnamed"
        super().__init__(*operands)


    def _get_time_signature(self) -> Union[None, 'og.TimeSignature']:
        return None # Only a Clip has a TimeSignature

    def _set_time_signature(self, time_signature: 'og.TimeSignature', pipe_it: bool = False) -> Self:
        return self


    # UNMASKED METHODS

    def elements(self) -> list['oe.Element']:
        return []

    def elements_unmasked(self) -> list['oe.Element']:
        return []


    def net_start_unmasked(self) -> 'ra.Position':
        """
        Gets the starting position of all its Elements.
        This is the same as the minimum Position of all `Element` positions.

        Returns:
            Position: The minimum Position of all Elements.
        """
        first_element_unmasked: oe.Element = self._first_element_unmasked()
        if first_element_unmasked is not None:
            return first_element_unmasked % ra.Position()
        return None


    def net_finish_unmasked(self) -> 'ra.Position':
        """
        Processes each element Position plus Length and returns the finish position
        as the maximum of all of them.

        Returns:
            Position: The maximum of Position + Length of all Elements.
        """
        return None


    def net_length_unmasked(self) -> 'ra.Length':
        """
        Returns the rounded `Length` to `Measures` that goes from start to position of the last `Element`.

        Returns:
            Length: Equal to last `Element` position converted to `Length` and rounded by `Measures`.
        """
        net_start_unmasked = self.net_start_unmasked()
        net_finish_unmasked = self.net_finish_unmasked()
        if not (net_start_unmasked is None or net_finish_unmasked is None):
            return ra.Length(net_finish_unmasked - net_start_unmasked)
        return ra.Length(self, 0)
        

    def _first_element(self) -> 'oe.Element':
        """
        Gets the first Element accordingly to it's Position on the TimeSignature.

        Args:
            None

        Returns:
            Element: The first Element of all Elements.
        """
        return None


    def _last_element(self) -> 'oe.Element':
        """
        Gets the last Element accordingly to it's Position on the TimeSignature.

        Args:
            None

        Returns:
            Element: The last Element of all Elements.
        """
        return None


    def _last_position(self) -> 'ra.Position':
        """
        Gets the last Element position.

        Args:
            None

        Returns:
            Position: The Position fo the last Element.
        """
        last_element: oe.Element = self._last_element()
        if last_element is not None:
            return last_element % ra.Position()
        return None


    def _last_position_unmasked(self) -> 'ra.Position':
        last_element: oe.Element = self._last_element_unmasked()
        if last_element is not None:
            return last_element % ra.Position()
        return None


    def net_length_unmasked(self) -> 'ra.Length':
        """
        Returns the rounded `Length` to `Measures` that goes from start to position of the last `Element`.

        Returns:
            Length: Equal to last `Element` position converted to `Length` and rounded by `Measures`.
        """
        elements_unmasked = self.elements_unmasked()
        if elements_unmasked:
            return ra.Length(self.net_finish_unmasked() - self.net_start_unmasked())
        return ra.Length(self, 0)


    def net_duration_unmasked(self) -> 'ra.Duration':
        """
        Returns the `Duration` that goes from `start` to the `finish` of all elements.

        Returns:
            Duration: Equal to `Clip.finish() - Clip.start()` converted to `Duration`.
        """
        return ra.Duration(self.net_length_unmasked())
    
    
    def checksum(self) -> int:
        return 0


    def composition_filename(self) -> str:
        # Process title separately (replace whitespace with underscores)
        title: str = self % str()
        processed_title = str(title).replace(" ", "_").replace("\t", "_").replace("\n", "_").replace("__", "_")
        composition_designations: list[str] = [
            processed_title,
            type(self).__name__,
            o.checksum_to_string(self.checksum())
        ]
        # 1. Filter empty strings and convert all parts to lowercase
        filtered_strings = [
            designation.strip().lower() 
            for designation in composition_designations 
            if designation
        ]
        # 2. Join with single underscore (no leading/trailing/double underscores)
        return "_".join(filtered_strings)


    # Ignores the self Length
    def gross_start(self) -> 'ra.Position':
        """
        This is the same as `self % Position()`.

        Args:
            None

        Returns:
            Position: The gross position equivalent to `Position`.
        """
        return self % ra.Position()


    def net_start(self) -> 'ra.Position':
        """
        Gets the starting position of all its Elements.
        This is the same as the minimum Position of all `Element` positions.

        Args:
            None

        Returns:
            Position: The minimum Position of all Elements.
        """
        return None


    def start(self) -> 'ra.Position':
        net_start = self.net_start()
        if net_start is not None:
            return net_start.roundMeasures()
        return None


    # Ignores the self Length
    def gross_finish(self) -> 'ra.Position':
        """
        This is the same as `ra.Position(self % ra.Length())`.

        Args:
            None

        Returns:
            Position: The gross position equivalent to `Length`.
        """
        return ra.Position(self % ra.Length())


    # Ignores the self Length
    def net_finish(self) -> 'ra.Position':
        """
        Processes each element Position plus Length and returns the finish position
        as the maximum of all of them.

        Args:
            None

        Returns:
            Position: The maximum of Position + Length of all Elements.
        """
        return None


    def finish(self) -> 'ra.Position':
        net_finish = self.net_finish()
        if net_finish is not None:
            return ra.Length( net_finish ).roundMeasures() % ra.Position()
        return None


    def stackable_length(self) -> 'ra.Length':
        return ra.Length(self, 0)


    def playable_length(self) -> 'ra.Length':
        return ra.Length(self, 0)


    def gross_length(self) -> 'ra.Length':
        """
        Returns the rounded `Length` to `Measures` that goes from 0 to position of the last `Element`.

        Args:
            None

        Returns:
            Length: Equal to last `Element` position converted to `Length` and rounded by `Measures`.
        """
        return self.length().roundMeasures()


    def length(self) -> 'ra.Length':
        """
        Returns the rounded `Length` to `Measures` that goes from start to position of the last `Element`.

        Args:
            None

        Returns:
            Length: Equal to last `Element` position converted to `Length` and rounded by `Measures`.
        """
        if self._items:
            return ra.Length(self.net_finish() - self.gross_start())
        return ra.Length(self, 0)

    
    def net_length(self) -> 'ra.Length':
        """
        Returns the rounded `Length` to `Measures` that goes from start to position of the last `Element`.

        Args:
            None

        Returns:
            Length: Equal to last `Element` position converted to `Length` and rounded by `Measures`.
        """
        if self._items:
            return ra.Length(self.net_finish() - self.start())
        return ra.Length(self, 0)
    
    
    def gross_duration(self) -> 'ra.Duration':
        """
        Returns the `Duration` that goes from 0 to the `finish` of all elements.

        Args:
            None

        Returns:
            Duration: Equal to `Clip.finish()` converted to `Duration`.
        """
        if self._items:
            return ra.Duration(self.gross_finish() - self.gross_start())
        return ra.Duration(self, 0)

    
    def duration(self) -> 'ra.Duration':
        """
        Returns the `Duration` based on the last finish position of the existing `Element`s.

        Args:
            None

        Returns:
            Duration: Equal to last finish `Element` position converted to `Duration`.
        """
        if self._items:
            return ra.Duration(self.net_finish() - self.gross_start())
        return ra.Duration(self, 0)

            
    def net_duration(self) -> 'ra.Duration':
        """
        Returns the `Duration` that goes from `start` to the `finish` of all elements.

        Returns:
            Duration: Equal to `Clip.finish() - Clip.start()` converted to `Duration`.
        """
        if self._items:
            return ra.Duration(self.net_finish() - self.net_start())
        return ra.Duration(self, 0)


    def all_elements(self) -> list['oe.Element']:
        return []


    def all_elements_duration(self) -> 'ra.Duration':
        elements_duration: ra.Duration = ra.Duration(self)
        all_elements: list[oe.Element] = self.elements()
        for single_element in all_elements:
            elements_duration += single_element % ra.Duration()
        return elements_duration

    
    def all_elements_unmasked_duration(self) -> 'ra.Duration':
        elements_duration: ra.Duration = ra.Duration(self)
        all_unmasked_elements: list[oe.Element] = self.elements_unmasked()
        for single_element in all_unmasked_elements:
            elements_duration += single_element % ra.Duration()
        return elements_duration
    

    def at_position_elements(self, position: 'ra.Position') -> list['oe.Element']:
        return []


    def __mod__(self, operand: o.T) -> o.T:
        match operand:
            case od.Pipe():
                match operand._data:
                    case og.TimeSignature():
                        return self._get_time_signature()
                    case _:
                        return super().__mod__(operand)
            # By definition Clips are always at Position 0
            case ra.Position():
                return operand.copy( ra.Position(self, 0) )
            case ra.Duration():
                return self.duration()
            case ra.Length():
                return self.gross_length()
            case od.CompositionConvertible():
                convertible: ra.Convertible = operand._data
                if isinstance(operand, od.Net):
                    match convertible:
                        case ra.Finish():
                            return self.net_finish()
                        case ra.Position():
                            return self.start()
                        case ra.Duration():
                            return self.net_duration()
                        case ra.Length():
                            return self.net_length()
                        case _:
                            return ol.Null()
                else:
                    return self % convertible
            case od.Name():
                return od.Name(self._name)
            case og.TimeSignature():
                return self._get_time_signature().copy()
            case list():
                if operand: # Non empty list
                    parameters: list = []
                    for single_item in self.items_unmasked():
                        operand_parameter: any = single_item
                        for single_parameter in operand:
                            if isinstance(operand_parameter, o.Operand):
                                operand_parameter %= single_parameter
                        parameters.append( operand_parameter )
                    return parameters
                return super().__mod__(operand)
            case og.PitchTransitions():
                return og.PitchTransitions()
            case ou.Checksum():
                checksum: int = self.checksum()
                return ou.Checksum(checksum)
            case _:
                return super().__mod__(operand)


    def getPlotlist(self, position_beats: Fraction | None = None) -> list[dict]:
        """
        Returns the plotlist for a given Position.

        Args:
            position: The reference Position where the `Composition` starts at.

        Returns:
            list[dict]: A list with multiple Plot configuration dictionaries.
        """
        return []


    def getPlaylist(self, position_beats: Fraction | None = None) -> list[dict]:
        return []


    def getMidilist(self, position_beats: Fraction | None = None) -> list[dict]:
        return []


    def getSerialization(self) -> dict:
        """
        Returns the serialization in a form of a dictionary of `Clip` parameters.

        Args:
            None

        Returns:
            dict: A dictionary with multiple the `Clip` configuration.
        """
        serialization = super().getSerialization()

        serialization["parameters"]["name"]             = self._name
        return serialization

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict) -> Self:
        """
        Sets all `Clip` parameters based on a dictionary input previously generated by `getSerialization`.

        Args:
            serialization: A dictionary with all the `Clip` parameters.

        Returns:
            Clip: The self Clip object with the respective set parameters.
        """
        if isinstance(serialization, dict) and ("class" in serialization and serialization["class"] == self.__class__.__name__ and "parameters" in serialization and
            "name" in serialization["parameters"]):

            super().loadSerialization(serialization)
            self._name              = serialization["parameters"]["name"]
        return self


    def empty_copy(self, *parameters) -> Self:
        """
        Returns a Composition with all the same parameters but the list that is empty.

        Args:
            *parameters: Any given parameter will be operated with `<<` in the sequence given.

        Returns:
            Composition: Returns the copy of self but with an empty list of items.
        """
        new_composition: Composition    = super().empty_copy()
        new_composition._name           = self._name
        return new_composition << parameters


    def __lshift__(self, operand: any) -> Self:
        match operand:
            case Composition():
                super().__lshift__(operand)
                self._name = operand._name

            case od.Pipe():
                match operand._data:
                    case og.TimeSignature():
                        self._set_time_signature(operand._data, True)

                    case list():
                        for single_operand, single_parameter in zip(self.items_unmasked(), operand._data):
                            single_operand << od.Pipe(single_parameter)

                    case _:                 super().__lshift__(operand)

            case od.Name():
                self._name = operand._data
            case og.TimeSignature():
                self._set_time_signature(operand, False)
            case str():
                field = od._normalize_dsl(operand)
                if field.find("ts_") == 0:
                    timesignature_parameters = field.split("_")
                    if len(timesignature_parameters) > 1:
                        top: int = o.string_to_number(timesignature_parameters[1])
                        if len(timesignature_parameters) > 2:
                            bottom: int = o.convert_to_int(timesignature_parameters[2])
                            self << og.TimeSignature(top, bottom)
                        else:
                            self << og.TimeSignature(top)
                else:
                    super().__lshift__(operand)

            case list():
                for single_operand, single_parameter in zip(self.items_unmasked(), operand):
                    single_operand << single_parameter
            case _:
                super().__lshift__(operand)
        return self


    def __ipow__(self, operand: Any) -> Self:
        if isinstance(operand, int):
            return self.__imul__(operand)
        return super().__ipow__(operand)



#####################################################################################################
##############################################  CLIP  ###############################################
#####################################################################################################


TypeClip = TypeVar('TypeClip', bound='Clip')    # TypeClip represents any subclass of Operand


class Clip(Composition):  # Just a container of Elements
    """`Container -> Composition -> Clip`

    This type of `Container` aggregates only `Element` items. This is the only class
    that can be Plotted.

    Parameters
    ----------
    DrumKit({}), dict : Allows the setting of a Drum Kit to be associated to Trigger elements
    list([]) : A list of `Element` type items.
    int : Returns the len of the list.
    TimeSignature(settings) : A Time Signature on which `TimeValue` units are based and `Element` items placed.
    Name("Track 1") : Where the track name and respective Devices are set.
    Name("Clip") : Where the track name and respective Devices are set.
    Devices(settings % Devices()) : Where the track name and respective Devices are set.
    Auto(False) : Sets the Auto Stacking on or off.
    None, Length : Returns the length of all combined elements.
    """
    def __init__(self, *operands):
        super().__init__()
        self._time_signature: og.TimeSignature  = og.settings._time_signature.copy()
        self._position_beats: Fraction  = Fraction(0)
        self._devices: list[str]        = og.settings._devices.copy()
        self._track_number: int         = 1 # Only useful to render .midi files
        self._items: list[oe.Element]   = []
        self._drum_kit: dict[str, int]  = {}
        self._plot_iteration: int = 0
        self._plot_axes: list[int] = [0] * 8
        for single_operand in operands:
            self << single_operand


    def _get_time_signature(self) -> 'og.TimeSignature':
        return self._time_signature


    def _set_time_signature(self, time_signature: 'og.TimeSignature', pipe_it: bool = False) -> Self:
        if not pipe_it:
            beats_per_measure_ratio: Fraction \
                = time_signature % ra.BeatsPerMeasure() % Fraction() / self._time_signature._top
            for element in self._items:
                element._position_beats *= beats_per_measure_ratio
                element._duration_beats *= beats_per_measure_ratio
        self._time_signature << time_signature
        return self


    def __getitem__(self, index: Any) -> 'oe.Element':
        match index:
            case of.Frame():
                index._set_inside_clip(self)
                framed_items: list[Any] = index._get_filtered_elements()
                if framed_items:
                    return framed_items[0]  # The first occurrence
            case ra.Convertible():
                elements_unmasked = self.elements_unmasked()
                for single_element in elements_unmasked:
                    if single_element == index:
                        return single_element
            case od.Pipe():
                match index._data:
                    case of.Frame():
                        pipped_frame = index._data
                        pipped_frame._set_inside_clip(self)
                        for single_item in self.elements_unmasked():
                            frame_result = pipped_frame.frame(single_item)
                            if single_item == od.Pipe(frame_result):
                                return single_item
                    case ra.Convertible():
                        elements_unmasked = self.elements_unmasked()
                        for single_element in elements_unmasked:
                            frame_result = index
                            if single_element == od.Pipe(frame_result):
                                return single_element
                    case _:
                        return super().__getitem__(index)
            case _:
                return super().__getitem__(index)

    
    def __setitem__(self, index: Any, value: 'oe.Element') -> Self:
        """
        Read and Write method
        """
        if isinstance(value, oe.Element):
            target_element: oe.Element | ol.Null = self[index]
            # Can't set with an element already in the items list
            if isinstance(target_element, oe.Element) and all(value is not item for item in self._items):
                element = value.copy()  # Decoupling guaranteed
                self._replace(target_element, element)    # Makes sure it propagates
                element._set_owner_clip(self) # Makes sure `value` is owned by the Clip
        return self._sort_items()


    def __next__(self) -> 'oe.Element':
        return super().__next__()


    def _first_element(self) -> 'oe.Element':
        """
        Gets the first Element accordingly to it's Position on the TimeSignature.

        Returns:
            Element: The first Element of all Elements.
        """
        return super().first()


    def _last_element(self) -> 'oe.Element':
        """
        Gets the last Element accordingly to it's Position on the TimeSignature.

        Returns:
            Element: The last Element of all Elements.
        """
        return super().last()


    # UNMASKED METHODS
    
    def _first_element_unmasked(self) -> 'oe.Element':
        """
        Gets the first Element accordingly to it's Position on the TimeSignature.

        Returns:
            Element: The first Element of all Elements.
        """
        elements_unmasked = self.elements_unmasked()
        if elements_unmasked:
            return elements_unmasked[0]
        return None


    def _last_element_unmasked(self) -> 'oe.Element':
        """
        Gets the last Element accordingly to it's Position on the TimeSignature.

        Returns:
            Element: The last Element of all Elements.
        """
        elements_unmasked = self.elements_unmasked()
        if elements_unmasked:
            return elements_unmasked[-1]
        return None


    def is_masked(self) -> bool:
        for single_element in self._items:
            if single_element._masked:
                return True
        return False


    def elements(self) -> list['oe.Element']:
        return self._items


    def elements_unmasked(self) -> list['oe.Element']:
        return [
            single_element for single_element in self._items
            if not single_element._masked
        ]


    def len_unmasked(self) -> int:
        """
        Returns the total number of editable items

        Returns:
            int: Returns the equivalent to the len(self._unmasked_items()).
        """
        return len(self.elements_unmasked())


    def first_unmasked(self) -> Any:
        """
        Gets the first Item accordingly to it's Position on the TimeSignature.

        Returns:
            Item: The first Item of all Items.
        """
        return self._first_element_unmasked()


    def last_unmasked(self) -> Any:
        """
        Gets the last Item accordingly to it's Position on the TimeSignature.

        Returns:
            Item: The last Item of all Items.
        """
        return self._last_element_unmasked()


    def _element_index(self, item: Any) -> int | None:
        """
        Returns the index of a given item by its id or `None` if nonexistent in the unmasked list.
        """
        for index, single_element in enumerate(self.elements_unmasked()):
            if item is single_element:
                return index
        return None


    def _replace(self, old_item: Any = None, new_item: Any = None) -> Self:
        if isinstance(new_item, oe.Element):
            return super()._replace(old_item, new_item)
        return self

        
    def _set_owner_clip(self, owner_clip: 'Clip' = None) -> Self:
        """
        Allows the setting of a distinct `Clip` in the contained Elements for a transition process
        with a shallow `Clip`.
        """
        source_clip: 'Clip' | None = None
        if owner_clip is None:
            for single_element in self._items:
                source_clip = single_element._owner_clip
                single_element._set_owner_clip(self)
        elif isinstance(owner_clip, Clip):
            self._time_signature << owner_clip._time_signature    # Does a parameters copy
            for single_element in self._items:
                source_clip = single_element._owner_clip
                single_element._set_owner_clip(owner_clip)
        if source_clip is not None and source_clip is not self:
            self._drum_kit.update(source_clip._drum_kit)
        return self


    def _test_owner_clip(self) -> bool:
        for single_element in self._items:
            if single_element._owner_clip is not self:
                return False
        return True


    def checksum(self) -> int:
        """16-bit checksum for a `Clip`, combining Element checksums."""
        master: int = 0
        for single_element in self._items:
            master += single_element.checksum()
        return master & 0xFFFF  # 16-bit


    # Ignores the self Length
    def net_start(self) -> 'ra.Position':
        """
        Gets the starting position of all its BASE Elements.
        This is the same as the minimum Position of all `Element` positions.

        Args:
            None

        Returns:
            Position: The minimum Position of all Elements.
        """
        first_element: oe.Element = self._first_element()
        if first_element is not None:
            return first_element % ra.Position(self) + self._position_beats
        return None


    # Ignores the self Length
    def net_finish(self) -> 'ra.Position':
        """
        Processes each element Position plus Length and returns the finish position
        as the maximum of all BASE them.

        Args:
            None

        Returns:
            Position: The maximum of Position + Length of all Elements.
        """
        if self._items:
            finish_beats: Fraction = Fraction(0)
            for item in self._items:
                if isinstance(item, oe.Element):
                    single_element: oe.Element = item
                    element_finish: Fraction = \
                        single_element._position_beats + single_element._duration_beats
                    if element_finish > finish_beats:
                        finish_beats = element_finish
            return ra.Position(self, finish_beats) + self._position_beats
        return None


    def net_finish_unmasked(self) -> 'ra.Position':
        """
        Processes each element Position plus Length and returns the finish position
        as the maximum of all of them.

        Returns:
            Position: The maximum of Position + Length of all Elements.
        """
        unmasked_elements: list[oe.Element] = self.elements_unmasked()
        if unmasked_elements:
            finish_beats: Fraction = Fraction(0)
            for single_element in unmasked_elements:
                single_element: oe.Element = single_element
                element_finish: Fraction = \
                    single_element._position_beats + single_element._duration_beats
                if element_finish > finish_beats:
                    finish_beats = element_finish
            return ra.Position(self, finish_beats) + self._position_beats
        return None


    def _last_position_unmasked(self) -> 'ra.Position':
        """
        Gets the last Element position.

        Returns:
            Position: The Position of the last Element.
        """
        last_element: oe.Element = self._last_element_unmasked()
        if last_element is not None:
            return last_element % ra.Position() + self._position_beats
        return None


    def stackable_length(self) -> 'ra.Length':
        if self._items:
            # Last position is the reference of the stackable length
            last_position: ra.Position = self._last_position()
            last_position_length: ra.Length = ra.Length( last_position.roundMeasures() ) + ra.Measure(1)
            # Finish position is considered instead of last position if is on a successive Measure
            finish_length: ra.Length = ra.Length( self.net_finish().roundMeasures() )
            if finish_length > last_position_length:
                return finish_length
            return last_position_length
        return ra.Length(self, 0)


    def playable_length(self) -> 'ra.Length':
        if self._items:
            finish_beats = Fraction(0)
            for single_element in self._items:
                element_finish_beats: Fraction = single_element._position_beats
                if not isinstance(single_element, oe.SingleMessage):
                    element_finish_beats += single_element._duration_beats
                if element_finish_beats > finish_beats and single_element._position_beats >= 0:
                    finish_beats = element_finish_beats
            return ra.Length(self, finish_beats).roundMeasures()
        return ra.Length(self, 0)


    def all_elements(self) -> list['oe.Element']:
        return self._items


    def at_position_elements(self, position: 'ra.Position') -> list['oe.Element']:
        position_beats: Fraction = position._rational
        return [
            single_element for single_element in self.all_elements()
            if single_element._position_beats <= position_beats < single_element._position_beats + single_element._duration_beats
        ] 


    def __eq__(self, other: any) -> bool:
        match other:
            case of.Frame():
                other._set_inside_clip(self)
                for single_element in self.elements_unmasked():
                    other_frame = other.frame(single_element)
                    if not single_element == other_frame:
                        return False
                return True
            case _:
                return super().__eq__(other)


    def __lt__(self, other: any) -> bool:
        match other:
            case of.Frame():
                other._set_inside_clip(self)
                for single_element in self.elements_unmasked():
                    other_item = other.frame(single_element)
                    if not single_element < other_item:
                        return False
                return True
            case _:
                return super().__lt__(other)


    def __gt__(self, other: any) -> bool:
        match other:
            case of.Frame():
                other._set_inside_clip(self)
                for single_element in self.elements_unmasked():
                    other_item = other.frame(single_element)
                    if not single_element > other_item:
                        return False
                return True
            case _:
                return super().__gt__(other)


    def __mod__(self, operand: o.T) -> o.T:
        """
        The % symbol is used to extract a Parameter, because a Container has
        only one type of Parameters it should be used in conjugation with list()
        to extract the Parameter list.

        Examples
        --------
        >>> clip = Track(Note("A"), Note("B"))
        >>> clip % list() >> Print()
        [<operand_element.Note object at 0x0000017B5F3FF6D0>, <operand_element.Note object at 0x0000017B5D3B36D0>]
        """
        match operand:
            case od.Pipe():
                match operand._data:
                    case ou.TrackNumber():
                        return operand._data << self._track_number
                    case _:
                        return super().__mod__(operand)
            case of.Frame():    # Works as a Selector, returns the Self container copy but with the Frame applied
                return self.__and__(operand)
            case ra.Position():
                return operand.copy(self, self._position_beats)
            case ou.TrackNumber():
                return ou.TrackNumber(self._track_number)
            case Devices():
                return Devices(self._devices)
            case ou.Iteration():
                return ou.Iteration(self._plot_iteration)
            case od.Axes():
                return od.Axes(self._plot_axes)
            case Section():
                new_section = Section(self._time_signature)
                new_section += self   # Implicit copy
                return new_section
            case Part():
                new_part = Part(self._time_signature)
                new_part += self
                return new_part
            case og.PitchTransitions():
                pitch_transitions = og.PitchTransitions()
                for i, single_element in enumerate(self._items):
                    if i > 0:
                        left_components: list[oe.Element] = self._items[i - 1].get_element_components()
                        right_components: list[oe.Element] = single_element.get_element_components()
                        for left, right in zip(left_components, right_components):
                            if isinstance(left, oe.Note) and isinstance(right, oe.Note):
                                left_pitch: int = left._pitch.get_absolute_pitch()
                                right_pitch: int = right._pitch.get_absolute_pitch()
                                delta_pitch: int = abs(right_pitch - left_pitch)
                                pitch_transitions._sum += delta_pitch
                                pitch_transitions._max = max(pitch_transitions._max, delta_pitch)
                            elif isinstance(left, oe.Trigger) and isinstance(right, oe.Trigger):
                                left_sample_id: int = left.get_sample_id()
                                right_sample_id: int = right.get_sample_id()
                                delta_sample: int = abs(right_sample_id - left_sample_id)
                                pitch_transitions._sum += delta_sample
                                pitch_transitions._max = max(pitch_transitions._max, delta_sample)
                return pitch_transitions
            case _:
                return super().__mod__(operand)


    def __imod__(self, operand: any) -> Self:
        new_clip = super().__imod__(operand)
        return new_clip._set_owner_clip()


    @staticmethod
    def _get_left_note_index(notes: list['oe.Note'], extended_durations: list[Fraction], tied_note: 'oe.Note') -> int:
        right_start: Fraction = tied_note._position_beats
        right_pitch: int = tied_note._pitch.get_absolute_pitch()
        for index, single_note in enumerate(notes):
            if extended_durations[index] >= 0:
                left_end: Fraction = single_note._position_beats + single_note._duration_beats + extended_durations[index]
                if left_end == right_start:
                    left_pitch: int = single_note._pitch.get_absolute_pitch()
                    if left_pitch == right_pitch:
                        return index
        return -1


    @staticmethod
    def _get_left_trigger_index(triggers: list['oe.Trigger'], extended_durations: list[Fraction], tied_trigger: 'oe.Trigger') -> int:
        right_start: Fraction = tied_trigger._position_beats
        right_sample_id: int = tied_trigger.get_sample_id()
        for index, single_trigger in enumerate(triggers):
            if extended_durations[index] >= 0:
                left_end: Fraction = single_trigger._position_beats + single_trigger._duration_beats + extended_durations[index]
                if left_end == right_start:
                    left_sample_id: int = single_trigger._pitch.get_sample_id()
                    if left_sample_id == right_sample_id:
                        return index
        return -1


    def get_element_components(self) -> list['oe.Element']:
        """Returns the elements directly, NO decoupling guaranteed (no copy)"""
        component_elements: list[oe.Element] = []
        component_notes: list[oe.Note] = []
        component_triggers: list[oe.Trigger] = []
        for clip_element in self._items:
            element_components = clip_element.get_element_components()
            for element_element in element_components:
                if isinstance(element_element, oe.Note):
                    component_notes.append(element_element)
                elif isinstance(element_element, oe.Trigger):
                    component_triggers.append(element_element)
                else:
                    component_elements.append(element_element)
        # Note pre-processing
        note_extended_durations: list[Fraction] = [Fraction(0)] * len(component_notes)
        for index, clip_note in enumerate(component_notes):
            if clip_note._tied: # For tied notes processing
                note_tied_index: int = Clip._get_left_note_index(component_notes, note_extended_durations, clip_note)
                if note_tied_index >= 0:
                    note_extended_durations[note_tied_index] += clip_note._duration_beats
                    note_extended_durations[index] = Fraction(-1)   # Negative extended duration, means to be excluded
        for single_note, extended_duration in zip(component_notes, note_extended_durations):
            if extended_duration == 0:    # Typical scenario comes first (optimization)
                component_elements.append(single_note)  # Note as is, no extension, untouched
            elif extended_duration > 0:
                copied_note = single_note.copy()    # Needs to be decoupled
                copied_note._duration_beats += extended_duration
                component_elements.append(copied_note)
        # Trigger pre-processing
        trigger_extended_durations: list[Fraction] = [Fraction(0)] * len(component_triggers)
        for index, clip_trigger in enumerate(component_triggers):
            if clip_trigger._tied: # For tied triggers processing
                trigger_tied_index: int = Clip._get_left_trigger_index(component_triggers, trigger_extended_durations, clip_trigger)
                if trigger_tied_index >= 0:
                    trigger_extended_durations[trigger_tied_index] += clip_trigger._duration_beats
                    trigger_extended_durations[index] = Fraction(-1)   # Negative extended duration, means to be excluded
        for single_trigger, extended_duration in zip(component_triggers, trigger_extended_durations):
            if extended_duration == 0:    # Typical scenario comes first (optimization)
                component_elements.append(single_trigger)  # Trigger as is, no extension, untouched
            elif extended_duration > 0:
                copied_note = single_trigger.copy()    # Needs to be decoupled
                copied_note._duration_beats += extended_duration
                component_elements.append(copied_note)
        return sorted(component_elements)


    if TYPE_CHECKING:
        from operand_metrics import Vector

    def getVectorslist(self) -> list['Vector']:
        from . import operand_metrics as om
        vectors_list: list[om.Vector] = []
        for single_element in self._items:
            vectors_list.append(single_element % om.Vector())
        return vectors_list


    def getPlotlist(self, position_beats: Fraction = None) -> list[dict]:
        """
        Returns the plotlist for a given Position.

        Args:
            position: The reference Position where the `Clip` starts at.

        Returns:
            list[dict]: A list with multiple Plot configuration dictionaries.
        """
        if not isinstance(position_beats, Fraction):
            position_beats = Fraction(0, 1)
        else:
            position_beats += self._position_beats

        self_plotlist: list[dict] = [
            single_playlist
                for single_element in self._items
                    for single_playlist in single_element.getPlotlist(position_beats)
        ]
        
        # sorted(set) returns the sorted list from set
        # list_none = list(set).sort() doesn't return anything but None !
        self_plotlist.insert(0,
            {
                "tempo": og.settings._tempos
            }
        )
        return self_plotlist


    def getPlaylist(self, position_beats: Fraction = None) -> list[dict]:
        """
        Returns the playlist for a given Position.

        Args:
            position: The reference Position where the Clip starts at.

        Returns:
            list[dict]: A list with multiple Play configuration dictionaries.
        """
        self_playlist: list[dict] = [
            {"devices": self._devices}
        ]
        if not isinstance(position_beats, Fraction):
            position_beats = Fraction(0, 1)
        else:
            position_beats += self._position_beats

        component_elements = self.get_element_components()
        for single_element in component_elements:
            self_playlist.extend(
                single_element.getPlaylist(position_beats, False)
            )
        return self_playlist


    def getMidilist(self, position_beats: Fraction = None) -> list[dict]:
        """
        Returns the midilist for a given Position.

        Args:
            position: The reference Position where the Clip starts at.

        Returns:
            list[dict]: A list with multiple Midi file configuration dictionaries.
        """
        if not isinstance(position_beats, Fraction):
            position_beats = Fraction(0, 1)
        else:
            position_beats += self._position_beats

        self_midilist: list[dict] = []
        component_elements = self.get_element_components()
        for single_element in component_elements:
            self_midilist.extend(
                single_element.getMidilist(position_beats)
            )
        return self_midilist


    def getSerialization(self) -> dict:
        """
        Returns the serialization in a form of a dictionary of `Clip` parameters.

        Args:
            None

        Returns:
            dict: A dictionary with multiple the `Clip` configuration.
        """
        serialization = super().getSerialization()

        if self._time_signature._top != 4 or self._time_signature._bottom != 4:
            serialization["parameters"]["time_signature"]   = o.serialize(self._time_signature)
        serialization["parameters"]["track_number"] = self._track_number
        # Useful for json interpretation and bottom placement
        serialization["parameters"]["elements"] = serialization["parameters"].pop("items")
        return serialization

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict) -> Self:
        """
        Sets all `Clip` parameters based on a dictionary input previously generated by `getSerialization`.

        Args:
            serialization: A dictionary with all the `Clip` parameters.

        Returns:
            Clip: The self Clip object with the respective set parameters.
        """
        if "elements" in serialization["parameters"]:
            serialization["parameters"]['items'] = serialization["parameters"].pop('elements')
            if isinstance(serialization, dict) and ("class" in serialization and serialization["class"] == self.__class__.__name__ and "parameters" in serialization and
                "track_number" in serialization["parameters"]):

                super().loadSerialization(serialization)
                if "time_signature" in serialization["parameters"]:
                    self._time_signature << o.deserialize(serialization["parameters"]["time_signature"])
                else:
                    self._time_signature << og.TimeSignature()
                self._track_number  = serialization["parameters"]["track_number"]
                self._set_owner_clip()
        return self


    def empty_copy(self, *parameters) -> Self:
        """
        Returns a Clip with all the same parameters but the list that is empty.

        Args:
            *parameters: Any given parameter will be operated with `<<` in the sequence given.

        Returns:
            Clip: Returns the copy of self but with an empty list of items.
        """
        new_clip: Clip          = super().empty_copy()
        new_clip._time_signature << self._time_signature
        new_clip._track_number  = self._track_number
        new_clip._devices       = self._devices.copy()
        new_clip._drum_kit      = o.deep_copy(self._drum_kit)
        return new_clip << parameters


    def __lshift__(self, operand: any) -> Self:
        from . import operand_action as oa
        from . import operand_transformation as tr
        match operand:
            case Clip():
                if operand is not self: # Optimization
                    super().__lshift__(operand)
                    self._time_signature    << operand._time_signature
                    self._position_beats    = operand._position_beats
                    self._track_number      = operand._track_number
                    self._drum_kit          = o.deep_copy(operand._drum_kit)
                    self._plot_iteration    = operand._plot_iteration
                    self._plot_axes         = operand._plot_axes.copy()
                    self._set_owner_clip()

            case od.Pipe():
                match operand._data:
                    case ou.TrackNumber():
                        self._track_number = operand._data._unit
                    case og.DrumKit():
                        self._drum_kit = operand._data._drum_kit
                    case dict():
                        self._drum_kit = operand._data

                    case list():
                        if operand._data == [] or all(isinstance(item, oe.Element) for item in operand._data):
                            # Doesn't set the owner_clip
                            self._items = operand._data
                        else:
                            super().__lshift__(operand)

                    case of.Frame():
                        operand._data._set_inside_clip(self)
                        framed_elements = operand._data._get_filtered_elements()
                        for single_item in framed_elements:
                            framed_parameter = operand._data.frame(single_item)
                            single_item << od.Pipe( framed_parameter )
                    case _:
                        super().__lshift__(operand)

            case oe.Element():  # Element wapping (wrap)
                for single_element in self.elements_unmasked():
                    self._replace(single_element, operand.copy()._set_owner_clip(self) << single_element)

            case of.Frame():
                frame: of.Frame = operand
                frame._set_inside_clip(self)
                framed_elements = frame._get_filtered_elements()
                non_input_filter_operand = frame.get_non_input_filter()
                match non_input_filter_operand:
                    case oa.Action():
                        # `act` always returns self
                        return non_input_filter_operand.act(self, framed_elements)  # Sorting already included
                    case tr.Transformation():   # Tricky buy still possible
                        # Start by removing the framed elements from the current Clip
                        self.delete(framed_elements, True)
                        # Create a new clone Clip with those same elements
                        framed_clip = self.empty_copy()
                        framed_clip._items = framed_elements
                        framed_clip._set_owner_clip()
                        non_input_filter_operand.transform(framed_clip) # Sorting already included
                        # Finally, add the transformed elements
                        self.extend(framed_clip._items)._set_owner_clip()
                    case oe.Element():
                        for single_framed in framed_elements:
                            self._replace(single_framed, non_input_filter_operand.copy()._set_owner_clip(self) << single_framed)
                    case list():
                        if non_input_filter_operand == [] or all(isinstance(item, oe.Element) for item in non_input_filter_operand):
                            # Replace framed elements with the new ones
                            self.delete(framed_elements, True)
                            elements_copy = o.deep_copy(non_input_filter_operand)
                            self.extend(elements_copy)._set_owner_clip()
                        else:
                            for single_element, single_parameter in zip(framed_elements, non_input_filter_operand):
                                single_element << single_parameter
                    case Clip():
                        clip_list = non_input_filter_operand.elements_unmasked()
                        self << frame.set_non_frame(clip_list)
                    case tuple():   # Many at once, for filtering frames only
                        for single_operand in non_input_filter_operand:
                            # Replace the Operand on the frame
                            self << frame.set_non_frame(single_operand)
                    case of.Frame():
                        for single_item in framed_elements:
                            framed_parameter = non_input_filter_operand.frame(single_item)
                            single_item << framed_parameter
                    case _:
                        for single_item in framed_elements:
                            single_item << non_input_filter_operand
                framed_elements = None

            case ra.Position():
                self._position_beats = operand._rational
            
            case oa.Action():
                operand.act(self, self.elements_unmasked())  # Sorting already included
                return self # Makes sure self is returned
            case tr.Transformation():
                operand.transform(self)  # Sorting already included
                return self # Makes sure self is returned

            case str():
                # "," and ":" is what defines a Token of multiple elements (Clip)
                if ":" in operand and "," in operand:
                    self.__lshift__(od.Line(operand))
                else:
                    super().__lshift__(operand)

            case od.Line(): # Place to set Line processing
                # get_elements_from_line already sets self has owner clip
                line_elements: list[oe.Element] = oe.get_elements_from_line(operand, self)
                self._items = line_elements

            case ou.TrackNumber():
                self._track_number = operand._unit
            case Devices():
                self._devices = operand._items.copy()
            case od.Device():
                self._devices = [operand._data]
            case og.DrumKit():
                self._drum_kit = operand % dict()
            case dict():
                self._drum_kit = o.deep_copy(operand)
                
            case od.Select():
                self.select(operand._data)
            case od.Mask():
                self.mask(operand._data)
            case od.Unmask():
                self.unmask()
            case list():
                if operand == [] or all(isinstance(item, oe.Element) for item in operand):
                    self._items = o.deep_copy(operand)
                    self._set_owner_clip()
                else:
                    super().__lshift__(operand)
            case dict():
                if all(isinstance(item, oe.Element) for item in operand.values()):
                    for index, item in operand.items():
                        if isinstance(index, int) and index >= 0 and index < len(self.elements_unmasked()):
                            self.elements_unmasked()[index] = item.copy()
                else:   # Not for me
                    for item in self.elements_unmasked():
                        item << operand
            case Composition():
                self._time_signature << operand._time_signature

            case _:
                super().__lshift__(operand)
        return self._sort_items()


    def __iand__(self, operand: Any) -> Self:
        match operand:
            case of.Frame():
                unmasked_items: list[Any] = self.items_unmasked()
                operand._set_inside_clip(self)
                filtered_elements = operand._get_filtered_elements()
                self.delete(unmasked_items).extend(filtered_elements)
            case _:
                super().__iand__(operand)
        return self._sort_items()


    def __ior__(self, operand: Any) -> Self:
        match operand:
            case of.Frame():
                operand._set_inside_clip(self)
                filtered_elements = operand._get_filtered_elements()
                self.extend(o.deep_copy(filtered_elements))
            case _:
                super().__ior__(operand)._set_owner_clip()
        return self._sort_items()


    def __ixor__(self, operand: Any) -> Self:
        match operand:
            case of.Frame():
                unmasked_items: list[Any] = self.items_unmasked()
                operand._set_inside_clip(self)
                filtered_elements = operand._get_filtered_elements()
                excluded_elements = [
                    single_unmasked for single_unmasked in unmasked_items
                    if not any(single_unmasked is single_filtered for single_filtered in filtered_elements)
                ]
                self.delete(unmasked_items).extend(excluded_elements)
            case _:
                super().__ixor__(operand)._set_owner_clip()
        return self._sort_items()


    # Avoids the costly copy of Track self doing +=
    def __iadd__(self, operand: any) -> Self:
        match operand:
            case Clip():
                operand_copy: Clip = operand.copy()._set_owner_clip(self)
                # Clip preserves the entirety of the operand Clip as is, unmasked
                self._items.extend(operand_copy._items)

            case oe.Element():
                new_element: oe.Element = operand.copy()._set_owner_clip(self)
                return self.append(new_element)._sort_items()  # Shall be sorted!
            
            case of.Frame():
                frame: of.Frame = operand
                non_input_filter_operand = frame.get_non_input_filter()
                match non_input_filter_operand:
                    case oe.Element():
                        existing_elements = self._items.copy()
                        self._items.clear()
                        new_element = non_input_filter_operand.copy()._set_owner_clip(self) << ra.Position(0)
                        loop_steps: int = (ra.Length(self) + ra.Measures(og.settings._loop_measures)) % ra.Steps() % int()
                        for _ in range(loop_steps):
                            self += new_element # starts by adding without any filter
                            new_element += ra.Step(1)
                        # Does the filtering on the new added elements
                        framed_elements = frame._set_inside_clip(self)._get_filtered_elements()
                        self._items.clear()
                        self._items.extend(existing_elements)
                        self._items.extend(framed_elements)
                    case _:
                        operand._set_inside_clip(self)
                        framed_elements = operand._get_filtered_elements()
                        for single_item in framed_elements:
                            single_item += operand.frame(single_item)
                        framed_elements = None
            
            case list():
                if all(isinstance(item, oe.Element) for item in operand):
                    new_elements: list[oe.Element] = [
                        single_element.copy()._set_owner_clip(self)
                        for single_element in operand if isinstance(single_element, oe.Element)
                    ]
                else: # Duplicate and add by index
                    new_elements: list[oe.Element] = [
                        self[index].copy() for index in operand
                    ]
                self.extend(new_elements)

            # Place to add Line processing
            case od.Line():
                line_elements: list[oe.Element] = oe.get_elements_from_line(operand)
                self += Clip().extend(line_elements)._set_owner_clip()

            case og.Locus():    # Inserts a Locus where crossing elements split
                crossing_elements: list[oe.Element] = [
                    single_element for single_element in self._items
                    if single_element.crosses(operand % ra.Position())
                ]
                # Starts by removing the overlapping elements from the clip
                self.delete(crossing_elements, True)
                # Creates new bordering elements
                bordering_elements: list[oe.Element] = []
                split_position_beats = operand % ra.Position() % Fraction()
                for single_element in crossing_elements:
                    element_start_beats = single_element._position_beats
                    element_finish_beats = element_start_beats + single_element._duration_beats
                    left_element = single_element
                    if element_start_beats < split_position_beats:
                        left_element._duration_beats -= element_finish_beats - split_position_beats
                        bordering_elements.append(left_element)
                    if element_finish_beats > split_position_beats:
                        right_element = single_element.copy()
                        right_element._position_beats = split_position_beats
                        right_element._duration_beats = element_finish_beats - split_position_beats
                        bordering_elements.append(right_element)
                self.extend(bordering_elements)
                # Makes sure all elements after split position are offset (Extends the duration)
                for single_element in self._items:
                    if single_element._position_beats >= operand._position_beats:
                        single_element._position_beats += operand._duration_beats

            case _:
                super().__iadd__(operand)
        return self._sort_items()  # Shall be sorted!


    def __isub__(self, operand: any) -> Self:
        match operand:
            case Clip():
                return self.delete(operand.elements_unmasked())
            case oe.Element():
                return self.delete([ operand ])
            case list():
                if all(isinstance(item, oe.Element) for item in operand):
                    return self.delete(operand)
                else: # Remove by index
                    elements_to_delete: list[oe.Element] = [
                        self[index] for index in operand
                    ]
                    return self.delete(elements_to_delete, True)
            
            case of.Frame():
                operand._set_inside_clip(self)
                framed_elements = operand._get_filtered_elements()
                for single_item in framed_elements:
                    single_parameter = operand.frame(single_item)
                    if single_parameter == ol.Full():
                        self.delete_item(single_item)
                    else:
                        single_item -= single_parameter
                framed_elements = None

            case str():
                elements_place: list[int] = o.string_to_list(operand)
                elements_to_delete: list[oe.Element] = []
                for index, placed in enumerate(elements_place):
                    if placed:
                        elements_to_delete.append(self[index])    # Shouldn't be copied
                return self.delete(elements_to_delete, True)
            
            case og.Locus():    # Cuts out the Locus are and trims any overlap
                self //= operand
                # Makes sure all elements after split position are offset
                locus_finish_beats = operand.finish() % Fraction()
                for single_element in self._items:
                    if single_element._position_beats >= locus_finish_beats:
                        single_element._position_beats -= operand._duration_beats

            case _:
                super().__isub__(operand)
        return self._sort_items()  # Shall be sorted!


    def __imul__(self, operand: any) -> Self:
        match operand:
            case Clip():
                operand_copy: Clip = operand.copy()._set_owner_clip(self)   # To be dropped

                start_position: ra.Position = operand_copy.net_start()
                if start_position is not None:

                    stackable_length: ra.Length = self.stackable_length()

                    for single_element in operand_copy._items:
                        single_element._position_beats += stackable_length._rational   # Does a position offset
                    
                    self._items.extend(operand_copy._items)

            case oe.Element():
                if self._items:
                    net_finish = self.net_finish()
                    new_element = operand.copy(net_finish)
                    self += new_element
                else:
                    self += operand

            case int():
                if operand >= 1:
                    single_shallow_copy: Clip = self.shallow_copy()
                    for _ in range(operand - 1):
                        self.__imul__(single_shallow_copy)
                else:
                    self._items.clear()

            case ra.TimeUnit(): # Replicates elements with the TimeUnit offset for each add
                self_repeating: int = operand % int() - 1
                if self_repeating > 0:
                    time_unit_clip = self.empty_copy()
                    position_time_unit = operand.copy(0)
                    for single_element in self._items:
                        if single_element == position_time_unit:
                            time_unit_clip += single_element
                    for _ in range(self_repeating):
                        self *= time_unit_clip

            case list():
                clip_elements: list[oe.Element] = []
                clip_start: ra.Position = ra.Position(self, 0)
                for locus_data in operand:
                    locus: og.Locus = og.Locus(self, locus_data)
                    if isinstance(locus_data, int):
                        locus << ra.Measures(self._get_time_signature(), 1)
                    locus_elements: list[oe.Element] = []
                    for single_element in self._items:
                        if single_element.overlaps(locus):
                            locus_elements.append(single_element.copy())    # decoupling element copy
                    for single_element in locus_elements:   # Elements trimming
                        single_element.trim(locus)
                        single_element -= locus.start() - clip_start   # Places each element
                    clip_elements.extend(locus_elements)
                    clip_start += locus._duration_beats
                self._items = clip_elements

            case of.Frame():
                operand._set_inside_clip(self)
                framed_elements = operand._get_filtered_elements()
                for single_item in framed_elements:
                    single_item *= operand.frame(single_item)
                framed_elements = None

            case str():
                self.__imul__(od.Line(operand))

            # Place to add Line processing
            case od.Line():
                line_elements: list[oe.Element] = oe.get_elements_from_line(operand)
                self *= Clip().extend(line_elements)._set_owner_clip()

            case og.Locus():    # Extract out the Locus are and trims everything else (Shrinks the duration)
                overlapping_elements: list[oe.Element] = [
                    single_element for single_element in self._items
                    if single_element.overlaps(operand)
                ]
                # Starts by removing ALL elements from the clip
                self.delete()
                # Creates new bordering elements
                for single_element in overlapping_elements:
                    single_element.trim(operand)
                self._items = overlapping_elements

            case _:
                super().__imul__(operand)
        return self._sort_items()  # Shall be sorted!


    def __rmul__(self, operand: any) -> Self:
        return self.__mul__(operand)

    
    def __itruediv__(self, operand: any) -> Self:
        match operand:
            case Clip():
                operand_copy: Clip = operand.copy()._set_owner_clip(self)   # To be dropped

                start_position: ra.Position = operand_copy.net_start()
                if start_position is not None:

                    finish_position: ra.Position = self.net_finish()
                    position_offset: ra.Position = finish_position - start_position

                    for single_element in operand_copy._items:
                        single_element._position_beats += position_offset._rational   # Does a position offset
                    
                    self._items.extend(operand_copy._items)

            case oe.Element():  # Equivalent to * when it comes to an Element
                self.__imul__(operand)

            case int():
                if operand > 1:
                    single_shallow_copy: Clip = self.shallow_copy()
                    for _ in range(operand - 1):
                        self.__itruediv__(single_shallow_copy)
                elif operand == 0:
                    self.delete()

            case of.Frame():
                operand._set_inside_clip(self)
                framed_elements = operand._get_filtered_elements()
                for single_item in framed_elements:
                    single_item /= operand.frame(single_item)
                framed_elements = None

            case ra.TimeUnit(): # Replicates elements with the TimeUnit offset for each add
                self_repeating: int = operand % int() - 1
                if self_repeating > 0:
                    time_unit_clip = self.empty_copy()
                    position_time_unit = operand.copy(0)
                    for single_element in self._items:
                        if single_element == position_time_unit:
                            time_unit_clip += single_element
                    position_time_unit += 1 # For length amount
                    offset_beats: Fraction = position_time_unit % ra.Beats() % Fraction()
                    for _ in range(self_repeating):
                        time_unit_clip += ra.Position(offset_beats) # Fraction is direct, no conversion
                        self += time_unit_clip

            case og.Locus():    # Extract out the Locus are and trims everything else
                self *= operand
                # Makes sure all elements after cropping are placed at the beginning of the clip
                locus_start_beats = operand.start() % Fraction()
                for single_element in self._items:
                    single_element._position_beats -= locus_start_beats

            case _:
                super().__itruediv__(operand)
        return self._sort_items()  # Shall be sorted!


    def __ifloordiv__(self, operand: any) -> Self:
        match operand:
            # Syntactic distinction without a Semantic distinction
            # c1 + c2 * c3 vs c1 // c2 * c3
            case Clip() | oe.Element():    # High precedence alias to +
                return self.__iadd__(operand)

            case int():
                if operand > 1:
                    for single_element in self.elements_unmasked():
                        single_element //= operand
                elif operand == 0:   # Merge all kinked elements, no splits
                    remaining_elements: list[oe.Element] = self.elements_unmasked()
                    while remaining_elements:
                        pitch_elements: list[oe.Element] = [ remaining_elements[0] ]
                        # Aggregate by Pitch
                        for i, single_element in enumerate(remaining_elements):
                            if i > 0:
                                if single_element % og.Pitch() == pitch_elements[0] % og.Pitch():
                                    pitch_elements.append(single_element)
                        # Remove splits
                        if len(pitch_elements) > 1:
                            root_element_i: int = 0
                            for i, single_element in enumerate(pitch_elements):
                                if i > 0:
                                    if single_element.start() == pitch_elements[root_element_i].finish():
                                        pitch_elements[root_element_i]._duration_beats += single_element._duration_beats
                                        self.delete_item(single_element, True)
                                    else:
                                        root_element_i = i
                        # Reset Remaining Elements list
                        remaining_elements = [
                            remaining_e for remaining_e in remaining_elements
                                if not any(id(remaining_e) == id(pitch_e) for pitch_e in pitch_elements)
                        ]

            case of.Frame():
                frame: of.Frame = operand
                non_input_filter_operand = frame.get_non_input_filter()
                match non_input_filter_operand:
                    case oe.Element():
                        return self.__iadd__(frame)
                    case _:
                        frame._set_inside_clip(self)
                        framed_elements = frame._get_filtered_elements()
                        for single_item in framed_elements:
                            single_item //= frame.frame(single_item)
                        framed_elements = None

            case ra.Duration() | ra.TimeValue() | float():
                new_elements: list[oe.Element] = []
                for first_element in self.elements_unmasked():
                    group_length: Fraction = first_element._duration_beats
                    segment_duration_beats: Fraction = ra.Duration(self, operand)._rational
                    if segment_duration_beats < group_length:
                        group_start: Fraction = first_element._position_beats
                        group_finish: Fraction = group_start + first_element._duration_beats
                        next_split: Fraction = group_start + segment_duration_beats
                        first_element._duration_beats = segment_duration_beats
                        if isinstance(operand, ra.Duration):    # Duration only splits once
                            next_element: oe.Element = first_element.copy()
                            new_elements.append(next_element)
                            next_element._position_beats = next_split  # Just positions the `Element`
                            next_element._duration_beats = group_length - segment_duration_beats
                        else:
                            while group_finish > next_split:
                                next_element: oe.Element = first_element.copy()
                                new_elements.append(next_element)
                                next_element._position_beats = next_split  # Just positions the `Element`
                                next_split += segment_duration_beats
                self.extend(new_elements)
            
            # Divides the Clip `Duration` by the given `Length` amount as denominator
            case ra.Length():
                total_segments: int = operand % int()   # Extracts the original imputed integer
                if total_segments > 1:
                    new_elements: list[oe.Element] = []
                    for first_element in self.elements_unmasked():
                        first_element._duration_beats /= total_segments
                        first_element_duration: Fraction = first_element._duration_beats
                        for next_element_i in range(1, total_segments):
                            next_element: oe.Element = first_element.copy() # already with the right duration
                            next_element._position_beats += first_element_duration * next_element_i
                            new_elements.append(next_element)
                    self.extend(new_elements)
            # Divides the `Duration` by sections with the given `TimeValue` (ex.: note value)
            
            case ra.Position() | ra.TimeUnit(): # Single point split if Position
                new_elements: list[oe.Element] = []
                for existent_element in self.elements_unmasked():
                    existent_start: Fraction = existent_element._position_beats
                    operand_position = ra.Position(self._time_signature, existent_start)
                    # It has to be `<<=` because position must be set at the exactly given TimeUnit regardless its position in the Measure !!
                    operand_position <<= operand
                    split_position: Fraction = operand_position._rational
                    if split_position > existent_start: # Can't split the start
                        existent_finish: Fraction = existent_start + existent_element._duration_beats
                        if split_position < existent_finish:    # Can't split the finish
                            left_duration: Fraction = split_position - existent_start
                            right_duration: Fraction = existent_finish - split_position
                            existent_element._duration_beats = left_duration
                            new_element: oe.Element = existent_element.copy()
                            new_elements.append(new_element)
                            new_element._position_beats = split_position
                            new_element._duration_beats = right_duration
                self.extend(new_elements)
                if self._items: # Uses the item Clip instead
                    self._items[0]._owner_clip.extend(new_elements)._sort_items()

            case og.Locus():    # Cuts out the Locus are and trims any overlap
                overlapping_elements: list[oe.Element] = [
                    single_element for single_element in self._items
                    if single_element.overlaps(operand)
                ]
                # Starts by removing the overlapping elements from the clip
                self.delete(overlapping_elements, True)
                # Creates new bordering elements
                bordering_elements: list[oe.Element] = []
                locus_start_beats = operand.start() % Fraction()
                locus_finish_beats = operand.finish() % Fraction()
                for single_element in overlapping_elements:
                    element_start_beats = single_element._position_beats
                    element_finish_beats = element_start_beats + single_element._duration_beats
                    left_element = single_element
                    if element_start_beats < locus_start_beats:
                        left_element._duration_beats -= element_finish_beats - locus_start_beats
                        bordering_elements.append(left_element)
                    if element_finish_beats > locus_finish_beats:
                        right_element = single_element.copy()
                        right_element._position_beats = locus_finish_beats
                        right_element._duration_beats = element_finish_beats - locus_finish_beats
                        bordering_elements.append(right_element)
                self.extend(bordering_elements)

            case _:
                super().__ifloordiv__(operand)
        return self._sort_items()  # Shall be sorted!


    def filter(self, *conditions) -> Self:
        """
        A `Filter` works exactly like a `Mask` with the difference of keeping just \
            the matching items and deleting everything else.

        Conditions
        ----------
        Any : Conditions that need to be matched in an `And` alike fashion.

        Returns:
            Container: The same self object with the items processed.
        """
        excluded_item_ids: set = set()
        if conditions:
            # And type of conditions, not meeting any means excluded
            for single_condition in conditions:
                match single_condition:
                    case of.Frame():
                        single_condition._set_inside_clip(self)
                        for single_item in self._items:
                            if not single_item == single_condition.frame(single_item):
                                excluded_item_ids.add(id(single_item))
                        self._delete_by_ids(excluded_item_ids)
                    case _:
                        super().filter(*conditions)
        return self


    def mask(self, *conditions) -> Self:
        """
        Masks the items that meet the conditions (equal to). No implicit copies.

        Conditions
        ----------
        Any : Conditions that need to be matched in an And fashion.

        Returns:
            Container Mask: A different object with a shallow copy of the original
            `Container` items now selected as a `Mask`.
        """
        if conditions:
            # Makes sure any existing mask is cleared first
            self.unmask()
            new_mask: list[bool] = []   # Decouples the process of getting the mask
            # And type of conditions, not meeting any means excluded
            for single_condition in conditions:
                match single_condition:
                    case Container():
                        for single_element in self._items:
                            if isinstance(single_element, o.Operand):
                                new_mask.append(any(single_element == cond_item for cond_item in single_condition))
                    case of.Frame():
                        single_condition._set_inside_clip(self)
                        for single_element in self._items:
                            if isinstance(single_element, o.Operand):
                                framed_result = single_condition.frame(single_element)
                                new_mask.append(single_element == framed_result)
                    case ot.Tamer():
                        for single_element in self._items:
                            if isinstance(single_element, o.Operand):
                                chaotic_result = single_condition.chaoticize()
                                new_mask.append(single_element == chaotic_result)
                    case od.Pipe():
                        if isinstance(single_condition._data, of.Frame):
                            single_condition._set_inside_container(self)
                            pipped_frame = single_condition._data
                            for single_element in self._items:
                                if isinstance(single_element, o.Operand):
                                    framed_result = pipped_frame.frame(single_element)
                                    new_mask.append(single_element == framed_result)
                        elif isinstance(single_condition._data, ch.Chaos):
                            pipped_frame = single_condition._data
                            for single_element in self._items:
                                if isinstance(single_element, o.Operand):
                                    chaotic_result = pipped_frame.chaoticize()
                                    new_mask.append(single_element == chaotic_result)
                        else:
                            for single_element in self._items:
                                if isinstance(single_element, o.Operand):
                                    new_mask.append(single_element == single_condition)
                    case _:
                        for single_element in self._items:
                            if isinstance(single_element, o.Operand):
                                new_mask.append(single_element == single_condition)
            # Finally apply the mask
            for single_element in self._items:
                single_element._masked = new_mask.pop(0)   # Pops the first bool each time
        return self


    def select(self, *conditions) -> Self:
        """
        Masks the items that do NOT meet the conditions (equal to). No implicit copies.

        Conditions
        ----------
        Any : Conditions that need to be matched in an And fashion.

        Returns:
            Container Mask: A different object with a shallow copy of the original
            `Container` items now selected as a `Mask`.
        """
        self.mask(*conditions)
        for single_element in self._items:
            single_element._masked = not single_element._masked
        return self


    def unmask(self) -> Self:
        for single_element in self._items:
            single_element._masked = False
        return self



#####################################################################################################
############################################  SECTION  ##############################################
#####################################################################################################


class Section(Composition):
    """`Container -> Composition -> Section`

    This type of `Container` aggregates `Clip` items. This type of `Composition` has \
        a `Position` working similarly to `Element` operands.
    A `Section` works similarly like an `Element`, meaning that adding two sections will result \
        in a `Part` as adding two elements result in a `Clip`.

    Parameters
    ----------
    list([]) : A list of `Clip` and `Playlist` type items.
    int : Returns the len of the list.
    Position(0) : It is possible to place a Section on a staff `Position`.
    None, Length : Returns the length of all combined elements.
    """
    def __init__(self, *operands):
        self._position_beats: Fraction  = Fraction(0)   # in Beats
        super().__init__()
        self._items: list[Clip] = []
        # Part sets the TimeSignature, this is just a reference
        self._owner_part: Part  = None
        for single_operand in operands:
            self << single_operand


    def _set_owner_part(self, owner_part: 'Part') -> Self:
        if isinstance(owner_part, Part):
            self._owner_part = owner_part
        return self


    # UNMASKED METHODS

    def elements(self) -> list['oe.Element']:
        elements: list[oe.Element] = []
        for single_clip in self._items:
            elements.extend(single_clip.elements())
        return elements

    def elements_unmasked(self) -> list['oe.Element']:
        elements_unmasked: list[oe.Element] = []
        for single_clip in self._items:
            elements_unmasked.extend(single_clip.elements_unmasked())
        return elements_unmasked


    def __getitem__(self, index: Any) -> 'Clip':
        return super().__getitem__(index)
    
    def __setitem__(self, index: Any, value: 'Clip') -> Self:
        """
        Read and Write method
        """
        if isinstance(value, Clip):
            target_clip: Clip = self[index]
            if isinstance(target_clip, Clip) and value is not target_clip:
                self._replace(target_clip, value)    # Makes sure it propagates
        return self
    

    def __next__(self) -> 'Clip':
        return super().__next__()
    
    def _sort_items(self) -> Self:
        # Clips aren't sortable
        return self


    def _last_element(self) -> 'oe.Element':
        """
        Returns the `Element` with the last `Position` in the given `Section`.

        Args:
            None

        Returns:
            Element: The last `Element` of all elements in each `Clip`.
        """
        last_element: oe.Element = None
        for single_clip in self._items:
            clip_last: oe.Element = single_clip._last_element()
            if clip_last:
                if last_element:
                    # Implicit conversion
                    if clip_last > last_element:
                        last_element = clip_last
                else:
                    last_element = clip_last
        return last_element


    def checksum(self) -> int:
        """16-bit checksum for a `Section`, combining Clip checksums."""
        master: int = 0
        for single_clip in self._items:
            master += single_clip.checksum()
        return master & 0xFFFF  # 16-bit


    def __eq__(self, other: o.Operand) -> bool:
        match other:
            case Section():
                return super().__eq__(other) and self._position_beats == other._position_beats
            case _:
                return super().__eq__(other)


    def __lt__(self, other: 'o.Operand') -> bool:
        match other:
            case Section():
                return self._position_beats < other._position_beats
            case _:
                return self % other < other


    def __gt__(self, other: 'o.Operand') -> bool:
        match other:
            case Section():
                return self._position_beats > other._position_beats
            case _:
                return self % other > other
    

    def net_start(self) -> ra.Position:
        """
        Gets the starting position of all its Clips.
        This is the same as the minimum `Position` of all `Clip` positions.
        This position is Section reference_time_signature based position.

        Args:
            None

        Returns:
            Position: The minimum `Position` of all Clips.
        """
        start_position: ra.Position = None
        for single_clip in self._items:
            clip_start: ra.Position = single_clip.net_start()
            if clip_start is not None:
                if start_position is not None:
                    if clip_start < start_position:
                        start_position = clip_start
                else:
                    start_position = clip_start
        return start_position


    def net_finish(self) -> ra.Position:
        """
        Processes each clip `Position` plus Length and returns the finish position
        as the maximum of all of them. This position is `Section` reference_time_signature based `Position`.

        Args:
            None

        Returns:
            Position: The maximum of `Position` + Length of all Clips.
        """
        finish_position: ra.Position = None
        for single_clip in self._items:
            clip_finish: ra.Position = single_clip.net_finish_unmasked()
            if clip_finish is not None:
                if finish_position is not None:
                    if clip_finish > finish_position:
                        finish_position = clip_finish
                else:
                    finish_position = clip_finish
        return finish_position


    def gross_length(self) -> 'ra.Length':
        """
        Returns the rounded `Length` to `Measures` that goes from start to position of the last `Element`.

        Args:
            None

        Returns:
            Length: Equal to last `Element` position converted to `Length` and rounded by `Measures`.
        """
        length_beats = Fraction(0)
        for single_clip in self._items:
            clip_length_beats = single_clip.length() % Fraction()
            section_length_beats = clip_length_beats + single_clip._position_beats
            if section_length_beats > length_beats:
                length_beats = section_length_beats
        return ra.Length(length_beats)


    def stackable_length(self) -> 'ra.Length':
        self_stackable_length_beats = Fraction(0)
        for single_clip in self._items:
            clip_stackable_length_beats: Fraction = single_clip.stackable_length() % Fraction()
            clip_stackable_length_beats += single_clip._position_beats
            if clip_stackable_length_beats > self_stackable_length_beats:
                self_stackable_length_beats = clip_stackable_length_beats
        return ra.Length(self_stackable_length_beats)


    def playable_length(self) -> 'ra.Length':
        self_playable_length_beats = Fraction(0)
        for single_clip in self._items:
            clip_playable_length_beats: Fraction = single_clip.playable_length() % Fraction()
            clip_playable_length_beats += single_clip._position_beats
            if clip_playable_length_beats > self_playable_length_beats:
                self_playable_length_beats = clip_playable_length_beats
        return ra.Length(self_playable_length_beats)


    def all_elements(self) -> list['oe.Element']:
        elements: list[oe.Element] = []
        for single_clip in self._items:
            elements.extend(single_clip.all_elements())
        return elements


    def at_position_elements(self, position: 'ra.Position') -> list['oe.Element']:
        position_beats: Fraction = position._rational - self._position_beats
        if position_beats < 0:
            return []
        return [
            single_element for single_element in self.all_elements()
            if single_element._position_beats <= position_beats < single_element._position_beats + single_element._duration_beats
        ] 


    def __mod__(self, operand: o.T) -> o.T:
        match operand:
            case od.Pipe():
                match operand._data:
                    case ra.Position():
                        return operand._data << ra.Position(self, self._position_beats)
                    case str():
                        return self._name
                    case _:
                        return super().__mod__(operand)
            case ra.Position() | ra.TimeValue() | ra.TimeUnit():
                return operand.copy( ra.Position(self._get_time_signature(), self._position_beats) )
            case od.Name():
                return operand << self._name
            case str():
                return self._name
            case od.Names():
                all_names: list[str] = []
                for single_clip in self._items:
                    all_names.append(single_clip._name)
                return od.Names(*tuple(all_names))
            case Part():
                return Part(self)
            case og.PitchTransitions():
                pitch_transitions = og.PitchTransitions()
                for single_clip in self._items:
                    pitch_transitions += single_clip % og.PitchTransitions()
                return pitch_transitions
            case _:
                return super().__mod__(operand)


    def getPlotlist(self, from_part: bool = False) -> list[dict]:
        """
        Returns the plotlist for a given Position.

        Returns:
            list[dict]: A list with multiple Plot configuration dictionaries.
        """
        plot_list: list = []
        # AS A SECTION THE PLAYING IS DONE RIGHT AWAY, WITHOUT ANY CONSIDERATION TO POSITION
        # ONLY WHEN from_part, IS THE Section POSITION SET
        section_position_beats = Fraction(0)
        if from_part:   # Section by itself is played right away, so, no position considered
            section_position_beats = self._position_beats
        for single_clip in self._items:
            clip_plotlist: list[dict] = single_clip.getPlotlist(section_position_beats)
            plot_list.extend( clip_plotlist )
        return plot_list


    def getPlaylist(self, from_part: bool = False) -> list[dict]:
        """
        Returns the playlist for a given Position.

        Args:
            None

        Returns:
            list[dict]: A list with multiple Play configuration dictionaries.
        """
        play_list: list = []
        # AS A SECTION THE PLAYING IS DONE RIGHT AWAY, WITHOUT ANY CONSIDERATION TO POSITION
        # ONLY WHEN from_part, IS THE Section POSITION SET
        section_position_beats = Fraction(0)
        if from_part:   # Section by itself is played right away, so, no position considered
            section_position_beats = self._position_beats
        for single_clip in self._items:
            play_list.extend(single_clip.getPlaylist(section_position_beats))
        return play_list


    def getMidilist(self, from_part: bool = False) -> list[dict]:
        """
        Returns the midilist for a given Position.

        Args:
            None

        Returns:
            list[dict]: A list with multiple Midi file configuration dictionaries.
        """
        midi_list: list = []
        # AS A SECTION THE PLAYING IS DONE RIGHT AWAY, WITHOUT ANY CONSIDERATION TO POSITION
        # ONLY WHEN from_part, IS THE Section POSITION SET
        section_position_beats = Fraction(0)
        if from_part:   # Section by itself is played right away, so, no position considered
            section_position_beats = self._position_beats
        for single_clip in self:
            midi_list.extend(single_clip.getMidilist(section_position_beats))
        return midi_list


    def getSerialization(self) -> dict:
        """
        Returns the serialization in a form of a dictionary of `Section` parameters.

        Args:
            None

        Returns:
            dict: A dictionary with multiple the `Section` configuration.
        """
        serialization = super().getSerialization()

        serialization["parameters"]["position_beats"]   = o.serialize(self._position_beats)
        # Useful for json interpretation and bottom placement
        serialization["parameters"]["clips"] = serialization["parameters"].pop("items")
        return serialization

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict) -> Self:
        """
        Sets all `Section` parameters based on a dictionary input previously generated by `getSerialization`.

        Args:
            serialization: A dictionary with all the `Block` parameters.

        Returns:
            Block: The self Block object with the respective set parameters.
        """
        if "clips" in serialization["parameters"]:
            serialization["parameters"]['items'] = serialization["parameters"].pop('clips')
            if isinstance(serialization, dict) and ("class" in serialization and serialization["class"] == self.__class__.__name__ and "parameters" in serialization and
                "position_beats" in serialization["parameters"]):

                super().loadSerialization(serialization)
                self._position_beats    = o.deserialize(serialization["parameters"]["position_beats"])
        return self


    def __lshift__(self, operand: any) -> Self:
        # A `Block` is Homologous to an Element, and thus, it processes Frames too
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case Section():
                super().__lshift__(operand)
                # No conversion is done, beat values are directly copied (Same for Element)
                self._position_beats    = operand._position_beats
                self._name              = operand._name
                # Because a Block is also defined by the Owner Part, this also needs to be copied!
                if self._owner_part is None:   # << and copy operation doesn't override ownership
                    self._owner_part    = operand._owner_part
                
            case od.Pipe():
                match operand._data:
                    case ra.Position():
                        self._position_beats = operand._data._rational
                    case str():
                        self._name = operand._data
                    case list():
                        if all(isinstance(item, Clip) for item in operand._data):
                            super().__lshift__(operand)
                        else:   # Not for me
                            for item in self._items:
                                item << operand._data
                    case _:
                        super().__lshift__(operand)

            case ra.Position() | ra.TimeValue() | ra.TimeUnit():
                self._position_beats = operand % ra.Position(self) % Fraction()
            case oe.Element():
                for item in self._items:
                    item << operand
            case Clip():
                self._items = [o.deep_copy(operand)]
            case list():
                if all(isinstance(item, Clip) for item in operand):
                    self._items = o.deep_copy(operand)
                else:   # Not for me
                    for item in self._items:
                        item << operand
            case dict():
                if all(isinstance(item, Clip) for item in operand.values()):
                    for index, item in operand.items():
                        if isinstance(index, int) and index >= 0 and index < len(self._items):
                            self._items[index] = item.copy()
                else:   # Not for me
                    for item in self._items:
                        item << operand

            case od.Name():
                self._name = operand % str()
            case str():
                self._name = operand

            case _:
                super().__lshift__(operand)
        return self


    def __iadd__(self, operand: any) -> Union['Part', 'Section']:
        # A `Block` is Homologous to an Element, and thus, it processes Frames too
        # Do `Frame**(Frame,)` to do a Frame of a frame, by wrapping a frame in a tuple
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case Section():
                new_part = Part()
                new_part += self
                new_part += operand
                return new_part
            case Clip():
                self.append(operand.copy())
            case oe.Element():
                self.append(
                    Clip().__iadd__(operand)
                )

            case ra.Position() | ra.TimeValue() | ra.TimeUnit():
                self << self % ra.Position() + operand
            case list():
                self.extend(o.deep_copy(operand))
            case _:
                super().__iadd__(operand)
        return self


    def __isub__(self, operand: any) -> Self:
        # A `Block` is Homologous to an Element, and thus, it processes Frames too
        # Do `Frame**(Frame,)` to do a Frame of a frame, by wrapping a frame in a tuple
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case Clip():
                return self.delete([ operand ])
            case ra.Position() | ra.TimeValue() | ra.TimeUnit():
                self << self % ra.Position() - operand
            case _:
                super().__isub__(operand)
        return self


    def __imul__(self, operand: any) -> Self:
        # A `Block` is Homologous to an Element, and thus, it processes Frames too
        # Do `Frame**(Frame,)` to do a Frame of a frame, by wrapping a frame in a tuple
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case Section():
                new_part = Part([self])   # Works akin to `Element` class
                stackable_length: ra.Length = self.stackable_length()
                if stackable_length is not None:
                    new_part += operand.copy(ra.Position(stackable_length))
                else:
                    new_part += operand
                return new_part
            case Clip():
                stackable_length: ra.Length = self.stackable_length()
                if stackable_length is not None:
                    stack_position: ra.Position = ra.Position(stackable_length)
                    positioned_clip: Clip = operand.copy()
                    positioned_clip._position_beats += stack_position._rational
                    self.append(positioned_clip)    # Implicit copy
                else:
                    self.append(operand.copy())     # Explicit copy
            case oe.Element():
                self.__imul__(Clip([operand]))
            case int():
                new_sections: list[Section] = []
                if operand > 0:
                    stackable_length: ra.Length = self.stackable_length()
                    if stackable_length is not None:
                        next_position: ra.Position = self % ra.Position()
                        for _ in range(operand):
                            self_copy: Section = self.copy(next_position)
                            new_sections.append(self_copy)
                            next_position += stackable_length
                return Part(self._get_time_signature(), od.Pipe(new_sections))._set_owner_part()._sort_items()

            case _:
                super().__imul__(operand)
        return self



#####################################################################################################
##############################################  PART  ###############################################
#####################################################################################################

class Part(Composition):
    """`Container -> Composition -> Part`

    This type of `Container` aggregates only `Section` items. This type
    of `Composition` has a `TimeSignature` working similarly to `Clip` operands, where
    `Clip` contains `Element` items while `Part` contains `Section` ones.

    Parameters
    ----------
    list([]) : A list of `Section` type items.
    int : Returns the len of the list.
    TimeSignature(settings) : It keeps its own Time Signature on which their `Section` items are placed.
    None, Length : Returns the length of all combined elements.
    """
    def __init__(self, *operands):
        super().__init__()
        self._items: list[Section]    = []
        for single_operand in operands:
            self << single_operand

    # UNMASKED METHODS

    def elements(self) -> list['oe.Element']:
        elements: list[oe.Element] = []
        for single_section in self._items:
            for single_clip in single_section:
                elements.extend(single_clip.elements())
        return elements

    def elements_unmasked(self) -> list['oe.Element']:
        elements_unmasked: list[oe.Element] = []
        for single_section in self._items:
            for single_clip in single_section:
                elements_unmasked.extend(single_clip.elements_unmasked())
        return elements_unmasked

    def _last_position_and_element_unmasked(self) -> tuple:
        last_elements_list: list[tuple[ra.Position, Clip]] = []
        for single_section in self._items:
            block_last_element: oe.Element = single_section._last_element_unmasked()
            if block_last_element is not None:
                # NEEDS TO TAKE INTO CONSIDERATION THE PART POSITION TOO
                last_elements_list.append(
                    ( single_section % ra.Position() + block_last_element % ra.Position(), block_last_element )
                )
        # In this case a dictionary works like a list of pairs where [0] is the key
        last_elements_list.sort(key=lambda pair: pair[0])
        if len(last_elements_list) > 0:
            return last_elements_list[-1]
        return None

    def _last_unmasked(self) -> 'oe.Element':
        """
        Returns the `Element` with the last `Position` in the given `Section`.

        Args:
            None

        Returns:
            Element: The last `Element` of all elements in each `Clip`.
        """
        last_position_element: tuple = self._last_position_and_element_unmasked()
        if last_position_element is not None:
            return last_position_element[1]
        return None


    def __getitem__(self, index: Any) -> 'Section':
        return super().__getitem__(index)
    
    def __setitem__(self, index: Any, value: 'Section') -> Self:
        """
        Read and Write method
        """
        if isinstance(value, Section):
            target_section: Section = self[index]
            if isinstance(target_section, Section) and value is not target_section:
                self._replace(target_section, value)    # Makes sure it propagates
                value._set_owner_part(self) # Makes sure `value` is owned by the Part
        return self._sort_items()
    

    def __next__(self) -> 'Section':
        return super().__next__()
    
    def _sort_items(self) -> Self:
        # Blocks aren't sortable
        return self


    def _set_owner_part(self, owner_part: 'Part' = None) -> Self:
        """
        Allows the setting of a distinct `Part` in the contained Elements for a transition process
        with a shallow `Part`.
        """
        if owner_part is None:
            for single_section in self._items:
                single_section._set_owner_part(self)
        elif isinstance(owner_part, Part):
            for single_section in self._items:
                single_section._set_owner_part(owner_part)
        return self


    def _test_owner_part(self) -> bool:
        for single_section in self:
            if single_section._owner_part is not self:
                return False
        return True


    def _last_position_and_element(self) -> tuple:
        last_elements_list: list[tuple[ra.Position, Clip]] = []
        for single_section in self._items:
            block_last_element: oe.Element = single_section._last_element()
            if block_last_element is not None:
                # NEEDS TO TAKE INTO CONSIDERATION THE PART POSITION TOO
                last_elements_list.append(
                    ( single_section % ra.Position() + block_last_element % ra.Position(), block_last_element )
                )
        # In this case a dictionary works like a list of pairs where [0] is the key
        last_elements_list.sort(key=lambda pair: pair[0])
        if len(last_elements_list) > 0:
            return last_elements_list[-1]
        return None

    def _last_element(self) -> 'oe.Element':
        """
        Returns the `Element` with the last `Position` in the given `Section`.

        Args:
            None

        Returns:
            Element: The last `Element` of all elements in each `Clip`.
        """
        last_position_element: tuple = self._last_position_and_element()
        if last_position_element is not None:
            return last_position_element[1]
        return None

    def _last_position(self) -> ra.Position:
        """
        Returns the `Position` of tha last `Element`.

        Args:
            None

        Returns:
            Position: The `Position` of the last `Element` of all elements in each `Section`.
        """
        last_position_element: tuple = self._last_position_and_element()
        if last_position_element is not None:
            # NEEDS TO TAKE INTO CONSIDERATION THE PART POSITION TOO, SO DON'T REMOVE THIS METHOD
            return last_position_element[0]
        return None

    def _last_position_unmasked(self) -> ra.Position:
        """
        Returns the `Position` of tha last `Element`.

        Args:
            None

        Returns:
            Position: The `Position` of the last `Element` of all elements in each `Section`.
        """
        last_position_element: tuple = self._last_position_and_element_unmasked()
        if last_position_element is not None:
            # NEEDS TO TAKE INTO CONSIDERATION THE PART POSITION TOO, SO DON'T REMOVE THIS METHOD
            return last_position_element[0]
        return None


    def checksum(self) -> int:
        """16-bit checksum for a `Part`, combining 16-bit checksums."""
        master: int = 0
        for single_section in self._items:
            master += single_section.checksum()
        return master & 0xFFFF  # 16-bit


    def net_start(self) -> ra.Position:
        """
        Gets the starting position of all its Blocks.
        This is the same as the minimum `Position` of all `Section` positions, which ones,
        share the same common Part TimeSignature reference.

        Args:
            None

        Returns:
            Position: The minimum `Position` of all Blocks.
        """
        start_position: ra.Position = None
        for single_section in self._items:
            # Already includes the Part TimeSignature conversion
            section_start: ra.Position = single_section.net_start()
            if section_start is not None:
                absolute_start: ra.Position = single_section % ra.Position() + section_start
                if start_position is not None:
                    if absolute_start < start_position:
                        start_position = absolute_start
                else:
                    start_position = absolute_start
        return start_position

    def net_finish(self) -> ra.Position:
        """
        Gets the finishing position of all its Blocks.
        This is the same as the maximum `Position` of all `Section` positions, which ones,
        share the same common Part TimeSignature reference.

        Args:
            None

        Returns:
            Position: The maximum `Position` of all Blocks.
        """
        finish_position: ra.Position = None

        for single_section in self._items:
            # Already includes the Part TimeSignature conversion
            section_finish: ra.Position = single_section.net_finish()
            if section_finish is not None:
                absolute_finish: ra.Position = single_section % ra.Position() + section_finish
                if finish_position is not None:
                    if absolute_finish > finish_position:
                        finish_position = absolute_finish
                else:
                    finish_position = absolute_finish
        return finish_position


    def stackable_length(self) -> 'ra.Length':
        self_stackable_length: ra.Length = ra.Length(self, 0)
        for single_section in self._items:
            clip_stackable_length: ra.Length = single_section.stackable_length()
            if clip_stackable_length._rational > self_stackable_length._rational:
                self_stackable_length._rational = clip_stackable_length._rational
        return self_stackable_length


    def playable_length(self) -> 'ra.Length':
        self_playable_length: ra.Length = ra.Length(self, 0)
        for single_section in self._items:
            clip_playable_length: ra.Length = single_section.playable_length()
            if clip_playable_length._rational > self_playable_length._rational:
                self_playable_length._rational = clip_playable_length._rational
        return self_playable_length


    def all_elements(self) -> list['oe.Element']:
        elements: list[oe.Element] = []
        for single_section in self._items:
            elements.extend(single_section.all_elements())
        return elements

    def at_position_elements(self, position: 'ra.Position') -> list['oe.Element']:
        elements: list[oe.Element] = []
        for single_section in self._items:
            elements.extend( single_section.at_position_elements(position) )
        return elements


    def __mod__(self, operand: o.T) -> o.T:
        match operand:
            case od.Pipe():
                match operand._data:
                    case str():                     return self._name
                    case _:                         return super().__mod__(operand)
            case od.Name():
                return operand << self._name
            case str():
                return self._name
            case od.Names():
                all_names: list[str] = []
                for single_section in self._items:
                    all_names.append(single_section._name)
                return od.Names(*tuple(all_names))
            case og.PitchTransitions():
                pitch_transitions = og.PitchTransitions()
                for single_block in self._items:
                    pitch_transitions += single_block % og.PitchTransitions()
                return pitch_transitions
            case _:
                return super().__mod__(operand)

    def __imod__(self, operand: any) -> Self:
        new_part = super().__imod__(operand)
        return new_part._set_owner_part()


    def getPlotlist(self) -> list[dict]:
        """
        Returns the plotlist for a given Position.

        Returns:
            list[dict]: A list with multiple Plot configuration dictionaries.
        """
        plot_list: list = []
        
        for single_section in self._items:
            block_plotlist: list[dict] = single_section.getPlotlist(True)
            # Section uses the Part Time Signature as Elements use the Clip Time Signature, so, no need for conversions
            plot_list.extend( block_plotlist )

        return plot_list


    def getPlaylist(self) -> list[dict]:
        """
        Returns the playlist for a given Position.

        Args:
            None

        Returns:
            list[dict]: A list with multiple Play configuration dictionaries.
        """
        play_list: list = []
        for single_section in self._items:
            play_list.extend(single_section.getPlaylist(True))
        return play_list


    def getMidilist(self) -> list[dict]:
        """
        Returns the midilist for a given Position.

        Args:
            None

        Returns:
            list[dict]: A list with multiple Midi file configuration dictionaries.
        """
        midi_list: list = []
        for single_section in self:
            midi_list.extend(single_section.getMidilist(True))
        return midi_list


    def getSerialization(self) -> dict:
        """
        Returns the serialization in a form of a dictionary of `Part` parameters.

        Args:
            None

        Returns:
            dict: A dictionary with multiple the `Part` configuration.
        """
        serialization = super().getSerialization()

        # Useful for json interpretation and bottom placement
        serialization["parameters"]["sections"] = serialization["parameters"].pop("items")
        return serialization

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict) -> Self:
        """
        Sets all `Part` parameters based on a dictionary input previously generated by `getSerialization`.

        Args:
            serialization: A dictionary with all the `Part` parameters.

        Returns:
            Part: The self Part object with the respective set parameters.
        """
        if "sections" in serialization["parameters"]:
            serialization["parameters"]['items'] = serialization["parameters"].pop('sections')
            if isinstance(serialization, dict) and ("class" in serialization and serialization["class"] == self.__class__.__name__ and "parameters" in serialization):

                super().loadSerialization(serialization)
                self._set_owner_part()
        return self


    def __lshift__(self, operand: any) -> Self:
        match operand:
            case Part():
                super().__lshift__(operand)
                self._name = operand._name
                self._set_owner_part()

            case od.Pipe():
                match operand._data:
                    case list():
                        if all(isinstance(item, Section) for item in operand._data):
                            super().__lshift__(operand)
                        else:   # Not for me
                            for item in self._items:
                                item << operand._data
                    case str():
                        self._name = operand._data
                    case _:
                        super().__lshift__(operand)

            case Clip() | oe.Element():
                for item in self._items:
                    item << operand
            case Section():
                self._items = [o.deep_copy(operand)]
                self._set_owner_part()
            case list():
                if all(isinstance(item, Section) for item in operand):
                    self._items = o.deep_copy(operand)
                    self._set_owner_part()
                else:   # Not for me
                    for item in self._items:
                        item << operand
            case dict():
                if all(isinstance(item, Section) for item in operand.values()):
                    for index, item in operand.items():
                        if isinstance(index, int) and index >= 0 and index < len(self._items):
                            self._items[index] = item.copy()
                else:   # Not for me
                    for item in self._items:
                        item << operand

            case od.Name():
                self._name = operand % str()
            case str():
                self._name = operand

            case _:
                super().__lshift__(operand)
        return self._sort_items()


    def __iadd__(self, operand: any) -> Self:
        match operand:
            case Part():
                for single_section in operand:
                    self += single_section
            case Section():
                self.append(Section(operand)._set_owner_part(self))._sort_items()
            case Clip():
                self += Section(operand)
            case oe.Element():
                self += Clip(operand)

            case list():
                for item in operand:
                    if isinstance(item, Section):
                        self.append(item.copy()._set_owner_part(self))
            case _:
                super().__iadd__(operand)
        return self


    def __isub__(self, operand: any) -> Self:
        match operand:
            case Part():
                return self.delete(operand._items)
            case Section():
                return self.delete([ operand ])
            case Clip():
                clip_block: Section = Section(operand)
                self -= clip_block
            case ra.Position() | ra.TimeValue():
                self << self % ra.Position() - operand
            case _:
                super().__isub__(operand)
        return self._sort_items()


    def __imul__(self, operand: any) -> Self:
        match operand:
            case Part():
                right_part: Part = Part(operand)._set_owner_part(self)

                left_length: ra.Length = self % ra.Length()
                position_offset: ra.Position = ra.Position(left_length)

                for single_section in right_part:
                    single_section += position_offset

                self.extend(right_part._items)
                
            case Section():
                self.__imul__(Part(operand))
            case Clip():
                self.__imul__(Section(operand))
            case oe.Element():
                self.__imul__(Clip(operand))

            case int():
                if operand > 1:
                    single_shallow_copy: Part = self.shallow_copy()
                    for _ in range(operand - 1):
                        self.__imul__(single_shallow_copy)
                elif operand == 0:
                    self.delete()
                
            case list():
                base_blocks: list[Section] = []
                
                position_measure: ra.Position = ra.Position(0)
                for block_index in operand:
                    new_section: Section = self[block_index].copy(position_measure)
                    base_blocks.append(new_section)
                    stackable_length: ra.Measure = new_section.stackable_length() % ra.Measure()
                    position_measure += stackable_length

                self._items = base_blocks

            case str():
                self *= o.list_chars(operand)

            case _:
                super().__imul__(operand)
        return self._sort_items()


    def __itruediv__(self, operand: any) -> Self:
        match operand:
            case Part():
                right_part: Part = Part(operand)._set_owner_part(self)

                left_length: ra.Length = self % ra.Duration() % ra.Length()
                position_offset: ra.Position = ra.Position(left_length.roundMeasures())

                for single_section in right_part:
                    single_section += position_offset

                self.extend(right_part._items)  # Propagates upwards in the stack
            case Section():
                self.__itruediv__(Part(operand))
            case Clip():
                self.__itruediv__(Section(operand))
            case oe.Element():
                self.__itruediv__(Clip(operand))

            case int():
                if operand > 1:
                    single_shallow_copy: Section = self.shallow_copy()
                    for _ in range(operand - 1):
                        self.__itruediv__(single_shallow_copy)
                elif operand == 0:
                    self.delete()
                    
            case _:
                super().__itruediv__(operand)
        return self._sort_items()

    def __ifloordiv__(self, operand: any) -> Self:
        match operand:
            case Part():
                self += operand
            case Section():
                self.__ifloordiv__(Part(operand))
            case Clip():
                self.__ifloordiv__(Section(operand))
            case oe.Element():
                self.__ifloordiv__(Clip(operand))

            case int():
                if operand > 1:
                    single_shallow_copy: Part = self.shallow_copy()
                    for _ in range(operand - 1):
                        self += single_shallow_copy
                elif operand == 0:
                    self.delete()

            case _:
                super().__ifloordiv__(operand)
        return self


