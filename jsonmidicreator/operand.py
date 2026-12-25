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
import re
import logging
from functools import cache
from typing import Union, TypeVar, TYPE_CHECKING, Type, Callable, List, Tuple, Optional, Any, Generic
from typing import Self
import ast

from fractions import Fraction
# Json Midi Creator Libraries
from . import creator as c

DEBUG = False

if DEBUG:
    logging.basicConfig(level=logging.DEBUG)
else:
    logging.basicConfig(level=logging.WARNING)

if TYPE_CHECKING:
    from operand import Operand  # Replace with the actual module name
    from operand_data import Inline


T = TypeVar('T')


class Operand:
    """`Operand`

    Operand is the root of all other classes, this is why it's omitted in the documented hierarchy
    given it's omnipresence. Operand has no self parameters despite keeping some state variables.
    It is possible to chain multiple operands with the operator `**` that result in operands being
    processed from right to left as if the left ones were wrapped by the right ones.

    Parameters
    ----------
    None : It has no parameters.
    """
    def __init__(self, *parameters):
        from . import operand_element as oe
        self._chained_operand: Operand | None  = None
        self._initiated: bool               = False
        self._set: bool                     = False # Intended to be used by Frame subclasses to flag set Operands
        self._index: int                    = -1    # negative means no iteration so far
        for single_parameter in parameters: # Faster than passing a tuple
            self << single_parameter

    # It has to skip self, contrary to the Frame __next__ that includes the self!!
    def __iter__(self):
        self._current_node: Operand = self._chained_operand    # Reset to the start node on new iteration
        return self
    
    # It has to skip self, contrary to the Frame __next__ that includes the self!!
    def __next__(self):
        if self._current_node is None: raise StopIteration
        previous_node = self._current_node
        match self._current_node:
            case Operand(): self._current_node = self._current_node._chained_operand
            case _:         self._current_node = None
        return previous_node

    
    def inline(self) -> 'Inline':
        """
        Temporary disables the `Operand` implicit copy by wrapping it in an `Inline` operand.
        """
        from . import operand_data as od
        return od.Inline(self)

    def get(self, operand: T) -> T:
        """Applies `% operand` returning the same type operand"""
        return self.__mod__(operand)

    def access(self, operand: T) -> T:
        """Applies `% Pipe(operand)` returning the same the operand directly"""
        from . import operand_data as od
        return self.__mod__(od.Pipe(operand))


    # & and | will not do a copy
    def __and__(self, operand: Any) -> Self:
        return self.copy().__iand__(operand)

    def __or__(self, operand: Any) -> Self:
        return self.copy().__ior__(operand)

    def __xor__(self, operand: Any) -> Self:
        return self.copy().__ixor__(operand)


    def __eq__(self, other: any) -> bool:
        from . import operand_label as ol
        from . import operand_data as od
        match other:
            case ol.Null():
                return False
            case ol.Full():
                return True
            case od.Conditional() | od.OperandType():
                return other == self
            case tuple():
                for single_condition in other:
                    if not self.__eq__(single_condition):
                        return False    # All must be equal
                return True
            case self.__class__():
                return True
        return self % other == other
    
    def __ne__(self, other: any) -> bool:
        return not self == other
    
    def __lt__(self, other: any) -> bool:
        match other:
            case tuple():
                for single_condition in other:
                    if not self.__lt__(single_condition):
                        return False    # All must be equal
                return True
        return self % other < other
    
    def __gt__(self, other: any) -> bool:
        match other:
            case tuple():
                for single_condition in other:
                    if not self.__gt__(single_condition):
                        return False    # All must be equal
                return True
        return self % other > other
    
    def __le__(self, other: any) -> bool:
        return self.__eq__(other) or self.__lt__(other)
    
    def __ge__(self, other: any) -> bool:
        return self.__eq__(other) or self.__gt__(other)
    
    def name(self) -> str:
        return self.__class__.__name__

    def __mod__(self, operand: T) -> T:
        """
        The % symbol is used to extract a Parameter, each Operand
        has different types of Parameters, as an example, the
        Operand Note() has the Parameters Velocity and Duration,
        and recursively, the Operands' Parameters themselves.

        Examples
        --------
        >>> given_operand = Note("A") << Duration(1/2)
        >>> print(given_operand % Duration() % NoteValue() % float())
        0.5
        """
        from . import operand_label as ol
        from . import operand_data as od
        from . import operand_unit as ou
        from . import operand_rational as ra
        match operand:
            case od.Pipe():
                return self.__mod__( operand % Operand() )
            case od.Copy():
                return self.copy(operand._data)
            case od.OperandType():
                return od.OperandType(type(self))
            case od.Serialization():
                return od.Serialization(self)
            case ra.Index():
                return ra.Index(self._index)
            case ol.Null():
                return ol.Null()
            case ol.Full():
                return self.copy()
            case od.AsIs():
                return self % operand._data
            case self.__class__():
                return self.copy()
            case tuple():
                results: list = []
                for single_parameter in operand:
                    if isinstance(single_parameter, tuple):
                        chained_results = self
                        for chained_parameter in single_parameter:
                            chained_results %= chained_parameter
                        results.append( chained_results )
                    else:
                        results.append( self % single_parameter )
                return tuple( results )
            case dict():
                serialization: dict = self.getSerialization()
                if len(operand) > 0:
                    return get_pair_key_data(operand, serialization)
                return serialization
            case _:
                return ol.Null()    # Has no equivalent parameter


    def __imod__(self, operand: any) -> Self:
        from . import operand_data as od
        pipped_operand = od.Pipe(operand)
        return self % pipped_operand


    # Makes sure no Non Operand has `% Operand` applied
    def __rmod__(self, operand: any) -> Self:
        from . import operand_label as ol
        return ol.Null()

    def getPlaylist(self, position_beats: Fraction | None = None) -> list[dict]:
        return []

    def getMidilist(self, midi_track = None, position_beats: Fraction | None = None) -> list[dict]:
        return []

    def getSerialization(self) -> dict:
        serialization = {
            "class": type(self).__name__,
            "parameters": {},
        }
        chained_operand = self._chained_operand
        if isinstance(self._chained_operand, Operand):
            chained_operand = self._chained_operand.getSerialization()
            serialization["chained_operand"] = chained_operand
        if self._index > -1:
            serialization["index"] = self._index
        return serialization

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict) -> Self:
        if "chained_operand" in serialization:
            self._chained_operand = deserialize(serialization["chained_operand"])
        if "index" in serialization:
            self._index = deserialize(serialization["index"])
        else:
            self._index = -1
        return self
       
    def set(self, operand: any) -> Self:
        """Applies `<<` on the operand while keeping self"""
        return self.__lshift__(operand)

    def __lshift__(self, operand: any) -> Self:
        from . import operand_label as ol
        from . import operand_data as od
        from . import operand_tamer as ot
        match operand:
            case od.Serialization():
                self.loadSerialization( operand.getSerialization() )
            case ol.Null():
                pass
            case od.AsIs():
                self.__lshift__(operand._data)
            case od.Reset():
                self.reset(operand._data)
            case od.Clear():
                if not isinstance(self, od.Clear):  # Avoids infinite recursion
                    self.clear(operand._data)
            case Operand():
                if isinstance(operand, ot.Tamer) and not isinstance(self, ot.Tamer):
                    self << operand.chaoticize()
                else:
                    self._initiated = operand._initiated
                    self._index = operand._index
                    self._set = False   # by default a new copy of data unsets the Operand
                    # COPY THE SELF OPERANDS RECURSIVELY
                    self._chained_operand = deep_copy(operand._chained_operand)
            case None:  # Does a reset
                self << self.__class__()
            case tuple():
                for single_parameter in operand:
                    self.__lshift__(single_parameter)
        return self
    
    def left(self, operand: any) -> Self:
        """Applies `<<=` on the operand while keeping self"""
        return self.__ilshift__(operand)


    def __ilshift__(self, operand: any) -> Self:
        from . import operand_data as od
        return self << od.Pipe( operand )
    
    # Makes sure no Non Operand has `<< Operand` applied
    def __rlshift__(self, operand: T) -> T:
        return operand


    def __irshift__(self, operand: any) -> Self:
        # This is the default result `Self >> Operand == Self`
        return self << (self >> operand)


    def __invert__(self) -> Self:
        '''Same as ~operand will return a copy of operand'''
        return self.copy()

    def copy(self, *parameters) -> Self:
        self_type = type(self)
        self_instantiation = self_type()
        self_copy = self_instantiation << self
        # if logging.getLogger().getEffectiveLevel() <= logging.DEBUG and not self_copy == self:   # CONSUMES TOO MUCH RESOURCES !!
        #     logging.error(f"Copied object {self.__class__.__name__} not identical!")
        for single_parameter in parameters: # Safe for Data class
            self_copy << single_parameter
        # !! DON'T DO THIS !!
        # return type(self)() << self << parameters
        return self_copy

    
    def reset(self, *parameters) -> Self:
        """Resets the `Operand`'s iterative variables"""
        # RESET THE SELF OPERANDS RECURSIVELY
        if self._chained_operand is not None:
            if isinstance(self._chained_operand, Operand):
                self << self._chained_operand.reset()
            else:
                self << self._chained_operand
        self._initiated     = False
        self._set           = False
        self._index         = -1    # negative means no iteration so far
        return self << parameters


    def restart(self, *parameters) -> Self:
        """Resets the `Operand`'s iterative variables"""
        # RESET THE SELF OPERANDS RECURSIVELY
        if self._chained_operand is not None:
            if isinstance(self._chained_operand, Operand):
                self << self._chained_operand.restart()
            else:
                self << self._chained_operand
        self._initiated     = False
        self._set           = False
        self._index         = -1    # negative means no iteration so far
        return self << parameters

    
    def clear(self, *parameters) -> Self:
        """Clears the Operand to the default state"""
        self._chained_operand = None
        return self.reset() << self.__class__() << parameters

    
    # The @ operator in Python is used for matrix multiplication (__@__)
    # Works as << with top precedence than << and with implicit copy
    def __matmul__(self, operand) -> Self:
        return self.copy().__lshift__( operand )

    
    def __rrshift__(self, operand: T) -> T:
        return operand   # No copy (read-only) !
    
    def __add__(self, operand: any) -> Self:
        return self.copy().__iadd__(operand)
    
    def __sub__(self, operand: any) -> Self:
        return self.copy().__isub__(operand)
    
    def __mul__(self, operand: any) -> Self:
        return self.copy().__imul__(operand)
    
    def __truediv__(self, operand: any) -> Self:
        return self.copy().__itruediv__(operand)
    
    def __floordiv__(self, operand: any) -> Self:
        return self.copy().__ifloordiv__(operand)
    
    # Makes sure no Non Operand has `// Operand` applied
    def __rfloordiv__(self, operand: any) -> Self:
        from . import operand_label as ol
        return ol.Null()

    # Single word callers

    def add(self, operand: any) -> Self:
        """Applies `+=` with the operand while keeping self"""
        return self.__iadd__(operand)

    def sub(self, operand: any) -> Self:
        """Applies `-=` with the operand while keeping self"""
        return self.__isub__(operand)

    def mul(self, operand: any) -> Self:
        """Applies `*=` with the operand while keeping self"""
        return self.__imul__(operand)

    def div(self, operand: any) -> Self:
        """Applies `/=` with the operand while keeping self"""
        return self.__itruediv__(operand)

    def floordiv(self, operand: any) -> Self:
        """Applies `//=` with the operand while keeping self"""
        return self.__ifloordiv__(operand)


    def __iadd__(self, operand: any) -> Self:
        if isinstance(operand, tuple):
            for single_parameter in operand:
                self.__iadd__(single_parameter)
        return self
    
    def __isub__(self, operand: any) -> Self:
        if isinstance(operand, tuple):
            for single_parameter in operand:
                self.__isub__(single_parameter)
        return self

    def __imul__(self, operand: any) -> Self:
        if isinstance(operand, tuple):
            for single_parameter in operand:
                self.__imul__(single_parameter)
        return self
    
    def __itruediv__(self, operand: any) -> Self:
        if isinstance(operand, tuple):
            for single_parameter in operand:
                self.__itruediv__(single_parameter)
        return self
    
    def __ifloordiv__(self, operand: any) -> Self:
        if isinstance(operand, tuple):
            for single_parameter in operand:
                self.__ifloordiv__(single_parameter)
        return self
    

    # Makes sure no Non Operand has `+= Operand` applied
    def __riadd__(self, operand: T) -> T:
        if isinstance(operand, tuple):
            for single_parameter in operand:
                self.__riadd__(single_parameter)
        return operand

    # Makes sure no Non Operand has `-= Operand` applied
    def __risub__(self, operand: T) -> T:
        if isinstance(operand, tuple):
            for single_parameter in operand:
                self.__risub__(single_parameter)
        return operand

    # Makes sure no Non Operand has `*= Operand` applied
    def __rimul__(self, operand: T) -> T:
        if isinstance(operand, tuple):
            for single_parameter in operand:
                self.__rimul__(single_parameter)
        return operand

    # Makes sure no Non Operand has `/= Operand` applied
    def __ritruediv__(self, operand: T) -> T:
        if isinstance(operand, tuple):
            for single_parameter in operand:
                self.__ritruediv__(single_parameter)
        return operand

    # Makes sure no Non Operand has `//= Operand` applied
    def __rifloordiv__(self, operand: T) -> T:
        if isinstance(operand, tuple):
            for single_parameter in operand:
                self.__rifloordiv__(single_parameter)
        return operand

    
    def __pow__(self, operand: Any) -> Self:
        '''
        This operator ** tags another Operand to self that will be the target of the << operation and \
            be passed to self afterwards in a chained fashion.
        '''
        return self.copy().__ipow__(operand)
    

    def __ipow__(self, operand: Any) -> Self:
        '''
        This operator ** tags another Operand to self that will be the target of the << operation and \
            be passed to self afterwards in a chained fashion.
        '''
        if operand is not None:
            self << operand
        # Makes sure the next_operand is set and remains set
        self._chained_operand = deep_copy(operand)
        return self
    

    def _tail_wrap(self, source: T) -> T:
        """
        While doing a `<<` on self, this wraps the inputted source with the tailed parameters \
            set with `**` operator and returns the result.

        This excludes the classes `Frame`, `Chaos` and `Tamer` that have their own means of \
            processing tailed parameters.
        """
        if isinstance(self._chained_operand, Operand):
            # Recursively get result from the tail chain
            next_result = self._chained_operand._tail_wrap(source)
            # Apply << operation between current next_operand and the result
            return self._chained_operand << next_result 
        return source  # Return source if there is no next operand in the chain



