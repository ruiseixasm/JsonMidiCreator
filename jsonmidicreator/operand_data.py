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
import re
# Json Midi Creator Libraries
from . import creator as c
from . import operand as o
from . import operand_label as ol



class Data(o.Operand):
    """`Data`

    Data has a single parameter that keeps Any type of data.

    Parameters
    ----------
    Any(None) : Any type of parameter can be used to be set as data.
    """
    def __init__(self, data = None):
        super().__init__()
        self._data = o.deep_copy(data)

    def __eq__(self, other: o.Operand) -> bool:
        if isinstance(other, Data):
            return self._data == other._data
        if isinstance(other, Conditional):
            return other == self
        return False
    
    def __lt__(self, other: o.Operand) -> bool:
        if isinstance(other, Data):
            return self._data < other._data
        return False
    
    def __gt__(self, other: o.Operand) -> bool:
        if isinstance(other, Data):
            return self._data > other._data
        return False
    
    def __le__(self, other: o.Operand) -> bool:
        return self == other or self < other
    
    def __ge__(self, other: o.Operand) -> bool:
        return self == other or self > other

    def __mod__(self, operand: o.T) -> o.T:
        """
        The % symbol is used to extract a Parameter, because a Data has
        only one type of Parameters that's a generic type of Parameter
        it should be used in conjugation with Operand() to extract it.

        Examples
        --------
        >>> some_data = Data(Bend(8191))
        >>> some_data % Operand() >> Print(0)
        {'class': 'Bend', 'parameters': {'unit': 8191}}
        """
        match operand:
            case Pipe():                    return self._data
            case Serialization():           return self.getSerialization()
            case dict():
                serialization: dict = self.getSerialization()
                if len(operand) > 0:
                    return o.get_pair_key_data(operand, serialization)
                return serialization
            case Data():
                return operand.copy(self)
            case _:                         return o.deep_copy(self._data)
            
    def __rmod__(self, operand: any) -> any:
        match operand:
            case dict():
                if isinstance(self._data, str):
                    return o.get_dict_key_data(self._data, operand)
                return {}
            case _:                         return ol.Null()
            
    def getSerialization(self) -> dict:
        serialization = super().getSerialization()
        serialization["parameters"]["data"] = o.serialize(self._data)
        return serialization

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict) -> 'Data':
        if isinstance(serialization, dict) and ("class" in serialization and serialization["class"] == self.__class__.__name__ and "parameters" in serialization and
            "data" in serialization["parameters"]):

            super().loadSerialization(serialization)
            self._data = o.deserialize(serialization["parameters"]["data"])
        return self

    def __lshift__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case self.__class__():  # Particular case Data restrict self copy to self, no wrapping possible!
                super().__lshift__(operand)
                self._data = o.deep_copy(operand._data)
            case Pipe():
                self._data = operand._data
            # Data doesn't load serialization, just processed data!!
            case Serialization():
                self.loadSerialization(operand % Pipe( dict() ))
            case Data():    # Not exactly the same as `case self.__class__()` above!!
                super().__lshift__(operand)
                self._data = o.deep_copy(operand._data)
            case _:
                self._data = o.deep_copy(operand)
        return self



class Pipe(Data):
    """
    Pipe() allows the direct extraction (%) or setting (<<)
    of the given Operand parameters without the normal processing.
    
    Parameters
    ----------
    first : Operand_like
        The Operand intended to be directly extracted or set

    Examples
    --------
    >>> single_note = Note()
    >>> position_source = single_note % Pipe( Position() )
    >>> position_copy = single_note % Position()
    >>> print(id(position_source))
    >>> print(id(position_copy))
    1941569818512
    1941604026545
    """
    def __init__(self, operand: any = None):
        super().__init__()
        self._data: any = operand

    def __eq__(self, other: o.Operand) -> bool:
        if isinstance(other, Data):
            return self._data == other._data
        return self._data == other
    
    def __lt__(self, other: o.Operand) -> bool:
        if isinstance(other, Data):
            return self._data < other._data
        return self._data < other
    
    def __gt__(self, other: o.Operand) -> bool:
        if isinstance(other, Data):
            return self._data > other._data
        return self._data > other
    
    # CHAINABLE OPERATIONS

    def __lshift__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case Pipe():
                super().__lshift__(operand)
                self._data = operand._data
            case _:
                self._data = operand
        return self