# OPERAND FUNCTIONS

@cache  # Important decorator to avoid repeated searches (class names are static, never change)
def find_class_by_name(root_class: type, name: str) -> type:
    """
    Recursively searches for a class with a given name in the hierarchy 
    starting from the root_class.

    Args:
        root_class: The starting class for the search.
        name (str): The name of the class to search for.

    Returns:
        The class if found, otherwise None.
    """
    if not isinstance(root_class, type):
        raise TypeError("root_class must be a class.")

    # Check if the current class matches the name (class NOT an object)
    if root_class.__name__ == name:
        return root_class
    
    # Recursively search in all subclasses (classes NOT objects)
    for subclass in root_class.__subclasses__():
        result = find_class_by_name(subclass, name)
        if result: return result
    
    # If no matching subclass is found, return None
    return None


def list_all_operand_classes(root_class: type, all_classes: list = None) -> list:
    if not all_classes:
        all_classes: list = []
    if not isinstance(root_class, type):
        return all_classes
    
    all_classes.append(root_class)
    # Recursively search in all subclasses (classes NOT objects)
    for subclass in root_class.__subclasses__():
        list_all_operand_classes(subclass, all_classes) # No need to catch the returned list because classes are already being appended    

    return all_classes


def get_root_classes_list(root_class: type) -> list:
    if not isinstance(root_class, type):
        return []   # Empty list
    
    # Recursively fills up (extends) self subclasses list (classes NOT objects)
    root_classes_list: list = [root_class]
    for subclass in root_class.__subclasses__():
        root_classes_list.extend( get_root_classes_list(subclass) )

    return root_classes_list