class Parameters(Data):
    """`Data -> Parameters`

    Wraps parameters in it.

    Parameters
    ----------
    Any(None) : The Parameters to be set on the targeted `Operand`.
    """
    def __init__(self, parameters: any = None):
        super().__init__()
        self._data: any = parameters

    # CHAINABLE OPERATIONS

    def __lshift__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case Parameters():
                super().__lshift__(operand)
                self._data = operand._data
            case _:
                self._data = operand
        return self



class Reset(Parameters):
    """`Data -> Parameters -> Reset`

    Does a reset of the Operand's original parameters and its volatile ones.

    Parameters
    ----------
    Any(None) : The Parameters to be set on the reset `Operand`.

    Returns:
        Operand: Returns the same reset operand.
    """
    pass



class Clear(Parameters):
    """`Data -> Parameters -> Clear`

    Besides doing a reset of the Operand's slate parameters and its volatile ones,
    sets the default parameters associated with an empty Operand (blank slate).

    Parameters
    ----------
    Any(None) : The Parameters to be set on the cleared `Operand`.

    Returns:
        Operand: Returns the same cleared operand.
    """
    pass



class Copy(Parameters):
    """`Data -> Parameters -> Copy`

    Creates and returns a copy of the left side `>>` operand.

    Parameters
    ----------
    Any(None) : The Parameters to be set on the copied `Operand`.

    Returns:
        Operand: Returns a copy of the left side `>>` operand.
    """
    pass



class Pitches(Parameters):
    """`Data -> Parameters -> Pitches`

    A List of pitches to be used by the class `Cluster`.

    Parameters
    ----------
    list([]) : The list of Pitches.
    """
    def __init__(self, pitches: list = []):
        super().__init__(pitches)



class OperandType(Data):
    """`Data -> OperandType`

    Represents the type of an operand.
    
    Parameters
    ----------
    type(None) : A single or multiple types can be set as accepted ones.
    """
    def __eq__(self, other: o.Operand) -> bool:
        if isinstance(other, OperandType):
            return self._data == other._data
        return isinstance(other, self._data)



class AsIs(Data):
    """`Data -> AsIs`

    `AsIs` lets pass any parameter, including non `Operand` ones, as they are.
    
    Parameters
    ----------
    Any() : Any type of operand.
    """
    pass



class CompositionConvertible(Data):
    """`Data -> CompositionConvertible`

    Because in a Composition convertibles can be gross or net, this specifies what time amount to be returned.
    
    Parameters
    ----------
    Convertible(0) : The amount of the convertible operand, like, Length or Duration.
    """
    pass



class Gross(CompositionConvertible):
    """`Data -> CompositionConvertible -> Gross`

    This corresponds to the values returned by the respective gross methods, the ones that return the
    entirety of the composition rounded in Measures. This is the **default** return.
    
    Parameters
    ----------
    Convertible(0) : The amount of the convertible operand, like, Length or Duration.
    """
    pass



class Net(CompositionConvertible):
    """`Data -> CompositionConvertible -> Net`

    This corresponds to the values returned by the respective net methods, the ones that return the
    timed amount specific to the Composition contained elements. This means that an empty composition
    will return `None`.
    
    Parameters
    ----------
    Convertible(0) : The amount of the convertible operand, like, Length or Duration.
    """
    pass



class Masking(Data):
    """`Data -> Masking`

    `Masking` is intended to be used with a Container, like a Clip, where the respective
    `Operand` items are set as masked or not masked based on a condition given.
    
    Parameters
    ----------
    Any : Conditions that need to be matched in an And fashion.
    """
    pass



class Select(Masking):
    """`Data -> Masking -> Select`

    `Select` uses a condition as the criteria for the Items NOT to be masked, masking all the others.
    
    Parameters
    ----------
    Any : Conditions that need NOT to be matched in an And fashion in order to an item NOT be masked.
    """
    pass



class Mask(Masking):
    """`Data -> Masking -> Mask`

    `Mask` uses a condition as the criteria for the Items to be masked.
    
    Parameters
    ----------
    Any : Conditions that needs to be matched in an And fashion in order to an item to be masked.
    """
    pass



class Unmask(Masking):
    """`Data -> Masking -> Unmask`

    Unmasks all items in the `Container`.

    Args:
        None
    """
    pass



class Parameter(Data):
    """`Data -> Parameter`

    `Parameter` allows a class to receive items as parameters.
    
    Parameters
    ----------
    Any() : Any type of operand.
    """
    pass



class InSubclip(Data):
    """`Data -> InSubclip`

    `InSubclip` allows parameters to be set on the clips inside the `Subclip` element.
    
    Parameters
    ----------
    Any() : Any type of operand.
    """
    pass