def convert_to_int(number: any) -> int:
    from . import operand_unit as ou
    from . import operand_rational as ra
    match number:
        case int():         return number
        case float():       return int(number)
        case Fraction():    return int(number)
        case str():         return string_to_number(number)
        case ou.Unit():     return number._unit
        case ra.Rational(): return int(number._rational)
        case _:             return 0


def serialize(data: any) -> any:
    match data:
        case Operand():
            return data.getSerialization()
        case dict():
            serialized_dict: dict = {}
            for key, value in data.items():
                # Recursively copy each serialized value
                serialized_dict[key] = serialize(value)
            return serialized_dict
        case list():
            serialized_list: list[any] = []
            for single_data in data:
                serialized_list.append(serialize(single_data))
            return serialized_list
        case tuple():
            serialized_list: list = serialize(list(data))
            return tuple(serialized_list)
        case Fraction():
            fraction_string: str = str(data)
            if '/' in fraction_string:
                return fraction_string
            return fraction_string + '/1'
        case _:
            if callable(data):
                serialized_dict: dict = {
                    "type": "function",
                    "name": data.__name__
                }
                return serialized_dict
            return data


def deserialize(data: any) -> any:
    match data:
        case dict():
            if "type" in data and "name" in data and data["type"] == "function":
                try:
                    func = globals()[data["name"]]
                    return func
                except KeyError:
                    print("Unknown function:", data["name"])
                except TypeError:
                    print("Object is not callable:", data["name"]) 
                return None
            else:
                if "class" in data:

                    operand_name = data["class"]
                    operand_class: type[Operand] = find_class_by_name(Operand, operand_name)   # Heavy duty call
                    if operand_class:
                        # Now able to load from the Operand perspective
                        return operand_class().loadSerialization(data)
                    elif logging.getLogger().getEffectiveLevel() <= logging.DEBUG:
                        logging.warning("Find class didn't found any class!")
                    return None
                
                deserialized_dict: dict = {}
                for key, value in data.items(): # Makes sure it processes Operands in dict
                    # Recursively copy each deserialized value
                    deserialized_dict[key] = deserialize(value)
                return deserialized_dict
        case Operand(): # just a fail safe
            return data
        case list():
            data_list: list[any] = []
            for single_serialization in data:
                data_list.append(deserialize(single_serialization))
            return data_list
        case tuple():   # JSON DOESN'T KEEP tuple() DATA TYPE !!!
            data_list: list = deserialize(list(data))
            return tuple(data_list)
        case str():
            if '/' in data:
                try:
                    return Fraction(data)
                except ValueError:
                    pass
            return data
        case _:
            return data


def deep_copy(data: T) -> T:
    match data:
        case Operand():
            return data.copy() # Only Operand has copy method
        case dict():
            data_dict: dict = {}
            for key, value in data.items():
                data_dict[key] = deep_copy(value)
            return data_dict
        case list():
            return [
                deep_copy(single_item) for single_item in data
            ]
        case tuple():
            data_list: list = deep_copy(list(data))
            return tuple(data_list)
        case _:
            return data


def deep_copy_dict(data: dict) -> dict:
    """
    Recursively creates a deep copy of a dictionary that may contain lists and other dictionaries.

    Args:
        data (dict): The dictionary to copy.

    Returns:
        dict: A deep copy of the original dictionary.
    """
    if isinstance(data, dict):
        # Create a new dictionary
        copy_dict = {}
        for key, value in data.items():
            # Recursively copy each value
            copy_dict[key] = deep_copy_dict(value)
        return copy_dict
    elif isinstance(data, list):
        # Create a new list and recursively copy each element
        return [deep_copy_dict(element) for element in data]
    else:
        # Base case: return the value directly if it's neither a list nor a dictionary
        return data


def deep_reset(data: any):
    match data:
        case Operand():
            return data.reset() # Only Operand has reset method
        case dict():
            for _, value in data.items():
                deep_reset(value)
        case list():
            for single_data in data:
                deep_reset(single_data)
        case tuple():
            deep_reset(list(data))