class Inline(Data):
    """`Data -> Inline`

    `Inline` disables the `Operand` implicit copy on basic operations like `+`, `*` or even `>>`.
    
    Parameters
    ----------
    Operand() : Any `Operand` to temporary disable operator implicit copies.

    Examples
    --------
    >>> four_notes = Note() / 4
    >>> inline_notes = Inline(four_notes)
    >>> four_notes.len() >> Print()
    4
    >>> inline_notes * 2
    >>> four_notes.len() >> Print()
    8
    """
    def __init__(self, operand: any = None):
        super().__init__()
        self._data: any = o.Operand() if operand is None else operand

    def __eq__(self, other: Any) -> bool:
        match other:
            case Inline():
                return self._data == other._data
            case _:
                return self._data == other

    def __mod__(self, operand: o.T) -> o.T:
        """
        The % symbol will extract the data source value.

        Examples
        --------
        >>> dotted_note = Dotted(1/4)
        >>> dotted_note % float() >> Print()
        0.25
        >>> dotted_note % Pipe( float() ) >> Print()
        0.375
        """
        match operand:
            case Pipe():
                return self._data
            case Inline() | Copy():
                return super().__mod__(operand)
            case _:
                if isinstance(self._data, o.Operand):
                    return self._data % operand
                return o.deep_copy(operand)
    
    # CHAINABLE OPERATIONS

    def __lshift__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case Inline():
                self._data = o.deep_copy(operand._data)
            case Pipe():
                self._data = o.deep_copy(operand._data)
            case tuple():
                if isinstance(self._data, o.Operand):
                    for single_operand in operand:
                        self._data << single_operand
            case _:
                if isinstance(self._data, o.Operand):
                    self._data << operand
        return self


    def __add__(self, operand: any) -> Self:
        self._data.__iadd__(operand)
        return self # remains as an Inline operand
    
    def __sub__(self, operand: any) -> Self:
        self._data.__isub__(operand)
        return self # remains as an Inline operand
    
    def __mul__(self, operand: any) -> Self:
        self._data.__imul__(operand)
        return self # remains as an Inline operand
    
    def __truediv__(self, operand: any) -> Self:
        self._data.__itruediv__(operand)
        return self # remains as an Inline operand



class Conditional(Data):
    """`Data -> Conditional`

    Operands that represent a Condition to be processed in bulk like And and Or.

    Parameters
    ----------
    Any(None) : A sequence of Any type of items that will be processed in bulk.
    """
    def __init__(self, *parameters):
        super().__init__(parameters)



class And(Conditional):
    """`Data -> Conditional -> And`

    A bulk of items that must all be validated as equal to the be considered equal.

    Parameters
    ----------
    Any(None) : A sequence of Any type of items that will be processed in bulk.
    """
    def __eq__(self, other: any) -> bool:
        if isinstance(other, And):
            return self._data == other._data
        for single_condition in self._data:
            if not other == single_condition:
                return False
        return True



class Or(Conditional):
    """`Data -> Conditional -> Or`

    A bulk of items that at least one must be validated as equal to all be considered equal.

    Parameters
    ----------
    Any(None) : A sequence of Any type of items that will be processed in bulk.
    """
    def __eq__(self, other: any) -> bool:
        if isinstance(other, Or):
            return self._data == other._data
        for single_condition in self._data:
            if other == single_condition:
                return True
        if isinstance(self._data, tuple) and len(self._data) > 0:
            return False
        return True



class Names(Data):
    """`Data -> Names`

    Used to return all names of the `Composition` contents.

    Parameters
    ----------
    str(None) : Group of names used in the `Composition` container.
    """
    def __init__(self, *parameters):
        super().__init__(parameters)    # Saves as a tuple



class DataMany(Data):
    """`Data -> DataMany`

    Works like an wrapper of multiple parameters.

    Parameters
    ----------
    Any(None) : Group of data wrapped altogether.
    """
    def __init__(self, *parameters):
        super().__init__(parameters)



class Performers(DataMany):
    def reset(self, *parameters) -> 'Performers':
        super().reset(*parameters)
        if isinstance(self._data, (tuple, list)):
            for single_operand in self._data:
                if isinstance(single_operand, o.Operand):
                    single_operand.reset()
        return self



class Elements(DataMany):
    """`Data -> DataMany -> Elements`

    Works as a wrapper of multiple elements needed to be used by multi element elements.

    Parameters
    ----------
    Element(None) : Group of elements wrapped altogether.
    """
    pass



class String(Data):
    """`Data -> String`

    Keeps a string and not any other type of data.
    """
    def __init__(self, string: str = ""):
        if isinstance(string, str):
            super().__init__(string)
        else:
            super().__init__()


    def __mod__(self, operand: o.T) -> o.T:
        match operand:
            case str():
                if not isinstance(self._data, str):
                    self._data = ""
                return self._data
        return super().__mod__(operand)

    # CHAINABLE OPERATIONS

    def __lshift__(self, operand: any) -> Self:
        super().__lshift__(operand)
        if not isinstance(self._data, str):
            self._data = ""
        return self



class DSL(String):
    """`Data -> String -> DSL`

    This class represents *Domain-Specific Language* concerning the setting of Elements and creation of Clips.

    Keeps a string and not any other type of data.
    """
    @staticmethod
    def normalize(dsl: str) -> str:
        """
        Converts a raw DSL string into a strict canonical format:
        - elements separated by ','
        - whitespace removed as structure
        - preserves ':' and '_'

        Literal Syntax instead of Inference Syntax
        DSL stands for Domain-Specific Language
        """

        # 1. Normalize line breaks to spaces
        dsl = dsl.replace("\n", " ")

        # # 2. Remove spaces
        # dsl = dsl.replace(" ", "")  # DON'T DO THIS, SAMPLES HAVE SPACES IN NAMES

        # 2a. Remove spaces around commas
        dsl = re.sub(r"\s*,\s*", ",", dsl)

        # 2b. Remove spaces around colons
        dsl = re.sub(r"\s*:\s*", ":", dsl)

        # 2c. Remove spaces around underscores
        dsl = re.sub(r"\s*_\s*", "_", dsl)

        # 4. Collapse multiple commas
        dsl = re.sub(r",+", ",", dsl)

        # 5. Remove leading/trailing commas
        dsl = dsl.strip(",")

        # 6. Remove leading/trailing spaces
        dsl = dsl.strip(" ")

        return dsl


    @staticmethod
    def strip_parentheses(field: str) -> str:
        if field.startswith("(") and field.endswith(")"):
            return field[1:-1]
        return field

    
    @staticmethod
    def has_top_level(text: str, separator: str) -> bool:
        depth = 0

        for char in text:
            if char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
            elif char == separator and depth == 0:
                return True

        return False


    def get_substrings(self, delimiter: str = ",", keep_parenthesis: bool = False) -> list[str]:
        """For things like: `sc:1/4:(:, r:, n:):(:, :):(:, :, :, :), n:1/4`"""
        token_dsl: str = DSL.normalize(self._data)
        tokens: list[str] = []
        depth: int = 0
        start: int = 0

        for index, char in enumerate(token_dsl):
            if char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
            elif char == delimiter and depth == 0:
                token = token_dsl[start:index]
                tokens.append(token if keep_parenthesis else DSL.strip_parentheses(token))
                start = index + 1

        token = token_dsl[start:]
        tokens.append(token if keep_parenthesis else DSL.strip_parentheses(token))

        return tokens