def deep_restart(data: any):
    match data:
        case Operand():
            return data.restart() # Only Operand has restart method
        case dict():
            for _, value in data.items():
                deep_restart(value)
        case list():
            for single_data in data:
                deep_restart(single_data)
        case tuple():
            deep_restart(list(data))

def deep_clear(data: any):
    match data:
        case Operand():
            return data.clear() # Only Operand has clear method
        case dict():
            for _, value in data.items():
                deep_clear(value)
        case list():
            for single_data in data:
                deep_clear(single_data)
        case tuple():
            deep_clear(list(data))



# GENERIC HANDY FUNCTIONS


# 14-bit value (0..16383)
#   bits 13..7  ->  MSB (7 bits)
#   bits  6..0  ->  LSB (7 bits)
#
# 0b1111111 == 0x7F == 127   (7-bit mask)

MASK_7BIT = 0b01111111   # 127 — the 7 low bits

def convert_14_to_7_bits(value: int) -> tuple[int, int]:
    """Returns the tuple in the format (MSB, LSB)
    """
    value_msb: int  = (value >> 7) & MASK_7BIT
    value_lsb: int  = value & MASK_7BIT
    return (value_msb, value_lsb)

def convert_7_to_14_bits(value_msb: int, value_lsb: int) -> int:
    """Takes in the values MSB and LSB
    """
    return ((value_msb & MASK_7BIT) << 7) | (value_lsb & MASK_7BIT)


def number_to_int(number: any) -> int:
    from . import operand_unit as ou
    from . import operand_rational as ra
    match number:
        case ou.Unit() | ra.Rational():
            return number % int()
        case int() | float() | Fraction():
            return int(number)
    return 0

def string_or_number(string: str) -> int | float | str:
    try:
        return int(string)
    except ValueError:
        try:    # float is tokened as a fraction '1/8'
            rational = Fraction(string)
            return float(rational)
        except ValueError:
            return string
        
def string_to_number(string: str, as_is: bool = False) -> int | float | None:
    # Keep only digits, periods, and forward slashes
    cleaned_string = re.sub(r"[^\d./]", "", string)
    if as_is: cleaned_string = string
    try:
        return int(cleaned_string)
    except ValueError:
        try:    # float is tokened as a fraction '1/8'
            rational = Fraction(cleaned_string)
            return float(rational)
        except ValueError:
            return None
        
def checksum_to_string(checksum: int) -> str:
    """4-char hex checksum (16-bit) as a string."""
    return f"{checksum & 0xFFFF:04x}" # 4 hexadecimal chars sized 16^4 = 65_536


def string_eval(string: str) -> Any:
    """Safely evaluate a string into int, float, Fraction, or list of them.
       If the string cannot be parsed, return it unchanged.
    """

    def parse_item(item: any) -> Any:
        """Recursively convert list items, numbers, or fraction strings."""
        if isinstance(item, (int, float)):
            return item
        if isinstance(item, list):
            return [parse_item(sub_item) for sub_item in item]
        if isinstance(item, str):
            item = item.strip()

            # Leave quoted literals untouched ('1' or "1")
            if item.startswith("'") and item.endswith("'") or item.startswith('"') and item.endswith('"'):
                return item
                # return stripped[1:-1]

            # Try to evaluate nested literals first
            try:
                literal_value = ast.literal_eval(item)
                return parse_item(literal_value)
            except Exception:
                pass
            # Try converting to Fraction
            if "/" in item:
                try:
                    numerator, denominator = item.split("/", 1)
                    return Fraction(int(numerator.strip()), int(denominator.strip()))
                except Exception:
                    pass
        # Return unchanged if nothing worked
        return item

    stripped = string.strip()

    # --- Step 1: Try literal eval normally ---
    try:
        parsed_value = ast.literal_eval(stripped)
        return parse_item(parsed_value) # It may be a list (with parsable strings)
    except Exception:
        pass

    # --- Step 2: Try to manually interpret list-like strings ---
    if stripped.startswith("[") and stripped.endswith("]"):
        # Remove brackets and split by commas
        inner_content = stripped[1:-1].strip()
        if inner_content:
            parts = [part.strip() for part in inner_content.split(",")]
            return [parse_item(part) for part in parts]
        return []

    # --- Step 3: Try single fraction as fallback ---
    if "/" in stripped:
        try:
            numerator, denominator = stripped.split("/", 1)
            return Fraction(int(numerator.strip()), int(denominator.strip()))
        except Exception:
            pass

    # --- Step 4: Nothing matched, return unchanged ---
    return string