class Line(DSL):
    """`Data -> String -> DSL -> Line`

    A `Line` is a string representing a series of Elements set by multiple tokens and fields.
    The previous `Element` configurations transit to the following ones.

    DSL stands for Domain-Specific Language: `Line[ Token(,)[ Field(:)[ Parameter(_) ] ] ]`

    The first field(:) for each token(,) in a `Line`, like in `"c:3b:F, c_-_4_1:3b"` has a tag that represents the
    respective `Element`, these are the tags:

        +-------+-----------------+
        | Tag   | Element         |
        +-------+-----------------+
        | "r"   | Rest            |
        | "t"   | Trigger         |
        | "n"   | Note (default)  |
        | "sc"  | Subclip         |
        | "c"   | Chord           |
        | "cl"  | Cluster         |
        | "tu"  | Tuplet          |
        | "tr"  | Triplet         |
        | "br"  | Broken          |
        | "sh"  | Shuffle         |
        | "rs"  | ReversedShuffle |
        | "ga"  | Galop           |
        | "rg"  | Offset          |
        | "of"  | ReversedOffset  |
        | "ro"  | Cluster         |
        | "cc"  | ControlChange   |
        | "pb"  | PitchBend       |
        | "pc"  | ProgramChange   |
        | "at"  | Aftertouch      |
        | "a"   | Automation      |
        | "msb" | BankSelectMSB   |
        | "lsb" | BankSelectLSB   |
        +-------+-----------------+
        
    Parameters
    ----------
    str("") : A DSL string with multiple tokens separated with `,` like `"n:1/8:C5#, n_9:1/8::75"`.
    """
    @staticmethod
    def is_a_line(string: str) -> bool:
        return DSL.has_top_level(string, ",") and DSL.has_top_level(string, ":")


    def get_tokens(self, keep_parenthesis: bool = False) -> list[str]:
        """For things like: `sc:1/4:(:, r:, n:):(:, :):(:, :, :, :), n:1/4`"""
        token_dsl: str = DSL.normalize(self._data)
        tokens: list[str] = []
        depth: int = 0
        start: int = 0

        for index, char in enumerate(token_dsl):
            if char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
            elif char == "," and depth == 0:
                token = token_dsl[start:index]
                tokens.append(token if keep_parenthesis else DSL.strip_parentheses(token))
                start = index + 1

        token = token_dsl[start:]
        tokens.append(token if keep_parenthesis else DSL.strip_parentheses(token))

        return tokens


    def len(self) -> int:
        return len(self.get_tokens())

    
    def get_token(self, index: int, keep_parenthesis: bool = False) -> str | None:
        tokens = self.get_tokens(keep_parenthesis)
        if index < len(tokens):
            return tokens[index]
        return None

    # CHAINABLE OPERATIONS

    def replace_token(self, index: int, token: str) -> Self:
        tokens = self.get_tokens(keep_parenthesis=True)
        # Ensure the index exists
        if index < len(tokens):
            # Replace the token
            tokens[index] = token
            # Rebuild the token string
            self._data = ",".join(tokens)
        return self

    
    def delete_token(self, index: int) -> Self:
        tokens = self.get_tokens(keep_parenthesis=True)
        if index < len(tokens):
            tokens[index] = ""
            # Rebuild the token string
            self._data = ",".join(tokens)
        return self


    def remove_token(self, index: int) -> Self:
        tokens = self.get_tokens(keep_parenthesis=True)
        if index < len(tokens):
            tokens.pop(index)
            # Rebuild the token string
            self._data = ",".join(tokens)
        return self


    def __iadd__(self, operand: any) -> Self:
        match operand:
            case Line():
                if self._data == "":
                    self._data = operand._data
                elif operand._data != "":
                    self._data += ", " + operand._data
            case str():
                self.__iadd__(Line(operand))
        return self # remains as an Inline operand


    def __imul__(self, operand: any) -> Self:
        if isinstance(operand, int) and self._data != "":
            if operand > 1:
                new_line = self._data
                for _ in range(operand - 1):
                    new_line += ", " + self._data
                self._data = new_line
            elif operand == 0:
                self._data = ""
        return self # remains as an Inline operand
    


class Token(DSL):
    """`Data -> String -> DSL -> Token`

    `Token` allows an Element to receive multiple parameters in a single string.
    
    The first field(:) for a token(,), has a tag, where where in `"c:3b:F"` is the tag "c", this tag represents the
    `Chord` element, these are the all available tags:

        +-------+-----------------+
        | Tag   | Element         |
        +-------+-----------------+
        | "r"   | Rest            |
        | "t"   | Trigger         |
        | "n"   | Note (default)  |
        | "sc"  | Subclip         |
        | "c"   | Chord           |
        | "cl"  | Cluster         |
        | "tu"  | Tuplet          |
        | "tr"  | Triplet         |
        | "br"  | Broken          |
        | "sh"  | Shuffle         |
        | "rs"  | ReversedShuffle |
        | "ga"  | Galop           |
        | "rg"  | Offset          |
        | "of"  | ReversedOffset  |
        | "ro"  | Cluster         |
        | "cc"  | ControlChange   |
        | "pb"  | PitchBend       |
        | "pc"  | ProgramChange   |
        | "at"  | Aftertouch      |
        | "a"   | Automation      |
        | "msb" | BankSelectMSB   |
        | "lsb" | BankSelectLSB   |
        +-------+-----------------+
        
    Parameters
    ----------
    str("") : A DSL string with multiple parameters, like, "n:1/8:C5#".
    """
    @staticmethod
    def is_a_token(string: str) -> bool:
        return DSL.has_top_level(string, ":")


    def get_fields(self, keep_parenthesis: bool = False) -> list[str]:
        """For things like: `sc:1/4:(:, r:, n:):(:, :):(:, :, :, :)`"""
        field_dsl: str = DSL.normalize(self._data)
        fields: list[str] = []
        depth: int = 0
        start: int = 0

        for index, char in enumerate(field_dsl):
            if char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
            elif char == ":" and depth == 0:
                field = field_dsl[start:index]
                fields.append(field if keep_parenthesis else DSL.strip_parentheses(field))
                start = index + 1

        field = field_dsl[start:]
        fields.append(field if keep_parenthesis else DSL.strip_parentheses(field))

        return fields


    def get_field(self, index: int, keep_parenthesis: bool = False) -> str | None:
        fields = self.get_fields(keep_parenthesis)
        if index < len(fields):
            return fields[index]
        return None

    
    def len(self) -> int:
        return len(self.get_fields())


    # CHAINABLE OPERATIONS

    def replace_field(self, index: int, field: str) -> Self:
        fields = self.get_fields(keep_parenthesis=True)
        # Ensure the index exists
        if index < len(fields):
            # Replace the field
            fields[index] = field
            # Rebuild the token string
            self._data = ":".join(fields)
        return self


    def delete_field(self, index: int) -> Self:
        fields = self.get_fields(keep_parenthesis=True)
        if index < len(fields):
            fields[index] = ""
            # Rebuild the token string
            self._data = ":".join(fields)
        return self


    def remove_field(self, index: int) -> Self:
        fields = self.get_fields(keep_parenthesis=True)
        if index < len(fields):
            fields.pop(index)
            # Rebuild the field string
            self._data = ":".join(fields)
        return self


    def __iadd__(self, operand: any) -> Self:
        match operand:
            case Line():
                if self._data == "":
                    self._data = operand._data
                elif operand._data != "":
                    self._data += ":" + operand._data
            case str():
                self.__iadd__(Line(operand))
        return self # remains as an Inline operand


    def __imul__(self, operand: any) -> Self:
        if isinstance(operand, int) and self._data != "":
            if operand > 1:
                new_line = self._data
                for _ in range(operand - 1):
                    new_line += ":" + self._data
                self._data = new_line
            elif operand == 0:
                self._data = ""
        return self # remains as an Inline operand
    


class Field(DSL):
    """`Data -> String -> DSL -> Field`

    A `Field` represents the Token components separated with '_', like in `"cl_8:3b:D_-_F_A"`.
    
    The first parameter(_) for a field(:), has a tag, where where in `"ch_3"` is the tag "ch", this tag represents the
    `Channel` operand, these are the all available tags for each `Operand`:
    
        +-------+--------------------+
        | Tag   | Operand            |
        +-------+--------------------+
        | "p"   | Position (default) |
        | "d"   | Duration           |
        | "l"   | Length             |
        | "gt"  | Gate               |
        | "ch"  | Channel            |
        | "pi"  | Pitch              |
        | "dg"  | Degree             |
        | "k"   | Key                |
        | "ks"  | KeySignature       |
        | "md"  | Mode               |
        | "o"   | Octave             |
        | "v"   | Velocity           |
        | "i"   | Inversion          |
        | "sz"  | Size               |
        | "ct"  | Count              |
        | "sw"  | Swing              |
        | "n"   | Number             |
        | "vl"  | Value              |
        | "b"   | Bend               |
        | "pg"  | Program            |
        | "pr"  | Pressure           |
        +-------+--------------------+
        
    Parameters
    ----------
    str("") : Any type of operand.
    """
    @staticmethod
    def is_a_field(string: str) -> bool:
        return DSL.has_top_level(string, "_")

    
    def get_parameters(self, keep_parenthesis: bool = False) -> list[str]:
        """For things like: `n_10`"""
        parameter_dsl: str = DSL.normalize(self._data)
        parameters: list[str] = []
        depth: int = 0
        start: int = 0

        for index, char in enumerate(parameter_dsl):
            if char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
            elif char == "_" and depth == 0:
                field = parameter_dsl[start:index]
                parameters.append(field if keep_parenthesis else DSL.strip_parentheses(field))
                start = index + 1

        field = parameter_dsl[start:]
        parameters.append(field if keep_parenthesis else DSL.strip_parentheses(field))

        return parameters


    def get_parameter(self, index: int, keep_parenthesis: bool = False) -> str | None:
        parameters = self.get_parameters(keep_parenthesis)
        if index < len(parameters):
            return parameters[index]
        return None

    
    def len(self) -> int:
        return len(self.get_parameters())

    # CHAINABLE OPERATIONS

    def replace_parameter(self, index: int, parameter: str) -> Self:
        parameters = self.get_parameters(keep_parenthesis=True)
        # Ensure the index exists
        if index < len(parameters):
            # Replace the field
            parameters[index] = parameter
            # Rebuild the token string
            self._data = "_".join(parameters)
        return self


    def delete_parameter(self, index: int) -> Self:
        parameters = self.get_parameters(keep_parenthesis=True)
        if index < len(parameters):
            parameters[index] = ""
            # Rebuild the token string
            self._data = "_".join(parameters)
        return self


    def remove_parameter(self, index: int) -> Self:
        parameters = self.get_parameters(keep_parenthesis=True)
        if index < len(parameters):
            parameters.pop(index)
            # Rebuild the parameter string
            self._data = ":".join(parameters)
        return self


    def __iadd__(self, operand: any) -> Self:
        match operand:
            case Parameter():
                if isinstance(operand._data, str):
                    if self._data == "":
                        self._data = operand._data
                    elif operand._data != "":
                        self._data += "_" + operand._data
            case str():
                self.__iadd__(Parameter(operand))
        return self # remains as an Inline operand

    
    def __imul__(self, operand: any) -> Self:
        if isinstance(operand, int) and self._data != "":
            if operand > 1:
                new_line = self._data
                for _ in range(operand - 1):
                    new_line += "_" + self._data
                self._data = new_line
            elif operand == 0:
                self._data = ""
        return self # remains as an Inline operand
    