def tag_to_int(tag: str) -> int:
    tag_string: str = tag.strip().lower()
    tag_int: int = -1
    if len(tag_string) == 1:
        ascii_value: int = ord(tag_string)
        if 48 <= ascii_value <= 57:     # 0 to 9
            tag_int = ascii_value - 48
        elif 97 <= ascii_value <= 122:  # a to z
            tag_int = ascii_value - 97
    return tag_int


def time_ms_to_minutes(time_ms: float | int) -> Fraction:
    from . import operand_rational as ra
    return ra.Minutes(time_ms / 60_000)._rational


#                           C      C#    D      D#    E      F      F#    G      G#    A      A#    B
_black_keys: tuple[bool] = (False, True, False, True, False, False, True, False, True, False, True, False)

def is_black_key(midi_note: int) -> bool:
    """Returns True if the given MIDI note is a black key."""
    return _black_keys[midi_note % 12]

def list_increment(size: int = 4) -> list[int]:
    return [i for i in range(size)]

def list_spread(content: any, size: int) -> list:
    return [deep_copy(content) for _ in range(size)]

def list_wrap(list_in: list, wrapper: 'Operand') -> list['Operand']:
    return [wrapper.copy(value) for value in list_in]


def list_mod(list_in: list, mod: any = 2) -> list:
    return [item % mod for item in list_in]