class To(String):
    """`Data -> String -> To`

    Sets the destination name Device in a `JsonTalkie` communication.

    Parameters
    ----------
    str("Device") : Name of the targeted Device.
    """
    def __init__(self, to: str = "Device"):    # By default is "Device"
        super().__init__(to)



class Name(String):
    """`Data -> String -> Name`

    `Clip` parameter that sets the name of the track for the Midilist exporting.
    Basically works like a tag on a `Clip`, where multiple clips can share the same track name.

    Parameters
    ----------
    str("Track 1") : Name of the `Clip` track.
    """
    def __init__(self, track_name: str = "Track 1"):    # By default is "Track 1"
        super().__init__(track_name)



class Sample(String):
    """`Data -> String -> Sample`

    The name of the sample being used by the `DrumKit` in the `Clip`.

    Parameters
    ----------
    str("Kick") : Name of the sample in the clip's drum kit.
    """
    def __init__(self, track_name: str = "Kick"):
        super().__init__(track_name)



class FilePath(String):
    """`Data -> String -> FilePath`

    The File path to a given file, like, "/drum_kits/default.json".

    Parameters
    ----------
    str("/drum_kits/default.json") : The filepath to a given file.
    """
    def __init__(self, file_path: str = "/drum_kits/default.json"):
        super().__init__(file_path)


    def loadFile(self) -> dict:
        import json
        try:
            with open(self._data, "r") as infile:
                return json.load(infile)
        except Exception as e:
            print(f"Unable to Load the file: {self._data}")
        return ol.Null()


    def __mod__(self, operand: o.T) -> o.T:
        match operand:
            case dict():
                return self.loadFile()
            case str():
                return self._data
            case _:
                return super().__mod__(operand)
            
        

class Serialization(Data):
    """`Data -> Serialization`

    Serialized data representing all the parameters of a given `Operand`.

    Parameters
    ----------
    dict(None) : A dictionary with all the `Operand` configuration.
    """
    def __init__(self, serialization: dict | o.Operand = None):
        super().__init__()
        match serialization:
            case o.Operand():
                self._data = serialization.copy()
            case dict():
                self._data = o.deserialize(serialization)
            case _:
                self._data = ol.Null()  # Contrary to None, ol.Null allows .copy() of itself


    def __mod__(self, operand: o.T) -> o.T:
        """
        The % symbol is used to extract a Parameter, for the case a Serialization(),
        those Operands are pass right away to the self Data Operand, with the
        exception of "% Operand()", that returns the self Data operand.

        Examples
        --------
        >>> serialization = Serialization() << Retrigger("D")
        >>> serialization % DataSource( Duration() ) >> Print(False)
        {'class': 'Duration', 'parameters': {'time_unit': {'class': 'NoteValue', 'parameters': {'value': 0.03125}}}}
        >>> serialization = Serialization() << (Retrigger("D") << Division(6))
        >>> serialization % DataSource( Duration() ) >> Print(False)
        {'class': 'Duration', 'parameters': {'time_unit': {'class': 'NoteValue', 'parameters': {'value': 0.08333333333333333}}}}
        """
        if isinstance(self._data, o.Operand):
            match operand:
                case dict():
                    if isinstance(self._data, o.Operand):
                        return self._data.getSerialization()
                    return dict()
        return super().__mod__(operand)


    def __eq__(self, other: o.Operand | dict) -> bool:
        if self._data is None:
            if isinstance(other, Data) and other._data is None:
                return True # If both have Null data then they are equal
            return False
        if isinstance(self._data, o.Operand):
            match other:
                case dict():
                    return self._data.getSerialization() == other
                case Serialization():
                    return self._data == other._data
                case o.Operand():
                    return self._data.__class__ == other.__class__ and self._data == other  # Just compares the Operand
                case _:
                    return False
        return super().__eq__(other)


    if TYPE_CHECKING:
        from .operand_rational import Position


    def getPlaylist(self, position_beats: Fraction | None = None) -> list:
        match self._data:
            case o.Operand():
                return self._data.getPlaylist(position_beats)
            case list():
                return self._data
        return []


    def getMidilist(self, midi_track = None, position_beats: Fraction | None = None) -> list:
        match self._data:
            case o.Operand():
                return self._data.getMidilist(midi_track, position_beats)
            case list():
                return self._data
        return []


    def getSerialization(self) -> dict:
        match self._data:
            case o.Operand():
                return self._data.getSerialization()
        return {}

    # CHAINABLE OPERATIONS

    def loadSerialization(self, serialization: dict) -> 'Serialization':
        self._data = o.deserialize(serialization)
        return self


    def __lshift__(self, operand: any) -> Self:
        operand = self._tail_wrap(operand)    # Processes the tailed self operands if existent
        match operand:
            case Serialization():
                super().__lshift__(operand)
                self._data = operand._data.copy()   # It's and Operand for sure
            case Pipe():
                match operand._data:
                    case o.Operand():
                        self._data = operand._data
                    case dict():
                        self._data = o.deserialize(operand._data)
            case o.Operand():   # DON'T REMOVE THIS STEP !!
                self._data = operand.copy()
            case dict():
                self._data = o.deserialize(operand)
        return self


    def __rrshift__(self, operand: o.T) -> o.T:
        if not isinstance(self._data, ol.Null) and isinstance(operand, o.Operand) and isinstance(self._data, o.Operand):
            return operand >> self._data
        else:
            return super().__rrshift__(operand)


    def __add__(self, operand: 'o.Operand') -> 'o.Operand':
        return self._data + operand


    def __sub__(self, operand: any) -> 'o.Operand':
        return self._data - operand


    def __mul__(self, operand: any) -> 'o.Operand':
        return self._data * operand


    def __truediv__(self, operand: any) -> 'o.Operand':
        return self._data / operand



class Deserialize(Serialization):
    """`Data -> Serialization -> Deserialize`

    This `Operand` allows the direct reading of a dict into its respective `Operand` type.

    Parameters
    ----------
    dict() : The content dictionary to load the `Operand` serialization from.
    """
    def __new__(self, serialization: dict = {}):
        if "content" in serialization and "filetype" in serialization and \
                serialization["filetype"] == "Json Midi Creator" and serialization["url"] == "https://github.com/ruiseixasm/JsonMidiCreator":
            operand_serialization: dict = serialization["content"]
            return o.deserialize(operand_serialization)  # Must convert to an Operand
        return None



class Load(Serialization):
    """`Data -> Serialization -> Load`

    This `Operand` allows the loading of a saved file directly in to its respective `Operand` type.

    Parameters
    ----------
    str("json/_Save_jsonMidiCreator.json") : The filename and respective path to load the `Operand` serialization from.
    """
    def __new__(self, filename: str = "json/_Save_jsonMidiCreator.json"):
        if isinstance(filename, str):
            operand_data = self.load_operand_data(filename)
            if operand_data:
                return o.deserialize(operand_data)   # Must convert to an Operand
            return None


    @staticmethod
    def load_operand_data(filename: str) -> dict:
        file_path: str = filename
        if not isinstance(file_path, str):
            file_path = None
        return {} if file_path is None else c.loadJsonMidiCreator(file_path)



class Device(Data):
    """`Data -> Device`

    Keeps a string as the name of the given midi device it represents.
    It can be a substring and not the full name of the device.

    Parameters
    ----------
    str("Synth") : The device name connected via midi.
    """
    def __init__(self, device: str = "Synth"):
        super().__init__( device if isinstance(device, str) else "Synth" )



class Axes(Data):
    """`Data -> Axes`

    The axes set by the `ArticulatedPlot` class on the `Clip` made of 8 integers as `list[int]`.
    """
    pass