def list_floor(list_in: list, floor: any = 12) -> list:
    return [item // floor for item in list_in]

def list_add(list_in: list, add: any = 0) -> list:
    return [item + add for item in list_in]

def list_sub(list_in: list, sub: any = 0) -> list:
    return [item - sub for item in list_in]

def list_mul(list_in: list, mul: any = 1) -> list:
    return [item * mul for item in list_in]

def list_div(list_in: list, div: any = 1) -> list:
    return [item / div for item in list_in]

def list_max(list_in: list, max: any = 15) -> list:
    return [deep_copy(max) if item > max else deep_copy(item)
            for item in list_in]

def list_min(list_in: list, min: any = 0) -> list:
    return [deep_copy(min) if item < min else deep_copy(item)
            for item in list_in]

def list_int(list_in: list) -> list:
    list_out: list[int] = []
    for number in list_in:
        if isinstance(number, (float, Fraction)):
            list_out.append(int(number))
        elif isinstance(number, Operand):
            list_out.append(number % int())
        else:   # Must be an integer
            list_out.append(number)
    return list_out

def list_float(list_in: list) -> list:
    list_out: list[float] = []
    for number in list_in:
        if isinstance(number, (int, Fraction)):
            list_out.append(float(number))
        elif isinstance(number, Operand):
            list_out.append(number % float())
        else:   # Must be a float
            list_out.append(number)
    return list_out

def list_round(list_in: list, ndigits: int = 0) -> list:
    list_out: list[float] = []
    for number in list_in:
        if isinstance(number, (int, float, Fraction)):
            list_out.append(round(number, ndigits))
        elif isinstance(number, Operand):
            list_out.append(number.copy(round(number % Fraction(), ndigits)))
        else:   # Must be a floatAppends whatever
            list_out.append(number)
    return list_out

def list_chars(chars: str) -> list[str]:
    list_out: list[str] = []
    for single_char in chars:
        list_out.append(single_char)
    return list_out

def list_swap(list_in: list, left: int, right: int) -> list:
    list_out: list = list_in.copy() # Shallow copy
    if list_in:
        list_len: int = len(list_in)
        list_out[left % list_len] = list_in[right % list_len]
        list_out[right % list_len] = list_in[left % list_len]
    return list_out

def list_repeat(items: list, repeats: list[int]) -> list:
    list_out: list = []
    if len(items) > len(repeats):
        repeats += [0] * (len(items) - len(repeats))
    elif len(items) < len(repeats):
        repeats = repeats[:len(items) - (len(repeats) - len(items))]
    if len(items) == len(repeats):
        for item, repeat in zip(items, repeats):
            list_out.extend([item] * repeat)
    return list_out

def list_choose(items: list, indexes: list[int]) -> list:
    list_out: list = []
    total_items: int = len(items)
    for single_index in indexes:
        list_out.append(deep_copy(items[single_index % total_items]))
    return list_out

def list_pick(items: list, indexes: list[int]) -> list:
    list_out: list = []
    available_items: list = deep_copy(items)
    total_items: int = len(items)
    for picked_items, single_index in enumerate(indexes):
        remaining_items: int = total_items - picked_items
        if remaining_items > 0:
            pick_index: int = single_index % remaining_items
            list_out.append( available_items.pop(pick_index) )
        else:
            break
    return list_out

def list_deplete(items: list, amount: list[int], indexes: list[int]) -> list:
    list_out: list = []
    available_items: list = deep_copy(items)
    available_amounts: list = deep_copy(amount)
    for single_index in indexes:
        if available_items and available_amounts:
            if available_amounts[single_index % len(available_amounts)] > 1:
                available_amounts[single_index % len(available_amounts)] -= 1
                list_out.append( available_items[single_index % len(available_items)] )
            elif available_amounts[single_index % len(available_amounts)] == 1:
                available_amounts.pop(single_index % len(available_amounts))
                list_out.append( available_items.pop(single_index % len(available_items)) )
            else:
                available_amounts.pop(single_index % len(available_amounts))
                available_items.pop(single_index % len(available_items))
        else:
            break
    return list_out


def list_trim(items: list, at: any) -> list:
    list_out: list = []
    total_items: int = len(items)
    if total_items > 0 and at > 0:
        next_position: any = items[0] * 0
        for item_index in range(total_items):
            list_out.append(deep_copy(items[item_index]))
            next_position += list_out[item_index]
            if not next_position < at:
                list_out[item_index] -= next_position - at
                break
    return list_out

def list_extend(items: list, to: any) -> list:
    list_out: list = deep_copy(items)
    total_items: int = len(items)
    if total_items > 0 and to > 0:
        total_extent: any = items[0] * 0
        for item_index in range(total_items):
            total_extent += items[item_index]
        if total_extent < to:
            list_out[-1] += to - total_extent
    return list_out

def list_snap(items: list, on: any) -> list:
    list_out: list = list_trim(items, on)
    list_out = list_extend(list_out, on)
    return list_out


def list_reverse(items: list[T]) -> list[T]:
    """Reverse a list."""
    return items[::-1]


def list_rotate(items: list[T], left: int = 1) -> list[T]:
    """Rotate list left by given number of positions (positive for left, negative for right)."""
    if not items:  # Handle empty list case
        return []
    left %= len(items)  # Normalize rotation amount
    return items[left:] + items[:left]


def list_get(operands: list['Operand'], *parameters: any) -> list:
    """Returns a same sized list as operands with the respective recursively parameters extracted."""
    list_parameters: list = []
    for single_operand in operands:
        parameter_get = single_operand
        for single_parameter in parameters:
            parameter_get %= single_parameter
        list_parameters.append(parameter_get)
    return list_parameters


def list_set(operands: list['Operand'], parameters: any) -> list:
    list_set_operands: list = deep_copy(operands)
    if isinstance(parameters, list):
        total_parameters: int = len(parameters)
        for index, single_operand in enumerate(list_set_operands):
            single_operand << parameters[index % total_parameters]
    else:
        for single_operand in list_set_operands:
            single_operand << parameters
    return list_set_operands

def list_range(range_in: range) -> list:
    return list(range_in)


def string_to_list(pattern: str = "1... 1... 1... 1...") -> list[int]:
    return [1 if char == '1' else 0 for char in pattern if char == '.' or char == '1']

def list_to_string(places: list[int] = [1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0]) -> str:
    pattern: str = ""
    for index, value in enumerate(places):
        if index > 0 and index % 4 == 0:
            pattern += ' '
        if value == 1:
            pattern += '1'
        else:
            pattern += '.'
    return pattern


def list_and(left: list[int], right: list[int]) -> list[int]:
    """Element-wise binary AND of two lists. Pads with 0s if lengths differ."""
    max_len = max(len(left), len(right))
    left_padded = left + [0] * (max_len - len(left))
    right_padded = right + [0] * (max_len - len(right))
    return [a & b for a, b in zip(left_padded, right_padded)]


def list_or(left: list[int], right: list[int]) -> list[int]:
    """Element-wise binary OR of two lists. Pads with 0s if lengths differ."""
    max_len = max(len(left), len(right))
    left_padded = left + [0] * (max_len - len(left))
    right_padded = right + [0] * (max_len - len(right))
    return [a | b for a, b in zip(left_padded, right_padded)]


def list_xor(left: list[int], right: list[int]) -> list[int]:
    """Element-wise binary XOR of two lists. Pads with 0s if lengths differ."""
    max_len = max(len(left), len(right))
    left_padded = left + [0] * (max_len - len(left))
    right_padded = right + [0] * (max_len - len(right))
    return [a ^ b for a, b in zip(left_padded, right_padded)]


def list_nor(left: list[int], right: list[int]) -> list[int]:
    """Element-wise binary NOR (NOT OR). Returns 1 only if both inputs are 0."""
    max_len = max(len(left), len(right))
    left_padded = left + [0] * (max_len - len(left))
    right_padded = right + [0] * (max_len - len(right))
    return [0 if a == 1 or b == 1 else 1 for a, b in zip(left_padded, right_padded)]


def list_not(left: list[int]) -> list[int]:
    """Element-wise binary NOT. Converts 1→0 and 0→1."""
    return [0 if a == 1 else 1 for a in left]  # Or: [1 - a for a in left]


def list_lshift(left: list[int], shift: int) -> list[int]:
    """Element-wise binary `<<`. Converts 01→10."""
    shift = max(min(shift, len(left)), 0)
    return left[shift:] + [0] * shift


def list_rshift(left: list[int], shift: int) -> list[int]:
    """Element-wise binary `>>`. Converts 10→01."""
    shift = max(min(shift, len(left)), 0)
    return [0] * shift + left[:shift]


def string_and(left: str, right: str) -> str:
    """Element-wise binary AND of two strings. Pads with 0s if lengths differ."""
    left_list: list[int] = string_to_list(left)
    right_list: list[int] = string_to_list(right)
    return list_to_string(list_and(left_list, right_list))


def string_or(left: str, right: str) -> str:
    """Element-wise binary OR of two strings. Pads with 0s if lengths differ."""
    left_list: list[int] = string_to_list(left)
    right_list: list[int] = string_to_list(right)
    return list_to_string(list_or(left_list, right_list))


def string_xor(left: str, right: str) -> str:
    """Element-wise binary XOR of two strings. Pads with 0s if lengths differ."""
    left_list: list[int] = string_to_list(left)
    right_list: list[int] = string_to_list(right)
    return list_to_string(list_xor(left_list, right_list))


def string_nor(left: str, right: str) -> str:
    """Element-wise binary NOR of two strings. Pads with 0s if lengths differ."""
    left_list: list[int] = string_to_list(left)
    right_list: list[int] = string_to_list(right)
    return list_to_string(list_nor(left_list, right_list))


def string_not(left: str) -> str:
    """Element-wise binary NOT of two strings. Pads with 0s if lengths differ."""
    left_list: list[int] = string_to_list(left)
    return list_to_string(list_not(left_list))


def string_lshift(left: str, shift: int) -> str:
    """Element-wise binary `<<`. Converts 01→10."""
    left_list: list[int] = string_to_list(left)
    return list_to_string(list_lshift(left_list, shift))


def string_rshift(left: str, shift: int) -> str:
    """Element-wise binary `>>`. Converts 10→01."""
    left_list: list[int] = string_to_list(left)
    return list_to_string(list_rshift(left_list, shift))


def found_dict_in_dict(dict_to_find: dict, in_dict: dict) -> bool:
    if isinstance(dict_to_find, dict) and isinstance(in_dict, dict):

        if dict_to_find == in_dict:
            return True
        
        for _, value in in_dict.items():
            result = found_dict_in_dict(dict_to_find, value)
            if result: return True
        
    return False


def get_dict_key_data(dict_key: str, in_dict: dict) -> any:
    if isinstance(dict_key, str) and isinstance(in_dict, dict):

        if dict_key in in_dict:
            return in_dict[dict_key]

        for _, value in in_dict.items():
            key_data = get_dict_key_data(dict_key, value)
            if key_data: return key_data       

    return None


def get_pair_key_data(pair_key: dict, in_dict: dict) -> any:
    if isinstance(pair_key, dict) and len(pair_key) > 0 and isinstance(in_dict, dict):
        # Get the first key-value pair
        first_key, second_key = next(iter(pair_key.items()))

        first_key_data: dict = get_dict_key_data(first_key, in_dict)
        if isinstance(first_key_data, dict):
            return get_dict_key_data(second_key, first_key_data)
        return first_key_data

    return None


def filter_list(items: List[Any], condition: Callable[[Any], bool]) -> List[Any]:
    """
    Removes all items from a list that don't satisfy a given condition.

    Args:
        items (list): The list to filter.
        condition (Callable): A function that takes an element and returns True if it should be kept.

    Returns:
        list: A new list containing only items that satisfy the condition.
    """
    return [item for item in items if condition(item)]


def playlist_position_beats(playlist: list[dict]) -> list[dict]:
    return [
        single_dict for single_dict in playlist
        if "position_beats" in single_dict
    ]

